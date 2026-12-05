"""Text-to-SQL, step 1: load dataset S's article list and category tree into a MariaDB database,
for a database knowledge base to query. The article text is left out: the questions are about
the data, not the prose.

    python get_data.py --all
    python sql_load.py           # into the database in SQL_DB_* (.env), e.g. a MariaDB Cloud service

Tables: article (29,460 rows: fi, sv, en), article_category (25,720), category_link (1,760).
The column comments are there to help: AI Retrieval reads them when it builds its semantic map.
"""
import csv, getpass, os
import mariadb, pyarrow.parquet as pq
from common import DATA, env

host = env("SQL_DB_HOST", "127.0.0.1")
settings = dict(host=host, port=int(env("SQL_DB_PORT", 3310)), user=env("SQL_DB_USER", "wiki"),
                password=env("SQL_DB_PASSWORD", "wiki"))
if env("SQL_DB_SOCKET"):
    settings = dict(unix_socket=env("SQL_DB_SOCKET"), user=env("SQL_DB_USER", getpass.getuser()))
elif host not in ("127.0.0.1", "localhost", "::1"):
    settings.update(ssl=True, ssl_verify_cert=True)   # MariaDB Cloud requires TLS
NAME = env("SQL_DB_NAME", "wikipedia")

con = mariadb.connect(**settings, autocommit=True)
cur = con.cursor()
cur.execute(f"CREATE DATABASE IF NOT EXISTS {NAME}")
cur.execute(f"USE {NAME}")
cur.execute("DROP TABLE IF EXISTS article, article_category, category_link")
cur.execute("""CREATE TABLE article (
  lang CHAR(2) NOT NULL COMMENT 'Language edition: fi = Finnish, sv = Swedish, en = English',
  page_id INT NOT NULL COMMENT 'Wikipedia page id, unique within one language edition',
  wikidata_id VARCHAR(16) COMMENT 'Wikidata item, e.g. Q178182. The same topic has the same wikidata_id in every language',
  title VARCHAR(255) NOT NULL COMMENT 'Article title in its own language',
  url VARCHAR(512) NOT NULL,
  date_modified DATETIME NOT NULL COMMENT 'When the article was last edited (UTC)',
  text_chars INT NOT NULL COMMENT 'Length of the article text in characters',
  PRIMARY KEY (lang, page_id), KEY (wikidata_id), KEY (title)
) COMMENT 'Wikipedia articles about the history of Finland, in Finnish, Swedish and English'""")
cur.execute("""CREATE TABLE article_category (
  page_id INT NOT NULL COMMENT 'page_id of a Finnish article (article.lang = fi)',
  category VARCHAR(255) NOT NULL COMMENT 'Finnish Wikipedia category name, without the Luokka: prefix',
  PRIMARY KEY (page_id, category), KEY (category)
) COMMENT 'Which categories each Finnish article is in'""")
cur.execute("""CREATE TABLE category_link (
  parent VARCHAR(255) NOT NULL COMMENT 'Category name',
  child VARCHAR(255) NOT NULL COMMENT 'A direct subcategory of parent',
  PRIMARY KEY (parent, child), KEY (child)
) COMMENT 'The Finnish category tree: each row is one parent category and one direct subcategory'""")

total = 0
for lang in ("fi", "sv", "en"):
    rows = pq.read_table(os.path.join(DATA, f"articles-{lang}.parquet"),
                         columns=["lang", "page_id", "wikidata_id", "title", "url", "date_modified", "text"]).to_pylist()
    data = [(r["lang"], r["page_id"], r["wikidata_id"], r["title"], r["url"],
             r["date_modified"].replace("T", " ").rstrip("Z"), len(r["text"] or "")) for r in rows]
    for i in range(0, len(data), 1000):
        cur.executemany("INSERT INTO article VALUES (?, ?, ?, ?, ?, ?, ?)", data[i:i + 1000])
    total += len(data)


def load_tsv(name, table):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        rows = [tuple(r) for r in list(csv.reader(f, delimiter="\t"))[1:]]
    for i in range(0, len(rows), 1000):
        cur.executemany(f"INSERT IGNORE INTO {table} VALUES (?, ?)", rows[i:i + 1000])
    return len(rows)


cats = load_tsv("article-categories-fi.tsv", "article_category")
links = load_tsv("category-links-fi.tsv", "category_link")
print(f"Loaded into {NAME}: {total:,} articles, {cats:,} article categories, {links:,} category links")
