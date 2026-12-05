"""Step 6: let AI Retrieval write answers with sources, for 10 of the test questions.

    python answers.py
    python answers.py --llm-model <model>     # another generation model for this run

Writes results/answers.md: each answer, the articles it cites, and whether the article that
answers the question is among them. Whether the answer itself is right is for you to check.
Generation is the expensive part: with Claude Sonnet 5, 10 answers cost roughly 2 MCU.
"""
import argparse, os, time
from common import AIRetrieval, RESULTS, load_questions, mcu_used, page_id_from_filename

PICK = [1, 2, 4, 29, 30, 9, 11, 31, 18, 32]   # 5 English, 3 Swedish, 2 Finnish questions

parser = argparse.ArgumentParser()
parser.add_argument("--llm-model")
parser.add_argument("--top-k", type=int, default=10)
args = parser.parse_args()

air = AIRetrieval()
questions = {int(q["id"]): q for q in load_questions()}
before = mcu_used(air.usage())
lines = ["# Generated answers", "",
         f"`retrieve-chunks-and-generate`, hybrid search, top {args.top_k} chunks"
         + (f", model {args.llm_model}" if args.llm_model else ", the knowledge base's model") + ".", ""]
cited_right = 0
for qid in PICK:
    q = questions[qid]
    t = time.perf_counter()
    res = air.generate(q["question"], top_k=args.top_k, llm_model=args.llm_model)
    seconds = time.perf_counter() - t
    cited = []
    for c in res.get("citations", []):
        name = c.get("document_name") or ""
        if name not in cited:
            cited.append(name)
    ok = any(page_id_from_filename(n) == int(q["expected_page_id"]) for n in cited)
    cited_right += ok
    lines += [f"## {qid}. [{q['lang']}] {q['question']}", "",
              f"Expected article: *{q['expected_title']}* — {'cited' if ok else '**not cited**'}. "
              f"{seconds:.1f} s.", "", res.get("answer", "").strip(), "",
              "Cited: " + (", ".join(f"`{n}`" for n in cited) or "nothing"), ""]
    print(f"{qid:2} {'✓' if ok else '✗'} {seconds:4.1f} s  {q['question'][:70]}")
    time.sleep(0.5)

after = mcu_used(air.usage())
lines.insert(4, f"The expected article was cited in {cited_right} of {len(PICK)} answers. "
                f"MCU used this month: {before} → {after}.\n")
os.makedirs(RESULTS, exist_ok=True)
open(os.path.join(RESULTS, "answers.md"), "w").write("\n".join(lines) + "\n")
print(f"\nExpected article cited in {cited_right}/{len(PICK)}. Wrote results/answers.md. MCU: {before} → {after}")
