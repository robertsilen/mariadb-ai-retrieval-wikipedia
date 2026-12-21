# Details

The numbers, costs and notes behind the [README](README.md).

- [All the results](#all-the-results)
- [Run the measurements yourself](#run-the-measurements-yourself)
- [Cost in detail](#cost-in-detail)
- [Notes for developers](#notes-for-developers)
- [Text-to-SQL (not tested yet)](#text-to-sql-not-tested-yet)
- [Files](#files)

## All the results

**The test.** 33 questions about Finnish history: 10 in English, 10 in Swedish and 13 in Finnish. They come from the [MariaDB Vector demo](https://github.com/MariaDB/mariadb-vector-wikipedia-rag), and each has one Wikipedia article that answers it. For each question we ask AI Retrieval for the 50 best chunks, see which articles they come from, and check whether the right article is among the first 5. The Swedish and Finnish questions test whether it finds English text from another language. Our knowledge base uses **Cohere Embed 3 Multilingual**, set through the API ([step 5](README.md#5-switch-to-a-multilingual-embedding-model)), not the portal's English default.

**The comparison.** The same questions on our own MariaDB 12.2, with MariaDB Vector: the same English articles, one vector per article. The vectors are the ready-made bge-m3 vectors of dataset S. This is a basic setup, with no chunks and no reranker, and we didn't try to optimize it.

The percentages below are out of 33 questions, so one question is 3 percentage points. For one language it is 8 to 10.

### First run: Basic parsing (5 December)

| Right article in the top 5 | All | English | Swedish | Finnish | Time per question |
|---|---|---|---|---|---|
| AI Retrieval: hybrid + reranker (the default) | 52% | 80% | 60% | 23% | 3.8 s |
| AI Retrieval: hybrid, no reranker | 58% | 80% | 70% | 31% | 0.6 s |
| AI Retrieval: semantic | 55% | 70% | 50% | 46% | 0.5 s |
| MariaDB Vector (bge-m3) | **76%** | 60% | **90%** | **77%** | 0.1 s* |
| MariaDB hybrid (vector + FULLTEXT) | 73% | **80%** | **90%** | 54% | 0.1 s* |

\* MariaDB ran on a laptop (MacBook M4); AI Retrieval was asked from Europe in `us-east-1`. So the times show how they feel to use, not which is faster.

- **English:** AI Retrieval is as good as MariaDB's hybrid search. Its chunks are good at details: for "Who was the president of Finland from 1956 to 1982?" it puts *Urho Kekkonen* 2nd (semantic) or 4th (hybrid). One vector for a whole article puts it 17th.
- **Finnish and Swedish:** this is where it falls behind. Question by question, AI Retrieval's hybrid search beats MariaDB Vector on 9 questions (6 of them English) and loses on 19 (17 of them Finnish or Swedish). Many misses find the right topic but the wrong article: *Hanko Naval Base* for Porkkala, *Battle of Vyborg Bay* and *Winter War* for the Continuation War. Our best explanation: a chunk doesn't know which article it comes from. Only the first chunk has the title, and the chunking keeps no headings. One vector for the whole article keeps the topic, and that matters most when the question is in another language. The second run tested this.
- **Reranker:** it helps the very first result a little, but it pushed the right article out of the top 10 for 4 questions (3 Finnish, 1 Swedish), and in for none. It also adds about 3 seconds, when it sorts 50 chunks.
- **Hybrid search and other languages:** its full-text half matches Swedish words such as *och* ("and") in the few English articles that contain Swedish: book titles in a list of works or sources, or song lyrics. Those articles are short, so a few such words are enough. That is why *Eirik Hornborg* (a historian whose works are listed in Swedish) and *Battle of Ruona–Salmi* come first for Swedish questions that have nothing to do with them. MariaDB's own hybrid search has the same problem with Finnish.
- **Pilot vs. full:** with the 300 pilot articles, 73% (hybrid + reranker), 82% (hybrid) and 85% (semantic) were in the top 5. Fewer articles means fewer wrong ones to compete with.
- **Answers:** the expected article was cited in 6 of 10 answers. Two more answers were right but cited other articles: *Pehr Evind Svinhufvud's first senate* instead of *Pehr Evind Svinhufvud*, and *Timeline of Finnish history* for Finland's first president. The other two, one Swedish and one Finnish, said "Information not found in context". The answers took 2 to 13 seconds.

All the numbers, also hit@1, hit@10, MRR and every question: [comparison](results/comparison.md), [AI Retrieval](results/ai-retrieval.md), [pilot](results/pilot.md), [MariaDB baseline](results/baseline.md), [answers](results/answers.md).

### Second run: Layout-aware parsing, and questions in English (17–18 December)

Two changes, tested separately:

- **Layout-aware parsing with Structure-aware chunking**, in a new knowledge base with the same embedding model (Cohere Embed 3 Multilingual) and the same vector store. Every chunk then starts with where it comes from, for example `[Context: 33924 Winter War > Winter War > Soviet intentions]`.
- **The same 33 questions, all in English** ([questions-in-english.tsv](questions-in-english.tsv)), on both knowledge bases. We translated the 23 Finnish and Swedish questions before running any of them.

To stay within our limit, we left out the 28 articles that would have cost the most to parse (see [Cost in detail](#cost-in-detail)); none of them answers a test question. Every search below is scored on the same 5,226 articles: the 28 are dropped from the rankings of the Basic knowledge base and of MariaDB too. For Basic that changed nothing: the scores are the same as in the first run.

| Right article in the top 5 | Questions as asked | All in English |
|---|---|---|
| AI Retrieval, Basic: semantic | 55% | 73% |
| AI Retrieval, Layout-aware: semantic | **70%** | 85% |
| AI Retrieval, Basic: hybrid | 58% | 85% |
| AI Retrieval, Layout-aware: hybrid | 61% | 76% |
| AI Retrieval, Basic: hybrid + reranker | 52% | **88%** |
| AI Retrieval, Layout-aware: hybrid + reranker | 52% | **88%** |
| MariaDB Vector (bge-m3) | **76%** | 79% |
| MariaDB hybrid (vector + FULLTEXT) | 73% | 82% |

- **Layout-aware helps semantic search the most.** With the questions as asked, it ranked the right article higher than Basic for 20 questions and lower for 5. For example *Mannerheim Line* went from 14th to 2nd, *Lapland War* (asked in Swedish) from 14th to 2nd, and *Paris Peace Treaties, 1947* (asked in Finnish) from 10th to 1st. Finnish questions went from 46% to 62%, Swedish from 50% to 70%. So the missing titles and headings were a big part of the problem.
- **Hybrid search gains less.** With the questions as asked, it went from 58% to 61%. With the questions in English it went down, from 85% to 76%. We don't know why.
- **The language of the question matters more than the parser.** Asked in English, every AI Retrieval search does better, and the best ones beat our MariaDB search. MariaDB Vector gains less from English questions (76% to 79%): it already did well with Finnish and Swedish.
- **The reranker depends on the language.** With English questions it gave the best result with both parsers (88%). With Finnish and Swedish questions it pushed right articles down, as in the first run.
- **Still not found:** *Porkkala Naval Base* (asked in Swedish) and *Jäger Movement* (asked in Finnish) are out of the top 50 in every Layout-aware search. Asked in English, hybrid search with the reranker puts them 1st and 4th with Basic, 5th and 8th with Layout-aware.

All the numbers, also hit@1, hit@10, MRR and every question: [comparison](results/layout-aware/comparison.md), and the runs in [results/layout-aware/](results/layout-aware/).

## Run the measurements yourself

```bash
python evaluate.py --label pilot     # after uploading only the pilot
python evaluate.py                   # after uploading everything
```

`evaluate.py` asks the 33 questions in four ways: hybrid with and without the reranker, semantic, and full text. It writes `results/ai-retrieval.md`. Retrieving costs no MCU. Reranking costs 6 MCU per 1,000 questions.

`--questions questions-in-english.tsv` asks the questions in English. To compare two knowledge bases that don't hold quite the same articles, `--list-articles FILE` writes down the articles of one, and `--only FILE` scores the other as if only those were loaded. `baseline.py` takes the same `--questions` and `--only`, and `python compare.py results/layout-aware` makes the table of the second run.

For the MariaDB side you need Docker (or your own MariaDB 11.8+) and [Ollama](https://ollama.com):

```bash
docker compose up -d
ollama pull bge-m3
python baseline.py --load
python compare.py
```

`docker compose` starts a MariaDB on port 3310; or set `BASELINE_DB_*` in `.env` to use your own. `--load` creates the tables `article_en` (with a FULLTEXT index) and `article_en_vector` (`VECTOR(1024)` with a vector index), and loads them in about 15 seconds. `baseline.py` then embeds each question with bge-m3 in Ollama (83 ms) and searches in SQL (17 ms for the vector search). Hybrid merges the vector and FULLTEXT lists with reciprocal rank fusion, in one SQL statement. `compare.py` puts everything in `results/comparison.md`.

## Cost in detail

**The first run, with Basic parsing:** the knowledge base card showed 68.75 MCU after everything: the pilot, the full upload, the scoring and the 10 answers. That matches the published rates ([Usage and Billing](https://mariadb.com/docs/mariadb-cloud/cloud-ai/ai-retrieval/usage-and-billing)) almost exactly:

| Step | Measured | MCU at the published rate |
|---|---|---|
| Basic parsing | 9,885 pages (about 2,250 bytes of text a page) | 59.3 |
| Embedding | about 5.6 M tokens, 20,903 chunks | ~7.4 |
| Reranking and answers | 2 scoring runs with the reranker, 10 answers | ~2 |
| **Total** | | **~68.7** |

The figure comes in late and in steps: right after the test the card showed 59.22 MCU, only the parsing, and half an hour later 68.75.

**The second run, with Layout-aware parsing,** cost 589 MCU to load 5,226 articles, according to the bill:

| | First run: Basic | Second run: Layout-aware |
|---|---|---|
| Articles | 5,254 | 5,226 |
| Pages | 9,885 | 11,893 |
| Chunks | 20,903 | 28,616 |
| Parsing | 59.3 MCU (6 per 1,000 pages) | 570.9 MCU (48 per 1,000 pages) |
| Embedding | 7.3 MCU | 18.6 MCU |
| **Loading in all** | **67 MCU** | **589 MCU** |

Two things make it cost more than the 8 times higher rate:

- **Layout-aware counts more pages.** For the same 5,226 articles it counted 11,893 pages, where Basic counted 9,339. Tables are the reason: an article that is mostly tables counts about twice as many pages, and wide family-tree tables count hundreds. *Rollo* is 38 pages with Basic and 704 with Layout-aware, *Gustav III* 17 and 610.
- **More chunks to embed.** Structure-aware chunking cuts at every section, and each chunk starts with its article and section, so there were 45% more chunks.

We loaded the articles that answer the test questions first, then the rest from the cheapest up. We stopped before the 28 that would have cost the most, about 79 MCU, half of it *Nicholas I of Russia* alone. The page counts from the first run, multiplied by how much more Layout-aware counted for similar articles, predicted the cost within 2%.

The vector store is a normal MariaDB Cloud database, billed separately from AI Retrieval. The free tier also covers 10 MCU-hours of Serverless databases a month.

## Notes for developers

Things worth knowing if you build on AI Retrieval, as of December 2026. Also meant as feedback for the MariaDB team.

**From the docs and the API**

- **Currently, documents must be in English.** Dataset S has 19,285 Finnish, 4,921 Swedish and 5,254 English articles; only the English ones could go in. Questions can be in other languages.
- **The free tier is a hard stop.** 100 MCU a month for each organization. During the preview it can't go over: when it is used up, uploads and questions fail until next month.
- **The default parser is the expensive one.** Layout-aware costs 48 MCU per 1,000 pages, Basic costs 6. The docs say Layout-aware adds nothing for Markdown files. For ours it did make semantic search clearly better, because each chunk then names its article and section. With the default search in English, it made no difference.
- **Bulk upload is only in the API.** The portal takes 5 files at a time. The API takes 100 per upload session: you get one upload address per file, send the files there, and confirm. That API is in the OpenAPI spec, not in the user docs.
- **A search can quietly return fewer chunks than you asked for.** `min_similarity` defaults to 0.5. Our scripts set it to 0.
- **Quotas:** 2 searches a second, 5 documents ingested at a time, 100 files per upload session, 50 MB per file. A document knowledge base runs on AWS only, in 4 regions; a database knowledge base runs in every region.
- **The docs are clear**, and every page also comes as Markdown: add `.md` to the URL.

**While running**

- **The portal's embedding model is English.** Knowledge bases made in the portal get Cohere Embed 3 English. Other models (Cohere Embed 3 Multilingual, Cohere Embed 4, Gemini Embedding 2 in `us-east-1`) can be chosen through the API, and `GET /ai/v1/providers/config?cloud=aws&region=...` lists them. The model can't be changed afterwards, so we made a new knowledge base through the API, on the same vector store.
- **MCU figures come late, and are in the billing API.** `GET https://api.skysql.com/billing/v2/bills?year=2026&month=12` gives the MCU for each knowledge base, split into parsing, embedding, reranking and answers. It is about half an hour behind, like the portal: the **Monthly free tier** banner still showed 0 MCU right after the pilot. `GET .../usage` is only for database knowledge bases. To know the cost in advance, multiply pages and tokens by the rates yourself; for us that came out right.
- **The API's counters stay at 0.** The knowledge base's `document_count` and `total_chunks` stayed 0 through the API, while the portal card showed the real numbers. The scripts count from the documents list instead.
- **A page is about 2,250 bytes of text.** The docs don't say how a Markdown "page" is counted. Many long articles were mostly table padding: 85% of *Nicholas I of Russia* was spaces. So `export_markdown.py` squeezes runs of spaces first, which made the files 22% smaller and parsing cheaper.
- **Tables can cost a lot of pages with Layout-aware.** A wide table counts as many pages: one article with a family tree of 2,232 columns came to 610 pages instead of 17. Upload a few documents first, and look at their `page_count` in the documents list before you upload the rest.
- **The parser name varies.** In the first run every upload asked for Basic parsing, but 2,174 documents report parser `default` and 3,080 report `basic`. All were billed as Basic. In the second run, 140 documents report `standard` and 5,086 `layout_aware`, and all were billed as Layout-aware.
- **Uploads can drop.** Sending files to the upload addresses in parallel gave dropped connections. Six at a time with retries worked.
- **An unfinished upload blocks its files for an hour.** When our first run crashed between sending and confirming, the session stayed open. Sent again, the same files were reported as duplicates but never ingested: 100 articles were missing until we cancelled the session. `upload.py` now cleans this up by itself.
- **Ingestion is fast.** The last document was ready 14 seconds after the last upload. The limit of 2 searches a second was no problem at this size.
- **Search times vary.** Searches without the reranker took about 0.6 seconds, but on 18 December about 3 seconds on the Basic knowledge base, while the Layout-aware one took 0.5 to 0.8 the same day. We don't know why.

## Text-to-SQL (not tested yet)

Everything is ready for a database knowledge base, but it hasn't been run. It would cost about 23 MCU: 16 to build its map of the tables, and 0.5 per question.

The test: the article list and category tree of dataset S (29,460 articles in Finnish, Swedish and English) go into a MariaDB Cloud database, and the knowledge base gets 14 questions. Each question has a hand-written SQL query, so the rows it returns can be checked. One question is a follow-up in the same session.

1. Run `python get_data.py --all`. Put the connection details of a MariaDB Cloud service (the vector store database from step 3 of the tutorial will do) in `.env` as `SQL_DB_HOST`, `SQL_DB_PORT`, `SQL_DB_USER` and `SQL_DB_PASSWORD`. Then load the tables:

   ```bash
   python sql_load.py
   ```

   This creates the database `wikipedia` with three tables: `article`, `article_category` and `category_link`. The columns have comments that explain them.

2. In the portal, go to **AI Retrieval** → **Create Knowledge Base** → **Database Knowledge Base**. Pick the service, then **Fetch schemas** → `wikipedia`, keep all tables, and create it. If the service has an IP allowlist, add the AI Retrieval IP address (see [Access and Security](https://mariadb.com/docs/mariadb-cloud/cloud-ai/ai-retrieval/access-and-security)).

3. Wait for **Ready**, then run:

   ```bash
   python sql_evaluate.py
   ```

   It finds the database knowledge base itself (with more than one, set `AIR_SQL_KB_ID` in `.env`). It writes `results/text-to-sql.md`, with each question, the SQL that was generated, and whether the rows are right. Column order, column names and extra columns don't matter, and numbers may differ by 0.5%.

## Files

| File | What it does |
|---|---|
| `get_data.py` | Downloads dataset S and checks the checksums |
| `export_markdown.py` | Writes one Markdown file per English article, optionally a pilot subset |
| `create_kb.py` | Makes a knowledge base with a multilingual embedding model, through the API |
| `upload.py` | Uploads files to the document knowledge base, 100 at a time; can be run again safely |
| `status.py` | Shows how ingestion is going, and estimates the cost |
| `answers.py` | 10 generated answers with their sources |
| `evaluate.py` | Scores AI Retrieval with the 33 questions, in four ways |
| `baseline.py` | Loads and scores MariaDB Vector, FULLTEXT and hybrid on your own MariaDB |
| `compare.py` | Puts all the runs in one table |
| `sql_load.py`, `sql_evaluate.py` | Text-to-SQL: load the tables, then score the database knowledge base |
| `questions.tsv`, `sql_questions.tsv` | The 33 test questions, and the 14 Text-to-SQL questions with their SQL |
| `questions-in-english.tsv` | The same 33 questions, all in English |
| `common.py` | Settings, the API client and the scoring, shared by the scripts; run it to list your knowledge bases |
| `results/` | What our first run produced; `results/layout-aware/` the second run |
