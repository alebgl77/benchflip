# BenchFlip

[![Verify BenchFlip](https://github.com/alebgl77/benchflip/actions/workflows/audit.yml/badge.svg?branch=main)](https://github.com/alebgl77/benchflip/actions/workflows/audit.yml) · [Roadmap](ROADMAP.md) · [Integration guide](INTEGRATION.md) · [Evidence](EVIDENCE.md) · [Contribute](CONTRIBUTING.md)

**How many tasks would it take to overturn first place?**

BenchFlip checks whether a rival can overtake the leader if the same disputed tasks are removed for everyone. Start with group totals. If the counts leave room for both outcomes, BenchFlip tells you which yes/no question to ask. [See three identical leads with different verdicts](#three-identical-leads-on-commonsenseqa).

[Try six tasks in your browser](https://alebgl77.github.io/benchflip/) · [Read the study](research/STUDY.md) · [Research note (PDF)](research/benchflip.pdf) · [Import lm-eval or Inspect logs](INTEGRATION.md#from-native-evaluation-logs)

**Can you make BenchFlip get it wrong?** Invent six tasks. Keep your answer private. [Join the blind challenge](https://github.com/alebgl77/benchflip/issues/8) with [pencil and paper](review/CHALLENGE.md).

In nine archived agent benchmarks, 606 pairs of runs differed by one point. Under a two-task limit with ten groups, counts settled 537 comparisons. For 321 of those, the counts still left open how many ways the ranking could reverse. [Reproduce the counts](research/STUDY.md#reproduce) or [download the source (ZIP)](https://github.com/alebgl77/benchflip/archive/refs/heads/main.zip).

## Six tasks out of 500

![On 500 tasks Opus leads Flash 384 to 379. Remove the same six tasks for every system, one per repository, and Flash leads Opus 379 to 378 on 494 tasks.](review/ranking-reversal.webp)

Claude 4.5 Opus solved 384 tasks. Gemini 3 Flash solved 379. To reverse their order in six removals, every task must be one that Opus solved and Flash missed. Can we find one in each of **six different repositories**?

## One question settles this case

The [SWE-bench Verified snapshot](research/SOURCES.md) covers 500 tasks, 11 systems and 12 repositories. All systems used mini-SWE-agent 2.0.0 on the 17 February 2026 leaderboard. The two systems above used the high setting.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="review/django-decision.webp">
  <img src="review/django-decision.gif" alt="The counts guarantee five qualifying repositories. A yes for Django guarantees six and lets Flash overtake Opus. A no would leave the outcome open.">
</picture>

The 132 pass counts guarantee a qualifying task in five repositories. As many as eleven could have one. Removing five tasks can at best produce a tie.

**Did Opus solve a Django task that Flash missed?** Yes. That gives Flash a path past Opus, **379 to 378**. Had the answer been no, the reviewer would still need another fact. [View the decision without animation](review/django-decision.webp)

Flash won Django **185 to 182**. Those totals hide which tasks the two systems solved in common.

Two hypothetical score tables agree on all 132 counts and differ in just **two of 5,500 cells**. In one, the leader cannot be overtaken under this rule. In the other, it can. Both tables can be generated locally. Neither is presented as the original run.

**What if reviewers flag specific tasks?** Restrict removals to the nine tasks in [SWE-bench #669](https://github.com/SWE-bench/SWE-bench/issues/669). Across all 512 subsets the lead stays at five. Two ties can break. [Recount the exclusions](research/recounts/README.md#swe-bench-verified) or check [Airline tool calls](research/recounts/README.md#airline) and [LongMemEval judgments](research/recounts/README.md#longmemeval).

## Three identical leads on CommonsenseQA

On the 1,221 CommonsenseQA questions in [Kensho’s WILD archive](https://huggingface.co/datasets/kensho/WILD/blob/main/data.parquet), GPT-4.1 leads three rivals **1,038 to 1,037**. GPT-4.1 leads each rival 1,007 to 1,006 in `general`. All four score 31 out of 35 in `person`.

Remove up to two questions for everyone, at most one per subtask. A rival can overtake GPT-4.1 only if both removals are questions GPT-4.1 answered correctly and the rival missed. The `general` scores guarantee at least one such question. That leaves one thing to check.

**Did GPT-4.1 get any `person` question right that this rival missed?**

| Rival | Qualifying `general` items | Qualifying `person` items | Ways to overtake |
| --- | ---: | ---: | ---: |
| Qwen1.5-32B-Chat | 71 | 1 | **71** |
| Qwen2.5-72B-Instruct | 57 | 0 | **0** |
| GLM-4-32B-0414 | 65 | 1 | **65** |

Qwen2.5-72B-Instruct got exactly the same 31 questions right as GPT-4.1 in `person`. Its best possible result is a tie. We chose these comparisons after the audit. GPT-4.1 ranked third. The overall winner stays ahead.

<details>
<summary>Check the arithmetic and see all ten WILD benchmarks</summary>

There are 1,186 questions in `general` and 35 in `person`. Allowing zero or one removal from each gives (1,186 + 1) × (35 + 1) = **42,732** possible sets per pair. Multiply the two middle columns to count strict overtakes. For example, each of the 71 qualifying questions in `general` pairs with the same question in `person` (item `4991874a5376a519`) against Qwen1.5-32B-Chat. The remaining scores are 1,036 to 1,037.

Following the [analysis plan](research/PLAN-10.md#additional-source-if-accessible), we checked all ten WILD benchmarks with multiple subtasks separately. We kept 51,414 items and excluded 581 for everyone because at least one of the 65 models had a missing or repeated observation. Of 20,800 pair comparisons, 629 started tied and 19,699 had a lead of at least two points.

| Benchmark | Items kept | One-point leads | Needed an answer | Reversible leads |
| --- | ---: | ---: | ---: | ---: |
| AIME | 60 | 430 | 34 | 29 |
| BBEH | 4,511 | 6 | 0 | 6 |
| BBH | 5,288 | 2 | 0 | 2 |
| ChemBench | 1,747 | 3 | 0 | 3 |
| CommonsenseQA | 1,221 | 15 | 15 | 5 |
| Finance Fundamentals | 600 | 15 | 0 | 15 |
| GSM-Symbolic | 7,500 | 0 | 0 | 0 |
| MATH | 5,000 | 1 | 0 | 1 |
| MMLU | 13,879 | 0 | 0 | 0 |
| MMLU-Pro | 11,608 | 0 | 0 | 0 |
| **Total** | **51,414** | **472** | **49** | **61** |

Group totals settled 423 of the 472 one-point leads, including 27 that could reverse. One yes/no answer settled each of the remaining 49, including 34 that could reverse. We checked all 673,654 allowed removal sets across those 49 comparisons.

AIME accounts for 430 of the 472 one-point leads. Without AIME, 15 of 42 needed an answer. The comparisons share models and questions. All nine unique winners kept first place under this rule. AIME started with a tie at the top.

</details>

## Two one-point leads on WorkBench

We checked 1,884 overlapping pair comparisons using the published WorkBench Revisited results. Two selected examples show why the margin alone can mislead.

| Domain | Starting scores | Strict overtakes after up to two removals |
| --- | --- | --- |
| Analytics | 114–113 | 5 of 6,721 legal subsets |
| Calendar | 108–107 | 0 of 5,611 legal subsets |

These are different pairs. The overall winner stays ahead. [Inspect the task IDs, grouping rule and full calculation](examples/WORKBENCH.md).

## Try it locally

**Python 3.10+** · From the extracted folder, run one command. No installation, model or API key is needed.

```sh
python -B examples/check_integration.py
```

Two six-task tables give A the same 4–3 lead and identical group totals. In one, B cannot win. In the other, B wins in exactly one of 19 allowed subsets. The script runs both through the CLI and checks each result by recounting the remaining rows. [Inspect the six rows](INTEGRATION.md#see-why-the-overlap-matters)

### Check it in 30 seconds

Extract the ZIP, open `review/BenchFlip-Review.html` in your browser and choose **Reveal the archived answer**. The reader runs offline in English or French. It contains the group counts and one archived answer. It has no task IDs or individual scores.

Or run the standalone checker with Node.js 22 from the repository root.

```sh
node review/check.cjs review/before.json
node review/check.cjs review/after.json
```

The [first file](review/before.json) gives `undetermined`. The [second](review/after.json) gives `vulnerable`. A third outcome, `stable`, rules out a strict overtake under the chosen policy. A tie after omission does not count. The original leader must be unique.

For CI, use [`review --gate`](INTEGRATION.md#use-the-result-in-ci). A valid file alone is insufficient to pass this check. Only `stable` exits with zero.

## Roadmap

**Give every leaderboard a result another team can challenge and replay.** A reviewer should be able to check a ranking long after the original models and leaderboard disappear.

| Target | What would demonstrate progress |
| --- | --- |
| 0.4 · Independent checks | Three blind comparisons by at least two outside teams, including both a stable case and an overtake. |
| 0.5 · Ranking changes in pull requests | Replay saved lm-eval and Inspect runs. Separate changes in scores, task lists and rules. |
| 0.6 · Disclosure controls | Let the owner see what a further answer reveals and decline it when necessary. |
| 1.0 · Portable evidence | Three independently maintained leaderboards publishing evidence and one verifier built outside this project. |

These are goals. [See the acceptance tests](ROADMAP.md) and [what has been verified so far](EVIDENCE.md). **The first independent replication is open.** [Choose a case](review/REPLICATE.md) or [propose an integration](https://github.com/alebgl77/benchflip/issues/new?template=adapter.yml).

## Audit your own benchmark

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="review/review-exchange.webp">
  <img src="review/review-exchange.gif" alt="The owner publishes group totals and a removal limit in JSON. The reviewer checks the file, asks for one answer if needed, then checks the updated JSON until a verdict is reached.">
</picture>

The **data owner** keeps the full CSV. The **reviewer** needs only the JSON. If the verdict is `undetermined`, the owner answers the requested question and the reviewer checks the updated file. Repeat until the verdict is settled. [View the exchange without animation](review/review-exchange.webp)

Use a complete binary CSV with a common task roster and columns `task,group,A,B,...`. Set the groups and omission budget before looking at outcomes. A 1 means a pass. The public review protocol allows at most one omission per group.

From the repository root, install the command with Python 3.10+ in a virtual environment.

~~~sh
python -m pip install .
benchflip review review/after.json --markdown
~~~

For a checkout with no installation, replace `benchflip` with `python -m benchflip`. The runtime uses only the standard library.

```sh
benchflip publish examples/verified.csv --budget 6 -o public.json
benchflip review public.json --markdown
benchflip answer examples/verified.csv public.json -o reviewed.json
benchflip review reviewed.json --markdown
benchflip reconcile examples/verified.csv reviewed.json
```

`publish` writes a local file. The owner can use `reconcile` to check the shared facts against the original CSV. For a portable report, run `python review/card.py reviewed.json report.html`.

To inspect both hypothetical tables, run `benchflip twins review/before.json -o hypothetical.json`. For decimal scores, custom omission limits and protected tasks, see the [full-table auditor](Reference.md).

## What could invalidate the conclusion?

A missing task, a different scoring rule or an incorrect answer can change the result. The checker verifies what follows from the supplied facts. It cannot authenticate them. An overtake establishes that the original leader can lose first place. Another system might also beat it. The calculation gives no probability of that happening.

We chose this policy and question order after inspecting the snapshot. One answer suffices here. The worst case for its initial counts is eleven. Group totals can disclose individual results too. With a known roster, extreme totals alone reveal 27 cells in this example.

## Reproduce the checks

```sh
python -B validate.py --ui
python -B tests/check_deletions.py
```

The first command rebuilds the offline demos and compares the Python and JavaScript checkers. The second enumerates legal omissions on 2,028 small tables with a unique leader. On Linux with Google Chrome on PATH, run `python -B tests/chrome.py screenshots` to check all four pages at 390, 820 and 1440 pixels.

## Contribute or get help

- **Researchers** can [challenge a verdict](https://github.com/alebgl77/benchflip/issues/new?template=replication.yml), inspect [108 pair comparisons and prior work](review/POSITION.md) or [cite the software](CITATION.cff).
- **Engineers** can [add a small test or a harness fixture](CONTRIBUTING.md). Check [the change history](CHANGELOG.md) before upgrading. The source version is 0.3.0 and the review format is `benchflip/1`.
- **Users** can [get help](.github/SUPPORT.md) or [report a sensitive issue](SECURITY.md). Keep private rows and traces out of public issues.

## License and data credits

The original code and synthetic examples use [Apache-2.0](LICENSE). The Python wheel contains the audit software. The repository also contains third-party data, summaries and offline demos with separate terms. Check the [notice](NOTICE) and [source notes](research/SOURCES.md) before redistributing them.

The SWE-bench team and leaderboard contributors supplied the original results under [CC BY-NC 4.0](https://github.com/SWE-bench/swe-bench.github.io/blob/3e09d1e57cdad5ac3aa2ff55bd38786d2e08ce4e/LICENSE). We filtered two cohorts, grouped task results by repository and computed the examples. [Source revisions and other datasets](research/SOURCES.md) · [Multiverse license](examples/LICENSE-multiverse.txt)
