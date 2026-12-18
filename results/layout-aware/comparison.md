# AI Retrieval vs. MariaDB Vector on the same English articles

Scored on the articles in results/layout-aware/articles.txt (5226 articles); other articles are dropped from the rankings. A hit is the article that answers the question among the first k articles.

## The 33 questions as asked (10 English, 10 Swedish, 13 Finnish)

| Run | hit@1 | hit@5 | hit@10 | MRR | hit@5 en | hit@5 sv | hit@5 fi |
|---|---|---|---|---|---|---|---|
| AI Retrieval, Basic: hybrid+rerank | 27% | 52% | 55% | 0.37 | 80% | 60% | 23% |
| AI Retrieval, Basic: hybrid | 24% | 58% | 67% | 0.37 | 80% | 70% | 31% |
| AI Retrieval, Basic: semantic | 15% | 55% | 67% | 0.32 | 70% | 50% | 46% |
| AI Retrieval, Basic: fulltext | 6% | 27% | 42% | 0.13 | 40% | 20% | 23% |
| AI Retrieval, Layout-aware: hybrid+rerank | 24% | 52% | 67% | 0.37 | 80% | 60% | 23% |
| AI Retrieval, Layout-aware: hybrid | 33% | 61% | 76% | 0.45 | 60% | 70% | 54% |
| AI Retrieval, Layout-aware: semantic | 33% | 70% | 85% | 0.52 | 80% | 70% | 62% |
| AI Retrieval, Layout-aware: fulltext | 3% | 24% | 36% | 0.13 | 50% | 0% | 23% |
| MariaDB Vector (bge-m3) | 42% | 76% | 88% | 0.57 | 60% | 90% | 77% |
| MariaDB FULLTEXT | 12% | 30% | 45% | 0.21 | 40% | 20% | 31% |
| MariaDB hybrid (RRF) | 30% | 73% | 88% | 0.50 | 80% | 90% | 54% |

## The same 33 questions, all in English

The en, sv and fi columns are the language each question was first asked in.

| Run | hit@1 | hit@5 | hit@10 | MRR | hit@5 en | hit@5 sv | hit@5 fi |
|---|---|---|---|---|---|---|---|
| AI Retrieval, Basic: hybrid+rerank | 55% | 88% | 91% | 0.67 | 70% | 100% | 92% |
| AI Retrieval, Basic: hybrid | 33% | 85% | 91% | 0.53 | 80% | 100% | 77% |
| AI Retrieval, Basic: semantic | 30% | 73% | 85% | 0.50 | 70% | 70% | 77% |
| AI Retrieval, Basic: fulltext | 18% | 36% | 73% | 0.29 | 40% | 40% | 31% |
| AI Retrieval, Layout-aware: hybrid+rerank | 48% | 88% | 100% | 0.66 | 80% | 100% | 85% |
| AI Retrieval, Layout-aware: hybrid | 33% | 76% | 97% | 0.53 | 60% | 90% | 77% |
| AI Retrieval, Layout-aware: semantic | 42% | 85% | 91% | 0.61 | 80% | 90% | 85% |
| AI Retrieval, Layout-aware: fulltext | 12% | 55% | 85% | 0.33 | 50% | 70% | 46% |
| MariaDB Vector (bge-m3) | 45% | 79% | 88% | 0.60 | 60% | 90% | 85% |
| MariaDB FULLTEXT | 15% | 36% | 58% | 0.28 | 40% | 50% | 23% |
| MariaDB hybrid (RRF) | 39% | 82% | 94% | 0.56 | 80% | 90% | 77% |
