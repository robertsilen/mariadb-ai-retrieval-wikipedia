# AI Retrieval: 33 test questions

Knowledge base: 5254 documents, 20903 chunks, embedding bedrock/cohere.embed-multilingual-v3. Top 50 chunks per question, turned into articles. Scored only on the 5,226 articles in results/layout-aware/articles.txt.

| Run | hit@1 | hit@5 | hit@10 | MRR | hit@5 en | hit@5 sv | hit@5 fi |
|---|---|---|---|---|---|---|---|
| hybrid+rerank | 27% | 52% | 55% | 0.37 | 80% | 60% | 23% |
| hybrid | 24% | 58% | 67% | 0.37 | 80% | 70% | 31% |
| semantic | 15% | 55% | 67% | 0.32 | 70% | 50% | 46% |
| fulltext | 6% | 27% | 42% | 0.13 | 40% | 20% | 23% |

| Run | median response time |
|---|---|
| hybrid+rerank | 7694 ms |
| hybrid | 3141 ms |
| semantic | 3062 ms |
| fulltext | 417 ms |

## Not in the top 5 (hybrid+rerank)

- [en] The 1918 war between the Reds and the Whites in Finland → expected *Finnish Civil War*, rank 11; top: Battle of Varkaus, Battle of Rautu, Battle of Vilppula
- [sv] Kriget mellan Finland och Sovjetunionen 1941–1944 → expected *Continuation War*, rank >50; top: Battle of Rovaniemi, Eirik Hornborg, Swedish Volunteer Company
- [sv] Det finska kavalleriet under trettioåriga kriget → expected *Hakkapeliitta*, rank >50; top: Battle of Ruona–Salmi, Russo-Swedish War (1495–1497), Finnish War
- [sv] Området nära Helsingfors som arrenderades ut till Sovjetunionen efter kriget → expected *Porkkala Naval Base*, rank >50; top: Forest Sami, Eirik Hornborg, Arthur Hjelt
- [fi] Suomen talouskriisi 1990-luvun alussa → expected *Early 1990s depression in Finland*, rank 34; top: Winter War, History of money in Finland, Ancient kings of Finland
- [fi] Karjalasta evakuoidut ihmiset sotien jälkeen → expected *Evacuation of Finnish Karelia*, rank 21; top: Karelian language, Finnish volunteers in the Waffen-SS, Winter War
- [fi] Venäläistämisen ajat 1800-luvun lopulla ja 1900-luvun alussa → expected *Russification of Finland*, rank 41; top: Carl Axel Gottlund, Johan Richard Danielson-Kalmari, Julius Ailio
- [fi] Saksassa koulutetut suomalaiset vapaaehtoiset ensimmäisen maailmansodan aikana → expected *Jäger Movement*, rank >50; top: Finnish volunteers in the Waffen-SS, Greater Finland, Winter War
- [fi] Keisarin julistus vuonna 1899, joka rajoitti Suomen autonomiaa → expected *February Manifesto*, rank 21; top: Johan Richard Danielson-Kalmari, Suomen Joutsen, Ancient kings of Finland
- [fi] Ruotsin ja Novgorodin välinen rauha vuonna 1323 → expected *Treaty of Nöteborg*, rank 6; top: Patrikas, Finland under Swedish rule, History of Finland
- [fi] Upseerien salaliitto Kustaa III:n Venäjän-sodan aikana → expected *Anjala League*, rank >50; top: Finnish Guards' Rifle Battalion, Kustaa Ahmala, Kustaa Jussila
- [fi] Toisen maailmansodan jälkeinen rauhansopimus, jossa Suomi menetti alueita → expected *Paris Peace Treaties, 1947*, rank 42; top: Greater Finland, Ryti–Ribbentrop Agreement, Teo Snellman
- [en] Who led the Senate that declared Finland independent in 1917? → expected *Pehr Evind Svinhufvud*, rank 29; top: Political history of Finland, Anders Wirenius, Background of the Winter War
- [sv] Vem var Finlands första president? → expected *Kaarlo Juho Ståhlberg*, rank 25; top: President of Finland, Political history of Finland, Lauri Kristian Relander
- [fi] Kuka johti Suomen armeijaa talvisodassa ja jatkosodassa? → expected *Carl Gustaf Emil Mannerheim*, rank >50; top: Ryti–Ribbentrop Agreement, Winter War, Gunnar Lindqvist
- [fi] Sodan jälkeinen presidentti, joka loi uuden linjan suhteessa Neuvostoliittoon → expected *Juho Kusti Paasikivi*, rank 32; top: Ryti–Ribbentrop Agreement, Winter War, Uuno Turhapuro – Suomen tasavallan herra presidentti
