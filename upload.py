"""Step 4: upload the Markdown files to your document knowledge base, 100 files at a time.

    python upload.py data/markdown-pilot-300     # the pilot first
    python upload.py data/markdown               # then everything (files already sent are skipped)

How the API works (POST .../upload-sessions): you list up to 100 files with their size and
SHA-256, get one presigned URL per file, PUT each file there, and then confirm. Confirmed files
are queued for ingestion. A file whose SHA-256 is already in the knowledge base is reported as
a duplicate and not sent again, so running this twice is safe.

Parsing is Basic (our files are plain Markdown; the default Layout-aware parser costs 8× more
MCU and adds nothing here) and chunking Recursive at 350 tokens, the most Cohere models take.
"""
import argparse, hashlib, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import requests
from common import AIRetrieval, DATA, mcu_used

parser = argparse.ArgumentParser()
parser.add_argument("folder", help="folder of .md files, e.g. data/markdown-pilot-300")
parser.add_argument("--batch", type=int, default=100, help="files per upload session (max 100)")
parser.add_argument("--parsing", default="basic", choices=["basic", "layout_aware"])
parser.add_argument("--chunking", default="recursive",
                    choices=["structure_aware", "fixed", "sentence", "recursive", "semantic"])
parser.add_argument("--chunk-size", type=int, default=350)
args = parser.parse_args()

air = AIRetrieval()
kb = air.knowledge_base()
if kb.get("status") != "ready":
    sys.exit(f"The knowledge base is '{kb.get('status')}', not 'ready'. Wait a few minutes and try again.")
print(f"Knowledge base: {kb.get('name')} ({kb.get('region')}), {kb.get('document_count', 0)} documents now")

state_path = os.path.join(DATA, f"upload-state-{air.kb_id}.json")
state = json.load(open(state_path)) if os.path.exists(state_path) else {"files": {}, "sessions": {}}


def save():
    with open(state_path, "w") as f:
        json.dump(state, f, indent=1)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def wait_for_session_slot(limit=5):
    """A knowledge base can have at most 5 open upload sessions. Wait while 5 are open."""
    while True:
        open_ids = []
        for sid, s in state["sessions"].items():
            if s.get("status") in ("completed", "expired", "cancelled", "failed"):
                continue
            try:
                s["status"] = air.upload_session(sid).get("status")
            except RuntimeError:
                s["status"] = "unknown"
            if s["status"] in ("pending", "partial", "unknown"):
                open_ids.append(sid)
        save()
        if len(open_ids) < limit:
            return
        print(f"  {len(open_ids)} upload sessions still open; waiting 30 s ...")
        time.sleep(30)


# A run that stopped between starting a session and confirming it leaves the session open for an
# hour. Meanwhile the API calls its files "duplicates" when you send them again, but never ingests
# them. So cancel such leftovers first and send their files again.
for sid, sess in state["sessions"].items():
    if sess.get("status") != "pending":
        continue
    sess["status"] = air.upload_session(sid).get("status")
    if sess["status"] == "pending":
        air.cancel_upload(sid)
        sess["status"] = "cancelled"
        resend = [n for n, f in state["files"].items() if f.get("session") == sid and f["status"] != "uploaded"]
        for n in resend:
            state["files"][n] = {"status": "to send again"}
        print(f"Cancelled the unfinished upload session {sid}; {len(resend)} files will be sent again")
save()

names = sorted(n for n in os.listdir(args.folder) if n.endswith(".md"))
todo = [n for n in names if state["files"].get(n, {}).get("status") not in ("uploaded", "duplicate")]
print(f"{len(names):,} files in {args.folder}, {len(todo):,} still to send")

usage_before = air.usage()
sent = dups = rejected = 0
for start in range(0, len(todo), args.batch):
    batch = todo[start:start + args.batch]
    contents = {n: open(os.path.join(args.folder, n), "rb").read() for n in batch}
    files = [{"filename": n, "content_type": "text/markdown", "size_bytes": len(contents[n]),
              "sha256": sha256(contents[n])} for n in batch]

    wait_for_session_slot()
    session = air.start_upload(files, parsing=args.parsing, chunking=args.chunking,
                               chunk_size=args.chunk_size)
    for w in session.get("warnings") or []:
        print("  warning:", w)
    for d in session.get("duplicates", []):
        state["files"][d["original_filename"]] = {"status": "duplicate", "file_id": d["existing_file_id"]}
        dups += 1
    sid = session.get("session_id")
    if not sid:                                    # every file was a duplicate
        save()
        continue
    state["sessions"][sid] = {"status": "pending"}
    for u in session["uploads"]:               # saved now, so a crash below can be cleaned up
        state["files"][u["original_filename"]] = {"status": "in session", "file_id": u["file_id"], "session": sid}
    save()

    def put(u):
        """PUT one file to its presigned URL (cloud storage, not the API, so no rate limit).
        A dropped connection is tried again; a file that still fails is left for the next run."""
        for attempt in range(4):
            try:
                r = requests.request(u.get("upload_method", "PUT"), u["upload_url"],
                                     data=contents[u["original_filename"]], headers=u["required_headers"],
                                     timeout=300)
                if r.status_code in (200, 201, 204) or attempt == 3:
                    return u, r.status_code, r.text[:200]
            except requests.RequestException as e:
                if attempt == 3:
                    return u, None, str(e)[:200]
            time.sleep(2 * (attempt + 1))

    put_ok = []
    with ThreadPoolExecutor(max_workers=6) as pool:      # 6 at a time instead of one by one
        for u, status, text in pool.map(put, session["uploads"]):
            name = u["original_filename"]
            if status in (200, 201, 204):
                put_ok.append(u["file_id"])
                state["files"][name] = {"status": "put", "file_id": u["file_id"], "session": sid}
            else:
                print(f"  PUT failed for {name} (sent again next run): {status} {text}")
    if not put_ok:
        continue

    result = air.confirm_upload(sid, put_ok)
    by_id = {v.get("file_id"): k for k, v in state["files"].items()}
    for a in result.get("accepted", []):
        state["files"][by_id[a["file_id"]]]["status"] = "uploaded"
        sent += 1
    stop = False
    for rj in result.get("rejected", []):
        state["files"][by_id[rj["file_id"]]]["status"] = "rejected: " + rj["reason"]
        rejected += 1
        stop = stop or rj["reason"] == "mcu_limit_reached"
    save()
    print(f"  {min(start + args.batch, len(todo)):,}/{len(todo):,} done: {sent} sent, "
          f"{dups} duplicates, {rejected} rejected")
    if stop:
        sys.exit("The organization reached its monthly MCU limit. Nothing more can be uploaded "
                 "this month unless MariaDB raises the limit.")

usage_after = air.usage()
print(f"\nSent {sent:,} files ({dups} duplicates, {rejected} rejected). Ingestion runs in the "
      f"background, 5 documents at a time: follow it with  python status.py --wait")
print(f"MCU used by the organization this month: {mcu_used(usage_before)} → {mcu_used(usage_after)} "
      "(parsing and embedding are counted as ingestion finishes)")
