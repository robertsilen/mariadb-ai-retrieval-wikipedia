"""Settings and helpers shared by the scripts.

    python common.py       # lists your knowledge bases with their ids and endpoints
"""
import csv, json, os, time
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
RESULTS = os.path.join(HERE, "results")
MARKDOWN = os.path.join(DATA, "markdown")

# --- Settings come from a file called .env next to this one (copy .env.example). ---
_env = os.path.join(HERE, ".env")
if os.path.exists(_env):
    for line in open(_env):
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            key, value = line.split("=", 1)
            key = key.strip().removeprefix("export ").strip()
            value = value.strip().strip('"').strip("'")
            if not os.environ.get(key):          # an empty value counts as unset
                os.environ[key] = value


def env(name, default=None):
    return os.environ.get(name) or default


# =====================================================================================
# MariaDB Cloud AI Retrieval REST API
# =====================================================================================
# Two hosts: the control plane (api.skysql.com) knows the knowledge bases, and the data plane
# of the knowledge base's region does the uploads and the searches. The knowledge base tells
# us its data plane host (deployed_domain), so you only set the API key. Without AIR_KB_ID the
# scripts use your only knowledge base of the right type.
CONTROL_PLANE = env("AIR_CONTROL_PLANE", "https://api.skysql.com")


class AIRetrieval:
    def __init__(self, kb_id=None, api_key=None, kb_type="document"):
        self.api_key = api_key or env("AIR_API_KEY")
        self.kb_type = kb_type
        self.kb_id = kb_id or (env("AIR_KB_ID") if kb_type == "document" else None)
        if not self.api_key:
            raise SystemExit("Set AIR_API_KEY in .env (MariaDB Cloud portal → your profile → API Keys).")
        self.session = requests.Session()
        self.session.headers.update({"X-API-Key": self.api_key, "Accept": "application/json"})
        self._data_plane = env("AIR_ENDPOINT")

    # --- plumbing ---
    def request(self, method, url, retries=8, **kw):
        """One HTTP call. Waits and tries again on 429 (2 requests a second per organization)."""
        for attempt in range(retries):
            r = self.session.request(method, url, timeout=120, **kw)
            if r.status_code == 429:
                wait = float(r.headers.get("Retry-After") or 2 ** attempt)
                time.sleep(min(wait, 60))
                continue
            if r.status_code >= 500 and attempt < 2:
                time.sleep(3)
                continue
            return r
        return r

    def call(self, method, url, ok=(200, 201, 204, 207), **kw):
        r = self.request(method, url, **kw)
        if r.status_code not in ok:
            raise RuntimeError(f"{method} {url} → HTTP {r.status_code}: {r.text[:800]}")
        return r.json() if r.content else {}

    def cp(self, path):
        return f"{CONTROL_PLANE}/ai/v1{path}"

    def dp(self, path):
        if not self._data_plane:
            host = self.knowledge_base().get("deployed_domain")
            if not host:
                raise SystemExit("The knowledge base has no deployed_domain yet. Is it Ready? "
                                 "Or set AIR_ENDPOINT in .env to the host shown in its Connect dialog.")
            self._data_plane = host
        host = self._data_plane.rstrip("/")
        if not host.startswith("http"):
            host = "https://" + host
        return f"{host}/ai/v1{path}"

    def kb(self, path=""):
        if not self.kb_id:
            self.kb_id = self.find_knowledge_base()
        return f"/knowledge-bases/{self.kb_id}{path}"

    def knowledge_bases(self):
        r = self.call("GET", self.cp("/knowledge-bases"))
        return r if isinstance(r, list) else r.get("knowledge_bases") or r.get("items") or []

    def find_knowledge_base(self):
        """No id in .env: use the only knowledge base of our type, or list them and stop."""
        kbs = [k for k in self.knowledge_bases() if k.get("type") == self.kb_type]
        if len(kbs) == 1:
            return kbs[0]["id"]
        name = "AIR_KB_ID" if self.kb_type == "document" else "AIR_SQL_KB_ID"
        if not kbs:
            raise SystemExit(f"You have no {self.kb_type} knowledge base yet. Create one in the portal "
                             "(AI Retrieval → Create Knowledge Base).")
        listing = "\n".join(f"  {k['id']}  {k.get('name')}" for k in kbs)
        raise SystemExit(f"You have {len(kbs)} {self.kb_type} knowledge bases. Put the id of the one "
                         f"to use in .env as {name}=\n{listing}")

    # --- control plane ---
    def knowledge_base(self):
        return self.call("GET", self.cp(self.kb()))

    def usage(self):
        """AI Retrieval's MCU this calendar month, added up from the organization's running bill:
        {"organization": 68.9, "knowledge_base": 68.9, "parts": {"base": 59.3, ...}}, where parts
        are this knowledge base's. The bill is about half an hour behind. (GET .../usage in the
        OpenAPI spec is only for database knowledge bases, and answers 404 for a document one.)
        Returns {} if the bill can't be read, so that a missing figure never stops a run."""
        self.kb()                                # finds the id if .env has none
        now = time.gmtime()
        r = self.request("GET", f"{CONTROL_PLANE}/billing/v2/bills",
                         params={"year": now.tm_year, "month": now.tm_mon})
        if r.status_code != 200:
            return {}
        organization, parts = 0, {}
        for item in r.json().get("items") or []:
            for lines in item["line_items"].values():
                for line in lines:
                    if line["unit"] != "MCU":    # databases are billed in "MCU Hours"
                        continue
                    mcu = line["included_usage"] + line["billable_usage"]
                    organization += mcu
                    if item["resource"]["resource_id"] == self.kb_id:
                        part = line["dimensions"].get("rate_key", "other")
                        parts[part] = parts.get(part, 0) + mcu
        return {"organization": organization, "knowledge_base": sum(parts.values()), "parts": parts}

    def options(self):
        return self.call("GET", self.cp("/options"))

    def retrieve_rows(self, query, session_key=None, generate=False, max_rows=100):
        body = {"query": query, "execute": True, "max_rows": max_rows}
        if session_key:
            body["session_key"] = session_key
        path = "/retrieve-rows-and-generate" if generate else "/retrieve-rows"
        return self.call("POST", self.cp(self.kb(path)), json=body, ok=(200,))

    # --- data plane ---
    def documents(self, limit=100, offset=0, query=None):
        params = {"limit": limit, "offset": offset}
        if query:
            params["query"] = query
        return self.call("GET", self.dp(self.kb("/documents")), params=params)

    def start_upload(self, files, parsing="basic", chunking="recursive", chunk_size=350):
        body = {"files": files, "parsing_strategy": parsing, "chunking_strategy": chunking,
                "chunk_size": chunk_size}
        return self.call("POST", self.dp(self.kb("/upload-sessions")), json=body)

    def confirm_upload(self, session_id, file_ids):
        return self.call("POST", self.dp(self.kb(f"/upload-sessions/{session_id}/confirmations")),
                         json={"file_ids": file_ids}, ok=(200, 207, 422))

    def upload_session(self, session_id):
        return self.call("GET", self.dp(self.kb(f"/upload-sessions/{session_id}")))

    def cancel_upload(self, session_id):
        """Cancel an unconfirmed session; deletes only the files sent to it, nothing ingested."""
        return self.call("DELETE", self.dp(self.kb(f"/upload-sessions/{session_id}")))

    def retrieve_chunks(self, query, top_k=50, method="hybrid", rerank=None, min_similarity=0.0):
        body = {"query": query, "top_k": top_k, "retrieval_method": method,
                "min_similarity": min_similarity}
        if rerank is not None:
            body["enable_rerank"] = rerank
            if rerank:
                body["rerank_top_k"] = min(top_k, 50)
        return self.call("POST", self.dp(self.kb("/retrieve-chunks")), json=body, ok=(200,))

    def generate(self, query, top_k=10, method="hybrid", llm_model=None):
        body = {"query": query, "top_k": top_k, "retrieval_method": method,
                "enable_citations": True}
        if llm_model:
            body["llm_model"] = llm_model
        return self.call("POST", self.dp(self.kb("/retrieve-chunks-and-generate")), json=body, ok=(200,))


