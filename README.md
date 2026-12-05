# MariaDB Cloud AI Retrieval with Wikipedia articles

A hands-on test of **[MariaDB Cloud AI Retrieval](https://mariadb.com/resources/blog/mariadb-cloud-ai-retrieval-managed-rag-over-documents-and-databases/)**, the managed RAG service in MariaDB Cloud (Public Preview, late 2026). It does two things:

- **Document knowledge base:** you upload files, it parses, chunks, embeds and reranks them, and answers questions through a REST API.
- **Database knowledge base:** you point it at tables in MariaDB, and it turns questions into SQL (Text-to-SQL).

We test both on the same data as the "Wikipedia RAG" challenge at Junction 2026: **dataset S** from [MariaDB/mariadb-wikipedia-datasets](https://github.com/MariaDB/mariadb-wikipedia-datasets), the Wikipedia articles about the history of Finland. AI Retrieval is scored with 33 test questions and compared with a plain MariaDB Vector setup on the same articles.

- AI Retrieval documentation: https://mariadb.com/docs/mariadb-cloud/cloud-ai/ai-retrieval
- MariaDB Cloud API reference (OpenAPI; covers the upload API as well): https://apidocs.skysql.com
- Dataset S: https://github.com/MariaDB/mariadb-wikipedia-datasets (release [s-2026-10](https://github.com/MariaDB/mariadb-wikipedia-datasets/releases/tag/s-2026-10))
- The MariaDB Vector demo this builds on: https://github.com/MariaDB/mariadb-vector-wikipedia-rag

## Status

| Part | State |
|---|---|
| Scripts for upload, scoring, answers and Text-to-SQL | Done, and used against MariaDB Cloud |
| MariaDB Vector baseline | **Done**: results below |
| AI Retrieval on MariaDB Cloud | **Running**: all 5,254 articles uploaded and ingested (20,903 chunks); scores are being checked and come here next |
| Text-to-SQL run | **Not run yet** |

## Key findings so far

**From the docs and the API, before running anything:**

- **English only.** "Documents must be in English." Dataset S has 19,285 Finnish, 4,921 Swedish and 5,254 English articles, so only the 5,254 English ones can go in. Junction's teams worked mostly in Finnish, so that already limits it for them.
- **The free tier is a hard stop.** Each organization gets 100 MCU a month for AI Retrieval, and during the preview it can't go over. Once it is used up, uploads and queries fail until the next month.
- **The default parser is the expensive one.** Layout-aware parsing costs 48 MCU per 1,000 pages, Basic costs 6. For Markdown and text files, Basic is enough.
- **Bulk upload is possible, but not where you'd look.** The portal uploads 5 files at a time. The REST API takes 100 files per upload session (presigned URLs, then a confirm call). That API is in the OpenAPI spec at apidocs.skysql.com, but not in the user docs.
- **A retrieval call can quietly return fewer results.** `min_similarity` defaults to 0.5, so a query can return fewer than `top_k` chunks. This test sets it to 0.
- **The embedding model is fixed** when you create the knowledge base. Chunks are at most 350 tokens with the Cohere models.

**Baseline (MariaDB 12.2, one bge-m3 vector per article, on the same English articles):**

- MariaDB Vector finds the right article in the top 5 for **76%** of the questions, and in the top 10 for **88%**.
- MariaDB FULLTEXT alone gets 27% in the top 5: most of the questions are in Finnish or Swedish, and the text is English.

**AI Retrieval:** results come here after the run.

## What is tested

1. **Document RAG.** All 5,254 English articles, one Markdown file per article, go into a document knowledge base. Each of the 33 test questions asks for the top 50 chunks. The chunks are turned into articles, and we check where the right article lands. There are four variants: hybrid with reranking (the default), hybrid, semantic, and full text.
2. **Answers with sources.** For 10 questions, AI Retrieval writes an answer, and we check whether it cites the right article.
3. **Text-to-SQL.** The article list and category tree of dataset S (29,460 articles in fi, sv and en) go into a MariaDB Cloud database, and a database knowledge base gets 14 questions. Each question has a gold SQL query, so its rows can be checked. One question is a follow-up in the same session.
4. **Baseline.** The same 33 questions run on your own MariaDB: MariaDB Vector with the ready-made bge-m3 vectors of dataset S, FULLTEXT, and both fused with reciprocal rank fusion in SQL.

**The questions** (`questions.tsv`) come from the MariaDB Vector demo: 10 in English, 10 in Swedish and 13 in Finnish, all about Finnish history. They are the 33 of its 37 questions whose answer article exists in English Wikipedia. The Swedish and Finnish questions test whether a multilingual embedding model finds English text from another language.

## Cost

AI Retrieval is measured in MCU (MariaDB Compute Units). The free tier is 100 MCU a month. Rates are from [Usage and Billing](https://mariadb.com/docs/mariadb-cloud/cloud-ai/ai-retrieval/usage-and-billing).

| Step | Estimate | How |
|---|---|---|
| Embedding the 5,254 articles (6.9 M tokens) | ~9 MCU | 1.33 MCU per 1 M tokens (Cohere Embed 3) |
| Basic parsing | 32–75 MCU | 6 MCU per 1,000 pages. The docs don't say how a "page" of Markdown is counted: 1 per file gives 32 |
| Scoring: 4 variants × 33 questions | ~1 MCU | Retrieval is free; reranking costs 6 MCU per 1,000 queries |
| 10 generated answers | ~2 MCU | Claude Sonnet 5 |
| Text-to-SQL: semantic map + 14 questions | ~23 MCU | 16 MCU per map build, 0.5 per question |
| **Total** | **~67–110 MCU** | Close to the free tier: do the pilot first |

The vector store is a MariaDB Cloud Serverless service. It is billed as a normal service, separately from AI Retrieval.

## Tutorial, step by step

You need:

- Python 3.10 or newer
- A MariaDB Cloud account (https://mariadb.com/products/cloud/); the free tier is enough for the pilot
- For the baseline: Docker or your own MariaDB 11.8+, and [Ollama](https://ollama.com)

### 1. Get the code

```bash
git clone https://github.com/robertsilen/mariadb-ai-retrieval-wikipedia.git
cd mariadb-ai-retrieval-wikipedia
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### 2. Download dataset S

```bash
python get_data.py --all
```

This puts the release files of dataset S in `data/` (about 58 MB) and checks their checksums. Without `--all` you get only the English articles and vectors.

### 3. Turn the articles into Markdown files

```bash
python export_markdown.py
python export_markdown.py --pilot 300
```

The first command writes 5,254 files to `data/markdown/`, named `<page_id>-<title>.md`, so every chunk traces back to its article. The second writes a 300-file pilot to `data/markdown-pilot-300/`: the 33 answer articles plus 267 random others, the same ones every time.

### 4. Create the document knowledge base

Everything here happens in the [MariaDB Cloud portal](https://app.skysql.com). It takes about 15 minutes, most of it waiting.

**4.1 A database for the vectors.** A knowledge base keeps its chunks and vectors in a MariaDB Cloud database of yours: MariaDB 11.8 or newer, in the same region as the knowledge base. On the **Dashboard**, click **Create New Service** and choose a **Serverless** service on AWS in `us-east-1`. Wait until it says *Healthy*.

![The MariaDB Cloud Dashboard with one Serverless service in us-east-1. Create New Service and AI Retrieval in the left menu are marked.](images/mariadb-cloud-services.png)

You can skip this step and pick *Auto-provision new service* in the form below instead. We made our own so we could see what the knowledge base puts in it.

**4.2 Open AI Retrieval.** Click **AI Retrieval** in the left menu (under *AI & Automation*), then **Create Knowledge Base**.

**4.3 Fill in the form.**

![The Create Knowledge Base form: Document Knowledge Base, AWS, Northern Virginia (us-east-1), Use existing service](images/mariadb-cloud-create-knowledge-base.png)

| Setting | Choose |
|---|---|
| Type | **Document Knowledge Base** |
| Name, description | Anything. We used *Wikipedia S en (multilingual)*. |
| Cloud Provider & Region | **AWS**, **Northern Virginia (us-east-1)**. Document knowledge bases also run in London (`eu-west-2`), Frankfurt (`eu-central-1`) and Singapore (`ap-southeast-1`); the database from 4.1 must be in the same one. |
| Vector Store Configuration | **Use existing service** → the service from 4.1 |
| Embedding model (scroll down) | **Cohere Embed 3 Multilingual.** **Not the default:** the form preselects Cohere Embed 3 English. It can't be changed later, and only Multilingual can match the Finnish and Swedish questions to English text. |
| Generation model | Claude Sonnet 5 |
| Reranker | On |

Click **Create Knowledge Base**. The price shown next to the button is $0.125 per MCU; the free tier covers the first 100 MCU a month (see [Cost](#cost)).

**4.4 Wait for Ready.** The new knowledge base appears as a card on the AI Retrieval page. After a few minutes its status turns **Ready**.

![The Knowledge Bases page with the card for Wikipedia S en (multilingual): Ready, 2,300 documents, 11,117 chunks, vector store my-service-8ira. The Create Knowledge Base button is marked.](images/mariadb-cloud-knowledge-bases.png)

The card counts documents and chunks as they are ingested; this screenshot was taken halfway through the upload in step 7. **Test** lets you try questions in the portal, without code.

**4.5 Make an API key.** Click your name in the top right, then **API Keys** → **Create New** (or go straight to https://app.skysql.com/user-profile/api-keys). Copy the key: it is shown only once.

![The API Keys section of the MariaDB Cloud profile page, with the Create New button](images/mariadb-cloud-api-keys.png)

**4.6 Put the key in `.env`:**

```
AIR_API_KEY=...
```

That is all the scripts need. They find the knowledge base and its regional endpoint (`deployed_domain`) through the API. If you have more than one document knowledge base, run `python common.py` to list them with their ids, and add the one to use as `AIR_KB_ID=...`.

### 5. Upload the pilot and watch the cost

```bash
python upload.py data/markdown-pilot-300
python status.py --wait
```

`upload.py` sends 100 files per upload session with Basic parsing and Recursive chunking at 350 tokens. It remembers what it has sent, so you can run it again safely. `status.py` shows each document's status and the MCU your organization has used this month. The portal's **Monthly free tier** banner shows the same.

From the MCU used by the pilot, work out what all 5,254 articles will cost before you go on.

### 6. Score the pilot

```bash
python evaluate.py --label pilot
```

The pilot has only 300 articles, so it is easier than the real test. This step checks that everything works.

### 7. Upload everything and score it

```bash
python upload.py data/markdown
python status.py --wait
python evaluate.py
```

The 300 pilot files are skipped as duplicates. Ingestion runs 5 documents at a time, so expect it to take a while. The scores go to `results/ai-retrieval.md` and `.json`.

### 8. Answers with sources

```bash
python answers.py
```

This writes `results/answers.md`: 10 answers, the articles each one cites, and whether the right article is among them. Read the answers yourself to judge them.

### 9. The MariaDB baseline

```bash
docker compose up -d
ollama pull bge-m3
python baseline.py --load
```

`docker compose` starts a MariaDB on port 3310; or set `BASELINE_DB_*` in `.env` to use your own. `--load` creates two tables, `article_en` (with a FULLTEXT index) and `article_en_vector` (`VECTOR(1024)` with a vector index, M=16), and loads them in about 15 seconds. It then scores the vector, FULLTEXT and hybrid searches. Later runs need only `python baseline.py`.

### 10. Compare

```bash
python compare.py
```

This writes `results/comparison.md`, with all the runs in one table.

### 11. Text-to-SQL

1. Use the service from step 4.1, or create another one the same way, and put its connection details in `.env` as `SQL_DB_HOST`, `SQL_DB_PORT`, `SQL_DB_USER` and `SQL_DB_PASSWORD`. Then load the tables:

   ```bash
   python sql_load.py
   ```

   This creates the database `wikipedia` with three tables: `article`, `article_category` and `category_link`. The columns have comments that explain them.

2. In the portal, go to **AI Retrieval** → **Create Knowledge Base** → **Database Knowledge Base**. Pick the service, then **Fetch schemas** → `wikipedia`, keep all tables, and create it. If the service has an IP allowlist, add the AI Retrieval IP address (see [Access and Security](https://mariadb.com/docs/mariadb-cloud/cloud-ai/ai-retrieval/access-and-security)).

3. Wait for **Ready**, then run (the script finds the database knowledge base itself; with more than one, set `AIR_SQL_KB_ID` in `.env`):

   ```bash
   python sql_evaluate.py
   ```

   It writes `results/text-to-sql.md`, with each question, the SQL that was generated, and right or wrong.

### 12. Clean up

Delete the knowledge bases in the portal, and then the vector store service. Deleting a knowledge base does not delete the chunks in its vector store.

## How the scoring works

- **Document RAG.** For each question we ask for the top 50 chunks, with `min_similarity` 0 so nothing is filtered out. Each chunk's file name gives its article, and each article keeps its best rank.
  - **hit@k** is the share of questions whose answer article is among the first *k* articles.
  - **MRR** is the average of 1/rank.
  - The baseline is scored the same way, on articles directly.
- **Text-to-SQL.** Our gold SQL runs on the same database. A question counts as right when every column of the gold answer appears among the returned columns with the same values. Column order, column names and extra columns don't matter, and numbers may differ by 0.5% for rounding.

## Results

### MariaDB baseline

MariaDB 12.2.2 on a MacBook (M4).

- **Vectors:** the bge-m3 vectors of dataset S, one per article, with a vector index (M=16, `mhnsw_ef_search` 80).
- **FULLTEXT:** in natural language mode, on title and text.
- **Hybrid:** reciprocal rank fusion of the two top-50 lists, in one SQL statement.

| Run | hit@1 | hit@5 | hit@10 | MRR | hit@5 en | hit@5 sv | hit@5 fi |
|---|---|---|---|---|---|---|---|
| MariaDB Vector (bge-m3) | 42% | 76% | 88% | 0.57 | 60% | 90% | 77% |
| MariaDB FULLTEXT | 9% | 27% | 42% | 0.19 | 30% | 20% | 31% |
| MariaDB hybrid (RRF) | 30% | 73% | 88% | 0.50 | 80% | 90% | 54% |

- **Speed:** embedding a question took a median of 83 ms (bge-m3 in Ollama). The vector search in SQL took about 17 ms, and FULLTEXT about 4 ms.
- **Hybrid** helps the English questions (60% → 80% in the top 5), where keywords match. It hurts the Finnish ones (77% → 54%): Finnish keywords don't match English text, so FULLTEXT only adds noise.
- **Misses:** most come from questions that name the topic without its name, such as "Who was the president of Finland from 1956 to 1982?" (Urho Kekkonen, rank 17). One vector for a whole article blurs the detail. AI Retrieval's chunks should do better here.

Details: [results/baseline.md](results/baseline.md).

### AI Retrieval

Not run yet. After step 7, the table comes from `results/ai-retrieval.md` and the side-by-side from `results/comparison.md`.

### Text-to-SQL

Not run yet. After step 11, the results come from `results/text-to-sql.md`.

## Observations

**Before running: from the docs and the API**

- The docs are clear and current, and every page also comes as Markdown (add `.md` to the URL).
- The upload API, webhooks, usage and quota endpoints are in the OpenAPI spec (https://apidocs.skysql.com) but not in the user docs. For thousands of files the API is the only practical way, apart from syncing an S3 or GCS bucket.
- The quotas are modest for a preview:
  - 2 retrieval requests per second
  - 5 documents ingested at a time
  - 100 files per upload session
  - 50 MB per file
- The OpenAPI spec lists `GET /ai/v1/knowledge-bases/{id}/usage` for MCU used and the limit, but in December 2026 it answered 404. The portal's **Monthly free tier** banner on the Billing page is the only place to see it.
- A document knowledge base runs on AWS only (4 regions). A database knowledge base runs in every region.

**While running:** comes here after the run: steps, time taken, what broke, MCU actually used.

## Files

| File | What it does |
|---|---|
| `get_data.py` | Downloads dataset S and checks the checksums |
| `export_markdown.py` | Writes one Markdown file per English article, optionally a pilot subset |
| `upload.py` | Uploads files to the document knowledge base through upload sessions; can be run again safely |
| `status.py` | Shows ingestion status and MCU used |
| `evaluate.py` | Scores AI Retrieval with the 33 questions, in four variants |
| `answers.py` | 10 generated answers with citations |
| `baseline.py` | Loads and scores MariaDB Vector, FULLTEXT and hybrid on your own MariaDB |
| `compare.py` | Puts all the runs in one table |
| `sql_load.py` | Loads the Text-to-SQL tables into a MariaDB database |
| `sql_evaluate.py` | Scores the database knowledge base against gold SQL |
| `questions.tsv` | The 33 test questions and their expected English articles |
| `sql_questions.tsv` | The 14 Text-to-SQL questions with gold SQL |
| `common.py` | Settings, the REST API client and the scoring, shared by the scripts |

## Licences

- **Code:** MIT (see `LICENSE`).
- **Wikipedia text:** [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Every article keeps its URL, so it can be credited.
- **Dataset S:** see [mariadb-wikipedia-datasets](https://github.com/MariaDB/mariadb-wikipedia-datasets).
