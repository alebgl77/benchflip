# Data lineage and verification

## SWE-bench

Credit to the SWE-bench team and leaderboard contributors. The [source repository license](https://github.com/SWE-bench/swe-bench.github.io/blob/3e09d1e57cdad5ac3aa2ff55bd38786d2e08ce4e/LICENSE) is [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The bundled SWE-bench tables, embedded examples, evidence files and derived summaries retain this attribution. We selected cohorts, reshaped binary results by task, grouped them by repository and computed the statistics. No endorsement is implied.

[Leaderboard source](https://github.com/SWE-bench/swe-bench.github.io/blob/3e09d1e57cdad5ac3aa2ff55bd38786d2e08ce4e/data/leaderboards.json) · Git blob 1609701d2d73b0f785d28d247155886062d942f1 · [project](https://www.swebench.com/).

- Verified, 17 February 2026, mini-SWE-agent 2.0.0, 500 tasks × 11 systems.
- Multilingual, 13 February 2026, mini-SWE-agent 2.0.0a0, 300 tasks × 11 systems.

For each suite select entries for that date, agent, version and per-instance data. Each is tagged one attempt. Retain every resolved flag in source order by system. The repository is the portion of the task ID preceding its last hyphen. The resulting 8,800 cells were compared directly to the pinned public file. The two cohorts differ. The snapshots are not a ranking of all present-day models. The optional command below rechecks original Git bytes.

```sh
python -B examples/verify_swe.py path/to/leaderboards.json
```

## MMLU-Pro

Jon-Paul Cacioli, [Beyond the Mean](https://arxiv.org/abs/2604.27405), [repository at analysis revision](https://github.com/synthiumjp/beyond_the_mean/tree/579ba99f66384f4deac17046b8262927ef5a4ab3).

[Domain counts](domain_counts.json) contains numerical frequencies only. Trial index 0 through 9, domain and 16 lexicographic pass/fail cells in file order for Llama 3 8B, Llama 3.1 8B, Qwen 2.5 7B and Qwen3 8B. The four source filenames and Git blob IDs are embedded. Verification aligned records by trial, domain and item ID, requiring one nonmissing outcome per system. No responses, answer keys or questions are included. The frozen README names MIT. The source paper and data remain attributable to the upstream author. Use the command below for an optional rebuild from a byte-exact checkout.

```sh
python -B repetition.py --upstream path/to/beyond_the_mean
```

The older analysis in the classic directory selects extreme cells in the first five trial indices. The new analysis includes all items separately in every trial. Its supports and bounds are independent of that filter.

## Multiverse

See [exact source, processing and sensitivity analysis](../examples/MULTIVERSE.md) and the [upstream notice](../examples/LICENSE-multiverse.txt). The table comprises all 71 datasets in that file, including a flagged dataset. Removing it is an explicit secondary control. These are dataset-level accuracies. The aggregate mean used here differs from the official core selection.

## Three archive recounts

[Methods and attribution](recounts/README.md) · [Input paths, revisions and Git blob IDs](recounts/sources.json)

The code reads Sierra Research’s four historical Airline files, the SWE-bench leaderboard above and SAWM’s four v3 LongMemEval grading files. The [derived results](recounts/results.json) include counts and question IDs. Source terms remain in effect. The original trajectories and saved answers stay upstream.

## What was checked

The main validation command requires no network. It checks the packaged observations against the bundled evidence and independent oracles. Verification against newly downloaded upstream files is optional. Git blob identities refer to the byte representation before any newline normalization. A digest detects mismatched input within a trusted workflow. It does not validate the original scoring procedure or establish a causal explanation.
