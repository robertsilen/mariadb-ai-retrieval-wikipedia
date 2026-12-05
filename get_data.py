"""Step 1: download dataset S from github.com/MariaDB/mariadb-wikipedia-datasets.

    python get_data.py            # what the document test needs (English articles + vectors)
    python get_data.py --all      # also the Finnish and Swedish files, for the Text-to-SQL test

Files go to data/ and are checked against the release's SHA256SUMS.
"""
import argparse, hashlib, os, sys
import requests
from common import DATA

RELEASE = "https://github.com/MariaDB/mariadb-wikipedia-datasets/releases/download/s-2026-10"
BASIC = ["articles-en.parquet", "vectors-bge-m3-en.parquet"]
ALL = BASIC + ["articles-fi.parquet", "articles-sv.parquet",
               "article-categories-fi.tsv", "category-links-fi.tsv"]

parser = argparse.ArgumentParser()
parser.add_argument("--all", action="store_true", help="also the files for the Text-to-SQL test")
args = parser.parse_args()

os.makedirs(DATA, exist_ok=True)
sums = {}
for line in requests.get(f"{RELEASE}/SHA256SUMS", timeout=60).text.splitlines():
    if line.strip():
        digest, name = line.split()
        sums[name.lstrip("*")] = digest


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


for name in (ALL if args.all else BASIC):
    path = os.path.join(DATA, name)
    if os.path.exists(path) and sha256(path) == sums.get(name):
        print(f"{name}: already here")
        continue
    print(f"{name}: downloading ...", end=" ", flush=True)
    with requests.get(f"{RELEASE}/{name}", stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(path + ".part", "wb") as f:
            for block in r.iter_content(1 << 20):
                f.write(block)
    os.replace(path + ".part", path)
    if sums.get(name) and sha256(path) != sums[name]:
        sys.exit(f"\n{name}: checksum does not match the release. Delete it and run again.")
    print(f"{os.path.getsize(path) / 1e6:.1f} MB, checksum ok")
