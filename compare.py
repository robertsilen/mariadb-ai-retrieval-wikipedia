"""Measurements (optional): put AI Retrieval and the MariaDB baseline side by side.

    python compare.py        # reads results/*.json, writes results/comparison.md
"""
import json, os
from common import RESULTS, table

runs = {}
for name, prefix in (("ai-retrieval.json", "AI Retrieval"), ("baseline.json", "")):
    path = os.path.join(RESULTS, name)
    if not os.path.exists(path):
        print(f"(no results/{name} yet)")
        continue
    for run, s in json.load(open(path))["summary"].items():
        runs[f"{prefix}: {run}" if prefix else run] = s

if not runs:
    raise SystemExit("Run evaluate.py and baseline.py first.")
text = ("# AI Retrieval vs. MariaDB Vector on the same 5,254 English articles\n\n"
        "33 test questions (10 English, 10 Swedish, 13 Finnish). A hit is the article that answers "
        "the question among the first k articles.\n\n" + table(runs) + "\n")
open(os.path.join(RESULTS, "comparison.md"), "w").write(text)
print(text)
