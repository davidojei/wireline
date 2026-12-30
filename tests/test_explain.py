import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from wireline.explain import contributions


def test_contributions_add_up_to_the_model_logits():
    rng = np.random.default_rng(0)
    x = pd.DataFrame(rng.normal(size=(300, 3)), columns=["a__slope", "b__slope", "c__slope"])
    y = np.repeat([0, 2, 8], 100)
    model = make_pipeline(StandardScaler(), LogisticRegression()).fit(x, y)
    row = x.iloc[[5]]
    logits = model.decision_function(row)[0]
    intercept = model[-1].intercept_
    total = contributions(model, row, 8).sum() + intercept[2] - intercept[0]
    assert np.isclose(total, logits[2] - logits[0])
