# Repeated non-code check

Fixed after the SWE sweep and before running this analysis on the ten recorded MMLU-Pro trials. An earlier exploratory project had already used these data for a different question, so this is not a blind replication or formal registration.

Use all four systems, 2,000 items and k = 0 through 9, separately. Group by reported domain. Keep raw correctness bits, score each task once. Compute the observed number of matched-group single-slot switches at the score ceiling, and its sharp lower and upper bounds from anonymous triple counts. Report the full distribution by trial and whether existence is identified. No pooling, retuning, moving the ceiling or dropping subjects. These ten trials reuse the same items. We do not treat the counts as independent or assign probabilities to the compatible tables. No model calls.
