# When do totals settle a ranking?

**In 606 one-point comparisons between agent runs, the group counts settled 537. The remaining 69 took 80 yes/no answers.** The corresponding number left open on six larger ProEval datasets was zero out of nine. These two archives have different tasks, systems and score distributions. Their contrast does not isolate a cause.

A reviewer asks whether the initial leader can be passed if everyone loses the same two items, at most one from any group. A tie is insufficient. We check the counts first, then ask whether the leader passed an item the challenger missed in a specified group. We check each verdict against the underlying grades. No models are called.

[Main design fixed before the new comparisons](https://github.com/alebgl77/benchflip/commit/bbee137684654cc564fb7ffd51efe391061275ef) · [Agent extension fixed separately](https://github.com/alebgl77/benchflip/commit/9ec0f1b04885508b7dca0e02e916198f9c1aa865) · [Main results](cohorts.json) · [Agent results](agents.json)

## Ten cohorts

A gap of two or more already rules out a strict overtake at this budget. That explains **every first-place result in this table**. The information question is interesting only for smaller gaps. A dash in the minimum column means no admissible number of omissions can overturn first place under the group cap.

| Cohort | Items | Systems | Lead | Minimum to pass first | Untied pairs | One-point pairs | Open after counts |
|---|---:|---:|---:|---:|---:|---:|---:|
| GSM8K | 1,319 | 16 | 2 | 3 | 120 | 3 | 0 |
| SVAMP | 700 | 16 | 3 | 4 | 117 | 5 | 0 |
| MMLU | 1,534 | 16 | 17 | – | 120 | 0 | 0 |
| StrategyQA | 1,603 | 16 | 15 | – | 120 | 1 | 0 |
| GQA | 2,000 | 14 | 47 | – | 90 | 0 | 0 |
| Jigsaw | 1,500 | 16 | 26 | – | 120 | 0 | 0 |
| SWE-bench Verified | 500 | 11 | 5 | 6 | 53 | 2 | 0 |
| SWE-bench Multilingual | 300 | 11 | 2 | 3 | 55 | 2 | 0 |
| WorkBench Revisited | 690 | 24 | 10 | 11 | 275 | 2 | 0 |
| MMLU-Pro trial 0 | 2,000 | 4 | 49 | – | 6 | 0 | 0 |

The first six are the complete binary collection from [ProEval](https://github.com/google-deepmind/proeval/tree/2b8fbcfb1a8262c1acccb10fa1f2d4707a2d2296/data). Four initial ties leave 687 pairs. The last four are previously inspected development cohorts with three initial ties and 389 eligible pairs. They include two tracks from one family. All 15 one-point pairs can reverse. None of the other nine MMLU-Pro trials has a one-point pair or a change at the top.

## Separate extension to agent runs

We proposed this extension after seeing the results above. Of 304 runs, 287 qualified. A run can differ by scaffold, model or reasoning effort. Tied first places have no unique leader. Lower-ranked pairs still enter the pair analysis.

| Benchmark | Items | Runs kept / excluded | First place | Untied pairs | One-point | Open | Can flip |
|---|---:|---:|---|---:|---:|---:|---:|
| AssistantBench | 33 | 32 / 0 | Can flip | 376 | 181 | 42 | 58 |
| CORE-Bench Hard | 45 | 64 / 0 | Can flip | 1,931 | 177 | 4 | 176 |
| GAIA | 165 | 31 / 5 | Tied | 459 | 11 | 0 | 11 |
| Online-Mind2Web | 300 | 23 / 0 | Stable | 248 | 8 | 0 | 8 |
| SciCode | 65 | 32 / 6 | Tied | 427 | 140 | 22 | 82 |
| ScienceAgentBench | 102 | 25 / 0 | Stable | 292 | 18 | 0 | 18 |
| SWE-bench Verified Mini | 50 | 25 / 4 | Tied | 288 | 18 | 1 | 6 |
| τ-bench Airline | 50 | 41 / 1 | Stable | 781 | 52 | 0 | 52 |
| USACO | 307 | 14 / 1 | Stable | 91 | 1 | 0 | 1 |

A total of 344 tied pairs were excluded. Of 4,893 eligible comparisons, 4,287 are settled by the gap. Among the 606 remaining pairs, 412 can flip. Without the group cap, 428 could flip. The compact ten-block pair packets total 2,244,081 bytes initially and 2,247,267 after review. Those are sums over separate files, excluding transport, repeated transmissions and any common manifest. Answers and bytes measure different costs.

## How much does grouping matter?

The ProEval and agent blocks are mechanical. Grouping by index or sorted task rank modulo ten tests a rule. It has no special scientific status. Changing the partition changes the permitted removals **and** what the counts reveal. The patterns below combine these effects.

| Blocks | ProEval open / 9 | Agents open / 606 | Agent answers | Agent flips / 606 |
|---:|---:|---:|---:|---:|
| 5 | 1 | 142 | 168 | 401 |
| 10 | 0 | 69 | 80 | 412 |
| 20 | 0 | 27 | 33 | 420 |

For the secondary test each pair receives the smallest budget that could beat its gap arithmetically. The next table excludes pairs where too few distinct groups or items make that impossible.

| Stratum | Feasible by size | Open after counts | Answers | Can flip |
|---|---:|---:|---:|---:|
| ProEval | 94 | 51 | 149 | 70 |
| Development | 135 | 33 | 187 | 80 |
| Agent runs | 2,964 | 1,118 | 2,390 | 1,740 |

## Reproduce

Use Python 3.10+ and Node.js 22 from the repository root. Download the six files ending in `_predictions.csv` for the binary benchmarks in [ProEval](https://github.com/google-deepmind/proeval/tree/2b8fbcfb1a8262c1acccb10fa1f2d4707a2d2296/data), the [WorkBench archive](https://raw.githubusercontent.com/olly-styles/WorkBench/49c7dfd00c03d384ec59ea57374f50b766aa5613/data/results/item_level_results.csv.gz) and [HAL matrix](https://raw.githubusercontent.com/hardy-education/scaffold_eval/896328ccf1dab76d0e40a1b1e500d4cc0253e673/data/hal_response_matrix.csv) into one local directory. Leave the compressed file intact. Keep source material out of Git.

```sh
python -B research/cohorts.py DIRECTORY --node --check
python -B research/agents.py DIRECTORY --node --check
python -B research/independent.py DIRECTORY
```

The first two scripts check the external file identities and compare every initial and final packet with the JavaScript reader. WorkBench templates use aliases t00 to t68 in sorted (domain, template) order. Lexicographic group order breaks equal-size question ties. The last script implements a second count without importing the audit engine. All checks are internal. See [the proof](../review/METHOD.md) and [how to test an unseen suite](../review/REPLICATE.md).

## How many different removals work?

This question came **after** the two analyses. A yes/no verdict does not tell us how many different pairs of tasks would reverse a ranking. With the same ten blocks and 606 one-point gaps in the agent archive, counts alone give these sharp bounds.

| What the reviewer can establish | Pairs |
|---|---:|
| Zero reversing sets | 150 |
| An exact, positive number | 66 |
| A reversal exists, but the number varies across compatible tables | 321 |
| Even existence is unresolved | 69 |

Thus 321 of 537 settled comparisons still have an unknown count. Of the 69 open comparisons, 25 admit a reversal in the archived grades. The sets are unweighted. Counting them does not assign a probability to their removal.

Use the same input directory as above with `python -B research/witnesses.py DIRECTORY`. The [research note](benchflip.pdf) gives both proofs ([TeX source](benchflip.tex)). The [enumeration test](../tests/test_witnesses.py) checks the endpoints across all compatible small tables for five group layouts.

## Boundaries and attribution

This is a fixed-grade sensitivity analysis of archived cohorts. None of these operations estimates a probability of a grading error. Pairs overlap. Group counts can disclose individual outcomes. A direct recount assumes the archive is correctly aligned. Nothing here tests the original grading process.

Credit to Huang, Zeng, Kumaresan and Wang for ProEval. We transformed error labels into successes, created blocks and reported derived counts under the [source terms](https://github.com/google-deepmind/proeval/blob/2b8fbcfb1a8262c1acccb10fa1f2d4707a2d2296/data/README.md) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) unless otherwise indicated). Credit to [HAL and the scaffold study](https://github.com/hardy-education/scaffold_eval/tree/896328ccf1dab76d0e40a1b1e500d4cc0253e673/data), the [SWE-bench and MMLU-Pro contributors](SOURCES.md) and [WorkBench](../examples/WORKBENCH.md). Source terms remain in effect, including CC BY-NC 4.0 for SWE-bench-derived results. No endorsement is implied.
