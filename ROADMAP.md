# Give every leaderboard a way to challenge first place

Imagine reviewing a pull request that removes 18 disputed tasks. Before merging it, you can see which comparisons change, which stay open, and which single fact would settle the next one. You can replay the result after the leaderboard changes and without access to the models.

**The goal for 1.0 is a claim an outside team can check with its own software.** A leaderboard should be able to publish a small file alongside its scores. A reader should be able to challenge the ranking even if the publisher retires its site.

[Try the current CLI](INTEGRATION.md) · [Run a blind check](review/REPLICATE.md) · [See the evidence](EVIDENCE.md) · [Propose a change](CONTRIBUTING.md)

## Available today

The 0.3.0 source tree reads aligned scores, builds a `benchflip/1` review file and checks it in Python or JavaScript. For an unresolved claim, `twins` can produce two hypothetical tables with identical published facts and opposite verdicts. The [six-task exercise](examples/check_integration.py) checks both outcomes against direct enumeration.

Public review assumes equally weighted binary outcomes, a unique initial leader and at most one removal per group. The [full-table auditor](Reference.md) supports a different set of policies. Publishing a review file for arbitrary metrics remains an open problem.

## What earns the next release

These are proposed milestones. The acceptance tests below decide when each is ready. Integrations are targets and imply no upstream endorsement.

### 0.4 · Let someone else choose the test

**Question.** Can a reviewer predict the outcome of an unseen benchmark from the evidence a publisher can share?

- Collect three blind checks from at least two independent teams. Include a stable case and a strict overtake. Preserve any disagreement alongside the successes.
- Freeze the grouping, removal limit, benchmark revision and recount procedure before revealing the verdict. Record every question, including an unanswered one.
- Publish a small set of synthetic input files with expected results, rejection cases and a standalone checker contract. A new implementation must be able to run the cases without installing BenchFlip.

**Exit test.** Every definite verdict agrees with the separate recount. A single reproducible conflict blocks the milestone until explained and covered by a regression test. A lack of evidence stays visible as `undetermined`.

[Take the blind challenge](review/REPLICATE.md) · [Report a discrepancy](https://github.com/alebgl77/benchflip/issues/new?template=replication.yml)

### 0.5 · Catch a change of winner during code review

**Question.** Did the ranking change because the scores changed, because the task list changed, or because somebody changed the rules?

- Prototype importers for [lm-eval](https://github.com/EleutherAI/lm-evaluation-harness) and [Inspect](https://github.com/UKGovernmentBEIS/inspect_ai) from saved per-item results. Refuse missing rows, mixed runs and incompatible scoring rules. Reproduce the upstream score before auditing it.
- Produce a local before/after report with distinct sections for roster, grades, policy and the verdict. If two revisions cannot be compared, show the first reason and stop.
- Run the comparison in a sample pull request with read-only permissions. Keep row-level inputs out of the report, job summary and uploaded artifacts.

**Exit test.** Replay a pinned binary run from each harness. A deliberately reweighted score must fail import. A policy-only change must never appear as an improvement in the model.

[Propose a fixture for one harness](https://github.com/alebgl77/benchflip/issues/new?template=adapter.yml)

### 0.6 · Put a limit on what the reviewer can learn

**Question.** What is the least information a publisher can release before the next answer costs too much?

- Show which individual results are already forced by the reported counts. Preview what another answer reveals when combined with earlier releases.
- Let the owner refuse a question, protect a group and cap the number of answers. Return an explicit unresolved result when the available facts run out.
- Compare question policies on held-out suites. Track answer count, bytes, inferred cells and time to a decision separately. Keep hindsight strategies in a separate analysis.

**Exit test.** For small tables enumerate all compatible completions and compare inferred cells with the preview. Replay two individually ambiguous reports that reveal a cell together. Include cases where the only sound choice is to stop.

### 1.0 · Publish a portable review protocol

The adoption target is **three independently maintained leaderboards** publishing replayable evidence and **one verifier maintained outside this repository**. Count only linked, reproducible deployments that opt in to attribution.

Freeze the file semantics, error behavior, migration rules and conformance cases. Archive the checker, evidence and policy together. The outside verifier must agree on valid cases, reject malformed ones and identify unsupported versions without guessing. An offline reader must be able to reconstruct the claim on a clean machine.

## Research beyond the binary case

| Research question | First experiment | What would rule out the proposed approach? |
| --- | --- | --- |
| Can a reviewer handle weighted scores without seeing each task? | Use small integer weights and enumerate compatible tables. | Two completions violate a claimed bound. |
| Can removals respect overlapping categories, such as language and repository? | Compare exact solutions on tiny crossed groups with the one-group rule. | The reduction admits a forbidden subset or rules out a valid one. |
| Can an unresolved result explain exactly what evidence is missing? | Ask a third party to distinguish two opposite completions and name the first distinguishing fact. | The explanation depends on a hidden row or silently changes the policy. |

A new policy needs its own proof, small exhaustive oracle and failure cases before it can return a definite verdict. Existing `benchflip/1` files must keep their meaning.

## How to change the order

Open a [proposal](https://github.com/alebgl77/benchflip/issues/new?template=adapter.yml) with the decision you need to make, a synthetic example and a failure you need the tool to catch. Correctness defects come first. Next come independent checks and integrations someone can reproduce. A public deployment earns a place in the [evidence record](EVIDENCE.md) only with permission and a way to check it.
