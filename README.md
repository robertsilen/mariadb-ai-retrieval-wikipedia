# MariaDB Cloud AI Retrieval with Wikipedia articles

**[MariaDB Cloud AI Retrieval](https://mariadb.com/resources/blog/mariadb-cloud-ai-retrieval-managed-rag-over-documents-and-databases/)** lets you upload documents and ask questions about them in plain language. You get back the passages that answer the question, or a written answer with sources. It is a managed service in MariaDB Cloud, in Public Preview (December 2026).

This is a test of it with 5,254 Wikipedia articles about the history of Finland. It explains how the service works, compares it with a search built by hand with the open source [MariaDB Vector](https://mariadb.com/docs/server/reference/sql-structure/vectors/vector-overview), and shows the steps, so you can repeat the test. The [dataset](https://github.com/MariaDB/mariadb-wikipedia-datasets) was originally prepared for Europe's largest hackathon, Junction 2026, that [MariaDB Foundation hosted a challenge at](https://github.com/MariaDB/hackathons).

## The short answer

- **In English it works well, and takes little effort.** It found the right article in the top 5 for 29 of 33 questions. A simple search with MariaDB Vector, which we ran locally and didn't try to optimize, found 26 or 27.
- **The answers show their sources.** 8 of 10 written answers were right. For the other two it said it couldn't find the answer, and didn't make one up.
- **It is best used in English.** MariaDB's [docs](https://mariadb.com/docs/mariadb-cloud/cloud-ai/ai-retrieval) currently say that documents must be in English, and we recommend asking in English too. With questions in Finnish or Swedish it found 15 of 23 at best, against 19 with MariaDB Vector.
- **The parser decides the price.** Loading all 5,254 articles cost about $8 with the Basic parser. With the default one, Layout-aware, 5,226 of them cost about $74. For our English questions, both did equally well with the default search.

**Worth trying if** your documents and questions are in English, and you don't want to build the parsing, chunking, search and answers yourself. **Build it yourself with MariaDB Vector if** you need other languages, want open source that runs anywhere, or already have clean text.

**Not tested:** PDF and Word files, the portal's default embedding model (English only), questions about database tables, and heavy use.

All the results, and notes for developers, are in [DETAILS.md](DETAILS.md).

## Compared with building it yourself

| | AI Retrieval | MariaDB Vector, built by hand |
|---|---|---|
| **What it is** | A managed, proprietary service in MariaDB Cloud | Open source, on any machine |
| **Getting started** | A few clicks | Docker, an embedding model and some scripts |
| **PDF, Word and other files** | Turns them into text for you | You do it yourself |
| **Search** | Semantic, full text or both, and a reranker | Vector, full text or both, in SQL |
| **Written answers with sources** | Included | You add an LLM yourself |
| **Languages** | Currently, documents must be in English | Depends on the embedding model |
| **Cost** | By use: $8–74 to load our articles | No usage fees; your own machine |

We asked both the same 33 questions in English. Each has one article that answers it. How often was it found?

| | Right article first | Right article in the top 5 |
|---|---|---|
| AI Retrieval, default search, Basic parser | **18** of 33 | **29** of 33 |
| AI Retrieval, default search, Layout-aware parser | 16 | **29** |
| MariaDB Vector, basic setup, not optimized | 15 | 26 |
| MariaDB Vector + full text, basic setup, not optimized | 13 | 27 |

*Basic setup* means one vector for each whole article, with no chunks and no reranker, on MariaDB 12.2 on a laptop.

It is a small test, so a difference of two or three questions says little. The two also use different embedding models: Cohere Embed 3 Multilingual in AI Retrieval, and the open bge-m3 with MariaDB Vector.

## How AI Retrieval works

RAG (retrieval-augmented generation) means: find the passages that answer a question, then let an LLM write the answer from them.

```
Your files --> parse into text --> cut into chunks --> embed --> vector store
                                                                 (a MariaDB Cloud
                                                                  database of yours)

A question --> search the vector store --> rerank --> the best chunks
                                                      or an answer with sources
```

- **Knowledge base:** what you create and ask. We test the kind that takes files. Another kind turns questions into SQL on tables you already have.
- **Parsing:** *Basic* reads only the text. *Layout-aware*, the default, also reads headings and tables, and costs 8 times as much per page.
- **Chunks:** pieces of up to 350 tokens. With Layout-aware, each chunk also says which document and section it comes from.
- **Embedding:** a model turns each chunk into a vector, a list of numbers that stands for its meaning.
- **Search:** *semantic* compares meanings, *full text* matches words, and *hybrid*, the default, does both. A *reranker* then sorts the best chunks again with a second model.
- **Answers:** an LLM (Claude Sonnet 5 by default) writes them from the best chunks, and cites the ones it used.

MariaDB's own documentation: [AI Retrieval](https://mariadb.com/docs/mariadb-cloud/cloud-ai/ai-retrieval) and the [API reference](https://apidocs.skysql.com).

## Try it in the portal, without code

You need a [MariaDB Cloud account](https://mariadb.com/products/cloud/) and a document in English: PDF, Word, PowerPoint, HTML, Markdown or plain text. The free tier covers it.

**1. Open AI Retrieval.** Log in to the [portal](https://app.skysql.com) and click **AI Retrieval** in the left menu. You don't need to make a database first.

![A new MariaDB Cloud account on the Provision Cloud Database page. The free tier banner (Serverless 0 / 10 MCU-h, AI Services 0 / 100 MCU) and AI Retrieval in the left menu are marked.](images/mariadb-cloud-new-account.png)

**2. Create a knowledge base.** Click **Create Document Knowledge Base**. Give it a name, choose **Auto-provision new service**, and leave the rest as it is. Click **Create Knowledge Base**, and wait a few minutes until it says **Ready**.

![The Create Knowledge Base form: Document Knowledge Base, name Wikipedia Test, AWS, Northern Virginia (us-east-1). Auto-provision new service is marked.](images/mariadb-cloud-create-knowledge-base.png)

<details>
<summary>What the settings mean, and more screenshots</summary>

| Setting | What it means |
|---|---|
| Cloud Provider & Region | Where it runs. We used AWS, Northern Virginia (us-east-1). London, Frankfurt and Singapore also work. |
| Vector Store Configuration | *Auto-provision new service* makes a MariaDB Cloud database for the chunks and vectors. If you already have one in the same region (MariaDB 11.8 or newer), you can pick *Use existing service*. |
| Embedding model | Cohere Embed 3 English, set for you. It can't be changed afterwards. |
| Generation model | Writes the answers. Claude Sonnet 5 is the default; Claude Opus 5, Claude Fable 5.1 and Gemini 3.8 Flash are also offered. |
| Reranker | Sorts the best chunks again. On by default. |

The AI Retrieval page before you have a knowledge base:

![The AI Retrieval page before any knowledge base exists: Create your first knowledge base, with Document Knowledge Base and Database Knowledge Base. Create Document Knowledge Base is marked.](images/mariadb-cloud-first-knowledge-base.png)

The new knowledge base, while it is being made:

![The new knowledge base Wikipedia Test while it is being provisioned: vector store my-service-hofd, LLM Claude Sonnet 5, reranker enabled, 0 documents. The embedding model, Cohere Embed 3 English, is marked.](images/mariadb-cloud-knowledge-base-provisioning.png)

The vector store is an ordinary MariaDB Cloud database, so it also shows up on the **Dashboard**:

![The MariaDB Cloud Dashboard with the vector store my-service-8ira: Healthy, MariaDB Serverless, us-east-1. Its name is marked.](images/mariadb-cloud-services.png)

</details>

**3. Upload a document.** Click **Upload Documents**, pick up to 5 files, and leave the parsing and chunking as they are. Wait until they are **Ingested**. At the published rate, 100 pages cost about 5 of your 100 free MCU.

**4. Ask.** Click **Test**. On the **Retrieve & Generate** tab, type a question and click **Test Query**.

Steps 3 and 4 follow MariaDB's [quickstart](https://mariadb.com/docs/mariadb-cloud/cloud-ai/ai-retrieval/quickstart); we uploaded our own files through the API.

## Example questions and answers

Real answers from our test, shortened. All 10 are in [results/answers.md](results/answers.md).

**"Which peace treaty ended the Winter War?"**

> The Moscow Peace Treaty ended the Winter War. It was signed by Finland and the Soviet Union on 12 March 1940, with ratifications exchanged on 21 March … [1].
>
> *Sources: Moscow Peace Treaty, Winter War, Interim Peace. 5.6 s.*

**"Vem var Finlands första president?"** (Swedish: who was Finland's first president?)

> Enligt tidslinjen för finsk historia blev Kaarlo Juho Ståhlberg Finlands första president, den 26 juli 1919 [7]. …
>
> *Sources: Timeline of Finnish history, List of candidates in Finnish presidential elections. 3.2 s.*

Right, and in the language of the question.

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

- **Reranker: leave it on for English.** With Basic, it put the right article first for 18 questions instead of 11. It added 3 to 5 seconds when it sorted 50 chunks, but only 0.1 seconds with 5 chunks in our one example.
- **Parser: Basic was enough for clean English text,** at about a ninth of the cost. MariaDB's docs recommend Layout-aware for PDF and Word files with headings and tables, which we didn't test.
- **Embedding model: choose it before you load anything.** The portal gives you an English one. The API offers others ([step 5](#5-switch-to-a-multilingual-embedding-model)).

## Other languages than English

Currently, documents must be in English. So we kept the articles in English, but asked 23 of the questions in Finnish and Swedish, with the embedding model Cohere Embed 3 Multilingual. Then we asked the same 23 in English. How often was the right article in the top 5?

| | Asked in Finnish or Swedish | The same questions in English |
|---|---|---|
| AI Retrieval, default search, Basic parser | 9 of 23 | **22** of 23 |
| AI Retrieval, default search, Layout-aware parser | 9 | 21 |
| AI Retrieval, semantic search, Layout-aware parser | 15 | 20 |
| MariaDB Vector, basic setup, not optimized | **19** | 20 |
| MariaDB Vector + full text, basic setup, not optimized | 16 | 19 |

- **Translating the question into English helps the most.**
- **If you can't translate,** use semantic search, Layout-aware parsing and no reranker.

## Cost

AI Retrieval counts in MCU (MariaDB Compute Units), at $0.125 each when we tested. During the preview, 100 MCU a month are free, and then it stops until next month. MariaDB raised our limit for the Layout-aware run.

| | Basic parser | Layout-aware parser (default) |
|---|---|---|
| Parsing 1,000 pages | 6 MCU | 48 MCU |
| Articles loaded | 5,254 | 5,226 |
| Loading them, all in all | 67 MCU, about $8 | 589 MCU, about $74 |

With Layout-aware we left out the 28 articles that would have cost the most, to stay within our limit. None of them answers a test question.

- **Asking is cheap.** Searching is free, reranking costs 6 MCU per 1,000 questions, and a written answer cost us about 0.2 MCU, or 2 cents.
- **Tables can surprise you with Layout-aware.** One article with a wide family tree counted as 610 pages instead of 17. Try a few files first.
- **The vector store is billed separately,** as a normal MariaDB Cloud database.

## Tutorial: repeat the test with 5,254 articles

You need Python 3.10 or newer and a MariaDB Cloud account. The free tier covers it with the Basic parser.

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

`get_data.py` downloads the English articles of dataset S ([release s-2026-10](https://github.com/MariaDB/mariadb-wikipedia-datasets/releases/tag/s-2026-10)), and their vectors for the comparison, into `data/`.

### 2. Turn the articles into Markdown files

```bash
python export_markdown.py                # all 5,254 articles
python export_markdown.py --pilot 300    # a small first batch
```

Each file starts with the title and the Wikipedia URL. It is named `<page_id>-<title>.md`, so every chunk can be traced back to its article.

### 3. Create a knowledge base in the portal

Do steps 1 and 2 of [Try it in the portal](#try-it-in-the-portal-without-code). If you made one there already, use that.

### 4. Make an API key

Click your name in the top right, then **API Keys** → **Create New** (or go to https://app.skysql.com/user-profile/api-keys). Copy the key: it is shown only once.

![The API Keys section of the MariaDB Cloud profile page, with the Create New button](images/mariadb-cloud-api-keys.png)

Put it in `.env` as `AIR_API_KEY=...`. The scripts find the knowledge base through the API. `python common.py` lists yours; if you have more than one, put the id of the one to use in `.env` as `AIR_KB_ID=...`.

### 5. Switch to a multilingual embedding model

The portal gave the knowledge base an English embedding model, and that can't be changed afterwards. So we make a second knowledge base through the API, with **Cohere Embed 3 Multilingual**. You can skip this if all your questions are in English, but your numbers may then differ from ours.

```bash
python create_kb.py --models     # the embedding models in your region
python create_kb.py --dry-run    # show the request, send nothing
python create_kb.py              # make the multilingual knowledge base
```

`create_kb.py` copies the other settings from the knowledge base you made in the portal, and uses the same vector store. It puts the new id in `.env`. You can then delete the English knowledge base in the portal.

### 6. Upload the articles

```bash
python upload.py data/markdown-pilot-300     # optional: the small first batch
python upload.py data/markdown               # everything; files already sent are skipped
python status.py --wait
```

This uses **Basic** parsing, the cheapest. All the articles were ready within 20 minutes, and cost 67 MCU. `status.py` shows how far it is and what it costs. The bill is about half an hour behind.

To try **Layout-aware** parsing, use a new knowledge base. All 5,254 articles would cost about 670 MCU, much more than the free tier covers:

```bash
python create_kb.py --name "Wikipedia S en (layout-aware)"
python upload.py data/markdown --parsing layout_aware --chunking structure_aware
```

This is our knowledge base after the first run, with the cost and the **Test** button:

![The Knowledge Bases page with the card for Wikipedia S en (multilingual): Ready, 5,254 documents, 20,903 chunks, 68.75 MCU this month, vector store my-service-8ira. The MCU figure and the Test button are marked.](images/mariadb-cloud-knowledge-bases.png)

### 7. Ask a question

In the portal, click **Test**. With the API, take `KB` and `ENDPOINT` from `python common.py`:

```bash
set -a; source .env; set +a      # puts AIR_API_KEY in the shell
export KB=...
export ENDPOINT=...

curl -s "$ENDPOINT/ai/v1/knowledge-bases/$KB/retrieve-chunks-and-generate" \
  -H "X-API-Key: $AIR_API_KEY" -H "Content-Type: application/json" \
  -d '{"query": "Which peace treaty ended the Winter War?", "top_k": 5,
       "retrieval_method": "hybrid", "enable_citations": true}'
```

The answer, shortened:

```json
{
  "answer": "The Moscow Peace Treaty ended the Winter War. It was signed by Finland and the Soviet Union on 12 March 1940, ... [1]. ...",
  "citations": [
    {"citation_id": 1, "document_name": "288706-Moscow_Peace_Treaty.md", "chunk_text": "# Moscow Peace Treaty ..."},
    {"citation_id": 2, "document_name": "33924-Winter_War.md", "chunk_text": "# Winter War ..."}
  ],
  "llm_model": "bedrock/anthropic.claude-sonnet-5",
  "timings": {"retrieval_ms": 262, "reranking_ms": 118, "generation_ms": 2944, "total_ms": 3627}
}
```

To get only the passages, use `/retrieve-chunks` instead. `python answers.py` asks 10 of the test questions this way.

### 8. Clean up

Delete the knowledge bases in the portal, and then the vector store database on the **Dashboard**. Deleting a knowledge base does not delete its chunks in the vector store.

<a name="second-run-layout-aware-parsing-and-questions-in-english-1718-december"></a>

## More details

[DETAILS.md](DETAILS.md) has the rest:

- [All the results](DETAILS.md#all-the-results), for the [first run](DETAILS.md#first-run-basic-parsing-5-december) with Basic parsing and the [second run](DETAILS.md#second-run-layout-aware-parsing-and-questions-in-english-1718-december) with Layout-aware parsing and questions in English
- [How to run the measurements yourself](DETAILS.md#run-the-measurements-yourself), also with MariaDB Vector
- [Cost in detail](DETAILS.md#cost-in-detail)
- [Notes for developers](DETAILS.md#notes-for-developers), also meant as feedback for the MariaDB team
- [Text-to-SQL](DETAILS.md#text-to-sql-not-tested-yet), prepared but not tested yet
- [What each file does](DETAILS.md#files)

## Licences

- **Code:** MIT (see `LICENSE`).
- **Wikipedia text:** [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Every article keeps its URL, so it can be credited.
- **Dataset S:** see [mariadb-wikipedia-datasets](https://github.com/MariaDB/mariadb-wikipedia-datasets).
