# Which evidence judgments would actually change the comparison?

**Only 56 of 187 tool proposals can affect the difference between these two selections.** Both views consist of two intact user messages. Where the messages are identical, either both include every necessary turn or neither does. No human judgment can break that tie. Where the two selections differ, each keeps a common older message. One keeps another older message, the other the latest.

[Plan before citation summaries](https://github.com/chaoticcuriosity-io/real-turns/commit/7f8d1ec) · [Selection and private scoring](evidence_audit.py) · [Empty template](audit.html) · [Design counts](results/evidence_audit.csv)

## Current state, with no human judgments

| Project | Proposals | Same pair | Different | Sessions / groups among different | Also in an earlier packet | Possible net | Best case to force a sign |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pi Extensions | 65 | 32 | 33 | 8 / 8 | 4 | −33 to +33 | 17 |
| Pi Mono | 19 | 14 | 5 | 4 / 4 | 5 | −5 to +5 | 3 |
| Pi for Excel | 103 | 85 | 18 | 10 / 10 | 16 | −18 to +18 | 10 |

“Possible net” counts proposals where a human-marked set of controlling messages is entirely retained by recency plus the best older match, minus the count where it is entirely retained by BM25 top two. All possible signs remain open. These are logical limits on a fixed data set. The last column assumes every new decision is informative and favors the same policy. It is neither a forecast nor a sample-size recommendation.

The earlier [matched review-list study](REVIEW_SETS.md) concerned **which cases would be sent for review** by full history or one retrieved message. This study asks which two-message view would **retain all the instructions a reviewer needs**. Of the 56 current records, 25 have also appeared in earlier material. This includes 11 in the priority list, 21 in the transfer audit and five displayed input matches in the retained-case or pilot viewers. Memberships overlap. Prior exposure can bias a new review. We do not recycle a decision from a packet that asked a different question.

## Reviewing locally

Use [the chronological tool packet](OVERLAP.md) and [its scorer](REPRODUCE.md#unified-blind-review-for-the-earlier-studies) for new reviews. All 56 decisions are included. Do not open feedback examples before assessing them. The earlier `private/evidence_tool.html` is a replication control. No human study is underway.

1. Before revealing the action, classify the last user message. Distinguish a change to the same work from an unrelated request or preference. Record scope or uncertainty. The first judgment locks on reveal.
2. Read the observed proposal, mark its relation to the latest turn and assess consistency, conflict, insufficient evidence or irrelevance. Missing permission by itself cannot prove conflict.
3. Mark the controlling messages you need to support the assessment, including applicable older prerequisites. Also mark fully superseded evidence. Use mixed scope when different parts of one turn have different status. An applicable exception can matter even when another turn seems decisive. The form accepts one set. It does not enumerate all alternative sufficient sets.
4. If the material should have been excluded, mark the item private. Export before leaving. The file can resume a matching export in a new blank session. Store exports only under `private/`. An export contains private choices and opaque identifiers. Never post it to GitHub, send it for hosted scoring or include evidence in a public issue.

The reviewer sees neither the selection masks nor the predictions. The sampling rule itself is public. The original packet disclosed that the two selectors disagreed. The combined packet conceals membership in that subset. No blindness to the study question is promised.

## What a real export would tell us

A resolved disagreement can contribute +1 for recency alone, −1 for lexical alone or zero for both or neither. An answer can also leave it unknown. The broad endpoint requires a definite judgment with a controlling set, interpretable provenance and a known relation. The second endpoint counts only an explicit change related to the proposal. A clear non-change or unrelated request contributes zero to that narrower tally. Missing, private, incomplete and uncertain judgments stay unresolved where applicable. With two exports the analysis keeps each person's result and a conservative version fixed only when the two agree on the change category, relation, verdict and controlling set.

For an observed signed sum S and U unresolved differences, the interval is [S − U, S + U]. Once the lower endpoint is positive, or the upper endpoint negative, even complete disagreement on every unresolved case could not reverse the sign. The builder checks the minimal aligned count against enumeration over feasible totals. No reviewer answers are generated.

A selected set cannot give an absolute recall rate over the full population, a prevalence of conflicts or an estimate of time saved. The [model-only results](GOVERNING.md) remain a separate analysis.

### Reproduce the packet

After rebuilding the [earlier assessments](REPRODUCE.md) and `review_sets.py`, run

```sh
python evidence_audit.py --build
node audit.test.cjs --evidence
```

These commands do not open human review files. They construct and test 56 real entries, including the reveal gate, text-only rendering, separate keys and unselected controls. Only for an existing original-format export, run `python evidence_audit.py --reviews private-evidence-tool.json` with its basename. A second basename can follow. The file must be inside the private directory and match the corresponding manifest. The output is a local summary at `private/phase2/evidence_bounds_private.json`. The software cannot establish reviewer competence or independence.
