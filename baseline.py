"""The yardstick: the same 33 questions on the same 5,254 English articles, searched by your own
MariaDB with MariaDB Vector (the ready-made bge-m3 vectors of dataset S, one per article) and
FULLTEXT.

    docker compose up -d                 # a MariaDB on port 3310, or set BASELINE_DB_* in .env
    ollama pull bge-m3                   # the embedding model of the stored vectors
    python baseline.py --load            # once: tables + 5,254 articles and vectors (~1 min)
    python baseline.py                   # score it

Three searches, each giving the top 50 articles:
  vector   ORDER BY VEC_DISTANCE_COSINE(...) LIMIT 50, using the vector index
  fulltext MATCH(title, text) AGAINST (...) in natural language mode
  hybrid   both, fused with reciprocal rank fusion (RRF) in one SQL statement
"""
import argparse, getpass, json, os, time
from array import array
import mariadb, pyarrow.parquet as pq, requests
from common import (DATA, RESULTS, env, load_only, load_questions, median, rank_of, save_json,
                    summarize, table)

parser = argparse.ArgumentParser()
parser.add_argument("--load", action="store_true", help="create the tables and load the data")
parser.add_argument("--questions", default="questions.tsv",
                    help="questions-in-english.tsv has the same 33 questions, all in English")
parser.add_argument("--label", default="baseline", help="name of the results file")
parser.add_argument("--only", help="file of page ids, one per line: score only these articles "
                    "(the others are dropped from the top 50, as if they were not loaded)")
args = parser.parse_args()
only = load_only(args.only)

DB = dict(host=env("BASELINE_DB_HOST", "127.0.0.1"), port=int(env("BASELINE_DB_PORT", 3310)),
          user=env("BASELINE_DB_USER", "wiki"), password=env("BASELINE_DB_PASSWORD", "wiki"))
if env("BASELINE_DB_SOCKET"):                       # e.g. a Homebrew MariaDB: /tmp/mysql.sock
    DB = dict(unix_socket=env("BASELINE_DB_SOCKET"), user=env("BASELINE_DB_USER", getpass.getuser()))
NAME = env("BASELINE_DB_NAME", "wiki")
OLLAMA = env("OLLAMA_URL", "http://localhost:11434")
EF_SEARCH = 80   # candidates the vector index looks at; with M=16 this finds the exact top 10

con = mariadb.connect(**DB, autocommit=True)
cur = con.cursor()

if args.load:
    cur.execute(f"CREATE DATABASE IF NOT EXISTS {NAME}")
    cur.execute(f"USE {NAME}")
    cur.execute("DROP TABLE IF EXISTS article_en_vector, article_en")
    cur.execute("""CREATE TABLE article_en (
        page_id INT PRIMARY KEY, wikidata_id VARCHAR(16), title VARCHAR(255) NOT NULL,
        url VARCHAR(512), text MEDIUMTEXT NOT NULL,
        FULLTEXT (title, text))""")
    # A VECTOR INDEX needs a NOT NULL column. M=16 instead of the default 6: with 1,024
    # dimensions the default missed a fifth of the true top 10 (mariadb-vector-wikipedia-rag).
    cur.execute("""CREATE TABLE article_en_vector (
        page_id INT PRIMARY KEY, embedding VECTOR(1024) NOT NULL,
        VECTOR INDEX (embedding) M=16 DISTANCE=cosine)""")
    t = time.time()
    rows = pq.read_table(os.path.join(DATA, "articles-en.parquet"),
                         columns=["page_id", "wikidata_id", "title", "url", "text"]).to_pylist()
    for i in range(0, len(rows), 200):
        cur.executemany("INSERT INTO article_en VALUES (?, ?, ?, ?, ?)",
                        [(r["page_id"], r["wikidata_id"], r["title"], r["url"], r["text"])
                         for r in rows[i:i + 200]])
    vectors = pq.read_table(os.path.join(DATA, "vectors-bge-m3-en.parquet"),
                            columns=["page_id", "embedding"]).to_pylist()
    for i in range(0, len(vectors), 500):        # a VECTOR column takes little-endian float32 bytes
        cur.executemany("INSERT INTO article_en_vector VALUES (?, ?)",
                        [(v["page_id"], array("f", v["embedding"]).tobytes()) for v in vectors[i:i + 500]])
    print(f"Loaded {len(rows):,} articles and {len(vectors):,} vectors in {time.time() - t:.0f} s")

cur.execute(f"USE {NAME}")
cur.execute(f"SET mhnsw_ef_search = {EF_SEARCH}")

