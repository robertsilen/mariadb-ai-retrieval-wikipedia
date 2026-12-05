# AI Retrieval: 33 test questions

Knowledge base: 0 documents, 0 chunks, embedding bedrock/cohere.embed-multilingual-v3. Top 50 chunks per question, turned into articles.

| Run | hit@1 | hit@5 | hit@10 | MRR | hit@5 en | hit@5 sv | hit@5 fi |
|---|---|---|---|---|---|---|---|
| hybrid+rerank | 45% | 73% | 88% | 0.58 | 90% | 80% | 54% |
| hybrid | 52% | 82% | 94% | 0.65 | 90% | 80% | 77% |
| semantic | 45% | 85% | 100% | 0.63 | 90% | 80% | 85% |
| fulltext | 27% | 61% | 70% | 0.41 | 90% | 50% | 46% |

| Run | median response time |
|---|---|
| hybrid+rerank | 2898 ms |
| hybrid | 366 ms |
| semantic | 331 ms |
| fulltext | 325 ms |

## Not in the top 5 (hybrid+rerank)

- [en] The Russian occupation of Finland during the Great Northern War → expected *Great Wrath*, rank 6; top: Continuation War, Suomenlinna, Finland under Swedish rule
- [sv] Det finska kavalleriet under trettioåriga kriget → expected *Hakkapeliitta*, rank 7; top: Finnish War, Suomen Joutsen, Arvid Mörne
- [sv] Området nära Helsingfors som arrenderades ut till Sovjetunionen efter kriget → expected *Porkkala Naval Base*, rank 23; top: Torsten Thure Renvall, Jörn Donner, Petter Forsström
- [fi] Karjalasta evakuoidut ihmiset sotien jälkeen → expected *Evacuation of Finnish Karelia*, rank 12; top: Winter War, Karjalan kunnailla, Petter Forsström
- [fi] Venäläistämisen ajat 1800-luvun lopulla ja 1900-luvun alussa → expected *Russification of Finland*, rank 9; top: Winter War, Great Wrath, Finland under Swedish rule
- [fi] Saksassa koulutetut suomalaiset vapaaehtoiset ensimmäisen maailmansodan aikana → expected *Jäger Movement*, rank 20; top: Ryti–Ribbentrop Agreement, Winter War, Suomen Joutsen
- [fi] Toisen maailmansodan jälkeinen rauhansopimus, jossa Suomi menetti alueita → expected *Paris Peace Treaties, 1947*, rank 17; top: Ryti–Ribbentrop Agreement, Shelling of Mainila, Winter War
- [fi] Kuka johti Suomen armeijaa talvisodassa ja jatkosodassa? → expected *Carl Gustaf Emil Mannerheim*, rank 9; top: Winter War, Ryti–Ribbentrop Agreement, Shelling of Mainila
- [fi] Sodan jälkeinen presidentti, joka loi uuden linjan suhteessa Neuvostoliittoon → expected *Juho Kusti Paasikivi*, rank 8; top: Ryti–Ribbentrop Agreement, Winter War, Shelling of Mainila
