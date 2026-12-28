# Add a ranking check to a pipeline

Use BenchFlip after scoring. It reads completed results locally. No model calls, credentials or runtime packages are required.

| What you have | Start here |
| --- | --- |
| A source checkout and Python 3.10+ | Run `python -B examples/check_integration.py`. |
| Saved lm-evaluation-harness samples or Inspect AI v2 logs | [Check two runs against an independent roster](#from-native-evaluation-logs). |
| A published `benchflip/1` file | Run `python -m benchflip review packet.json` or `node review/check.cjs packet.json`. |
| An aligned binary table | Use the owner workflow below. |
| Graded scores or protected rows | Use the [full-table auditor](Reference.md). Its policy and exit codes differ. |
| Only a screenshot, weighted average or overall rank | Request compatible per-group counts or aligned scores first. |

## Install or use the checkout

From the repository root, `python -m benchflip --version` runs the checkout directly. To install the CLI in a clean virtual environment, run `python -m pip install .`. This builds from source and may fetch build tools. Use the existing interpreter and checkout for an offline run. Record the full Git commit you reviewed alongside the version.

## From native evaluation logs

These are local BenchFlip readers for completed runs. The evaluation frameworks need no patch. Only use trusted files. Choose the revision, complete task list, grouping and budget before looking at outcomes. Create a UTF-8 CSV with the header `task,group` and one row per expected ID. Use the actual IDs in the logs. Check this roster against the dataset separately. An item missing from both runs and the roster cannot be detected here.

### lm-evaluation-harness

Use the [per-sample export](https://github.com/EleutherAI/lm-evaluation-harness/blob/65a25f43a712bceced763bcb2a1e31e16936253f/docs/interface.md) from `--log_samples`. Pass each JSONL file with the matching summary JSON. Preserve sample order within each export for the native digest. The roster keys are decimal doc_id values. Choose an available binary mean and filter.

```sh
python -m benchflip ingest-lm roster.csv --task gsm8k_local --metric exact_match --filter strict-match --run A samples-a.jsonl results-a.json --run B samples-b.jsonl results-b.json --budget 2 -o counts.json
```

The reader checks effective size, filter coverage, ordered input digest, target and document hashes, task configuration and reported means. It supports limited runs only on the explicit effective roster. The native digest does not bind grades or prove model identity. A substitution preserving both inputs and reported means can escape detection.

### Inspect AI

Use [saved Inspect logs](https://inspect.aisi.org.uk/eval-logs.html) in version 2 JSON or .eval format. Supply a named scorer with default scalar accuracy. The reader accepts a single epoch with text inputs and C/I or 0/1 grades. It compares task version, scorer settings and per-ID input, choices and target fingerprints. It refuses incompatible formats, including v3. Limits are 128 MiB input, 32 MiB per archive member read and 512 MiB expanded archive size.

```sh
python -m benchflip ingest-inspect roster.csv --scorer match --run A a.eval --run B b.eval --budget 2 -o counts.json
python -m benchflip review counts.json --markdown
```

For either reader, add `--mode ordered` to include the answers needed for a settled review. For a blind review, start with totals and keep the original logs private. The output contains chosen system and group labels, sizes, pass counts, the budget and any requested answers. Check for disclosure before sharing. The readers reject an initial tie, a changed roster or identifier reuse with different sample content. Output files must be new.

### What was tested

The [two public lm-eval runs](https://github.com/cadamcat/dual-radeon-vllm/tree/23c2beb2e200353fda84afa216c2cea2f7c579e9/benchmarks/vllm-54210-gsm8k/validate-20q) each scored 15/20 under both strict-match and flexible-extract. BenchFlip rejected the tied start. Two [Inspect fixtures](https://github.com/UKGovernmentBEIS/inspect_ai/tree/5795c46689666d72b9833e9e7142f8de56996947/tests/log/test_eval_log) gave matching one-item results in JSON and .eval at budget zero. These are compatibility checks. For an end-to-end comparison, [the synthetic CLI test](tests/test_ingest.py) builds matching six-task runs in both formats, changes their order and checks both the open and final packets. Neither upstream project has endorsed this integration.

## See why the overlap matters

A leads B **4 to 3**. Each row has equal weight. Remove at most two rows, the same for both systems, at most one from each group. The two tables below have identical public group counts.

| Task | Group | A in both tables | B in table 1 | B in table 2 |
| --- | --- | ---: | ---: | ---: |
| 1 | x | 1 | 0 | 0 |
| 2 | x | 0 | 0 | 0 |
| 3 | y | 1 | 1 | 0 |
| 4 | y | 0 | 0 | 1 |
| 5 | z | 1 | 1 | 1 |
| 6 | z | 1 | 1 | 1 |

**Did A pass a task in y that B missed?** In table 1 the answer is no. Even the best removal only ties the scores. In table 2 the answer is yes. Removing tasks 1 and 3 puts B ahead, 3 to 2.

Run [the example](examples/check_integration.py) to generate both tables in a temporary directory, compare their public files and recount all 19 legal subsets per table. It checks all three verdicts, a rejected input and a deliberately wrong answer. The script exits successfully when those checks pass.

## Owner and reviewer workflow

Start with a UTF-8 CSV headed `task,group,A,B`. Additional systems get their own columns. Require one unique task ID per row, one group per task, a complete roster, fixed 0/1 grades and a unique initial leader. Check the roster against an external manifest. A missing row across *all* systems cannot be detected from the CSV alone.

1. Agree on the benchmark revision, groups, systems, scoring rule and removal limit before inspecting the results. Keep that agreement outside the review file.
2. The owner creates the initial JSON. Here the agreed limit is two.

   ```sh
   python -m benchflip publish scores.csv --budget 2 -o counts.json
   ```

3. The reviewer checks `counts.json` against the agreement, then runs the review. The JSON result includes `status`, the leader, rival bounds and the next `question` if one is needed.

   ```sh
   python -m benchflip review counts.json
   ```

4. Only for `undetermined`, the owner can answer using the same input. The reviewer checks the returned file again. Preserve the original counts, order, budget and previous answers. Use fresh filenames for each round. The CLI refuses to overwrite an existing output.

   ```sh
   python -m benchflip answer scores.csv counts.json -o round1.json
   python -m benchflip review round1.json
   ```

5. The owner can run `python -m benchflip reconcile scores.csv round1.json` to check every published count and answer against the CSV. This uses the budget from the packet. It cannot establish that the budget was agreed in advance, the roster was complete or the grading was correct.

`publish` only writes a local file. Share it deliberately. Inspect names, singleton groups, extreme counts and the combined information from successive answers first. See [data handling](SECURITY.md).

## Use the result in CI

Pin a reviewed BenchFlip revision in the build environment. Keep the agreed policy and the checker outside the inputs that a proposed change can edit. Run in reporting mode first. A team can then choose to require a definite stable result for a particular claim.

```sh
python -m benchflip review packet.json --gate
```

| Exit | Meaning for `review --gate` | Suggested response |
| ---: | --- | --- |
| 0 | `stable` | The supplied facts rule out a strict overtake under the stated policy. |
| 2 | Input or CLI error | Fix the invocation or reject the packet. |
| 3 | `vulnerable` | A strict overtake is possible. Review the claim and the disputed tasks. |
| 4 | `undetermined` | Ask the returned question or leave the claim open. |

Treat any other nonzero exit as a failed check. Without `--gate` a valid review returns zero for all three verdicts. The Node checker reports the status in JSON. Do not treat successful parsing as evidence of stability.

A minimal step for a job with the pinned CLI already installed and an approved packet on disk follows. Write the report to a restricted workspace if the labels are sensitive. Do not upload it automatically.

```yaml
- name: Check the published ranking
  run: python -m benchflip review packet.json --gate -o review-result.json
```

## What travels in the JSON

`benchflip/1` has five top-level fields. The [example packet](review/before.json) and [validation code](benchflip/verdict.py) show the exact representation.

| Field | Contract |
| --- | --- |
| `format` | The literal string `benchflip/1`. |
| `budget` | An integer from zero to one less than the number of tasks. At most one omission per group. |
| `systems` | Ordered unique system names. The pass vectors use this order. |
| `groups` | Ordered records with `name`, positive `rows` and one integer in `passes` per system. |
| `answers` | Records with `group`, `rival` and Boolean `yes` for previously ambiguous overlaps. |

Treat internal Python functions as implementation details. New consumers should depend on the command line and versioned packet. The project is pre-1.0. Pin and test upgrades. [Read the method](review/METHOD.md) and [check known evidence](EVIDENCE.md) before relying on the result.
