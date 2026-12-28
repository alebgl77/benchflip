# Original One Ticket experiment

Open index.html for the bilingual interactive example of 490 common tasks and 4 possible winners. This directory preserves the first research demonstration, its 15 regression tests and its original binary inputs. Use the project-level auditor for new datasets. The classic scripts use a different input convention and do not take a group column.

For its six-drop experiment, three sets of 494 tasks have 492 in common across all three and 493 in common pairwise. Under uniform deletion of exactly six without group constraints, 1,065,363 of 21,057,686,727,000 sets yield a different sole winner. This statement is unrelated to the probability of a four-way switch.

The small-panel search covers all ordered system pairs with at least one distinguishing task per direction. The chosen seven-task Verified panel gives each system five passes. Keeping just those successes makes it uniquely perfect. The separate repeat check concerns selected extreme MMLU-Pro items only. See the [source notes](../research/SOURCES.md) and [project methods](../research/METHODS.md).

Run python -B -m unittest -q in this directory. Rebuild the original interactive page with node build.cjs.
