"""Text-to-SQL, step 2: ask the database knowledge base the 14 questions in sql_questions.tsv
and check its rows against the rows of our own (gold) SQL, run on the same database.

    python sql_evaluate.py           # needs SQL_DB_* in .env (and AIR_SQL_KB_ID if you have several)

A question is right when every column of the gold answer appears among the returned columns,
with the same values (numbers may differ by 0.5% for rounding; order, column names and extra
columns do not matter). Question 13 is a follow-up to 12, asked in the same session.
Each answered question costs 0.5 MCU.
"""
import csv, datetime, decimal, getpass, os, time
import mariadb
from common import AIRetrieval, HERE, RESULTS, env, mcu_used, save_json

air = AIRetrieval(kb_id=env("AIR_SQL_KB_ID"), kb_type="database")
host = env("SQL_DB_HOST", "127.0.0.1")
settings = dict(host=host, port=int(env("SQL_DB_PORT", 3310)), user=env("SQL_DB_USER", "wiki"),
                password=env("SQL_DB_PASSWORD", "wiki"), database=env("SQL_DB_NAME", "wikipedia"))
if env("SQL_DB_SOCKET"):
    settings = dict(unix_socket=env("SQL_DB_SOCKET"), user=env("SQL_DB_USER", getpass.getuser()),
                    database=env("SQL_DB_NAME", "wikipedia"))
elif host not in ("127.0.0.1", "localhost", "::1"):
    settings.update(ssl=True, ssl_verify_cert=True)
cur = mariadb.connect(**settings).cursor()


def norm(v):
    if isinstance(v, (int, float, decimal.Decimal)) and not isinstance(v, bool):
        return float(v)
    if isinstance(v, (datetime.date, datetime.datetime)):
        return v.isoformat(sep=" ")
    if isinstance(v, str):
        s = v.strip()
        try:
            return float(s)
        except ValueError:
            return s
    return v


def same(a, b):
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) <= max(0.5, 0.005 * abs(b))
    return a == b


def columns(rows):
    return [list(col) for col in zip(*rows)] if rows else []


def column_matches(gold_col, got_col):
    if len(gold_col) != len(got_col):
        return False
    key = lambda x: (isinstance(x, str), x if x is not None else "")
    return all(same(g, h) for g, h in zip(sorted(gold_col, key=key), sorted(got_col, key=key)))


def correct(gold_rows, got_rows):
    got_cols = columns(got_rows)
    used = set()
    for g in columns(gold_rows):
        hit = next((i for i, c in enumerate(got_cols) if i not in used and column_matches(g, c)), None)
        if hit is None:
            return False
        used.add(hit)
    return True


def rows_of(response):
    """The rows of the first result set, as lists of normalized values."""
    results = response.get("results") or []
    if not results:
        return []
    keys, data = results[0].get("col_keys") or [], results[0].get("data") or []
    out = []
    for row in data:
        values = [row.get(k) for k in keys] if isinstance(row, dict) else list(row)
        out.append([norm(v) for v in values])
    return out


questions = list(csv.DictReader(open(os.path.join(HERE, "sql_questions.tsv"), encoding="utf-8"), delimiter="\t"))
before = mcu_used(air.usage())
sessions, results, right = {}, [], 0
for q in questions:
    cur.execute(q["gold_sql"])
    gold = [[norm(v) for v in row] for row in cur.fetchall()]
    t = time.perf_counter()
    try:
        res = air.retrieve_rows(q["question"], session_key=sessions.get(q["follow_up_of"]))
        error = res.get("error")
    except RuntimeError as e:
        res, error = {}, str(e)
    seconds = time.perf_counter() - t
    sessions[q["id"]] = res.get("session_key")
    got = rows_of(res)
    ok = not error and correct(gold, got)
    right += ok
    results.append({"id": int(q["id"]), "question": q["question"], "ok": ok, "seconds": round(seconds, 1),
                    "sql": res.get("sql"), "error": error, "gold_sql": q["gold_sql"],
                    "gold": gold[:10], "got": got[:10], "rows": len(got)})
    print(f"{q['id']:>2} {'✓' if ok else '✗'} {seconds:4.1f} s  {q['question']}")
    time.sleep(0.5)

after = mcu_used(air.usage())
save_json("text-to-sql.json", {"right": right, "total": len(questions), "results": results,
                               "mcu_used_before": before, "mcu_used_after": after})
lines = ["# Text-to-SQL: database knowledge base", "",
         f"**{right} of {len(questions)}** questions answered with the right rows. "
         f"MCU used this month: {before} → {after}.", ""]
for r in results:
    lines += [f"## {r['id']}. {r['question']} — {'right' if r['ok'] else '**wrong**'}", "",
              "Generated SQL:", "", "```sql", (r["sql"] or "(none)").strip(), "```", ""]
    if r["error"]:
        lines += [f"Error: {r['error']}", ""]
    if not r["ok"]:
        lines += ["Our SQL:", "", "```sql", r["gold_sql"], "```", "",
                  f"Expected (first rows): `{r['gold'][:5]}`", "", f"Got (first rows): `{r['got'][:5]}`", ""]
os.makedirs(RESULTS, exist_ok=True)
open(os.path.join(RESULTS, "text-to-sql.md"), "w").write("\n".join(lines) + "\n")
print(f"\n{right}/{len(questions)} right. Wrote results/text-to-sql.md. MCU: {before} → {after}")
