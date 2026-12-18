# AI Retrieval: 33 test questions

Knowledge base: 5254 documents, 20903 chunks, embedding bedrock/cohere.embed-multilingual-v3. Top 50 chunks per question, turned into articles. Scored only on the 5,226 articles in results/layout-aware/articles.txt.

| Run | hit@1 | hit@5 | hit@10 | MRR | hit@5 en | hit@5 sv | hit@5 fi |
|---|---|---|---|---|---|---|---|
| hybrid+rerank | 55% | 88% | 91% | 0.67 | 70% | 100% | 92% |
| hybrid | 33% | 85% | 91% | 0.53 | 80% | 100% | 77% |
| semantic | 30% | 73% | 85% | 0.50 | 70% | 70% | 77% |
| fulltext | 18% | 36% | 73% | 0.29 | 40% | 40% | 31% |

| Run | median response time |
|---|---|
| hybrid+rerank | 6716 ms |
| hybrid | 3234 ms |
| semantic | 3080 ms |
| fulltext | 563 ms |

## Not in the top 5 (hybrid+rerank)

- [en] The 1918 war between the Reds and the Whites in Finland → expected *Finnish Civil War*, rank 11; top: Battle of Varkaus, Battle of Rautu, Battle of Vilppula
- [en] The Russian occupation of Finland during the Great Northern War → expected *Great Wrath*, rank 6; top: History of Turku, Governor-General of Finland, Finland under Swedish rule
- [en] Who led the Senate that declared Finland independent in 1917? → expected *Pehr Evind Svinhufvud*, rank 29; top: Political history of Finland, Anders Wirenius, Background of the Winter War
- [fi] The post-war president who created a new line in relations with the Soviet Union → expected *Juho Kusti Paasikivi*, rank 17; top: Finno-Soviet Treaty of 1948, History of Finland, Conference on Security and Co-operation in Europe
