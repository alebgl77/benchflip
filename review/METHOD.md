# How little more does a reviewer need to know?

## Scope

Take a complete, fixed, binary system-by-task matrix with a unique original winner. Every row has the same weight and belongs to one group. At most K common rows may be removed, at most one per group. Keep at least one row. Ask whether **any** challenger can strictly overtake the original leader. A tie does not count. A successful challenger need not itself be the sole winner. This is an existence question, not a frequency estimate.

A maintainer shares only system names in order, each group label, group size and pass totals in that order, K and optionally named yes/no answers. Each answer concerns one group and one challenger. It says whether the leader passed at least one case that challenger missed there. The unit of cost is a named Boolean answer. The count excludes the base report, identifiers and channel overhead. No claims of a globally minimum encoding.

## Sharp public test

Write a and b for the group's leader and rival pass counts, n for its size. The number of leader-only passes lies in the sharp interval

\[
[\max(0,a-b),\min(a,n-b)].
\]

The question is forced yes if a>b. It is forced no if a=0 or b=n. Otherwise both answers are feasible. One common construction suffices for every combination of free answers, even across different rivals. Within each group place the leader's passes first. Place each rival's b passes in the first b positions. For a free yes, move that rival's first pass to position b+1. This position lies outside the leader's prefix. Choices affect disjoint columns or groups.

Let m be the full score gap and h=m+1. Let L count guaranteed yes groups and U count possible yes groups for that challenger. The maximum margin improvement under allowed deletions is bounded sharply by min(K,L) and min(K,U) across compatible tables. One favorable deletion gains exactly one point. One per group is allowed. The predicate is thus

- Forced overtake if min(K,L) ≥ h.
- Impossible if min(K,U) < h.
- Otherwise undecided.

For the leaderboard, one forced overtake suffices. All challengers must be blocked to guarantee stability. If neither condition holds, simultaneously setting remaining free cells to no makes the table stable. Setting enough of one contender's cells to yes makes it vulnerable. Calculating bounds separately is therefore exact here. Sharing information across rivals, such as pair tables between nonleaders, would change the feasible family and lies outside this contract.

## Two-cell counterexample

Choose any still undecided rival. Set its number of favorable groups to h−1 by assigning h−1−L free cells to yes, keeping the next queried cell free. Set every other free cell to no. For that next cell the rival has b passes and the leader has a with 0<a≤b<n. Exchange the rival's entries at positions 1 and b+1. This preserves every reported total and prior answer, yet gives that rival exactly h favorable groups. The two completions disagree at precisely two binary cells. No single changed bit could preserve its column's group total, so two is optimal. This is the distance between two *compatible hypothetical matrices*, not the minimum edit to the actual observed matrix.

## Certificates and query cost

For an unresolved rival let u=U−L and t=h−L. Its threshold needs t additional yes answers among u free cells. The overall claim is an OR of disjoint threshold functions.

- For a known vulnerable matrix a shortest certificate takes the smallest t over rivals that can actually overtake, using t true predicates for that rival.
- For a known stable matrix each rival needs u−t+1 negative answers. Sum these minima over all unresolved rivals. No cross-rival saving is possible under the stated query language.
- For a reviewer who starts blind, the worst case is the sum of u over unresolved rivals. An adversary answers yes on each rival's first t−1 questions, then no. With any bit unread, a completion can still make one rival succeed, and another completion makes all fail. Asking all bits attains the bound. This is the deterministic exact decision cost. Randomized approximation is outside scope.
- The default policy queries the highest-scoring unresolved challenger, then the largest unresolved group, with ties broken by original order. This rule is deterministic and public. The example was designed retrospectively. The rule is not claimed optimal in expectation.

## Worked example

The [frozen source](../research/SOURCES.md) has 500 tasks and 11 systems, with the top totals 384, 379, 379 and 378. The first two rivals can gain six points if six groups qualify. Their intervals are [5,11] and [5,10]. The next rival needs seven points so cannot win under this policy. Leader-only passes against the first rival are already guaranteed in Astropy, Seaborn, pytest, scikit-learn and Sphinx. Django is the largest missing group, with 182 leader passes and 185 rival passes among 231 tasks. The observed matrix answers yes there. Every table consistent with that extra answer now admits a strict overtake. Substituting no would leave an open question.

The first additional answer suffices here. That is both the minimum and the observed cost in this example. In the worst compatible case it takes eleven. No claim that one bit authenticates the leaderboard. The new analysis answers a different question from the earlier four-way, 490-common-task demonstration.

## Limitations

Scores, roster, common denominator, grouping and answers are publisher assertions. A public reviewer verifies their implications. A private maintainer can reconcile these assertions against the source file. Neither operation validates the original grading or publisher identity. Two different source files can match the same packet. An initial tie is rejected. Extreme group totals, singleton groups, names and future joins can reveal individual outcomes. With known group membership, extreme totals alone determine 27 of 5,500 cells on Verified and 251 of 3,300 on Multilingual. Minimize disclosures subject to your release policy. Coarsening groups changes the threat model and requires a new analysis.

The threshold algebra, intersection bounds and certificate complexity have prior art. The candidate contribution is the specific review contract combining a fixed release, replayable yes/no queries, exact witness constructions and strict group-constrained leaderboard semantics. See [positioning and competitor boundaries](POSITION.md).
