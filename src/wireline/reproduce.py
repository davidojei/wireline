"""Reproduce training and evaluation with one command: python -m wireline.reproduce"""

import subprocess
import sys

STEPS = [
    ["wireline.train"],
    ["wireline.chance", "reports/logistic"],
    ["wireline.simple"],
    ["wireline.export"],
]

for step in STEPS:
    print(f"\n=== {' '.join(step)} ===", flush=True)
    subprocess.run([sys.executable, "-m", *step], check=True)
