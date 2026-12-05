"""Step 2: write each English article as its own Markdown file, ready to upload.

    python export_markdown.py              # all 5,254 articles → data/markdown/
    python export_markdown.py --pilot 300  # a small first batch → data/markdown-pilot-300/

A file is named <page_id>-<title>.md, so every chunk that AI Retrieval returns can be traced
back to its Wikipedia article. The pilot always contains the 33 articles that answer the test
questions, plus random other articles (the same ones every time).
"""
import argparse, os, random, re, unicodedata
import pyarrow.parquet as pq
from common import DATA, MARKDOWN, load_questions

parser = argparse.ArgumentParser()
parser.add_argument("--pilot", type=int, help="only this many articles")
args = parser.parse_args()

articles = pq.read_table(os.path.join(DATA, "articles-en.parquet"),
                         columns=["page_id", "title", "url", "text"]).to_pylist()
articles = [a for a in articles if (a["text"] or "").strip()]

if args.pilot:
    answers = {int(q["expected_page_id"]) for q in load_questions()}
    others = [a for a in articles if a["page_id"] not in answers]
    random.Random(1).shuffle(others)
    chosen = [a for a in articles if a["page_id"] in answers]
    chosen += others[:max(0, args.pilot - len(chosen))]
    articles = sorted(chosen, key=lambda a: a["page_id"])
    out_dir = os.path.join(DATA, f"markdown-pilot-{args.pilot}")
else:
    out_dir = MARKDOWN


def squeeze(text):
    """Collapse runs of spaces. Many long articles are mostly Markdown tables (family trees)
    padded with spaces: 85% of 'Nicholas I of Russia' is padding. AI Retrieval throws the
    padding away when it chunks, but parsing is billed per page before that, so squeezing it
    out first makes all files 22% smaller and parsing cheaper. The text itself is unchanged."""
    return "\n".join(re.sub(r"[ \t]{2,}", " ", line).rstrip() for line in text.split("\n"))


def slug(title):
    """'Treaty of Nöteborg' → 'Treaty_of_Noteborg': safe in any file system and URL."""
    ascii_title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "_", ascii_title).strip("_")[:80] or "article"


os.makedirs(out_dir, exist_ok=True)
total = 0
for a in articles:
    text = a["text"].strip()
    if text.startswith("# "):                      # the dataset's text starts with "# Title"
        first, _, text = text.partition("\n")
    body = f"# {a['title']}\n\nSource: {a['url']}\n\n{squeeze(text.strip())}\n"
    with open(os.path.join(out_dir, f"{a['page_id']}-{slug(a['title'])}.md"), "w", encoding="utf-8") as f:
        f.write(body)
    total += len(body)

print(f"Wrote {len(articles):,} files, {total / 1e6:.1f} M characters (about {total / 4e6:.1f} M tokens), to {out_dir}")
