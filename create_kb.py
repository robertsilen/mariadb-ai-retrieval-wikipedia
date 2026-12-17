"""Step 5: make a document knowledge base with a multilingual embedding model, through the API.

The portal makes document knowledge bases with Cohere Embed 3 English. Our test questions are also
in Finnish and Swedish, so we need Cohere Embed 3 Multilingual, and the API lets you choose it.

    python create_kb.py --models     # the embedding models of your knowledge base's region
    python create_kb.py --dry-run    # show what would be sent, send nothing
    python create_kb.py              # make it

It copies the region, the LLM, the reranker setting and the vector store from the knowledge base
you made in the portal, so no second database is made. The new knowledge base's id goes into .env
as AIR_KB_ID. Afterwards, delete the English one in the portal.
"""
import argparse, json, os, re, sys, time
from common import HERE, AIRetrieval

parser = argparse.ArgumentParser()
parser.add_argument("--from-kb", help="id of the knowledge base to copy settings from "
                                      "(default: your only document knowledge base)")
parser.add_argument("--model", default="bedrock/cohere.embed-multilingual-v3",
                    help="embedding model, as --models lists it")
parser.add_argument("--name", default="Wikipedia S en (multilingual)")
parser.add_argument("--description", default="Dataset S, 5,254 English Wikipedia articles on the "
                    "history of Finland. github.com/robertsilen/mariadb-ai-retrieval-wikipedia")
parser.add_argument("--models", action="store_true", help="list the embedding models and stop")
parser.add_argument("--dry-run", action="store_true", help="print the request and stop")
args = parser.parse_args()

air = AIRetrieval(kb_id=args.from_kb)
source = air.knowledge_base()           # with no id: the only document knowledge base
print(f"Copying from: {source['name']} ({source['region']}, "
      f"{source['configuration']['embedding_model']})")

if args.models:
    config = air.call("GET", air.cp("/providers/config"),
                      params={"cloud": source["cloud_provider"], "region": source["region"]})
    for m in config.get("embedding_models", []):
        print(f"  {m['name']:42} {m['display_name']}{'  (default)' if m.get('is_default') else ''}")
    sys.exit()

body = {
    "name": args.name,
    "description": args.description,
    "type": "document",
    "cloud_provider": source["cloud_provider"],
    "region": source["region"],
    "configuration": {
        "embedding_provider": args.model.split("/")[0],
        "embedding_model": args.model,
        "llm_model": source["configuration"]["llm_model"],
    },
    "reranker_enabled": source.get("reranker_enabled", True),
    "vector_store_service_id": source["vector_store_service_id"],
}
print("POST /ai/v1/knowledge-bases\n" + json.dumps(body, indent=2))
if args.dry_run:
    sys.exit()

kb = air.call("POST", air.cp("/knowledge-bases"), json=body)
print(f"\nCreated {kb['id']}, status {kb.get('status')}. Waiting for Ready ...")
air.kb_id = kb["id"]
status, started = None, time.time()
while status not in ("ready", "failed", "error"):
    time.sleep(15)
    try:
        status = air.knowledge_base().get("status")
    except RuntimeError as e:               # right after creating, the API can answer 404 for a moment
        if "HTTP 404" not in str(e) or time.time() - started > 120:
            raise
print(f"Status: {status}")

# Point the scripts at the new knowledge base.
env_path = os.path.join(HERE, ".env")
lines = open(env_path).read().splitlines() if os.path.exists(env_path) else []
lines = [l for l in lines if not re.match(r"\s*(export\s+)?AIR_KB_ID\s*=", l)] + [f"AIR_KB_ID={kb['id']}"]
open(env_path, "w").write("\n".join(lines) + "\n")
print(f"Wrote AIR_KB_ID={kb['id']} to .env. Now delete '{source['name']}' in the portal.")
