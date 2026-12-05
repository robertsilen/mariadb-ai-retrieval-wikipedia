# AI Retrieval vs. MariaDB Vector on the same 5,254 English articles

33 test questions (10 English, 10 Swedish, 13 Finnish). A hit is the article that answers the question among the first k articles.

| Run | hit@1 | hit@5 | hit@10 | MRR | hit@5 en | hit@5 sv | hit@5 fi |
|---|---|---|---|---|---|---|---|
| MariaDB Vector (bge-m3) | 42% | 76% | 88% | 0.57 | 60% | 90% | 77% |
| MariaDB FULLTEXT | 9% | 27% | 42% | 0.19 | 30% | 20% | 31% |
| MariaDB hybrid (RRF) | 30% | 73% | 88% | 0.50 | 80% | 90% | 54% |
