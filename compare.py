"""Measurements (optional): put AI Retrieval and the MariaDB baseline side by side.

    python compare.py                        # results/ai-retrieval.json + baseline.json -> results/comparison.md
    python compare.py results/layout-aware   # every run in that folder -> its own comparison.md

Runs with the questions in English (--questions questions-in-english.tsv) get a table of their own.
"""
import json, os, sys
from common import RESULTS, table

# File name (without .json, and without -english) -> how its runs are named in the table.
NAMES = {"ai-retrieval": "AI Retrieval", "basic": "AI Retrieval, Basic",
         "layout-aware": "AI Retrieval, Layout-aware"}
ORDER = ["ai-retrieval", "basic", "layout-aware", "baseline", "local"]

folder = sys.argv[1] if len(sys.argv) > 1 else RESULTS
if os.path.abspath(folder) == os.path.abspath(RESULTS):
    files = ["ai-retrieval.json", "baseline.json"]
else:
    files = [f for f in os.listdir(folder) if f.endswith(".json")]

tables, articles = {"questions.tsv": {}, "questions-in-english.tsv": {}}, set()
base = lambda f: f[:-5].removesuffix("-english")
for name in sorted(files, key=lambda f: (ORDER.index(base(f)) if base(f) in ORDER else 99, f)):
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        print(f"(no {path} yet)")
        continue
    data = json.load(open(path))
    if "summary" not in data:
        continue
    prefix = NAMES.get(base(name), "")
    tables[data.get("questions_file", "questions.tsv")].update(
        {f"{prefix}: {run}" if prefix else run: s for run, s in data["summary"].items()})
    articles.add(data.get("only"))

if not any(tables.values()):
    raise SystemExit("Run evaluate.py and baseline.py first.")
scopes = articles - {None}           # a run without --only has all the articles of its own source
scope = next(iter(scopes)) if len(scopes) == 1 else None
text = ["# AI Retrieval vs. MariaDB Vector on the same English articles", "",
        (f"Scored on the articles in {scope}; other articles are dropped from the rankings. "
         if scope else "All 5,254 articles. ")
        + "A hit is the article that answers the question among the first k articles.", ""]
if tables["questions.tsv"]:
    text += ["## The 33 questions as asked (10 English, 10 Swedish, 13 Finnish)", "",
             table(tables["questions.tsv"]), ""]
if tables["questions-in-english.tsv"]:
    text += ["## The same 33 questions, all in English", "",
             "The en, sv and fi columns are the language each question was first asked in.", "",
             table(tables["questions-in-english.tsv"]), ""]
text = "\n".join(text)
open(os.path.join(folder, "comparison.md"), "w").write(text)
print(text)