def mcu_used(usage):
    """The organization's MCU this month, from AIRetrieval.usage(). About half an hour behind."""
    if not usage:
        return "n/a (see the Billing page in the portal)"
    return round(usage["organization"], 2)


# =====================================================================================
# Test questions and scoring (shared by evaluate.py and baseline.py)
# =====================================================================================
def load_questions(name="questions.tsv"):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def load_only(path):
    """--only: the page ids in a file, one per line. Without a file: None, meaning all articles."""
    if not path:
        return None
    return {int(line) for line in open(path) if line.strip()}


def page_id_from_filename(name):
    """Files are named <page_id>-<title>.md, so the page id is everything before the first '-'."""
    head = os.path.basename(name or "").split("-", 1)[0].split(".", 1)[0]
    return int(head) if head.isdigit() else None


def rank_of(expected_page_id, ranked_page_ids):
    """1-based rank of the expected article in a ranked list of article ids, or None."""
    for i, pid in enumerate(ranked_page_ids, start=1):
        if pid == expected_page_id:
            return i
    return None


def unique_in_order(items):
    seen, out = set(), []
    for x in items:
        if x is not None and x not in seen:
            seen.add(x)
            out.append(x)
    return out


def summary(ranks):
    """hit@1, hit@5, hit@10 (share of questions whose article is in the top k) and MRR."""
    n = len(ranks)
    if not n:
        return {"n": 0}
    hit = lambda k: sum(1 for r in ranks if r and r <= k) / n
    return {"n": n, "hit@1": hit(1), "hit@5": hit(5), "hit@10": hit(10),
            "mrr": sum(1 / r for r in ranks if r) / n}


def summarize(rows):
    """rows: dicts with 'lang' and 'rank'. Returns summaries for all and per question language."""
    out = {"all": summary([r["rank"] for r in rows])}
    for lang in ("en", "sv", "fi"):
        out[lang] = summary([r["rank"] for r in rows if r["lang"] == lang])
    return out


def pct(x):
    return f"{round(100 * x)}%"


def table(name_to_summary):
    """Markdown table: one row per run, columns hit@1/5/10, MRR, plus hit@5 per language."""
    lines = ["| Run | hit@1 | hit@5 | hit@10 | MRR | hit@5 en | hit@5 sv | hit@5 fi |",
             "|---|---|---|---|---|---|---|---|"]
    for name, s in name_to_summary.items():
        a = s["all"]
        lines.append(f"| {name} | {pct(a['hit@1'])} | {pct(a['hit@5'])} | {pct(a['hit@10'])} | "
                     f"{a['mrr']:.2f} | {pct(s['en']['hit@5'])} | {pct(s['sv']['hit@5'])} | "
                     f"{pct(s['fi']['hit@5'])} |")
    return "\n".join(lines)


def save_json(name, obj):
    path = os.path.join(RESULTS, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else None


if __name__ == "__main__":
    for k in AIRetrieval().knowledge_bases():
        print(f"{k.get('name')}: {k.get('type')} knowledge base, {k.get('status')}, {k.get('region')}")
        print(f"  KB={k['id']}")
        print(f"  ENDPOINT={k.get('deployed_domain')}")
