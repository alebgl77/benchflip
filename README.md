# BenchFlip

**How many tasks would it take to overturn first place?**

BenchFlip checks whether a rival can overtake the leader if the same disputed tasks are removed for everyone. Start with group totals. If the counts leave room for both outcomes, BenchFlip gives you a yes/no question to ask the data owner.

[Download the demo and source (ZIP)](https://github.com/alebgl77/benchflip/archive/refs/heads/main.zip) · [Check the evidence](review/after.json) · [Read the proof](review/METHOD.md) · [Run the tests](#reproduce-the-checks)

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

## Check it in 30 seconds

Extract the ZIP, open `review/BenchFlip-Review.html` in your browser and choose **Reveal the archived answer**. The reader runs offline in English or French. It contains the group counts and one archived answer. It has no task IDs or individual scores.

Or run the standalone checker with Node.js 22 from the repository root.

```sh
node review/check.cjs review/before.json
node review/check.cjs review/after.json
```

The first result is `undetermined`. The second is `vulnerable`. A third outcome, `stable`, rules out a strict overtake under the chosen policy. A tie after omission does not count. The original leader must be unique.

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

The first command rebuilds the demos and compares the Python and JavaScript checkers. The second enumerates legal omissions on 2,028 small tables with a unique leader. On Linux with Google Chrome on PATH, run `python -B tests/chrome.py screenshots` to check all three pages at 390, 820 and 1440 pixels.

**Independent replication wanted.** Pick an unseen binary suite, fix the groups and budget, then compare the final public verdict against a separate exhaustive search on the full table. A single conflicting definite verdict is a bug. [Replication steps](review/REPLICATE.md) · [Related work and all 108 pair comparisons](review/POSITION.md) · [CI runs](https://github.com/alebgl77/benchflip/actions/workflows/audit.yml)

## Data credits

The SWE-bench team and leaderboard contributors supplied the original results under [CC BY-NC 4.0](https://github.com/SWE-bench/swe-bench.github.io/blob/3e09d1e57cdad5ac3aa2ff55bd38786d2e08ce4e/LICENSE). We filtered two cohorts, grouped task results by repository and computed the examples. [Source revisions and other datasets](research/SOURCES.md) · [Multiverse license](examples/LICENSE-multiverse.txt)
