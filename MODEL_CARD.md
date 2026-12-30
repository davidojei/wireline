# Model card: Wireline

## Intended use
A portfolio and research demonstration of time-series fault warning. Not for operational or
safety decisions.

## Model
Multiclass logistic regression on rolling one-minute features (changes, spread, slope, frozen
sensor share, valve movement). Valve positions and missing-sensor flags are left out because they
mostly described how a well was set up. One model per cross-validation fold.

## Data
Petrobras 3W 2.0.0, offshore wells. Events 3 and 6 are excluded (2 real wells each). Training uses
real, simulated and hand-drawn files; validation and testing use real files only.

## Warning rule
A warning needs 3 minutes in a row above the line, and repeats hourly if it stays on. The line is
set on validation wells for 1 false warning per day. On test wells the rate was 2.8.

## Limits
- Results say nothing about other fields or onshore wells.
- Few wells per problem, so per-problem results are uncertain.
- Test results were looked at several times during development, so they are probably optimistic.
- Every well is used for validation in one fold and testing in another.
- The luck comparison assumes warnings arrive at random; real ones cluster.
- The API does not remember earlier requests, so a live system would need to store warning state.
- An unseen well uses a fixed default model and its performance is unknown.

## Safety
Silence does not mean a well is healthy. Model files (joblib) can run code: load only your own.
