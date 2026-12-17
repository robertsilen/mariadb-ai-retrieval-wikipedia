"""Step 6: see how ingestion is going, and roughly what it costs.

The real MCU figure comes from the bill, which is about half an hour behind. So this also
estimates it from the published rates: Basic parsing at 6 MCU per 1,000 pages, and embedding at
1.33 MCU per million tokens (about 4 bytes a token). In our test the estimate was 59.3 + 7.4 MCU,
and the bill said 59.3 + 7.3.

    python status.py            # once
    python status.py --wait     # every minute until no document is waiting or processing
"""
import argparse, collections, time
from common import AIRetrieval

parser = argparse.ArgumentParser()
parser.add_argument("--wait", action="store_true")
parser.add_argument("--failed", action="store_true", help="list the documents that failed")
args = parser.parse_args()

air = AIRetrieval()
started = time.time()
while True:
    kb = air.knowledge_base()
    counts, failed, stages, offset = collections.Counter(), [], collections.Counter(), 0
    chunks = pages = size = 0
    while True:
        page = air.documents(limit=100, offset=offset)
        docs = page.get("documents", [])
        for d in docs:
            counts[d["status"]] += 1
            chunks += d.get("chunks_created") or 0
            pages += d.get("page_count") or 0
            size += d.get("file_size_bytes") or 0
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
          + f", {chunks:,} chunks, {pages:,} pages; estimated MCU with Basic parsing: {pages * 6 / 1000:.1f}"
          + f" + embedding {size / 4 / 1e6 * 1.33:.1f}"
          + (f" ({minutes:.0f} min)" if args.wait else ""))
    if args.failed:
        for name, err in failed:
            print(f"  failed: {name}: {err}")
    if not args.wait or (counts["pending"] + counts["processing"]) == 0:
        break
    time.sleep(60)

if usage:
    parts = ", ".join(f"{name} {mcu:.2f}" for name, mcu in sorted(usage["parts"].items()))
    print(f"On the bill this month (about half an hour behind): {usage['knowledge_base']:.2f} MCU for this "
          f"knowledge base" + (f" ({parts})" if parts else "")
          + f", {usage['organization']:.2f} for the organization")
else:
    print("The bill can't be read: see the Billing page in the portal.")
