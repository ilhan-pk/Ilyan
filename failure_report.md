# Ilyan failure history and regression report

Probes are scored before training, every 500 steps and after training; the best
non-forgetting checkpoint is restored. Every failure seen in history is carried
into the next run as targeted corrective rehearsal from `probe_fixes.jsonl`.

## Recurring and recent failures

| probe | failures | last seen | category | likely cause | correction |
|---|---|---|---|---|---|
| Who is Jacinto Diakos? | 7 | 2026-12-24T15:46:33Z | identity | Identity answer or negation drifted away from the Ilhan/Ilyan anchor. | Keep identity lessons in the replay pool and failure rehearsal. |
| What is 9 added to itself 4 times? | 5 | 2026-12-24T15:46:33Z | math | Arithmetic method or table drifted under competing answer formats. | Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl. |
| What is the state animal of Kerala? | 5 | 2026-12-24T15:46:33Z | kerala | A low-frequency Kerala fact was diluted by broad web, chat and Malayalam batches. | Rehearse the short factual answer and paraphrased variants every batch. |
| What is the state bird of Kerala? | 5 | 2026-12-24T15:46:33Z | kerala | A low-frequency Kerala fact was diluted by broad web, chat and Malayalam batches. | Rehearse the short factual answer and paraphrased variants every batch. |
| Which city is the cultural capital of Kerala? | 5 | 2026-12-24T15:46:33Z | kerala | A low-frequency Kerala fact was diluted by broad web, chat and Malayalam batches. | Rehearse the short factual answer and paraphrased variants every batch. |
| Is 17 times 6 equal to 94? | 4 | 2026-12-24T11:10:03Z | math | Arithmetic method or table drifted under competing answer formats. | Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl. |
| What is Ilhan's full name? | 4 | 2026-12-24T15:46:33Z | identity | Identity answer or negation drifted away from the Ilhan/Ilyan anchor. | Keep identity lessons in the replay pool and failure rehearsal. |
| What is the capital of Kerala? | 4 | 2026-12-24T15:46:33Z | kerala | A low-frequency Kerala fact was diluted by broad web, chat and Malayalam batches. | Rehearse the short factual answer and paraphrased variants every batch. |
| Who is the owner of JDC Community Clinic? | 4 | 2026-12-24T15:46:33Z | identity | Identity answer or negation drifted away from the Ilhan/Ilyan anchor. | Keep identity lessons in the replay pool and failure rehearsal. |
| What is a language model? | 3 | 2026-12-23T15:08:31Z | general | General knowledge answer drifted under new-material updates. | Rehearse the concise correct answer next run. |
| What is the highest peak in Kerala? | 3 | 2026-12-24T15:46:33Z | kerala | A low-frequency Kerala fact was diluted by broad web, chat and Malayalam batches. | Rehearse the short factual answer and paraphrased variants every batch. |
| Why is my canvas blank? | 3 | 2026-12-24T15:46:33Z | web | Canvas or web-debugging checklist was not recalled clearly enough. | Rehearse the debugging checklist and a minimal working canvas example. |
| How many districts are in Kerala? | 2 | 2026-12-24T15:46:33Z | kerala | A low-frequency Kerala fact was diluted by broad web, chat and Malayalam batches. | Rehearse the short factual answer and paraphrased variants every batch. |
| What is 1/2 as a decimal? | 2 | 2026-12-22T15:02:10Z | math | Arithmetic method or table drifted under competing answer formats. | Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl. |
| What is 15% of 200? | 2 | 2026-12-23T20:05:11Z | math | Arithmetic method or table drifted under competing answer formats. | Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl. |
| What is 17 multiplied by 6? | 2 | 2026-12-23T20:05:11Z | math | Arithmetic method or table drifted under competing answer formats. | Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl. |
| What is 5 + 7? | 2 | 2026-12-23T20:05:11Z | math | Arithmetic method or table drifted under competing answer formats. | Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl. |
| What is 9 times 6? | 2 | 2026-12-23T15:08:31Z | math | Arithmetic method or table drifted under competing answer formats. | Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl. |
| What is the area of a rectangle with length 8 and width 5? | 2 | 2026-12-24T15:46:33Z | math | Arithmetic method or table drifted under competing answer formats. | Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl. |
| What is the longest river in Kerala? | 2 | 2026-12-24T15:46:33Z | kerala | A low-frequency Kerala fact was diluted by broad web, chat and Malayalam batches. | Rehearse the short factual answer and paraphrased variants every batch. |
| Where is Ilhan from? | 2 | 2026-12-24T15:46:33Z | identity | Identity answer or negation drifted away from the Ilhan/Ilyan anchor. | Keep identity lessons in the replay pool and failure rehearsal. |
| Who is Ilhan? | 2 | 2026-12-24T15:46:33Z | identity | Identity answer or negation drifted away from the Ilhan/Ilyan anchor. | Keep identity lessons in the replay pool and failure rehearsal. |
| Who trained you? | 2 | 2026-12-24T15:46:33Z | identity | Identity answer or negation drifted away from the Ilhan/Ilyan anchor. | Keep identity lessons in the replay pool and failure rehearsal. |
| How do I catch an error in Python? | 1 | 2026-12-22T06:46:14Z | python | A practical Python answer lost its canonical concise code pattern. | Rehearse the exact working example with imports/open()/try-except intact. |
| How many hours are in a day? | 1 | 2026-12-23T15:08:31Z | general | General knowledge answer drifted under new-material updates. | Rehearse the concise correct answer next run. |
| Multiply 17 by 6. | 1 | 2026-12-23T08:10:24Z | math | Arithmetic method or table drifted under competing answer formats. | Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl. |
| Show me how to read a text file in Python. | 1 | 2026-12-21T17:18:18Z | python | A practical Python answer lost its canonical concise code pattern. | Rehearse the exact working example with imports/open()/try-except intact. |
| What is 20 - 13? | 1 | 2026-12-23T20:05:11Z | math | Arithmetic method or table drifted under competing answer formats. | Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl. |
| What is 27 x 4? | 1 | 2026-12-21T17:18:18Z | math | Arithmetic method or table drifted under competing answer formats. | Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl. |
| What is 38 x 6? | 1 | 2026-12-23T20:05:11Z | math | Arithmetic method or table drifted under competing answer formats. | Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl. |
| What is 7 + 8? | 1 | 2026-12-23T20:05:11Z | math | Arithmetic method or table drifted under competing answer formats. | Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl. |
| What is 7 x 8? | 1 | 2026-12-22T10:21:04Z | math | Arithmetic method or table drifted under competing answer formats. | Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl. |
| What is 8 x 7? | 1 | 2026-12-23T08:10:24Z | math | Arithmetic method or table drifted under competing answer formats. | Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl. |
| What is four groups of six? | 1 | 2026-12-21T17:18:18Z | math | Arithmetic method or table drifted under competing answer formats. | Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl. |
| What is the LCM of 4 and 6? | 1 | 2026-12-23T08:10:24Z | math | Arithmetic method or table drifted under competing answer formats. | Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl. |