VECTOR_SQL = """
SELECT page_id, VEC_DISTANCE_COSINE(embedding, VEC_FromText(?)) AS distance
FROM article_en_vector ORDER BY distance LIMIT 50"""

FULLTEXT_SQL = """
SELECT page_id, MATCH(title, text) AGAINST (?) AS relevance
FROM article_en WHERE MATCH(title, text) AGAINST (?) ORDER BY relevance DESC LIMIT 50"""

# Reciprocal rank fusion: each article scores 1/(60 + rank) in each list, and the sums decide.
# The rank must come from the window's own ORDER BY: a derived table's order is not kept.
HYBRID_SQL = f"""
WITH v AS (SELECT page_id, ROW_NUMBER() OVER (ORDER BY distance) AS r FROM ({VECTOR_SQL}) x),
     f AS (SELECT page_id, ROW_NUMBER() OVER (ORDER BY relevance DESC) AS r FROM ({FULLTEXT_SQL}) y)
SELECT page_id, SUM(1 / (60 + r)) AS score
FROM (SELECT * FROM v UNION ALL SELECT * FROM f) both_lists
GROUP BY page_id ORDER BY score DESC LIMIT 50"""


def embed(text):
    r = requests.post(f"{OLLAMA}/api/embed", timeout=300, json={
        "model": "bge-m3", "input": [text], "options": {"num_ctx": 8192, "num_batch": 8192}})
    r.raise_for_status()
    return json.dumps(r.json()["embeddings"][0])


def search(sql, params):
    t = time.perf_counter()
    cur.execute(sql, params)
    ids = [row[0] for row in cur.fetchall()]
    return ids, (time.perf_counter() - t) * 1000


questions = load_questions(args.questions)
cur.execute("SELECT page_id, title FROM article_en")
titles = dict(cur.fetchall())
runs, per_question = {}, {"vector": [], "fulltext": [], "hybrid": []}
embed_ms = []
for q in questions:
    t = time.perf_counter()
    vec = embed(q["question"])
    embed_ms.append((time.perf_counter() - t) * 1000)
    for name, sql, params in (("vector", VECTOR_SQL, (vec,)),
                              ("fulltext", FULLTEXT_SQL, (q["question"],) * 2),
                              ("hybrid", HYBRID_SQL, (vec, q["question"], q["question"]))):
        ids, ms = search(sql, params)
        ids = [i for i in ids if only is None or i in only]
        per_question[name].append({"id": int(q["id"]), "lang": q["lang"], "ms": round(ms, 1),
                                   "rank": rank_of(int(q["expected_page_id"]), ids),
                                   "top3": [titles.get(i) for i in ids[:3]]})

labels = {"vector": "MariaDB Vector (bge-m3)", "fulltext": "MariaDB FULLTEXT", "hybrid": "MariaDB hybrid (RRF)"}
for name, rows in per_question.items():
    runs[labels[name]] = summarize(rows)
    runs[labels[name]]["median_ms"] = median([r["ms"] for r in rows])
cur.execute("SELECT VERSION()")
version = cur.fetchone()[0].split("-")[0]
save_json(f"{args.label}.json", {"mariadb": version, "ef_search": EF_SEARCH,
                            "questions_file": args.questions,
                            "only": f"{args.only} ({len(only)} articles)" if only else None,
                            "summary": runs,
                            "median_embed_ms": round(median(embed_ms)), "questions": per_question})

print(table(runs))
lines = [f"# Baseline: MariaDB {version} on the same {len(only or titles):,} English articles", "",
         "One bge-m3 vector per article (from dataset S), vector index M=16, ef_search 80; FULLTEXT on "
         "title and text; hybrid = reciprocal rank fusion of the two top-50 lists in SQL.", "",
         table(runs), "",
         f"Embedding a question with bge-m3 in Ollama: median {round(median(embed_ms))} ms. SQL: "
         + ", ".join(f"{labels[n]} median {runs[labels[n]]['median_ms']} ms" for n in per_question) + ".",
         "", "## Not in the top 5 (vector)", ""]
for q, r in zip(questions, per_question["vector"]):
    if not r["rank"] or r["rank"] > 5:
        lines.append(f"- [{q['lang']}] {q['question']} → expected *{q['expected_title']}*, "
                     f"rank {r['rank'] or '>50'}; top: {', '.join(map(str, r['top3']))}")
open(os.path.join(RESULTS, f"{args.label}.md"), "w").write("\n".join(lines) + "\n")
print(f"\nWrote results/{args.label}.md and .json")
