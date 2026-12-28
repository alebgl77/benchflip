# Scope and related work

A benchmark publisher has the full matrix. A reviewer has pass counts by category. Can the reviewer rule out a change in the lead if up to one disputed task per category is withdrawn from every system? If the counts leave the answer open, the reviewer can ask for one additional fact at a time.

## Related work

| Source | What it already covers | Practical boundary for BenchFlip |
| --- | --- | --- |
| [Leaderboard orderings](https://github.com/Rajveer-code/leaderboard-orderings) | Uncertainty about the verifier used to grade a response | Keep the grades fixed and change which tasks remain. |
| [Sensitivity of preference rankings](https://arxiv.org/abs/2508.11847) | Removing influential pairwise preferences in ranking systems | Use a common roster of binary tasks and reason from group counts. |
| [itemaudit](https://github.com/Ubaid0786/itemaudit) | Statistical and psychometric checks on a complete outcome matrix | Start the independent review with a common roster and aggregate counts only. |
| [EquiCert](https://arxiv.org/abs/2612.33486) and [its implementation](https://github.com/Pukcuas/EquiCert) | Equality archives, rank reversals after grading revision including withdrawal, and a one-bit result under its own assumptions | Hold grades fixed. Audit strict overtaking under shared omissions in distinct groups. Explain unresolved evidence with two minimal-distance completions. |
| [Decision Reliability Profiles](https://www.mdpi.com/1999-4893/19/8/676) | Pairwise sensitivity to targeted case removals under additive metrics | Determine which conclusions follow from a specific public release, then quantify the additional questions. |
| [The Query Complexity of Certification](https://arxiv.org/abs/2201.07736) | General Boolean certificate and query-complexity theory | Apply the theory to a precise publication contract. Avoid claiming priority for certificate complexity. |

The [SWE-bench discussion on redistribution](https://github.com/SWE-bench/experiments/issues/462) raises a real concern about publishing individual labels and matching evaluation harnesses. [Issue #524](https://github.com/SWE-bench/experiments/issues/524) shows why reconciling aggregate claims with individual observations matters. [Paired comparisons in lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness/issues/3831) and [SWE-bench #621](https://github.com/SWE-bench/SWE-bench/issues/621) concern statistical significance. This tool does not perform or replace those tests. These discussions are evidence of related questions. They are not endorsements or requests for this specific protocol.

## Reproduction across two archives

For every isolated pair, set the removal budget to its original gap plus one. The cap remains one per repository. Exclude two baseline ties. The policy was chosen after seeing the top of Verified. Each pair is evaluated independently of the other systems. The 108 comparisons overlap and are not an independent sample.

| Snapshot | Eligible | Settled by number of groups alone | Remaining | Settled by group totals among remaining | Extra questions needed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Verified | 53 | 41 | 12 | 5 | 7 pairs |
| Multilingual | 55 | 11 | 44 | 32 | 12 pairs |
| Both | 108 | 52 | 56 | 37 | 19 pairs |

Across the 19 undecided pairs the fixed question order uses 108 answers, versus 60 with retrospective selection and 233 for the sum of the worst cases. Question identities, setup data, and transport overhead are excluded. The gap between 108 and 60 is a testable improvement target. The [per-pair results](../research/disclosure.json) and [independent sweep](../research/disclosure_sweep.py) include negative cases and outcomes forced by the totals. The main engine cross-checks every eligible pair against direct row deletion.

## External adoption test

Before looking at new outcomes, ask an independent maintainer to freeze the group definition, common scoring harness, roster and allowed omissions. Store the aggregate file separately. Have a reviewer run the independent JavaScript verifier without the score matrix. The maintainer answers the requested predicates locally, then compares the final implication with a full-table audit. Record questions asked, bytes transferred, cells exposed by extreme totals, analyst time, decision and any mismatch.

A single wrong definite verdict invalidates the implementation. If grouping is artificial or the reviewer already receives a complete matrix, this product has little added value. If the data owner cannot disclose group counts, the current protocol is unsuitable. The first meaningful adoption outcome is a third party reproducing or revising a specific published claim using only the permitted evidence. No external pilot has been performed.
