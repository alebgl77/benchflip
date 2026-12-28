# How much of a leaderboard must be published to audit a four-way switch?

Research note · 28 December 2026 · retrospective results · no external peer review

## 1. Question and observable

A row contains binary successes for several systems and a group such as a repository. A switch consists of a common set of rows S and four distinct outside rows in the same group. Adding just one of the four rows to S makes its assigned system the sole winner. All four resulting panels have the same number of rows from every group. We count unordered cores with their four winner-indexed choices. If two options yield the same winner on the same core they count as different constructions. Each realized panel is a subset of real tasks. The alternative histograms below are mathematical completions of aggregate summaries.

We distinguish three objects. The deletion threshold is the minimum number of rows to remove from the complete table to change a conclusion. A protection set is a smallest set that cannot be removed if the conclusion is to survive all allowed omissions. The four-way switch count asks how many related selections can support four different unique winners. Conflating them would give the wrong interpretation.

## 2. Exact count at the score ceiling

Let a ≥ b ≥ c ≥ d be the four largest full scores on n rows, with fifth score strictly below d when present. The order of tied columns is fixed. With one additional binary row, each potential sole winner must already be tied for first on S. Each needs a success outside S, so the tie is at most d−1. Outside S there must be at least a−d+1 successes for A, plus three distinct misses for A that let B, C and D win individually. Thus

**|S| ≤ n − (a − d + 4).**

If a fifth score is below d−4, the original leader retains at least d−4 at that ceiling. This excludes outsiders from any switch at the ceiling or above. Otherwise our claim concerns the designated top four. The recorded Verified data give 490. At equality the core score is d−1 and every outsider has full score at most d−1. Adding a pivot produces a sole winner with d successes.

Use patterns ABCD in that order. A pivot group must contain 1000, 0100, 0010 and 0001. Let \(h_{g,p}\) be group counts and \(h_p\) their sums. The number of ways to choose four pivots is

\[
P=\sum_g h_{g,1000}h_{g,0100}h_{g,0010}h_{g,0001}.
\]

Write \(G=a-d,\ X=b-d,\ Y=c-d\). After reserving the four pivots, exactly G more omissions are possible. Each must be a success for A and a miss for D. B and C must lose X and Y successes. If j rows are 1110, the other three counts follow uniquely. Every pivot group gives the same number F of choices.

\[
F=\sum_j {h_{1000}-1\choose G-X-Y+j}
{h_{1100}\choose X-j}{h_{1010}\choose Y-j}{h_{1110}\choose j}.
\]

Use only valid binomial arguments. If P is zero, the result is zero. Otherwise **W = P F**. Equality is constructive. Any positive term yields four winning panels, each missing the G fixed rows plus the three unchosen pivots. The code rescored a witness across the full leaderboard. A zero at the ceiling alone says nothing about smaller cores.

## 3. Exact identification from anonymized histograms

For each group release all four eight-cell histograms obtained by dropping one of A, B, C and D. Order the remaining three bits lexicographically from 000 to 111. No task IDs are supplied. The release includes the top-four names in score order and the fifth score when applicable.

If h and h′ agree on every triple, the difference on any two four-bit patterns differing in one bit must sum to zero. The four-dimensional cube is connected, so every difference equals a common integer offset times the sign \(s_p=(-1)^{|p|}\). Conversely any such shift preserves all four histograms. Nonnegativity is necessary and sufficient. Around an observed table the offset lies between minus the smallest even cell and the smallest odd cell, inclusive.

The reader does not need any observed table. Start with cell 0000 set provisionally to zero. Propagate neighboring values using their known sums. Check every projected count, then intersect the integer bounds and any extra disclosed all-pass count. Invalid releases are rejected. This step uses classical marginal-table geometry. The question here is what happens to W over the resulting set.

**Sharp endpoints.** Each group has an independent feasible offset. Starting from each lowest feasible table, let z be the sum of offsets. The global histogram and hence F depend only on z. For a group g and offset x, let \(p_g(x)\) be its four-pivot product. Retain only the minimum and maximum achievable sum of pivot products at each z. The update for the minimum is

\[
L_i(z)=\min_x [L_{i-1}(z-x)+p_i(x)].
\]

Use the same recurrence with maximum for U. Multiply each endpoint by the nonnegative F(z), then minimize or maximize across z. Every transition corresponds to a feasible table, and all feasible tables occur. The endpoints are sharp. Interior integers need not be attainable. Up to 4,096 compatible histograms the program lists the full support. Larger products use this recurrence. For total offset width R, the convolution uses O(R+1) numeric states and at most O((R+1)²) transitions after fixed groups are separated. Evaluating F also takes up to O((R+1)(G+1)) binomial terms. These counts ignore arbitrary-precision arithmetic cost.

## 4. What the public cohort proves

In Verified, only Django has a free offset. Of 12 × 4 × 8 = 384 released counts, every one remains identical under all three completions. The marginal constraints are dependent. These are 384 entries, not independent observations.

| Django successes shared by all four | Eligible pivot groups | Fixed choices per pivot group | W | Distinct cores |
| ---: | ---: | ---: | ---: | ---: |
| 158, hypothetical | 144 | 276 | 39,744 | 25,344 |
| 159, observed | 30 | 115 | 3,450 | 3,450 |
| 160, hypothetical | 0 | n/a | 0 | 0 |

