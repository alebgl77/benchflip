# Contribute to BenchFlip

A six-row counterexample can be more useful than a large pull request. Start with a case where you know exactly who can overtake whom.

## Pick a first contribution

| If you know… | Try this | A useful result includes |
| --- | --- | --- |
| Evaluation methods | [Run a blind comparison](review/REPLICATE.md) on your own small suite. | A separate recount, the frozen policy and the verdict recorded before unblinding. [Submit a result](https://github.com/alebgl77/benchflip/issues/new?template=replication.yml) even if the outcome is inconclusive. |
| Python or JavaScript | Add a tiny case that one checker might misread. | Input, expected status or rejection, and the test that catches the difference. Start with [Python](tests/test_publish.py) and [JavaScript](review/test.cjs). |
| An evaluation harness | [Propose an adapter](https://github.com/alebgl77/benchflip/issues/new?template=adapter.yml) for one saved run. | A synthetic fixture, exact aggregation rule and one input that must be refused. |
| Technical writing | Run the [quickstart](README.md) from a fresh checkout. | The first step that was ambiguous, the command you tried and the wording that helped. |

Check [open issues](https://github.com/alebgl77/benchflip/issues) for existing work. For a protocol or scoring change, sketch the smallest example and its expected failure before building a new API.

## Work locally

Start from a branch of the latest `main`. Run from the repository root with Python 3.10+ and Node.js 22. The Python runtime uses only the standard library.

```sh
python -B examples/check_integration.py
python -B validate.py --ui
python -B tests/check_deletions.py
```

The first command is a quick check. The second includes it and rebuilds the offline demos. For browser changes, GitHub Actions also checks the pages in Chrome on Linux. See the [test notes](tests/README.md).

- **Verdict changes** need a small failing example, a direct recount and agreement across affected readers. A tie must never become a strict overtake.
- **Packet changes** need compatibility cases for `benchflip/1` or an explicit proposal for a new version. Include a malformed input.
- **Demo changes** belong in the source files. Rebuild the generated HTML, inspect the diff and check English and French.
- **Data changes** need provenance, permission to redistribute and a processing record. Prefer invented rows. Keep confidential data, prompts, model traces and credentials out of git and issues.

## Send a focused pull request

Describe the decision that changes for the user. Link the smallest reproducer, show the result before and after, and list the checks you ran. Call out anything untested. Documentation-only fixes can explain how the affected links and examples were checked.

The maintainer reviews scope, test evidence and data rights before merging. Changes to the review rule need a method update and a separate oracle. The [roadmap](ROADMAP.md) lists the evidence needed for larger milestones. No fixed response time is promised.

Submit only work you are entitled to share. Original code and synthetic example contributions use the [project license](LICENSE). Keep third-party terms and credits intact. Follow the [code of conduct](CODE_OF_CONDUCT.md). Report sensitive problems through the [security policy](SECURITY.md).
