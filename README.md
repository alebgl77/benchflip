# BenchFlip

**How many tasks would it take to overturn first place?**

BenchFlip checks whether a rival can overtake the leader if disputed tasks are removed for everyone. Start with group totals. When the answer is uncertain, the tool tells you exactly what to ask.

## Six tasks out of 500

Claude 4.5 Opus solved 384 tasks. Gemini 3 Flash solved 379. Remove six tasks that only the first of the two solved and the score becomes **378 to 379**.

There’s a catch. The same tasks must come out of every system’s score, and each must come from a different repository. Do six such tasks exist?

[Download the demo and source (ZIP)](https://github.com/alebgl77/benchflip/archive/refs/heads/main.zip) · [Check the evidence](review/after.json) · [Read the proof](review/METHOD.md) · [Run the tests](#reproduce-the-checks)

## One question settles this case

The [SWE-bench Verified snapshot](research/SOURCES.md) covers 500 tasks, 11 systems and 12 repositories. All systems used mini-SWE-agent 2.0.0 on the 17 February 2026 leaderboard. The two systems above used the high setting.

| Evidence available to a reviewer | What follows |
| --- | --- |
| A five-task lead | Five omissions can at most produce a tie. |
| All 132 system-by-repository pass counts | Five repositories guarantee a qualifying task. Up to eleven could have one. |
| Did Opus solve at least one Django task that Flash missed? **Yes.** | Django supplies the sixth repository. Flash can finish ahead of Opus on the remaining 494 tasks. |

Django looks like an unlikely place to ask. Flash won there, **185 to 182**. The totals hide which tasks the two systems solved in common.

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
benchflip reconcile examples/verified.csv reviewed.json
```

`publish` writes a local file. Give the reviewer the JSON and keep the full CSV with the data owner. Repeat the answer step with the latest JSON until the verdict is settled. For a portable report, run `python review/card.py reviewed.json report.html`.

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
