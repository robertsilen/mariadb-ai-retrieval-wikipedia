# Baseline: MariaDB 12.2.2 on the same 5,226 English articles

One bge-m3 vector per article (from dataset S), vector index M=16, ef_search 80; FULLTEXT on title and text; hybrid = reciprocal rank fusion of the two top-50 lists in SQL.

| Run | hit@1 | hit@5 | hit@10 | MRR | hit@5 en | hit@5 sv | hit@5 fi |
|---|---|---|---|---|---|---|---|
| MariaDB Vector (bge-m3) | 42% | 76% | 88% | 0.57 | 60% | 90% | 77% |
| MariaDB FULLTEXT | 12% | 30% | 45% | 0.21 | 40% | 20% | 31% |
| MariaDB hybrid (RRF) | 30% | 73% | 88% | 0.50 | 80% | 90% | 54% |

Embedding a question with bge-m3 in Ollama: median 114 ms. SQL: MariaDB Vector (bge-m3) median 11.0 ms, MariaDB FULLTEXT median 2.5 ms, MariaDB hybrid (RRF) median 14.6 ms.

## Not in the top 5 (vector)

- [en] The 1918 war between the Reds and the Whites in Finland → expected *Finnish Civil War*, rank >50; top: Battle of Vilppula, Battle of Tampere, Battle of Syrjäntaka
- [en] Defensive line on the Karelian Isthmus named after the commander-in-chief → expected *Mannerheim Line*, rank 16; top: Karelian Front, Karelian Group, U-asema
- [sv] Området nära Helsingfors som arrenderades ut till Sovjetunionen efter kriget → expected *Porkkala Naval Base*, rank 13; top: Moscow Armistice, Evacuation of Finnish Karelia, Hanko Naval Base
- [fi] Keisarin julistus vuonna 1899, joka rajoitti Suomen autonomiaa → expected *February Manifesto*, rank 8; top: Oathbreaker's flood, Red Declaration, Russification of Finland
- [fi] Suomen ja Saksan välinen sopimus kesällä 1944 → expected *Ryti–Ribbentrop Agreement*, rank 8; top: Soviet–Finnish Non-Aggression Pact, Paris Peace Treaties, 1947, Moscow Armistice
- [en] Who was the president of Finland from 1956 to 1982? → expected *Urho Kekkonen*, rank 17; top: 1956 Finnish presidential election, 1982 Finnish presidential election, List of candidates in Finnish presidential elections
- [en] Who led the Senate that declared Finland independent in 1917? → expected *Pehr Evind Svinhufvud*, rank 10; top: Senate of Finland, Independence of Finland, Eemil Nestor Setälä
- [fi] Kuka johti Suomen armeijaa talvisodassa ja jatkosodassa? → expected *Carl Gustaf Emil Mannerheim*, rank 9; top: Continuation War, 27th Jäger Battalion (Finland), Armas-Eino Martola
