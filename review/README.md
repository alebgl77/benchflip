# Review a claim

![The owner keeps task scores in a CSV. The reviewer receives totals and a removal limit in JSON and can request a yes or no answer.](review-protocol.webp)

Open [BenchFlip-Review.html](BenchFlip-Review.html) locally and choose **Reveal the archived answer**. To check the same evidence without the interface, run these commands from the repository root.

```sh
node review/check.cjs review/before.json
node review/check.cjs review/after.json
```

The [first file](before.json) gives the group totals. They leave the outcome `undetermined`. The [second file](after.json) adds one answer about Django. The verdict becomes `vulnerable`.

[Follow the decision](django-decision.gif) · [Trace the JSON exchange](review-exchange.gif) · [Read the proof](METHOD.md) · [Replicate on a new benchmark](REPLICATE.md)
