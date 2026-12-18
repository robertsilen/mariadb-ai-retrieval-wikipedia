# AI Retrieval: 33 test questions

Knowledge base: 5226 documents, 28616 chunks, embedding bedrock/cohere.embed-multilingual-v3. Top 50 chunks per question, turned into articles.

| Run | hit@1 | hit@5 | hit@10 | MRR | hit@5 en | hit@5 sv | hit@5 fi |
|---|---|---|---|---|---|---|---|
| hybrid+rerank | 48% | 88% | 100% | 0.66 | 80% | 100% | 85% |
| hybrid | 33% | 76% | 97% | 0.53 | 60% | 90% | 77% |
| semantic | 42% | 85% | 91% | 0.61 | 80% | 90% | 85% |
| fulltext | 12% | 55% | 85% | 0.33 | 50% | 70% | 46% |

| Run | median response time |
|---|---|
| hybrid+rerank | 4947 ms |
| hybrid | 836 ms |
| semantic | 714 ms |
| fulltext | 556 ms |

## Not in the top 5 (hybrid+rerank)

- [en] The 1918 war between the Reds and the Whites in Finland → expected *Finnish Civil War*, rank 7; top: Battle of Varkaus, Battle of Vilppula, Battle of Viipuri
- [en] Finland as an autonomous part of the Russian Empire → expected *Grand Duchy of Finland*, rank 8; top: Military of the Grand Duchy of Finland, List of ambassadors of Russia to Finland, Winter War
- [fi] The Finnish volunteers trained in Germany during the First World War → expected *Jäger Movement*, rank 8; top: Background of the Winter War, Finnish Civil War, Finnish volunteers in the Waffen-SS
- [fi] Who led the Finnish army in the Winter War and the Continuation War? → expected *Carl Gustaf Emil Mannerheim*, rank 6; top: Raising the Flag on the Three-Country Cairn, Aaro Pajari, Winter War
