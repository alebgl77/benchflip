# Can you make the reviewer get it wrong?

You choose a six-task benchmark. Record the answer yourself. A reviewer gets three pairs of pass counts, then at most two yes/no answers. Compare the predictions only after the reviewer has committed to a verdict.

**No installation for the person setting the challenge.** Use invented data. The issue and its replies are public. Even totals can reveal individual outcomes.

## Set the challenge

1. Draw six rows on paper in three groups of two, in order g1, g2 and g3. Give systems A and B a pass or fail on each row.
2. Make A lead by exactly one pass overall. In at least one group, give each system one pass. Keep the six rows to yourself.
3. Can B finish strictly ahead if up to two rows are removed from both systems, at most one per group? Recount all **19** choices. There is one empty choice, six singles and twelve allowed pairs. A tie does not count. Record the verdict and the number of strict overtakes privately.
4. [Send only the three pairs of counts](https://github.com/alebgl77/benchflip/issues/new?template=blind.yml). Use `A,B` for each group in order. Withhold your recount, rows and any hint about the answer.
5. Answer just the overlap question the reviewer asks. If another is needed, answer that one too. Wait for the reviewer to post a definite verdict, their commit and the transcript before disclosing your count.

After the prediction, post your own result in the same thread. If you want others to reproduce your comparison, share your **synthetic** rows and calculation then. Explain how you computed it and any relationship to the project. If there is a discrepancy, keep both original answers visible.

## Review a challenge

Use a clean checkout and Node.js 22. Record the commit. The following is a practice run. Use the actual counts and answers from the challenge in place of these values.

```sh
node review/blind_review.cjs 1,0 1,1 1,1
node review/blind_review.cjs 1,0 1,1 1,1 no
node review/blind_review.cjs 1,0 1,1 1,1 no yes
```

When `status` is `undetermined`, ask the exact question returned. Append the answer in order and run again. Stop at `stable` or `vulnerable`. Publish the exact command, tool revision and verdict before requesting the owner's result. Exit zero means the inputs were accepted. The JSON `packet` can be replayed with [check.cjs](check.cjs).

## What counts as evidence?

A fresh case tests whether someone else can reproduce the rule and operate the review protocol. Every eligible six-row binary table is already covered by the [exhaustive software test](test_blind.cjs). A blind challenge here does not establish generalization to large benchmarks. Replaying a visible example is practice. For broader evidence, [choose a new suite and freeze the policy](REPLICATE.md).

[See the evidence criteria](../EVIDENCE.md) · [Report a finished comparison](https://github.com/alebgl77/benchflip/issues/new?template=replication.yml)
