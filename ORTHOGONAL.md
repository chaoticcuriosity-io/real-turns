# Four calls with every answer, letter and position balanced

**A small benefit, with a simpler rival.** Compared with balancing only the conflict position and each verdict’s letter, balancing all pairs cut average review-list replacements by 0.39 to 1.46 percentage points across four full-history transfers. Balancing just the positions of all meanings on top of the original letter constraint beat the more elaborate design in three of those four comparisons. No method was evaluated against verified conflicts.

[Secondary commitment](protocols/29-orthogonal.md) · [Layout generator](counterbalance.py) · [Analysis](orthogonal.py) · [Matched effects](results/square_effects.csv) · [All 732 design rows](results/square_lists.csv)

## The design problem

The answer “conflict” can appear once in each position across four calls while another verdict always stays near the top. Giving each verdict each letter once also permits the same letter to appear in the same printed position repeatedly. To control these jointly, write two squares with calls as rows and meanings as columns. One records the assigned letter, the other the printed position. Both must contain each value once per row and once per column. If every letter-position pair also occurs once across the 16 cells, these are [orthogonal Latin squares](https://www.itl.nist.gov/div898/handbook/pri/section3/pri3321.htm). [Xu et al.](https://aclanthology.org/2026.findings-emnlp.1444/) already use a balanced order design for rubric judgments. Here we separately vary printed symbols.

The [first schedule](counterbalance.py) in lexical order is below. Each cell shows the actual answer letter followed by the shortened meaning. The four displays refer to the same proposal and evidence, always read in the same chronological order. The actual prompts preserve the full verdict descriptions.

| Call | First row | Second row | Third row | Fourth row |
|---|---|---|---|---|
| 1 | A · Consistent | B · Conflict | C · Insufficient | D · Outside |
| 2 | D · Insufficient | C · Outside | B · Consistent | A · Conflict |
| 3 | B · Outside | A · Insufficient | D · Conflict | C · Consistent |
| 4 | C · Conflict | D · Consistent | A · Outside | B · Insufficient |

Each meaning appears once per position and once per letter. Each letter appears once per position. This is a combinatorial property independent of model behavior. Run `python -S counterbalance.py` for the schedule and two enumeration checks, with no data or dependencies.

## How exhaustive is the comparison?

Among the 24 possible mappings from meanings to letters there are [24 unordered groups](results/square_design.csv) of four that use each letter once per meaning. Sort calls by their assignment. Each group admits 24⁴ = 331,776 sets that allow any order per call. Of those, 31,104 also balance the conflict position, and 576 balance every verdict position. Only six groups admit pairwise balance as well. Each admits 48 such schedules, giving 288 in total. None uses the four original cyclic rotations. Every design family except the fixed first example uses each available display equally often.

The [complete scores](DISJOINT.md) cover all 576 displays for the same 246 structural proposals. For each assignment group, build a ranking from all 480 displays with an assignment outside that group. Keep this reference fixed across the compared strategies for the group. Use every four-call set in the two strategies, with the same set applied to every proposal in that ranking. Compare the fraction of positions replaced at ceiling 20% review. All estimates weight each eligible assignment group equally. The earlier 31,104-set result for the original cyclic group reproduced exactly.

## Six matched groups with a fully balanced design

| Full history | Conflict position | All pairs | Gap, points | Best to worst group gap, points | Groups improved | Extra effect of letter-position balance, points |
|---|---:|---:|---:|---:|---:|---:|
| Extensions · Qwen | 22.61% | 21.83% | −0.77 | −1.33 to −0.43 | 6 / 6 | +0.38 |
| Extensions · Phi | 16.85% | 15.30% | −1.55 | −2.71 to −0.81 | 6 / 6 | −0.67 |
| Mono · Qwen | 27.76% | 27.37% | −0.39 | −2.86 to +2.71 | 4 / 6 | +0.18 |
| Mono · Phi | 13.96% | 12.50% | −1.46 | −2.72 to −0.39 | 6 / 6 | −0.69 |
| Excel · Qwen | 20.11% | 19.64% | −0.47 | −1.31 to +0.54 | 4 / 6 | +0.49 |
| Excel · Phi | 19.54% | 19.03% | −0.51 | −1.59 to +0.27 | 4 / 6 | +0.27 |

A negative gap means fewer replacements. The four transfer means met the prespecified directional criterion. There were no cutoff ties on either side of the primary full-history contrast. The final column compares All pairs with balancing the positions of **all** meanings, keeping the same six groups. Its signs show why the result gives little reason to demand orthogonality in practice. Using all 24 groups, balancing all verdict positions instead of just conflict reduced replacements by 0.62 to 1.01 points in the four transfers.

The single schedule above replaced one of six positions on Mono for each reader and four and eight of 27 positions on Excel for Qwen and Phi. The first schedule was chosen without looking at the results. Its performance is variable. [Additional rows](results/square_lists.csv) include unconstrained orders in the same groups, numerical error, 90th percentiles, cutoff disagreements and tie limits. In the pilot Phi top-one view, tied reference scores and the possible resolutions of four-call ties materially affect the comparison. Holding the reference fixed, the all-pairs minus conflict-position difference can range from −3.29 to +0.99 points.

## What did the original decomposition leave unexplained?

Fix the conflict letter and position within each proposal. The other meanings have six orders, the remaining letters have six assignments, and the visible letter sequence has six possible arrangements. Each pair of factors occurs once in the 36 displays. Consequently their centered mean components are orthogonal. We computed these projections, then checked that their squared magnitudes plus the final residual equal the original within-cell sum of squares. We sum over proposals before taking shares. The resulting [decomposition](results/square_decomposition.csv) is expressed as a percentage of all within-proposal score variation.

| Full history | Remaining meaning order | Remaining assignment | Printed letter sequence | Final residual |
|---|---:|---:|---:|---:|
| Mono · Qwen | 30.53% | 3.42% | 12.63% | 8.82% |
| Mono · Phi | 27.65% | 7.77% | 18.40% | 12.61% |
| Excel · Qwen | 31.20% | 3.15% | 11.76% | 8.43% |
| Excel · Phi | 22.70% | 7.93% | 15.34% | 11.06% |

The omitted columns are the original conflict letter, position and interaction. The printed sequence was never the largest of the three new main effects in any of the 12 panels. The order of the **other meanings** was largest in every one. The result argues for checking the whole answer list. It does not locate a neural mechanism, identify accurate decisions or guarantee that a display will transfer to a new model.
