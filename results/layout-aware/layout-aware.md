# AI Retrieval: 33 test questions

Knowledge base: 5226 documents, 28616 chunks, embedding bedrock/cohere.embed-multilingual-v3. Top 50 chunks per question, turned into articles.

| Run | hit@1 | hit@5 | hit@10 | MRR | hit@5 en | hit@5 sv | hit@5 fi |
|---|---|---|---|---|---|---|---|
| hybrid+rerank | 24% | 52% | 67% | 0.37 | 80% | 60% | 23% |
| hybrid | 33% | 61% | 76% | 0.45 | 60% | 70% | 54% |
| semantic | 33% | 70% | 85% | 0.52 | 80% | 70% | 62% |
| fulltext | 3% | 24% | 36% | 0.13 | 50% | 0% | 23% |

| Run | median response time |
|---|---|
| hybrid+rerank | 5367 ms |
| hybrid | 593 ms |
| semantic | 470 ms |
| fulltext | 414 ms |

## Not in the top 5 (hybrid+rerank)

- [en] The 1918 war between the Reds and the Whites in Finland → expected *Finnish Civil War*, rank 7; top: Battle of Varkaus, Battle of Vilppula, Battle of Viipuri
- [en] Finland as an autonomous part of the Russian Empire → expected *Grand Duchy of Finland*, rank 8; top: Military of the Grand Duchy of Finland, List of ambassadors of Russia to Finland, Winter War
- [sv] Kriget mellan Finland och Sovjetunionen 1941–1944 → expected *Continuation War*, rank 9; top: Greater Finland, Finland in World War II, Battle of Rovaniemi
- [sv] Kriget då Sverige förlorade Finland till Ryssland 1808–1809 → expected *Finnish War*, rank 7; top: Eirik Hornborg, Battle of Ruona–Salmi, Battle of Koljonvirta
- [sv] Det finska kavalleriet under trettioåriga kriget → expected *Hakkapeliitta*, rank 20; top: Werner Söderhjelm, Battle of Ruona–Salmi, Eirik Hornborg
- [sv] Området nära Helsingfors som arrenderades ut till Sovjetunionen efter kriget → expected *Porkkala Naval Base*, rank >50; top: Theodor Homén, Karl Wiik, Edith Södergran
- [fi] Suomen talouskriisi 1990-luvun alussa → expected *Early 1990s depression in Finland*, rank 14; top: Suomen Joutsen, Political history of Finland, History of money in Finland
- [fi] Karjalasta evakuoidut ihmiset sotien jälkeen → expected *Evacuation of Finnish Karelia*, rank 14; top: Yrjö Vesa, Jussi Niinistö, Karelian language
- [fi] Venäläistämisen ajat 1800-luvun lopulla ja 1900-luvun alussa → expected *Russification of Finland*, rank 24; top: Julius Ailio, Ernst Gustaf Palmén, Carl Axel Gottlund
- [fi] Saksassa koulutetut suomalaiset vapaaehtoiset ensimmäisen maailmansodan aikana → expected *Jäger Movement*, rank >50; top: Finnish volunteers in the Waffen-SS, Kven language, Suomenniemi
- [fi] Keisarin julistus vuonna 1899, joka rajoitti Suomen autonomiaa → expected *February Manifesto*, rank 14; top: Suomen Joutsen, Jaakko Forsman, Red Declaration
- [fi] Ruotsin ja Novgorodin välinen rauha vuonna 1323 → expected *Treaty of Nöteborg*, rank 6; top: Shlisselburg, Magnus Eriksson, Patrikas
- [fi] Upseerien salaliitto Kustaa III:n Venäjän-sodan aikana → expected *Anjala League*, rank >50; top: Kustaa Ahmala, Kustaa Jussila, Kustaa Rovio
- [fi] Toisen maailmansodan jälkeinen rauhansopimus, jossa Suomi menetti alueita → expected *Paris Peace Treaties, 1947*, rank 29; top: Greater Finland, Ryti–Ribbentrop Agreement, Dance Suomi
- [fi] Kuka johti Suomen armeijaa talvisodassa ja jatkosodassa? → expected *Carl Gustaf Emil Mannerheim*, rank 24; top: Ryti–Ribbentrop Agreement, Winter War, TK company
- [fi] Sodan jälkeinen presidentti, joka loi uuden linjan suhteessa Neuvostoliittoon → expected *Juho Kusti Paasikivi*, rank 24; top: Anthem of the Karelo-Finnish Soviet Socialist Republic, Uuno Turhapuro – Suomen tasavallan herra presidentti, Ryti–Ribbentrop Agreement