## Failure categories

- **math** — 30 failure(s): Arithmetic method or table drifted under competing answer formats. Fix: Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl.
- **kerala** — 26 failure(s): A low-frequency Kerala fact was diluted by broad web, chat and Malayalam batches. Fix: Rehearse the short factual answer and paraphrased variants every batch.
- **identity** — 21 failure(s): Identity answer or negation drifted away from the Ilhan/Ilyan anchor. Fix: Keep identity lessons in the replay pool and failure rehearsal.
- **general** — 4 failure(s): General knowledge answer drifted under new-material updates. Fix: Rehearse the concise correct answer next run.
- **web** — 3 failure(s): Canvas or web-debugging checklist was not recalled clearly enough. Fix: Rehearse the debugging checklist and a minimal working canvas example.
- **python** — 2 failure(s): A practical Python answer lost its canonical concise code pattern. Fix: Rehearse the exact working example with imports/open()/try-except intact.

## Run history

| run | commit | steps | before | checks | after (raw) | best checkpoint | final | failures |
|---|---|---|---|---|---|---|---|---|
| 50733455328 | ? | 1600/1600 | None | — | 77 | step 1550 — 77 | 77 | none |
| 50811434158 | ae91720 | 1600/1600 | 77 | 500:76 (What is 27 x 4?), 1000:76 (What is 9 added to itself 4 times?), 1500:74 (What is the state bird of Kerala?; Which city is the cultural capital of Kerala?; Show me how to read a text file in Python.) | 75 | step 0 — 77 | 77 | Show me how to read a text file in Python.; What is 27 x 4?; What is 9 added to itself 4 times?; What is four groups of six?; What is the state bird of Kerala?; Which city is the cultural capital of Kerala? |
| 50872143550 | 2d98728 | 1551/1600 | 77 | 500:75 (Who is Jacinto Diakos?; Is 17 times 6 equal to 94?), 1000:77, 1500:77 | 77 | step 1500 — 77 | 77 | Is 17 times 6 equal to 94?; Who is Jacinto Diakos? |
| 50960272057 | 3dbc5fb | 1600/1600 | 77 | 500:76 (Is 17 times 6 equal to 94?), 1000:77, 1500:75 (Why is my canvas blank?; How do I catch an error in Python?) | 77 | step 1000 — 77 | 77 | How do I catch an error in Python?; Is 17 times 6 equal to 94?; Why is my canvas blank? |
| 51003547357 | ae88ee4 | 1600/1600 | 77 | 500:76 (What is the highest peak in Kerala?), 1000:77, 1500:76 (What is 7 x 8?) | 77 | step 1000 — 77 | 77 | What is 7 x 8?; What is the highest peak in Kerala? |
| 51041627609 | 4425f88 | 1600/1600 | 77 | 500:76 (What is 1/2 as a decimal?), 1000:76 (What is 1/2 as a decimal?), 1500:76 (What is a language model?) | 75 | step 0 — 77 | 77 | What is 1/2 as a decimal?; What is 15% of 200?; What is a language model? |
| 51237732756 | fc268db | 1600/1600 | 77 | 500:76 (What is 8 x 7?), 1000:75 (What is the LCM of 4 and 6?; What is the state animal of Kerala?), 1500:75 (Multiply 17 by 6.; What is 17 multiplied by 6?) | 77 | step 0 — 77 | 77 | Multiply 17 by 6.; What is 17 multiplied by 6?; What is 8 x 7?; What is the LCM of 4 and 6?; What is the state animal of Kerala? |
| 51302786163 | d22e1ac | 1600/1600 | 77 | 500:76 (What is a language model?), 1000:75 (How many hours are in a day?; What is 5 + 7?), 1500:76 (What is 9 times 6?) | 76 | step 0 — 77 | 77 | How many hours are in a day?; What is 5 + 7?; What is 9 times 6?; What is a language model? |
| 51383386819 | 5cd4e8a | 1600/1600 | 77 | 500:77, 1000:70 (What is 7 + 8?; What is 15% of 200?; What is 5 + 7?; What is 20 - 13?; What is 17 multiplied by 6?; What is 38 x 6?; What is 9 added to itself 4 times?), 1500:77 | 77 | step 1500 — 77 | 77 | What is 15% of 200?; What is 17 multiplied by 6?; What is 20 - 13?; What is 38 x 6?; What is 5 + 7?; What is 7 + 8?; What is 9 added to itself 4 times? |
| 51531403766 | 81dee8c | 363/800 | 64 | — | 72 | step 0 — 64 | 72 | Is 17 times 6 equal to 94?; What is 9 added to itself 4 times?; What is Ilhan's full name?; What is the area of a rectangle with length 8 and width 5?; What is the capital of Kerala?; What is the highest peak in Kerala?; What is the longest river in Kerala?; What is the state animal of Kerala?; What is the state bird of Kerala?; Where is Ilhan from?; Which city is the cultural capital of Kerala?; Who is Ilhan?; Who is Jacinto Diakos?; Who is the owner of JDC Community Clinic?; Why is my canvas blank? |
| 51575414974 | 63b8a76 | 215/800 | 64 | — | 70 | step 0 — 64 | 70 | How many districts are in Kerala?; What is 9 added to itself 4 times?; What is Ilhan's full name?; What is the area of a rectangle with length 8 and width 5?; What is the capital of Kerala?; What is the highest peak in Kerala?; What is the longest river in Kerala?; What is the state animal of Kerala?; What is the state bird of Kerala?; Where is Ilhan from?; Which city is the cultural capital of Kerala?; Who is Ilhan?; Who is Jacinto Diakos?; Who is the owner of JDC Community Clinic?; Who trained you?; Why is my canvas blank? |

## Regression rules

- Any probe that fails in a run is added to the next run's failure-rehearsal pool.
- `tools/regression_tests.py` verifies probe coverage, fix coverage, web-app validity and the EWC/replay gate.
- The best in-run probe checkpoint is selected; no adapter state is carried between runs (fresh Qwen3-1.7B training).
