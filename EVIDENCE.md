# Evidence for the current review protocol

**No independent replication is recorded yet.** The checks below were produced within this project. A second implementation here can catch software errors. An outside team choosing unseen data tests a different claim.

## What you can check today

| Evidence | How to repeat it | What it establishes |
| --- | --- | --- |
| Ten cohorts and a separate extension to nine agent datasets | [Study design, data and commands](research/STUDY.md) | No unique first-place verdict required more evidence under the two-task policy. In the agent extension 69 of 606 one-point pairs needed 80 answers in total. |
| Counts of reversing sets, explored after the study | [Research note](research/benchflip.pdf) and [enumeration](tests/test_witnesses.py) | In 321 of 537 settled agent comparisons the group totals left the number of reversing sets unknown. |
| Native log readers | [Requirements and limitations](INTEGRATION.md#from-native-evaluation-logs), [lm-eval tests](tests/test_lm_logs.py) and [Inspect tests](tests/test_inspect_logs.py) | Local readers for supported binary exports. No upstream endorsement or certification. |
| Two synthetic tables with identical group counts | `python -B examples/check_integration.py` | Among 19 allowed subsets per table, one has no strict overtake and the other has exactly one. The public file alone leaves both outcomes possible. |
| Six-task blind challenge | `node review/test_blind.cjs` | All 480 eligible tables agree with a separate recount of 19 subsets each. An internal software test. |
| WorkBench Revisited | [Source, selection and reproduction](examples/WORKBENCH.md) | 1,884 eligible pair comparisons. Eight required more evidence than the template counts. The two detailed cases were selected retrospectively. |
| Exhaustive small-table comparisons | `python -B tests/check_deletions.py` | A direct enumeration checks the public verdict on 2,028 generated tables with a unique leader. |
| Two archived SWE-bench snapshots | [Pair analysis](review/POSITION.md) and `python -B validate.py --ui` | Of 108 eligible pairs, 52 settle from the number of groups alone, 37 more from counts and 19 require more evidence. The pairs overlap. |
| The Django question | [Before](review/before.json) and [after](review/after.json) | A single truthful answer settles this example. The worst case for the initial counts is eleven questions. |
| Interface and installation checks | [Workflow and results](https://github.com/alebgl77/benchflip/actions/workflows/audit.yml) | A passing run concerns the revision and environment shown in that run. |

The SWE-bench policy and question order were selected after inspection. These counts describe the archived inputs. They cannot estimate how often a new leaderboard will change.

## Independent replication record

[Set a blind challenge](review/CHALLENGE.md) · [Choose an unseen suite](review/REPLICATE.md) · [Submit a result or counterexample](https://github.com/alebgl77/benchflip/issues/new?template=replication.yml)

For a blind comparison, keep the direct recount hidden from the reviewer until the reviewer has recorded the verdict. Record the grouping and budget in advance. A fresh synthetic case is enough. Never disclose a restricted roster or raw traces.

Each entry should link to a report with the following fields.

- **Provenance.** Contributor attribution by consent, relationship to the project, software revision and public source or synthetic case.
- **Design.** Number of tasks, groups and systems, agreed budget, scoring rule, original gap and when the procedure was fixed.
- **Comparison.** Initial status, answers required, first definite status or reason for stopping, permitted subsets, ties and strict overtakes from a separate implementation.
- **Outcome.** Agreement, discrepancy or inconclusive result, limitations and any regression test or correction.

Keep disagreements visible. Link corrections to the original report. Entries based on published examples belong under reproduction, even when an outside contributor runs them. Only unseen cases with a separately computed result and documented independence count toward the [0.4 target](ROADMAP.md).

## Cite a result

Use [CITATION.cff](CITATION.cff) for the software. Also record the full commit, data revision, scoring and omission policy, transcript and whether the experiment was exploratory or prespecified. Credit each [upstream source](research/SOURCES.md) separately.
