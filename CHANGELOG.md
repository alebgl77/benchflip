# Change history

## Unreleased

- Added a WorkBench Revisited replay for two selected comparisons and a sweep over all model pairs. The source archive stays upstream.
- Added a six-task blind challenge, a reviewer command and a direct recount of all 480 eligible tables.
- Added a synthetic six-task CLI check with a direct recount and included it in `validate.py`. Both outcomes start from the same public counts.
- Documented `review --gate`, the packet fields, the replication procedure and the roadmap. Added issue forms and contributor guidance.
- Identified the original code and synthetic examples as Apache-2.0. Declared SPDX package metadata and removed the data-bearing README from wheel metadata. Source builds now require setuptools 77.0.3 or later. Runtime dependencies are unchanged.
- The verdict rule and `benchflip/1` format are unchanged.

## 0.3.0 source baseline

The [CLI and offline review tools](https://github.com/alebgl77/benchflip/pull/1) support aggregate review, question answering and source reconciliation. [The download link](https://github.com/alebgl77/benchflip/pull/2) and [illustrated walkthrough](https://github.com/alebgl77/benchflip/pull/3) document the six-removal example.

This baseline describes the [source revision](https://github.com/alebgl77/benchflip/commit/9e773d448ed30297b217fe2dff864db86ddb71da). Use the exact commit when reproducing a result. A source version does not imply a package registry release.
