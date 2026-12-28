# Analysis specification

This is a retrospective robustness check designed after seeing the leading four systems on Verified. It is neither a preregistration nor a fresh replication. Before computing the exhaustive sweep we fixed the following analysis.

- For each of Verified and Multilingual, enumerate all 330 unordered sets of four of the 11 systems. Each set is treated as its own leaderboard. Keep the original repository labels.
- Release anonymous three-way histograms for every triple among the four by repository, preserving exact counts. Release no row links. Consider all compatible nonnegative integer tables.
- For each quartet, count matched-project four-way single-task switches at the score upper bound. Compare the observed count to sharp endpoints. Record whether the four-way table varies, whether the count varies and whether zero and positive counts are both possible.
- Repeat with all tasks pooled as a sensitivity check. Pooling both relaxes the release and removes the project constraint on the final slot. Results measure the combined change.
- Keep negative results. The quartets overlap and are not independent samples. No hypothesis tests or population inference.
- The external time-series matrix is a separate check on the numeric engine. Do not turn its decimals into binary observations to obtain a better result.
