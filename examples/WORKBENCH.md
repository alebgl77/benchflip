# Two one-point leads. Only one can flip.

[WorkBench Revisited](https://arxiv.org/abs/2606.13715) publishes [per-task outcomes](https://github.com/olly-styles/WorkBench/pull/56) for workplace agents. Those outcomes let us test a precise question. Can the lower-scoring system finish strictly ahead if both systems lose up to two tasks from different task templates?

**The overall leader stays ahead.** Its 674 correct tasks put it ten clear of the runner-up on 690 tasks. This page examines pairs inside individual domains, including models further down the table. The two examples were selected after looking at the results.

| Domain | Pair by correct tasks | Legal subsets | Ties | Strict overtakes |
| --- | --- | ---: | ---: | ---: |
| Analytics | Kimi K2.6 **114** vs Gemini 3.1 Pro **113** | 6,721 | 424 | **5** |
| Calendar | Gemini 3.1 Pro **108** vs Claude Opus 4.8 **107** | 5,611 | 101 | **0** |

In both comparisons, a reviewer with only the group counts starts at `undetermined`. One answer settles each case.

## Verify the difference by hand

A tie is insufficient. With a one-point lead, the challenger needs two tasks the leader passed and the challenger missed. They must come from different groups.

**Analytics.** There are four such tasks. Their IDs end in 028, 068, 074 and 076. That gives six possible pairs. Tasks 074 and 076 share a base template, so only five pairs qualify. For example, remove `analytics-028` and `analytics-068` and the scores become 112 to 113.

**Calendar.** The only such task is `calendar-089`. Dropping it can tie the scores. No eligible second task puts the challenger ahead.

The group totals alone hide this difference. In each example, the reviewer asks about a template where both systems scored 8 out of 10. In Analytics their passes differ in that group. In Calendar they coincide.

## Reproduce from the upstream file

1. Download the [original compressed CSV](https://raw.githubusercontent.com/olly-styles/WorkBench/49c7dfd00c03d384ec59ea57374f50b766aa5613/data/results/item_level_results.csv.gz) and keep it compressed. This file contains task and action text. Keep it outside version control.
2. From the BenchFlip checkout, run the command below with Python 3.10+. Replace the last argument with the file location.

```sh
python -B examples/workbench_check.py path/to/item_level_results.csv.gz
```

The [script](workbench_check.py) checks the source bytes, extracts the 2026 cohort, recounts each retained roster and compares the two public verdicts with the original scores. It prints counts and model names. It writes no files and makes no network or model calls.

Add `--node` to replay all four example packets with the JavaScript checker. Add `--all` for the full Python pair analysis.

```sh
python -B examples/workbench_check.py path/to/item_level_results.csv.gz --node --all
```

## How the examples were selected

We screened all 276 pairs of the 24 systems on the complete task set and separately on six domains. That makes 1,932 overlapping comparisons. We excluded 48 initial ties. Eight of the remaining 1,884 comparisons required at least one answer beyond group counts. Seven ended in a strict overtake being possible and one ruled it out. We chose the two examples above to illustrate opposite conclusions with the same initial gap.

| Scope | Initial ties excluded | Initially unresolved | Final stable | Final vulnerable |
| --- | ---: | ---: | ---: | ---: |
| Full task set | 1 | 0 | 273 | 2 |
| Analytics | 4 | 1 | 258 | 14 |
| Calendar | 5 | 2 | 260 | 11 |
| Customer relationship manager | 8 | 4 | 262 | 6 |
| Email | 20 | 1 | 251 | 5 |
| Multi-domain | 2 | 0 | 269 | 5 |
| Project management | 8 | 0 | 256 | 12 |
| **Total** | **48** | **8** | **1,829** | **55** |

Initially unresolved comparisons are included in the final columns. The full-set row concerns all pairs, including those below first place. For the sweep, a lead of two or more cannot be overturned by two binary removals. For a one-point lead the reference calculation tests pairs from distinct templates until it finds a strict overtake or runs out of pairs.

## Scope and credit

We use `run_group=revisited_2026`, `tool_selection=all`, ground truth `v2`, fixed binary `correct` grades and equal task weights. The 690 tasks form 69 groups of ten by `base_template`. Each removal applies to both systems. We count the empty subset, singles and pairs from distinct groups. These counts describe the selected policy. They are neither event probabilities nor evidence of grading errors.

This grouping is our sensitivity test. WorkBench also measures unwanted side effects, which this analysis leaves out. The grouping and omission limit are choices to challenge. The analysis is internal and retrospective.

Source credit goes to Olly Styles, Sam Miller and the [WorkBench contributors](https://github.com/olly-styles/WorkBench/tree/49c7dfd00c03d384ec59ea57374f50b766aa5613). The [upstream license](https://github.com/olly-styles/WorkBench/blob/49c7dfd00c03d384ec59ea57374f50b766aa5613/LICENSE) applies to their repository. The archive is not bundled here.

[Challenge the assumption with a fresh case](../review/CHALLENGE.md) · [See the audit method](../review/METHOD.md)