[Independent enumeration](check_worlds.py) forms the six fixed omissions first and then lists all pivot choices. It counts distinct cores independently. The observed score vector starts at (384,379,379,378). The next score is 364. The four leaders tie at 377 on the shared core and one rises to 378 on each variant.

**A stronger release still fails.** [Explicit counterexamples](check_pairs.py) flip one focal column on eight or ten hypothetical Django records. They preserve every 2×2 pair table for all 55 pairs among eleven systems in each repository, in addition to all four focal triples. The three W values survive intact. This proves exact support for this enriched release as well. It does not preserve every mixed triple.

**A falsification boundary.** If all 165 triples among the eleven systems are supplied by repository, both counterfactuals become impossible here. [Auxiliary-system check](check_auxiliary.py) enumerates feasible splits of each Django cell. For an auxiliary system E, the mixed triples give the number of E successes with any two named leading bits equal to zero. Choosing five cells of weight zero or one then fixes every remaining cell by subtraction. At 160 there is no valid split for the sixth system. At 158 the ninth and tenth systems each admit individual splits but their joint cells cannot match the supplied mixed triples. The observed data witness feasibility at 159. This proof is specific to the recorded cohort and does not recover row identities.

**Minimal extra disclosure for this example.** One count, Django 1111, fixes the remaining offset. The three values of W are distinct, so any fixed-length message identifying W for all three completions needs at least three symbols, or two bits. An encoding of 158, 159, 160 as 0, 1, 2 attains this. One bit suffices for the yes/no question alone. This statement concerns additional information conditional on these particular summaries. There is no general two-bit guarantee and no privacy guarantee.

## 5. An impossibility example for any number q ≥ 4 of contenders

Take one group and all q-bit outcomes of even parity in one table, odd parity in another, once each. Every projection onto any q−1 columns contains every pattern exactly once on both sides. Append two identical additional records to both tables, one solved exactly by A and B and the other exactly by A and C. Both now have the same unique leader A. All proper marginal tables remain equal.

The even table contains no row solved by exactly one system, so a q-way single-slot switch is impossible at any size. In the odd table, reserve the q singleton rows as pivots and omit both appended records. The remaining core ties all systems. Each reserved row picks its own unique winner. The core has size n−q−2, attaining the upper bound by the same counting argument as Section 2. The parity construction is classical. The application to the exact switch property is the proposed claim. Tests independently instantiate q from 4 to 9. The implemented count solver targets q=4.

## 6. Deletions and required rows

For an incumbent A and opponent B, let each gain equal the original per-case A−B gap, reversed for a loss metric. Dropping that case removes exactly this much of the initial total margin. For an at-most budget and disjoint group caps, negative gains never help. Within each group take the largest positive gains up to its cap, merge them in descending order, then take prefixes. An exchange within a group replaces any chosen smaller gain by an available larger one. An exchange across groups uses the truncated lists. Each prefix is therefore optimal for its size until the final usable positive gain. Always leave at least one row. The first prefix strictly exceeding the margin is the threshold, or the first reaching it if ties count as failures. Minimize across challengers. For m systems and n rows this costs O(m n log n) time in the worst case.

For binary data and a fixed must-keep set, the worst loss against rival j is the smaller of the budget and the sum of group-capped counts of unlocked A-only successes against j. The solver in [protect.py](../benchflip/protect.py) keeps the least cost for each vector of capped counts, its multiplicity, intersection, union and one representative. Future feasibility depends only on those counts. The graded solver enumerates all inclusion-minimal adverse subsets within the budget, then searches hitting sets. Over-budget computations abstain. At six omissions with ties allowed on Verified, minimum must-keep sizes are 10, 24 and 36 at caps one, two and unlimited. This is conditional sensitivity to a choice of policy. It is not a recommendation to choose tasks based on the winner.

## 7. Stress tests and limits

| Cohort and rule | Quartets | Ambiguous four-way histograms | Ambiguous W | Both zero and positive W possible | Observed W positive |
| --- | ---: | ---: | ---: | ---: | ---: |
| Verified, by repository | 330 | 284 | 109 | 75 | 113 |
| Multilingual, by repository | 330 | 0 | 0 | 0 | 0 |
| Verified, pooled | 330 | 330 | 133 | 116 | 118 |
| Multilingual, pooled | 330 | 330 | 144 | 128 | 113 |

Each quartet is treated in isolation. The sweep conditions only on its four triples by group. Pooling also changes the allowed pivot groups. It is a sensitivity comparison, not a causal effect of disclosure. See [the full results](quartets.csv). Systems and rows overlap.

On ten recorded MMLU-Pro trials of four systems with 2,000 items each, the count is ambiguous in ten, existence in one (trial index 4), and actual W is positive in all ten. [Independent enumeration](verify_repetition.py) checks all 169,028 compatible domain histogram combinations across trials. These are not independent observations. [Multiverse](../examples/MULTIVERSE.md) tests graded omission thresholds separately and does not validate the binary theorem.

The analysis is retrospective. Benchmark composition, a single archived attempt on SWE, and post-selection all limit predictive interpretation. No result assigns likelihood to a compatible completion. No priority or externally validated novelty claim is made.
