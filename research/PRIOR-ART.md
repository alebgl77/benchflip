# Prior-art review · 28 December 2026

This is a targeted technical search across public papers, source repositories and benchmark discussions. It cannot certify priority. An indexed abstract, repository or open issue may be a preprint or a report by its author. Inclusion does not imply peer review or independent verification.

## Pass 1 · Can a ranking change under removals?

| Closest source | Overlap | What remains to distinguish |
| --- | --- | --- |
| [Huang et al., Dropping Just a Handful of Preferences](https://arxiv.org/abs/2508.11847) | Worst-case preference deletion in Bradley–Terry rankings | Our fixed additive totals have no rating refit. Their threat model deserves a separate solver. |
| [Decision Reliability Profiles](https://www.mdpi.com/1999-4893/19/8/676) | Targeted case removal under additive metrics, ties, strict reversals and random removal controls | The ordinary pairwise threshold is a baseline. Do not claim invention of this calculation. |
| [State-of-the-Art Claims Require State-of-the-Art Evidence](https://arxiv.org/abs/2605.17273) | Benchmark breakdown under task removal | The four related winner choices with shared counts are a different observable. |
| [Unified Perturbation Framework](https://arxiv.org/abs/2605.15761) | Structured perturbations of fitted leaderboards | Exact additive deletions solve a narrower problem. |
| [How Hard Is It to Rig a Benchmark?](https://arxiv.org/abs/2605.23628) and [source](https://github.com/polinamgordienko-glitch/How-Hard-is-it-to-Rig-a-Benchmark-A-Social-Choice-Analysis-of-Leaderboard-Robustness) | Strategic intervention and social-choice perspective | The intervention there is targeted training. One Ticket holds outcomes fixed when choosing rows. |

## Pass 2 · What does existing software already do?

| Artifact | Overlap and decision |
| --- | --- |
| [SWE-bench #623](https://github.com/SWE-bench/SWE-bench/issues/623) | Winner sensitivity under instance splits is already discussed. Treat this as an issue report. |
| [itemaudit](https://github.com/Ubaid0786/itemaudit/tree/6b01dbeecfeddf29f67b3fb114ee8b22784908e6) | Statistical and psychometric analysis on system-by-task matrices including SWE-bench. An offline table auditor alone is not novel. |
| [Near-tie robustness paper](https://arxiv.org/abs/2609.00482) and [code](https://github.com/qiaoyuan667/near-tie-robustness) | Recomposition under controlled comparisons and matching. Holding composition fixed is insufficient as a novelty claim. |
| [EquiCert](https://arxiv.org/abs/2612.33486) and [source](https://github.com/Pukcuas/EquiCert/tree/ba34f2d9703711a22cbf52f302a75ecfa0f187ee) | Crucial neighboring work on what extra evidence certifies a reversal under grading revision and withdrawal. It exploits canonical-answer equality. Our released evidence consists of anonymous joint pass counts, the target is a four-way selection property under fixed grades. |
| [leaderboard-orderings](https://github.com/Rajveer-code/leaderboard-orderings) | Grader swaps and partial identification of comparisons. Do not claim priority for identification in benchmark auditing. |
| [evalstats](https://github.com/clavis-systems/evalstats) | Significance analysis, paired tests and rating methods. One Ticket does not replace sampling uncertainty analysis. |

## Pass 3 · Could this be known under another name?

| Neighboring field | Consequence |
| --- | --- |
| [Protecting Elections](https://arxiv.org/abs/1905.11838) and [Optimal defense against election control by deleting voter groups](https://www.sciencedirect.com/science/article/pii/S000437021830050X) | Protecting selected rows against a deletion adversary already has direct social-choice precedents. The lock calculation is a useful diagnostic. |
| [Fibers of multi-way contingency tables](https://arxiv.org/abs/1401.1397) and [bounds on cell entries](https://pmc.ncbi.nlm.nih.gov/articles/PMC17264/) | Feasible completions, parity moves and bounds conditional on margins belong to established statistics. Do not market these ingredients separately. |
| [Correlated Errors in Large Language Models](https://arxiv.org/abs/2506.07962) | The existence of correlated LLM errors is already empirically established. Our question concerns the information a given release contains about an extremal selection event. |

## Search record and claim boundary

Search families included leaderboards with targeted removals, breakdown points, worst-case deletion, benchmark gaming, family-DIF recomposition, model comparison under additive metrics, paired audit software, mixed marginal tables, partial identification, optimal election defense, higher-order failures and contingency-table fibers. Primary code and READMEs were inspected where available. Representative GitHub README blob IDs were 3b7dc7f2cd6bec566fafece6358c7f960fec08ea for itemaudit, 97461789aa4472547d1a9b10bbeb1fa3bf890c31 for EquiCert, 3467bea5e9cdb445370ff85432e66b554c04a56b for near-tie-robustness and 353337056006349316fdcab0fce1e328c34acf72 for the benchmark rigging repository.

The candidate contribution is the exact **set of switch counts compatible with a specified report**, the score-ceiling factorization, the sharp endpoint program and a concrete release boundary on identical rows. On the chosen cohort the extra information supplied by all pair tables still leaves three possibilities. A single selected all-pass count or a richer set of mixed triples resolves them. None of the sources reviewed established this full statement. An equivalent published theorem, earlier implementation, or argument showing that the proposed observable lacks decision relevance would weaken the contribution. The source list is open to correction.
