import numpy as np

from wireline.alerts import alarm_starts, choose_threshold, false_alarms_per_day
from wireline.evaluate import score_instance


def test_alarm_needs_consecutive_minutes_and_repeats_when_stuck():
    assert alarm_starts([1, 1, 0, 1, 1, 1], 0.5).tolist() == [False] * 5 + [True]
    assert alarm_starts(np.ones(123), 0.5).sum() == 3


def test_threshold_respects_budget():
    rng = np.random.default_rng(0)
    data = [(rng.random(5000), np.ones(5000, dtype=bool))]
    threshold = choose_threshold(data, budget=1.0)
    assert false_alarms_per_day(data, threshold, 3, 60) <= 1.0


def test_warning_time_counts_from_first_alarm_to_established_fault():
    labels = [0] * 10 + [108] * 20 + [8] * 5
    scores = [0] * 14 + [1] * 21
    out = score_instance(labels, scores, [8] * 35, 8, 0.5, 3, 60)
    assert out["warning_minutes"] == 30 - 16
    assert out["false_alarms"] == 0 and out["named_correctly"]
