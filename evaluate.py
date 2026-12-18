"""Measurements (optional): score AI Retrieval with the 33 test questions.

    python evaluate.py                  # all four search variants
    python evaluate.py --runs hybrid+rerank
    python evaluate.py --questions questions-in-english.tsv --label ai-retrieval-english

To compare two knowledge bases that don't hold quite the same articles, write down the articles
of one with --list-articles FILE, and score both with --only FILE: the other articles are then
dropped from every ranking, as if they had not been loaded.

For each question we ask for the top 50 chunks (retrieve-chunks), turn the chunks into articles
by file name (keeping each article's best rank), and look for the article that answers the
question. hit@5 = the share of questions whose article is among the first 5 articles.

Retrieving chunks costs no MCU; reranking costs 6 MCU per 1,000 queries. One full run of the
four variants is 132 requests, at most 2 a second (the API's limit), so about 2 minutes.
"""
import argparse, os, time
import pyarrow.parquet as pq
from common import (AIRetrieval, DATA, RESULTS, load_only, load_questions, mcu_used, median,
                    page_id_from_filename, rank_of, save_json, summarize, table, unique_in_order)

VARIANTS = {   # name: (retrieval_method, rerank)
    "hybrid+rerank": ("hybrid", True),     # the knowledge base's default
    "hybrid": ("hybrid", False),
    "semantic": ("semantic", False),
    "fulltext": ("fulltext", False),
}

parser = argparse.ArgumentParser()
parser.add_argument("--runs", default=",".join(VARIANTS), help="comma-separated variants")
parser.add_argument("--top-k", type=int, default=50)
parser.add_argument("--label", default="ai-retrieval", help="name of the results file")
parser.add_argument("--questions", default="questions.tsv",
                    help="questions-in-english.tsv has the same 33 questions, all in English")
parser.add_argument("--only", help="file of page ids, one per line: score only these articles")
parser.add_argument("--list-articles", help="write the page ids in this knowledge base to this file")
args = parser.parse_args()
only = load_only(args.only)

air = AIRetrieval()
kb = air.knowledge_base()
# The knowledge base's own document_count and total_chunks stayed at 0 in the preview, so count
# the documents and their chunks from the documents list instead.
docs, offset = [], 0
while True:
    page = air.documents(limit=100, offset=offset)
    docs += page.get("documents", [])
    offset += len(page.get("documents", []))
    if not page.get("documents") or offset >= page.get("total", 0):
        break
kb["document_count"] = len(docs)
kb["total_chunks"] = sum(d.get("chunks_created") or 0 for d in docs)
kb["total_pages"] = sum(d.get("page_count") or 0 for d in docs)
if args.list_articles:
    ids = sorted({page_id_from_filename(d.get("filename") or d.get("source_name"))
                  for d in docs if d.get("status") == "ingested"} - {None})
    os.makedirs(os.path.dirname(os.path.abspath(args.list_articles)), exist_ok=True)
    open(args.list_articles, "w").write("".join(f"{i}\n" for i in ids))
    print(f"Wrote the {len(ids):,} articles in this knowledge base to {args.list_articles}")
questions = load_questions(args.questions)
titles = {r["page_id"]: r["title"] for r in
          pq.read_table(os.path.join(DATA, "articles-en.parquet"), columns=["page_id", "title"]).to_pylist()}
usage_before = air.usage()

runs, per_question = {}, {}
for name in args.runs.split(","):
    method, rerank = VARIANTS[name]
    rows = []
    for q in questions:
        t = time.perf_counter()
        res = air.retrieve_chunks(q["question"], top_k=args.top_k, method=method, rerank=rerank)
        ms = (time.perf_counter() - t) * 1000
        ranked = unique_in_order(page_id_from_filename(c.get("file_name") or c.get("document_name"))
                                 for c in res.get("chunks", []))
        ranked = [p for p in ranked if only is None or p in only]
        r = rank_of(int(q["expected_page_id"]), ranked)
        rows.append({"id": int(q["id"]), "lang": q["lang"], "rank": r, "ms": round(ms),
                     "chunks": len(res.get("chunks", [])),
                     "top3": [titles.get(p, str(p)) for p in ranked[:3]]})
        time.sleep(0.5)                       # stay under 2 requests a second
    runs[name] = summarize(rows)
    runs[name]["median_ms"] = median([r["ms"] for r in rows])
    per_question[name] = rows
    a = runs[name]["all"]
    print(f"{name:14} hit@1 {a['hit@1']:.0%}  hit@5 {a['hit@5']:.0%}  hit@10 {a['hit@10']:.0%}  "
          f"MRR {a['mrr']:.2f}  median {runs[name]['median_ms']} ms")

usage_after = air.usage()
save_json(f"{args.label}.json", {
    "knowledge_base": {k: kb.get(k) for k in ("name", "region", "configuration", "reranker_enabled",
                                               "document_count", "total_chunks", "total_pages")},
    "top_k": args.top_k, "questions_file": args.questions,
    "only": f"{args.only} ({len(only)} articles)" if only else None,
    "summary": runs, "questions": per_question,
    "mcu_used_before": mcu_used(usage_before), "mcu_used_after": mcu_used(usage_after)})

# A readable report next to the JSON.
lines = [f"# AI Retrieval: {len(questions)} test questions", "",
         f"Knowledge base: {kb.get('document_count')} documents, {kb.get('total_chunks')} chunks, "
         f"embedding {(kb.get('configuration') or {}).get('embedding_model')}. Top {args.top_k} chunks per question, "
         "turned into articles."
         + (f" Scored only on the {len(only):,} articles in {args.only}." if only else ""),
         "", table(runs), "",
         "| Run | median response time |", "|---|---|"]
lines += [f"| {n} | {s['median_ms']} ms |" for n, s in runs.items()]
first = next(iter(per_question))
lines += ["", f"## Not in the top 5 ({first})", ""]
for q, r in zip(questions, per_question[first]):
    if not r["rank"] or r["rank"] > 5:
        lines.append(f"- [{q['lang']}] {q['question']} → expected *{q['expected_title']}*, "
                     f"rank {r['rank'] or '>50'}; top: {', '.join(r['top3'])}")
open(os.path.join(RESULTS, f"{args.label}.md"), "w").write("\n".join(lines) + "\n")
print(f"\nWrote results/{args.label}.md and .json. MCU used this month: "
      f"{mcu_used(usage_before)} → {mcu_used(usage_after)}")
