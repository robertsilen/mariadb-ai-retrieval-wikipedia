# MariaDB Cloud AI Retrieval with Wikipedia articles

**[MariaDB Cloud AI Retrieval](https://mariadb.com/resources/blog/mariadb-cloud-ai-retrieval-managed-rag-over-documents-and-databases/)** lets you upload documents and ask questions about them in plain language. You get back the passages that answer the question, or a written answer with sources. It is a managed service in MariaDB Cloud, in Public Preview (December 2026).

This is an independent test of it with 5,254 Wikipedia articles about the history of Finland. It explains how the service works, compares it with a search built by hand with the open source [MariaDB Vector](https://mariadb.com/docs/server/reference/sql-structure/vectors/vector-overview), and shows every step, so you can repeat the test. The dataset was originally prepared for Europe's largest hackathon, Junction 2026, which took place in Espoo, Finland.

## The short answer

- **In English it works well, and takes little effort.** It found the right article in the top 5 for 29 of 33 questions. The search we built by hand found 26 or 27, so the two are about equal.
- **The answers show their sources.** 8 of 10 written answers were right. For the other two it said it couldn't find the answer, and didn't make one up.
- **It is made for English.** With questions in Finnish or Swedish it did clearly worse than our own search: 15 of 23 at best, against 19.
- **The parser decides the price.** Loading the articles cost about $8 with the Basic parser and $74 with the default one, Layout-aware. For our English questions, both did equally well with the default search.

**Worth trying if** your documents and questions are in English, and you don't want to build the parsing, chunking, search and answers yourself.

**Build it yourself with MariaDB Vector if** you need other languages, want open source that runs anywhere, or already have clean text.

**Not tested here:** PDF and Word files, which the Layout-aware parser is made for; the portal's default embedding model, which is for English only; questions about database tables (Text-to-SQL); and heavy use.

**On this page, from simple to detailed:**

1. The main points: [Compared with building it yourself](#compared-with-building-it-yourself) · [How AI Retrieval works](#how-ai-retrieval-works)
2. See it: [Try it in the portal, without code](#try-it-in-the-portal-without-code) · [Example questions and answers](#example-questions-and-answers)
3. Go further: [The settings that matter](#the-settings-that-matter) · [Other languages than English](#other-languages-than-english) · [Cost](#cost)
4. Repeat it: [Tutorial with all 5,254 articles](#tutorial-repeat-the-test-with-5254-articles) · [Run the measurements](#run-the-measurements-yourself)
5. Details: [All the results](#all-the-results) · [Cost in detail](#cost-in-detail) · [Notes for developers](#notes-for-developers) · [Text-to-SQL](#text-to-sql-not-tested-yet)

## Compared with building it yourself

Our own search runs on a laptop: MariaDB 12.2 with MariaDB Vector, one vector per article, made with the open model bge-m3.

| | AI Retrieval | Our own, with MariaDB Vector |
|---|---|---|
| **What it is** | A managed, proprietary service in MariaDB Cloud | Open source, on any machine |
| **Getting started** | A few clicks | Docker, an embedding model and some scripts |
| **PDF, Word and other files** | Turns them into text for you | You do it yourself |
| **Cutting text into chunks** | Done for you | You decide; we used whole articles |
| **Search** | Semantic, full text or both, and a reranker | Vector, full text or both, in SQL |
| **Written answers with sources** | Included | You add an LLM yourself |
| **Languages** | Documents must be in English | Depends on the model; bge-m3 worked well with Finnish and Swedish questions |
| **Cost** | By use: $8–74 to load our articles | No usage fees; your own machine |

Then the test: 33 questions about Finnish history, all in English. Each has one Wikipedia article that answers it. How many times was that article found?

| | Right article first | Right article in the top 5 |
|---|---|---|
| AI Retrieval, default search, Basic parser | **18** of 33 | **29** of 33 |
| AI Retrieval, default search, Layout-aware parser | 16 | **29** |
| MariaDB Vector | 15 | 26 |
| MariaDB Vector + full text | 13 | 27 |

The default search is hybrid with the reranker, explained in the next section.

Read this with some care:

- **It is a small test.** A difference of two or three questions says little.
- **The ingredients differ.** AI Retrieval used another embedding model (Cohere Embed 3 Multilingual) and 4 to 6 chunks per article, where ours has one vector per article. So this compares two ready setups, not two databases.
- **The text was already clean.** Parsing files is a big part of what AI Retrieval does for you, and Wikipedia articles don't put it to the test.

## How AI Retrieval works

RAG (retrieval-augmented generation) means: find the passages that answer a question, then let an LLM write the answer from them. AI Retrieval does both:

```
Your files --> knowledge base: parse, cut into chunks, embed --> vector store
                                                                 (tables in your own
                                                                  MariaDB Cloud database)

A question --> search the vector store: semantic, full text or hybrid
           --> rerank the best chunks (optional)
           --> either: the best chunks                         (retrieve-chunks)
               or:     an answer with sources, by an LLM       (retrieve-chunks-and-generate)
```

- **Knowledge base:** what you create and ask. There are two kinds. A **document knowledge base** takes files, and is what we test here. A **database knowledge base** points at tables you already have, and turns questions into SQL.
- **Parsing:** getting the text out of a file. *Basic* reads only the text. *Layout-aware*, the default, also reads headings and tables, and costs 8 times as much per page.
- **Chunks:** the text is cut into pieces of up to 350 tokens. With Layout-aware parsing and *Structure-aware* chunking, the default pair, each chunk starts with the document and section it comes from.
- **Embedding:** a model turns each chunk into a vector, a list of numbers that stands for its meaning. Chunks and vectors are stored in a MariaDB Cloud database of yours, the *vector store*.
- **Searching:** *semantic* search compares the meaning of the question with the meaning of each chunk. *Full text* matches the words themselves. *Hybrid* does both and merges the two lists. A *reranker* can then sort the best chunks again with a second model.
- **Answering:** the best chunks go to an LLM (Claude Sonnet 5 by default), which writes the answer and cites the chunks it used.
- **Two ways in:** the portal, to create, look and test, and a REST API with an API key, for apps and for loading many files.

MariaDB's own documentation: [AI Retrieval](https://mariadb.com/docs/mariadb-cloud/cloud-ai/ai-retrieval) and the [API reference](https://apidocs.skysql.com).

## Try it in the portal, without code

You need a MariaDB Cloud account (https://mariadb.com/products/cloud/) and a document in English: PDF, Word, PowerPoint, HTML, Markdown or plain text. The free tier covers it.

**1. Open AI Retrieval.** Log in to the [portal](https://app.skysql.com). A new account opens on **Provision Cloud Database**, but you don't need to make a database here. Click **AI Retrieval** in the left menu, under *AI & Automation*. The banner at the top shows the free tier: 100 MCU of AI services a month.

![A new MariaDB Cloud account on the Provision Cloud Database page. The free tier banner (Serverless 0 / 10 MCU-h, AI Services 0 / 100 MCU) and AI Retrieval in the left menu are marked.](images/mariadb-cloud-new-account.png)

**2. Create a knowledge base.** Click **Create Document Knowledge Base**, and fill in the form.

![The AI Retrieval page before any knowledge base exists: Create your first knowledge base, with Document Knowledge Base and Database Knowledge Base. Create Document Knowledge Base is marked.](images/mariadb-cloud-first-knowledge-base.png)

![The Create Knowledge Base form: Document Knowledge Base, name Wikipedia Test, AWS, Northern Virginia (us-east-1). Auto-provision new service is marked.](images/mariadb-cloud-create-knowledge-base.png)

| Setting | Choose | What it means |
|---|---|---|
| Type | **Document Knowledge Base** | Files, not tables |
| Name, description | Anything | |
| Cloud Provider & Region | **AWS**, **Northern Virginia (us-east-1)** | Where it runs. Document knowledge bases also run in London, Frankfurt and Singapore. |
| Vector Store Configuration | **Auto-provision new service** | Makes a MariaDB Cloud database in the same region, to store the chunks and vectors. If you already have one there (MariaDB 11.8 or newer), you can pick *Use existing service* instead. |
| Embedding model | Cohere Embed 3 English, set for you | Turns text into vectors. It can't be changed afterwards. |
| Generation model | **Claude Sonnet 5** | Writes the answers. Claude Opus 5, Claude Fable 5.1 and Gemini 3.8 Flash are also offered. |
| Reranker | **On** (the default) | Sorts the best chunks again. |

Click **Create Knowledge Base**. It opens on its own page and says *Provisioning* for a few minutes, then **Ready**.

![The new knowledge base Wikipedia Test while it is being provisioned: vector store my-service-hofd, LLM Claude Sonnet 5, reranker enabled, 0 documents. The embedding model, Cohere Embed 3 English, is marked.](images/mariadb-cloud-knowledge-base-provisioning.png)

**3. Upload a document.** Click **Upload Documents** and pick a file, or up to 5 at a time. Leave the parsing and chunking as they are, and click **Upload**. Wait until its status is **Ingested**. (**Add Datasource** is for syncing files from an S3 or Google Cloud Storage bucket.) At the published rate, 100 pages cost about 5 of your 100 free MCU.

**4. Ask.** Click **Test**. On the **Retrieve & Generate** tab, type a question about your document and click **Test Query**. You get an answer with its sources. The **Retrieve** tab shows the passages alone.

Steps 3 and 4 follow MariaDB's [quickstart](https://mariadb.com/docs/mariadb-cloud/cloud-ai/ai-retrieval/quickstart); we uploaded our own files through the API instead.

## Example questions and answers

Real answers from our test, shortened. All 10 are in [results/answers.md](results/answers.md).

**"Which peace treaty ended the Winter War?"**

> The Moscow Peace Treaty ended the Winter War. It was signed by Finland and the Soviet Union on 12 March 1940, with ratifications exchanged on 21 March … [1].
>
> *Sources: Moscow Peace Treaty, Winter War, Interim Peace. 5.6 s.*

**"Who was the president of Finland from 1956 to 1982?"**

> Urho Kekkonen served as the president of Finland from 1956 to 1982, making him the eighth and longest-serving president of Finland [1]. … He resigned in 1982 due to poor health [5].
>
> *Sources: Urho Kekkonen, List of heads of state of Finland, Kekkonen V cabinet. 4.4 s.*

**"Vem var Finlands första president?"** (Swedish: who was Finland's first president?)

> Enligt tidslinjen för finsk historia blev Kaarlo Juho Ståhlberg Finlands första president, den 26 juli 1919 [7]. …
>
> *Sources: Timeline of Finnish history, List of candidates in Finnish presidential elections. 3.2 s.*

Right, though it found the answer in a timeline and not in the article about Ståhlberg. The answer comes back in the language of the question.

**"Kuka johti Suomen armeijaa talvisodassa ja jatkosodassa?"** (Finnish: who led the Finnish army in the Winter War and the Continuation War?)

> Information not found in context.

The answer is Mannerheim, but the search didn't bring up his article. At least the LLM didn't make something up.

## The settings that matter

How often the right article was in the top 5, for the 33 questions in English:

| Search | Basic parser | Layout-aware parser |
|---|---|---|
| Hybrid + reranker (the default) | **29** | **29** |
| Hybrid | 28 | 25 |
| Semantic | 24 | 28 |

- **Reranker: leave it on for English.** It put the right article first for 18 questions instead of 11 with Basic, and 16 instead of 11 with Layout-aware. It added 3 to 5 seconds in our test, where it sorted 50 chunks. With 5 chunks, in the example in [step 7](#7-ask-a-question), it took 0.1 seconds.
- **Parser: Basic was enough for clean text in English.** With the default search, Layout-aware found no more, and cost about 9 times as much. It helped when we searched by meaning alone, and with questions in other languages. For PDF and Word files with headings and tables, MariaDB's docs recommend Layout-aware. We didn't test that.
- **Embedding model: choose before you load anything.** The portal gives you Cohere Embed 3 English. The API offers others, but only when you create the knowledge base ([step 5](#5-switch-to-a-multilingual-embedding-model)).

## Other languages than English

The docs say that documents must be in English. So we kept the articles in English, but asked questions in Finnish and Swedish, with the embedding model Cohere Embed 3 Multilingual. These are 23 of our 33 questions, first as written, and then translated into English. How often was the right article in the top 5?

| | Asked in Finnish or Swedish | The same questions in English |
|---|---|---|
| AI Retrieval, default search, Basic | 9 of 23 | **22** of 23 |
| AI Retrieval, default search, Layout-aware | 9 | 21 |
| AI Retrieval, semantic, Layout-aware | 15 | 20 |
| MariaDB Vector (bge-m3) | **19** | 20 |
| MariaDB Vector + full text | 16 | 19 |

- **Translating the question helps the most.** The same search went from 9 to 22.
- **If you can't translate,** use semantic search, Layout-aware parsing, and no reranker. The reranker pushed right articles down.
- **MariaDB Vector with bge-m3 hardly minded the language:** 19 against 20.

## Cost

AI Retrieval counts in MCU (MariaDB Compute Units), at $0.125 each when we tested. During the preview, 100 MCU a month are free. When they are used up, it stops until next month. MariaDB raised our limit for the run with the Layout-aware parser.

| | Basic parser | Layout-aware parser (default) |
|---|---|---|
| Parsing 1,000 pages | 6 MCU | 48 MCU |
| Loading our articles, all in all | 67 MCU, about $8 | 589 MCU, about $74 |

- **Asking is cheap.** Searching is free, and reranking costs 6 MCU per 1,000 questions. A written answer cost us about 0.2 MCU, or 2 cents.
- **Tables can surprise you with Layout-aware.** They count as extra pages: one article with a wide family tree counted as 610 pages instead of 17. Try a few files first.
- **The vector store is billed separately,** as a normal MariaDB Cloud database.

More in [Cost in detail](#cost-in-detail).

## Tutorial: repeat the test with 5,254 articles

You need Python 3.10 or newer and a MariaDB Cloud account. The free tier covers it with the Basic parser.

The articles are **dataset S** from [MariaDB/mariadb-wikipedia-datasets](https://github.com/MariaDB/mariadb-wikipedia-datasets) (release [s-2026-10](https://github.com/MariaDB/mariadb-wikipedia-datasets/releases/tag/s-2026-10)).

### 1. Get the code and the data

```bash
git clone https://github.com/robertsilen/mariadb-ai-retrieval-wikipedia.git
cd mariadb-ai-retrieval-wikipedia
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python get_data.py
```

`get_data.py` downloads the English articles of dataset S, and their vectors for the comparison, into `data/`, and checks the checksums. Add `--all` for the Finnish and Swedish files too; only Text-to-SQL needs them.

### 2. Turn the articles into Markdown files

```bash
python export_markdown.py
python export_markdown.py --pilot 300
```

The first command writes one file per article, 5,254 in all, to `data/markdown/`. Each file starts with the title and the Wikipedia URL, and is named `<page_id>-<title>.md`, so every chunk AI Retrieval returns can be traced back to its article. The second command makes a small first batch of 300 files in `data/markdown-pilot-300/`: the 33 articles that answer the test questions, plus 267 random others.

### 3. Create a knowledge base in the portal

Do steps 1 and 2 of [Try it in the portal](#try-it-in-the-portal-without-code), and wait until it is **Ready**. If you made one there already, use that.

The vector store is an ordinary MariaDB Cloud database, so it also shows up on the **Dashboard**. Here is ours:

![The MariaDB Cloud Dashboard with the vector store my-service-8ira: Healthy, MariaDB Serverless, us-east-1. Its name is marked.](images/mariadb-cloud-services.png)

### 4. Make an API key

Click your name in the top right, then **API Keys** → **Create New** (or go straight to https://app.skysql.com/user-profile/api-keys). Copy the key: it is shown only once.

![The API Keys section of the MariaDB Cloud profile page, with the Create New button](images/mariadb-cloud-api-keys.png)

Put it in `.env`:

```
AIR_API_KEY=...
```

That is all the scripts need: they find the knowledge base and its regional address through the API. `python common.py` lists your knowledge bases. If you have more than one, put the id of the one to use in `.env` as `AIR_KB_ID=...`.

### 5. Switch to a multilingual embedding model

The portal gave the knowledge base Cohere Embed 3 English, and the embedding model can't be changed afterwards. Through the API you can choose another model when you create a knowledge base. This is how we got **Cohere Embed 3 Multilingual**, which lets Finnish and Swedish questions find English text. If all your questions are in English, you can skip this step, but then your numbers may differ from ours: we used the multilingual model for everything, and didn't test the English one.

```bash
python create_kb.py --models     # the embedding models in your region
python create_kb.py --dry-run    # show the request, send nothing
python create_kb.py              # make the multilingual knowledge base
```

In `us-east-1` there are four models: Cohere Embed 3 English (the default), Cohere Embed 3 Multilingual, Cohere Embed 4 and Gemini Embedding 2. We used Cohere Embed 3 Multilingual and didn't try the last two.

`create_kb.py` copies the region, the LLM, the reranker setting and the vector store from the knowledge base you made in the portal, so no second database is made. It sends this request to `POST https://api.skysql.com/ai/v1/knowledge-bases`:

```json
{
  "name": "Wikipedia S en (multilingual)",
  "type": "document",
  "cloud_provider": "aws",
  "region": "us-east-1",
  "configuration": {
    "embedding_provider": "bedrock",
    "embedding_model": "bedrock/cohere.embed-multilingual-v3",
    "llm_model": "anthropic.claude-sonnet-5"
  },
  "reranker_enabled": true,
  "vector_store_service_id": "<the vector store of your portal knowledge base>"
}
```

It waits until the new knowledge base is Ready and puts its id in `.env` as `AIR_KB_ID`, so the other scripts use it. You can then delete the English knowledge base in the portal.

### 6. Upload the articles

```bash
python upload.py data/markdown-pilot-300     # optional: a small first batch
python upload.py data/markdown               # everything; files already sent are skipped
python status.py --wait
```

`upload.py` sends 100 files at a time, which is the API's limit. The portal takes only 5. It cuts the text into chunks of up to 350 tokens, the most the Cohere models take. It remembers what it has sent, so you can run it again safely.

It asks for **Basic** parsing, the cheapest. Basic keeps no headings, so a chunk from the middle of an article doesn't say which article it is from. For our second run we used Layout-aware parsing with Structure-aware chunking instead, in a new knowledge base. It costs about 9 times as much, more than the free tier covers:

```bash
python upload.py data/markdown --parsing layout_aware --chunking structure_aware
```

Then every chunk starts with where it comes from, like this one from the *Winter War* article: `[Context: 33924 Winter War > Winter War > Soviet intentions]`. What that changed: see [the second run](#second-run-layout-aware-parsing-and-questions-in-english-1718-december).

`status.py --wait` shows how many documents are ready, and estimates the cost from the pages and the text. The pilot came to 977 pages, about 6 MCU. All 5,254 articles came to 9,885 pages and 20,903 chunks, and were ready within 20 minutes.

It also shows the real MCU figure from your bill, which is about half an hour behind. The same figure is **MCU this month** on the knowledge base's card on the AI Retrieval page. This is ours after the first run:

![The Knowledge Bases page with the card for Wikipedia S en (multilingual): Ready, 5,254 documents, 20,903 chunks, 68.75 MCU this month, vector store my-service-8ira. The MCU figure and the Test button are marked.](images/mariadb-cloud-knowledge-bases.png)

### 7. Ask a question

**In the portal:** click **Test** on the card (marked in the screenshot above), and type a question.

**With the API:** `python common.py` prints `KB=...` and `ENDPOINT=...` for your knowledge base. Set them in your shell, along with the key:

```bash
set -a; source .env; set +a      # puts AIR_API_KEY in the shell
export KB=...                    # from python common.py
export ENDPOINT=...              # from python common.py
```

Search: get the 3 best chunks.

```bash
curl -s "$ENDPOINT/ai/v1/knowledge-bases/$KB/retrieve-chunks" \
  -H "X-API-Key: $AIR_API_KEY" -H "Content-Type: application/json" \
  -d '{"query": "Which peace treaty ended the Winter War?", "top_k": 3,
       "retrieval_method": "hybrid", "enable_rerank": false}'
```

The answer, shortened:

```json
{
  "query": "Which peace treaty ended the Winter War?",
  "chunks": [
    {"document_name": "4170780-Interim_Peace.md", "chunk_index": "0", "score": "0.0303",
     "chunk_text": "# Interim Peace\n\nSource: https://en.wikipedia.org/wiki/Interim_Peace\n\nThe Interim Peace (Finnish: Välirauha, ..."},
    {"document_name": "288706-Moscow_Peace_Treaty.md", "chunk_index": "0", "score": "0.0164",
     "chunk_text": "# Moscow Peace Treaty\n\nSource: https://en.wikipedia.org/wiki/Moscow_Peace_Treaty\n\nThe Moscow Peace Treaty was signed by ..."},
    {"document_name": "373210-Northern_War_of_16551660.md", "chunk_index": "23", "score": "0.0164",
     "chunk_text": "Charles X Gustav fell ill in early 1660 and died on 23 February of that year. ..."}
  ],
  "retrieval_method": "hybrid",
  "reranking_enabled": false
}
```

With hybrid search the score only tells the order. Note the third chunk: it has no title, so nothing in it says which article it is from. That matters in [the results](#all-the-results).

An answer with sources:

```bash
curl -s "$ENDPOINT/ai/v1/knowledge-bases/$KB/retrieve-chunks-and-generate" \
  -H "X-API-Key: $AIR_API_KEY" -H "Content-Type: application/json" \
  -d '{"query": "Which peace treaty ended the Winter War?", "top_k": 5,
       "retrieval_method": "hybrid", "enable_citations": true}'
```

```json
{
  "answer": "The Moscow Peace Treaty ended the Winter War. It was signed by Finland and the Soviet Union on 12 March 1940, ... [1]. This is also confirmed in the account of the Winter War itself ... [2], and in the description of the Interim Peace ... [3].",
  "citations": [
    {"citation_id": 1, "document_name": "288706-Moscow_Peace_Treaty.md", "chunk_text": "# Moscow Peace Treaty ..."},
    {"citation_id": 2, "document_name": "33924-Winter_War.md", "chunk_text": "# Winter War ..."},
    {"citation_id": 3, "document_name": "4170780-Interim_Peace.md", "chunk_text": "# Interim Peace ..."}
  ],
  "llm_model": "bedrock/anthropic.claude-sonnet-5",
  "reranking_enabled": true,
  "timings": {"retrieval_ms": 262, "reranking_ms": 118, "generation_ms": 2944, "total_ms": 3627}
}
```

**With the scripts:** `python answers.py` asks 10 of the test questions this way, and writes the answers and their sources to `results/answers.md`.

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

## All the results

**The test.** 33 questions about Finnish history: 10 in English, 10 in Swedish and 13 in Finnish. They come from the [MariaDB Vector demo](https://github.com/MariaDB/mariadb-vector-wikipedia-rag), and each has one Wikipedia article that answers it. For each question we ask AI Retrieval for the 50 best chunks, see which articles they come from, and check whether the right article is among the first 5. The Swedish and Finnish questions test whether it finds English text from another language. Our knowledge base uses **Cohere Embed 3 Multilingual**, set through the API ([step 5](#5-switch-to-a-multilingual-embedding-model)), not the portal's English default.

**The comparison.** The same questions on our own MariaDB 12.2, with MariaDB Vector: the same English articles, one vector per article. The vectors are the ready-made bge-m3 vectors of dataset S.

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

- **Layout-aware parsing with Structure-aware chunking**, in a new knowledge base with the same embedding model (Cohere Embed 3 Multilingual) and the same vector store.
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

- **Documents must be in English.** Dataset S has 19,285 Finnish, 4,921 Swedish and 5,254 English articles; only the English ones could go in. Questions can be in other languages.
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

## Clean up

Delete the knowledge bases in the portal, and then the vector store database on the **Dashboard**. Deleting a knowledge base does not delete the chunks in its vector store.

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

## Licences

- **Code:** MIT (see `LICENSE`).
- **Wikipedia text:** [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Every article keeps its URL, so it can be credited.
- **Dataset S:** see [mariadb-wikipedia-datasets](https://github.com/MariaDB/mariadb-wikipedia-datasets).
