# A blind check on a new benchmark

Use a small binary suite where the data owner can inspect every permitted subset. The published SWE-bench example is a development case. Use fresh data for this test.

1. Record the code revision, task roster, equal weighting, fixed grades, group definition and omission budget before checking results. Require a unique initial leader. Keep the budget below the number of tasks.
2. Have the data owner verify that each system faced exactly the same tasks once. Withhold one score in a separate copy and confirm that the incomplete CSV fails. An entirely absent row requires checking the roster outside One Ticket.
3. On the complete data, use `python -m oneticket publish scores.csv --budget 3 -o start.json`, replacing 3 with the agreed budget. Send only the JSON to the reviewer. Check first that group names, counts and any implied cell values may be disclosed.
4. The reviewer runs `node review/check.cjs start.json` and records the verdict. If unresolved, the data owner runs `python -m oneticket answer scores.csv start.json -o step1.json`. Continue from the latest packet. Record the first settled verdict and number of answers before sharing any full-table result.
5. Separately enumerate all subsets of up to the agreed budget with distinct groups. For each subset, discard those same tasks for every system and sum retained successes. Record whether any rival ever strictly exceeds the initial leader. Keep this implementation separate from One Ticket. An initial tie is outside the protocol.
6. Compare the two records. A mismatch on a definite verdict fails the test. A tie alone is insufficient. If possible, reduce any failure to a synthetic example with no confidential data.

Report the revision, task and group counts, number of systems, initial gap, budget, number of questions, final verdict, exhaustive result and any discrepancy. Include time and bytes exchanged if measuring cost. Do not post restricted task data. An independent result on one suite is evidence about that suite only.
