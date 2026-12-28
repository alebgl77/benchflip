# One Ticket

**How many benchmark rows can disappear before a different system takes the lead? Can a reader check that claim using only the summaries you publish?**

One Ticket audits a completed score matrix. It operates offline with exact integer comparisons. It needs neither a model endpoint nor training data.

[Open the bilingual CSV auditor](ui/One-Ticket-Audit.html) · [Replay the original 491-task example](classic/index.html) · [Methods and proof](research/METHODS.md) · [Prior work](research/PRIOR-ART.md)


## Try it in a minute

Download the archive and extract it. Open `ui/One-Ticket-Audit.html` in a modern browser or run the commands below from the extracted directory with Python 3.10+. The browser uses JavaScript and accepts CSV. Python needs only the standard library and supports the entire research workflow.

```sh
python -B -m oneticket audit examples/verified.csv --budget 6 --cap 1 --locks
python -B -m oneticket verify examples/verified.csv research/audit.json
python -B -m oneticket switch examples/verified.csv
python -B -m oneticket identify research/triples.json
python -B -m oneticket identify research/plus-one.json
```

The last two calls read aggregate counts only. The first permits **0, 3,450 or 39,744** four-way switches at the maximum common core size. Adding a single count, **159**, pins the answer to **3,450**. Only the middle count is observed. These are constructions, each defined by a common core and one additional task per potential winner. Multiple constructions can share the same core.

## Bring a table

Each row has equal weight and identifies the same case across systems. Use UTF-8 CSV, TSV, a JSON array of objects, or JSON Lines with identical keys. Scores may be negative or fractional. Fields `task` and optional `group` are strings. Other columns are system names. Group labels define a partition. Without them the whole table is one group.

```csv
task,group,System-A,System-B
case-1,search,0.9,0.1
case-2,search,0.7,0.4
case-3,math,0.2,0.8
```

```sh
python -B -m oneticket audit scores.csv --budget 1 -o audit.json
python -B -m oneticket verify scores.csv audit.json
```

For this example A leads by 0.5 in total. Removing case-1 gives B a 0.3 lead. A is vulnerable with budget one. Scores are parsed as exact decimal strings, including scientific notation. The parser rejects missing cells, duplicate keys, repeated task identifiers, nonfinite numbers and precision or absolute decimal scales above 60. Keep identifiers nonempty, printable, trimmed and at most 512 characters. Never encode missing outcomes as failures without an explicit scoring rule.

## What each command establishes

| Command or option | Meaning |
| --- | --- |
| `audit` | Minimum number of rows whose joint removal lets any challenger strictly exceed the unique initial leader. The new lead can be shared. |
| `--budget K` | Assess stability for up to K omissions, always retaining at least one row. Default 1. The minimum is calculated even when greater than K. |
| `--cap C` | At most C omitted rows in each group. No default cap. A zero cap forbids every omission. |
| `--lower` | Smaller values win, for example per-case error or latency. |
| `--ties-fail` | Count a new tie for first as failure. An initial tie produces an abstention in either mode. |
| `--locks` | Minimum number of rows that must stay to prevent all such changes within the budget. Reports one optimal set, how many exist, their union and intersection. |
| `--gate` | Exit 3 on vulnerability, baseline tie or incomplete requested protection. Invalid input exits 2. Without the flag a completed audit exits 0 even if vulnerable. |
| `verify` | Recompute a CLI audit from its recorded options, compare the whole JSON and input SHA-256. A match confirms reproducibility under those options. It provides no authentication of the author, policy or input. |
| `switch` | Binary only. Count four-way switches at the score ceiling, give one example when attainable and calculate what triples alone identify. |
| `release` | Publishable-format aggregate JSON with no row IDs. Retains system and group names. Add `--reveal GROUP` to include its all-four success count. No data are uploaded. Aggregation alone provides no privacy guarantee. |
| `identify` | Use the released triple histograms alone to bound the switch count. Endpoints are attainable. The full set is listed for up to 4,096 compatible histograms. |

All CLI totals and gaps are scaled integers. Divide by `scale` for sums and by the retained row count again for means. Use arbitrary-precision integers to read large counts. `worst_remaining_gap` is a signed difference of sums at the most adverse allowed deletion for each opponent. `minimum: null` with `status: exact` in a deletion audit means no permitted strict reversal (or tie under the chosen rule) while retaining a row. A tied baseline returns `stable: null`. The JSON export from the browser has a separate, presentation-oriented schema. Use CLI output with `verify`. Output files are created exclusively to prevent overwriting prior reports.

## Scope and interpretation

- The general audit supports complete, fixed, aligned scores with a shared unweighted mean or sum. It can audit accuracy, rewards, per-task losses and stored per-item rates. Corpus F1, AUC, medians, Elo, fitted Bradley–Terry scores, unequal denominators and missing-outcome mechanisms need different estimators. Never reinterpret a nonlinear metric as a mean of its components.
- The four-way analysis is restricted to 0/1 outcomes where 1 is a success, up to 6,000 rows, with the first four systems by total. A tie with fifth place is rejected. The four pivot choices must belong to the same group. A zero count at the ceiling leaves smaller cores open. The group cap in a deletion audit and matched group sizes in the switch experiment are different constraints.
- Protection is exact where reported. Large graded searches and binary state explosions return `status: limit` with null protection fields. The primary threshold remains valid. The binary solver has work, memory-proxy and soft time limits. Reproduction of a timeout can vary by machine.
- Deliberately finding adverse selections after observation is a stress test. Lock sets diagnose dependence on particular rows. Freezing whichever cases favor the current winner would bake that preference into the evaluation. Set the policy before collecting fresh scores.
- Results describe recorded outcomes. This package performs no inference, so it cannot establish upstream cache conditions, data contamination, sampling uncertainty, transfer to future systems or manipulation by benchmark maintainers.

## Reproduction and integration

```sh
python -B validate.py
python -B validate.py --ui
python -B performance.py
```

The full validation also requires Node.js, tested with version 22. It rebuilds the three HTML files, checks byte equality and compares Python and JavaScript. The included workflow runs the full check when installed in a GitHub repository. It has not been run remotely. From a checked-out project, CI can also use the following policy check, with a budget chosen in advance.

```sh
python -B -m oneticket audit examples/verified.csv --budget 5 --gate
```

[Data and exact revisions](research/SOURCES.md) · [Full sweep](research/quartets.csv) · [Graded external control](examples/MULTIVERSE.md) · [Future study protocol](research/PROTOCOL.md)
