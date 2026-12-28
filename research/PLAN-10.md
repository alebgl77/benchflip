# How much evidence does a ranking need?

Analysis plan, 28 December 2026. Publish this plan before computing the new comparisons. This is a fixed analysis of existing public archives. The four development cohorts have already been inspected. The six ProEval headers and documentation were checked for feasibility. This is an internal study. No original leaderboard is being amended.

## Selection

Use **all six** binary datasets in [ProEval](https://github.com/google-deepmind/proeval/tree/2b8fbcfb1a8262c1acccb10fa1f2d4707a2d2296/data). Use every model column and every row, aligned by unique index, with success equal to one minus the binary error label. Exclude the two continuous datasets. The six are GSM8K, SVAMP, MMLU, StrategyQA, GQA and Jigsaw. Source categories are unavailable across all six. Use ten deterministic blocks by integer index modulo ten as a mechanical stress test. These blocks carry no semantic meaning. Repeat with five and twenty blocks to measure sensitivity to that choice.

Report the following **separately** as development cohorts with source-defined groups.

- [SWE-bench Verified and Multilingual](SOURCES.md), the two frozen CSVs grouped by repository. These are two tracks of the same family.
- [MMLU-Pro](SOURCES.md), domain groups, trial 0 of the archived four-system frequency tables. Use all nine other trials as a sensitivity check.
- [WorkBench Revisited](../examples/WORKBENCH.md), full 2026 roster grouped by base template. Use correct grades only.

No ranking-based selection. Pre-existing score files are pinned by revision or digest. Report any missing or ambiguous observations. Reject a malformed cohort rather than silently dropping a model or imputing scores. No replacement based on the verdict.

## Endpoints

Use fixed binary grades, equal item weights and a shared omission set of at most two items, at most one per group. Only strict overtakes count. For each cohort, report first place against **all** rivals separately from all unordered model pairs. Disclose initial ties and omit them from the corresponding verdict denominator. Record the minimum number of distinct-group removals to lose first place, or impossibility, even if it exceeds two. Compare with unrestricted removals at the same budget.

The primary information endpoint is the fraction of one-point pairs left unresolved by group counts. Report the numerator and denominator for each cohort, the six new cohorts pooled, and the development cohorts separately. If no such pair exists, report that. Show wider margins settled by arithmetic, pairs settled by counts, and pairs requiring evidence. Record final verdicts, number of yes/no answers and compact UTF-8 JSON packet sizes. Use BenchFlip's default question order with sorted groups and model names. For a secondary stress test, set each pair's budget to its gap plus one, capped at the item count minus one. Report the number of cases geometrically possible before using pass counts, then the unresolved and vulnerable counts. Do not mix the budgets.

Check the reviewer against a separate row-level calculation. Recount strict two-item reversals by counting eligible pairs of leader-only wins across groups. Stop on any definite disagreement. A tie at the top has no unique leader. Report all deviations. Comparisons overlap and are descriptive. No independence, causal, privacy or statistical significance claim follows.

## Additional source if accessible

The WILD archive has a separate, optional replication stratum. Its data host was unavailable at planning time. Use [the frozen file](https://huggingface.co/datasets/kensho/WILD/blob/fe90808058cbfe6748ce6d17f1af8e3bc087a681/data.parquet) with SHA-256 `a05b82039576b994143f4fc2660dd2f2765099e0442315a18a84c3a945cd4aca`. Include all tasks having at least two subtasks. Group by subtask. Exclude a key (task, subtask, item_id) for everyone if any of the 65 models has other than one observation. Report exclusions. Apply the same endpoints to the common roster. Keep these results separate.
