"""Step 5: see how ingestion is going, and how many MCU the organization has used.

    python status.py            # once
    python status.py --wait     # every minute until no document is waiting or processing
"""
import argparse, collections, json, time
from common import AIRetrieval, mcu_used

parser = argparse.ArgumentParser()
parser.add_argument("--wait", action="store_true")
parser.add_argument("--failed", action="store_true", help="list the documents that failed")
args = parser.parse_args()

air = AIRetrieval()
started = time.time()
while True:
    kb = air.knowledge_base()
    counts, failed, stages, offset = collections.Counter(), [], collections.Counter(), 0
    while True:
        page = air.documents(limit=100, offset=offset)
        docs = page.get("documents", [])
        for d in docs:
            counts[d["status"]] += 1
            if d["status"] == "processing" and d.get("stage_name"):
                stages[d["stage_name"]] += 1
            if d["status"] == "failed":
                failed.append((d["source_name"], d.get("error_message")))
        offset += len(docs)
        if not docs or offset >= page.get("total", 0):
            break
    usage = air.usage()
    minutes = (time.time() - started) / 60
    print(f"[{time.strftime('%H:%M:%S')}] {kb.get('status')}: {dict(counts)}"
          + (f" stages {dict(stages)}" if stages else "")
          + f", {kb.get('total_chunks', '?')} chunks, MCU used this month: {mcu_used(usage)}"
          + (f" ({minutes:.0f} min)" if args.wait else ""))
    if args.failed:
        for name, err in failed:
            print(f"  failed: {name}: {err}")
    if not args.wait or (counts["pending"] + counts["processing"]) == 0:
        break
    time.sleep(60)

print("\nUsage report:", json.dumps(usage, indent=1))
