# Experiments, including failed ones

## Baseline: logistic regression
1. Score = 1 - P(normal). **Failed:** rounded to 1.0, so thresholds could not separate minutes.
2. Log-space score, no clipping. **Failed:** extreme feature values gave thresholds up to about 1e21
   and the solver did not converge.
3. Scaled features clipped to [-10, 10]: converged. Current baseline.

Both changes were made after looking at validation thresholds, not test results.

## Diagnosis: false alarms on WELL-00006
Baseline alarms in 88 of its 117 test files, mostly named event 4. The strongest contributions
come from valve positions (ESTADO-M2, ESTADO-SDV-GL) and missing-sensor flags, which describe
how a well is set up more than whether a fault is developing. Found by looking at test results.

## Experiment: drop valve positions and missing flags (`--no-setup`)
Run with simulated data, on the author's assistant's machine.

| | All features | No setup features |
|---|---|---|
| Validation: files detected | 46 | 54 |
| Validation: files warned early | 26 | 31 |
| Test: false alarms per normal day | 4.8 | 2.8 |
| Test: WELL-00006 false alarms | 446 | 71 |
| Test: files detected | 70 | 62 |
| Test: event 7 detected (of 36) | 11 | 1 |
| Test: event 1 detected (of 4) | 3 | 0 |

Kept on validation totals, though validation lost one event 7 detection (3 to 2).
Caveats: the idea came from test results, and each well serves as validation in one fold and
test in another. The false alarm budget of 1 per day is still not met.

## Experiment: LightGBM, no setup features (`--model lightgbm`): worse, not adopted
Fixed conservative settings, not tuned. Same rows, folds and alert rules as the baseline.

| | Logistic regression | LightGBM |
|---|---|---|
| Validation: files detected | 54 | 47 |
| Validation: files warned early | 31 | 19 |
| Test: false alarms per normal day | 2.8 | 9.4 |

1454 of LightGBM's 1577 false alarms came from WELL-00002. Cause not yet investigated.
LightGBM still sees which sensors are missing (as NaN), even without the missing flags.

## Experiment: scale to each sensor's own past (`--relative`): not adopted
| | LogReg | LogReg, scaled | LightGBM | LightGBM, scaled |
|---|---|---|---|---|
| Validation: files detected | 54 | 80 | 47 | 36 |
| Validation: warned early (of 42) | 31 | 11 | 19 | 19 |
| Test: false alarms per normal day | 2.8 | 2.0 | 9.4 | 7.3 |

Scaled LogReg's higher total is mostly event 4 (343 files). Events 2 and 8 lost detections and
early warnings collapsed, so it fails the rule. Tuning stops here.
Current model: logistic regression with `--no-setup`. False alarm budget of 1 per day: not met.

## Check: early warnings vs random alarms (`wireline.chance`)
Event 2: 11 of 11 warned, 0.1 to 1.9 expected by chance. Event 8: 11 of 12, 8.0 to 11.8 expected,
so no evidence of skill there. Event 5: 6 of 7, 2.9 to 4.0 expected (weak, 3 wells).

The setup features are now dropped by default (`--keep-setup` restores them).

## Baseline: simple pressure/temperature rule (`python -m wireline.simple`)
| | Simple rule | Logistic regression |
|---|---|---|
| Event 2 warned (of 11) | 11 | 11 |
| Event 2 median warning, minutes | 69 | 83 |
| False alarms per normal day | 6.7 | 2.8 |

The rule catches DHSV closure just as often. The model's gain is fewer false alarms.
Neither meets the budget of 1 per day.
