# External check on graded scores

The table in `multiverse.csv` contains the 71 dataset rows and all 17 classifiers from [aeon-toolkit/multiverse, accuracy_mean.csv](https://github.com/aeon-toolkit/multiverse/blob/adc21c11e42c32ab981f7edb2b0d45e1a38f812a/results/multiverse/accuracy_mean.csv). Its Git blob is `87edfccf5821775561e7c1c6bdb99b285c5c9336`. All 1,207 scores retain the original decimal strings, in original row and column order. The first header became `task`. The added `group` uses the terminal suffix, with `_eq` as equalized, `_nmv` as imputed, `_disc` as discretized and all remaining names as other. These are mechanical labels for testing, without a claim of statistical independence.

Each row is a complete multivariate time-series classification problem. The audit computes the unweighted mean accuracy of each classifier across the included rows. Higher is better. Scores are recorded estimates, and only arithmetic on the published decimals is exact. This analysis uses the entire pinned file and differs from the official Multiverse-core task selection. No training or predictions were repeated.

## Independent check

Run `python -B verify_multiverse.py` from this directory. The script reconstructs the source Git blob and recomputes the surviving totals for every omission of zero, one or two datasets using decimal arithmetic. It imports no code from the audit engine.

| Included datasets | Original leader | Single drops changing winner | HC2 wins after two drops | MRHydra wins | RDST wins |
| --- | --- | ---: | ---: | ---: | ---: |
| All 71 rows | HC2, 80.4888% | 0/71 | 2,480 | 4 | 1 |
| 70 rows excluding the flagged dataset | HC2, 80.5166% | 0/70 | 2,407 | 7 | 1 |

The authors' [dataset notes](https://github.com/aeon-toolkit/multiverse/blob/adc21c11e42c32ab981f7edb2b0d45e1a38f812a/docs/datasets.md) flag a target-derived channel in a version of BenzeneConcentration. The second analysis excludes `BenzeneConcentration_disc_nmv` as a sensitivity check.

Every two-drop MRHydra win requires removal of `UIPRMD-SASLR-C` and one of four other datasets in the full table. The only two-drop RDST win requires removing `KERAAL-RTK` and `UIPRMD-DS-C`. The same structure holds with seven MRHydra partners after excluding the flagged dataset. A single protected row cannot block all two-drop winner changes because the two families include disjoint pairs. Requiring `UIPRMD-SASLR-C` and either member of the RDST pair to remain in the benchmark blocks every such change. This guarantee only covers the stated deletion budget and scoring rule.

## Credit

Middlehurst, Rushbrooke, Ismail-Fawaz, Devanne, Forestier, Dempster, Webb, Holder and Bagnall (2026), [The Multiverse of Time Series Machine Learning: an Archive for Multivariate Time Series Classification](https://arxiv.org/abs/2603.20352). The upstream repository specifies [BSD 3-Clause](https://github.com/aeon-toolkit/multiverse/blob/adc21c11e42c32ab981f7edb2b0d45e1a38f812a/LICENSE). The upstream notice and terms are included in `LICENSE-multiverse.txt`.
