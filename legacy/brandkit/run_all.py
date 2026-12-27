#!/usr/bin/env python3
"""Rebuild everything from the public data: download -> corpus -> analysis/models -> brandable dictionary.

  python run_all.py          (about 2-3 minutes after the downloads)
"""
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
STEPS = ["fetch_data.py", "step1_corpus.py", "step2_analyze.py", "step3_dictionary.py"]

for s in STEPS:
    print(f"\n=== {s} ===", flush=True)
    r = subprocess.run([sys.executable, "-W", "ignore", str(HERE / s)], cwd=HERE)
    if r.returncode != 0:
        sys.exit(f"{s} failed (exit {r.returncode})")
print("\nDone. Try:  python generate.py --seeds <two or three words about your product>")
