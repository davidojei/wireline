# Wireline

![CI](https://github.com/davidojei/wireline/actions/workflows/ci.yml/badge.svg)

An early-warning research project for oil wells. It reads sensor data, raises a warning when a
problem seems to be building up, guesses which problem, and says what it noticed.

**It is not ready to run real wells: it gives too many false warnings.**
The name nods to oilfield wireline work. **This project does not process wireline logs.**

![Dashboard replaying a recording](docs/dashboard.png)

## Results

Tested on 40 real wells. Each well was scored by a model that never trained on it.

| Question | Answer |
|---|---|
| False warnings per day of healthy running | 2.8 (target: 1, **not met**) |
| Safety valve shutting by itself, warned early | 11 of 11 files, median 83 minutes before |
| Would random warnings do that? | No: about 0.1 to 1.9 of 11 expected by luck |
| Ice-like blockage (hydrate), warned early | 11 of 12, but luck would give 8 to 12 |
| Simple pressure/temperature rule, same valve test | 11 of 11, but 6.7 false warnings per day |

The model's advantage over the simple rule is fewer false warnings, not more valve closures caught.

| Problem (3W event) | Files | Noticed | Warned early |
|---|---|---|---|
| Rise in water and sediment (1) | 4 | 0 | 0 of 4 |
| Safety valve shuts by itself (2) | 22 | 22 | 11 of 11 |
| Unsteady flow (4) | 343 | 15 | not measurable |
| Rapid drop in output (5) | 11 | 8 | 6 of 7 (weak evidence) |
| Mineral build-up in control valve (7) | 36 | 1 | 1 of 5 |
| Blockage in main pipe (8) | 14 | 12 | 11 of 12 (no better than luck) |
| Blockage in service pipe (9) | 57 | 6 | 0 of 3 |

"Warned early" counts only files that contain healthy, developing and established periods.

## Where it fails

- False warnings pile up on a few wells.
- It often names the wrong problem.
- Some warnings react to frozen or faulty sensors.
- An alert already on before a fault starts is counted as a miss.

## How it works

```
sensor readings -> 1-minute summaries (past only) -> logistic regression -> warning + reasons
```

- **Split by well:** 3 folds train, 1 sets the warning line, 1 tests.
- **Real data only for testing.** Simulated and hand-drawn files are used for training only.
- **No future data:** tests change later readings and check earlier features do not move.
- LightGBM and per-well scaling were tried and rejected. See [EXPERIMENTS.md](EXPERIMENTS.md).

## Run it

Python 3.11 or newer (developed on 3.14) and about 2 GB for the data.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt -c constraints.txt
git clone --depth 1 https://github.com/petrobras/3W data/3W
$env:PYTHONPATH="src"
python -m wireline.reproduce    # train, evaluate, save the model
pytest
uvicorn api.main:app --port 8001
```

Dashboard: it shows saved model output, so it needs no API. Refresh the recordings with
`python -m api.export_replays`, then `cd dashboard`, `npm ci`, `npm run dev`, and open
http://localhost:3000.

Docker (API only, after `reproduce`):

```powershell
docker build -t wireline .
docker run --rm -p 8001:8001 -v "${PWD}/models:/app/models" -v "${PWD}/data:/app/data" wireline
```

## Data

[Petrobras 3W Dataset 2.0.0](https://github.com/petrobras/3W), data under CC BY 4.0, credit
Petrobras. See [MODEL_CARD.md](MODEL_CARD.md) for limits.
