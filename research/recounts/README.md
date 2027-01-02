# Three checks on published agent evaluations

[Airline](#airline) · [SWE-bench Verified](#swe-bench-verified) · [LongMemEval](#longmemeval) · [Code](audit.py) · [Results and task IDs](results.json)

These are exploratory recounts of public archives. The last two apply common exclusions to individual scores. The first compares actions behind identical rewards. The recount script calls no models or judges. These checks do not count as independent replications of BenchFlip.

From the repository root, with Python 3.10+ and no extra packages, choose a study or run all three.

```sh
python -B research/recounts/audit.py airline
python -B research/recounts/audit.py verified
python -B research/recounts/audit.py memory
```

The script downloads only the selected [pinned inputs](sources.json), checks their Git blob IDs and compares the recount with [results.json](results.json). For offline use, put the unmodified source files in one directory with their original filenames and run `python -B research/recounts/audit.py all --data /path/to/files`. Keep the files outside the repository. Run the [offline tests](../../tests/test_recounts.py) with `python -B -m unittest discover -s tests -p test_recounts.py`. They repeat the February comparison from the bundled table.

## Airline

On [τ²-bench task 13](https://github.com/sierra-research/tau2-bench/issues/540#issuecomment-8122415339), all 16 trials passed. Nine tried to update a flight and received availability errors. Seven attempted no write.

The [June 2025 Airline archive](https://github.com/sierra-research/tau2-bench/tree/9826b62bc1ef4d00e70339c0d84a083d7e35ec79/data/tau2/results/final) has four configurations, 50 tasks and four trials per combination. Of 5,829 tool calls, 1,008 attempted a write and 114 of those received error replies. Each cell below counts task–configuration groups where at least two trials differ. The 75 groups with mixed rewards are reported separately in the JSON.

| Comparison | Four passes (70) | Four failures (55) |
| --- | ---: | ---: |
| Ordered tool calls with arguments | 64 | 52 |
| Ordered write attempts | 7 | 45 |
| Ordered writes with non-error replies | 1 | 45 |
| Same calls ignoring order, retaining duplicates | 0 | 43 |

Empty lists matter. Requiring a non-error write in **every** trial leaves 29 all-pass and 40 all-fail groups. Their unordered writes differ in **0/29** and **30/40** groups respectively. This filter selects on observed behavior. The lone ordered difference among all-pass groups, Claude 3.7 Sonnet on task 44, is a reordering of the same updates.

The [six write tools](https://github.com/sierra-research/tau2-bench/blob/9826b62bc1ef4d00e70339c0d84a083d7e35ec79/src/tau2/domains/airline/tools.py) book, cancel, issue a certificate or update baggage, passengers or flights. Match replies by call ID within a trial. Compare names and arguments in request order, sorting object keys and preserving array order. The JSON lists [attempts, non-error replies] in trial order for the seven all-pass groups with differing attempts.

A reply alone cannot establish [what committed](https://github.com/sierra-research/tau2-bench/issues/608). Order can matter. The simulator can vary, the configurations share tasks, and the files record two runner revisions. These tasks predate the 1.0.0 fixes. For related work on repeated actions with controlled inputs see [Bellibatlu et al.](https://arxiv.org/abs/2609.13582).

## SWE-bench Verified

[SWE-bench #669](https://github.com/SWE-bench/SWE-bench/issues/669) flags nine tasks. Remove each of the 512 subsets, including the empty set, from all systems. Keep every other resolved flag fixed. There is no per-repository limit here. Each cohort uses one attempt per system on the same 500 tasks.

| mini-SWE-agent cohort | Systems | Lead in tasks | Strict pairs that changed order or tied |
| --- | ---: | ---: | ---: |
| 2.0.0 · 17 Feb 2026 | 11 | 5 in every subset | 0/53 |
| 1.7.0 · 7 Aug 2025 | 5 | 25 or 26 | 0/10 |

Only two February ties can break. Each pair differs on a single flagged task, so each tie breaks in 256 subsets.

| Pair, all on high | Deciding task | Before | Without all nine |
| --- | --- | ---: | ---: |
| MiniMax M2.5 vs Gemini 3 Flash | `django__django-14404` | 379–379 | 373–372 |
| GPT 5.2 vs GLM 5 | `django__django-13023` | 364–364 | 358–357 |

This checks exclusions. It cannot determine whether a system used the solution text. The [six-task example](../../README.md#six-tasks-out-of-500) allows a different set of removals.

Credit to the SWE-bench team and leaderboard contributors. The tables and derived counts use [their per-instance results](https://github.com/SWE-bench/swe-bench.github.io/blob/3e09d1e57cdad5ac3aa2ff55bd38786d2e08ce4e/data/leaderboards.json) under [CC BY-NC 4.0](https://github.com/SWE-bench/swe-bench.github.io/blob/3e09d1e57cdad5ac3aa2ff55bd38786d2e08ce4e/LICENSE). We selected the two cohorts and recomputed counts after each exclusion.

## LongMemEval

[SAWM's Basira comparison](https://github.com/xiaowu0162/LongMemEval/issues/61#issuecomment-8235133957) reports four gains and three losses when increasing the recall cap from 160 to 320. Matching [the four v3 files](https://github.com/SAWM-io/basira-longmemeval/tree/b6c391b24e86ee104126491ef465e1ac07b51b19/reponses) by question ID confirms the saved answer is unchanged between grading passes at each cap.

On each pass, six of 124,750 two-question exclusions reverse the lead. These are all pairs of the same four gains. Another 1,972 exclusions produce ties. These counts do not estimate a probability.

Two gains stand out. Both answers give 21 days for `9a707b81` and 12 days for `gpt4_7bc6cf22`, with matching dates within each pair. Both grading passes reject the 160 versions and accept the 320 versions. The wording differs within each pair.

| Scores in order 320 vs 160 | Pass 1 | Pass 2 |
| --- | ---: | ---: |
| All 500 questions | 492–491 | 493–492 |
| Exclude those two (498 left) | 490–491 | 491–492 |
| Separately exclude three disputed items (497 left) | 491–489 | 492–489 |

The duration pair was selected after reading the judgments. The other set comprises [#66](https://github.com/xiaowu0162/LongMemEval/issues/66), [#67](https://github.com/xiaowu0162/LongMemEval/issues/67) and [#70](https://github.com/xiaowu0162/LongMemEval/issues/70), the open December 2026 issues with “gold” in the title on 2 January 2027. Neither selection changes the published labels or establishes a grading error.

On 2 January 2027, [SAWM reproduced the six reversals](https://github.com/xiaowu0162/LongMemEval/issues/61#issuecomment-8306457275) using the original labels. SAWM also graded each of the four saved answers ten more times with the original prompt and `gpt-4o-2024-08-06` at temperature 0.

| [New judgments](https://github.com/SAWM-io/liquid-memory/blob/41bcd0a40a6b0fb929600398a81b9869bcbe7a95/evidence/2027-01-02/SAWM-BenchFlip-20270102.zip) | Accepted at 160 | Accepted at 320 |
| --- | ---: | ---: |
| `9a707b81` (21 days) | 0/10 | 10/10 |
| `gpt4_7bc6cf22` (12 days) | 10/10 | 10/10 |

Only the 21-day split persisted. The judge accepted the 12-day answer at 160 on all ten new passes after rejecting it on both original passes. The scores and exclusion counts above use the original judgments.
