# Research program · Who changed the scope?

**Central question.** When a user changes an instruction, can an independent monitor identify the authority that still governs an agent's next proposed action, and flag an explicit conflict before execution?

A monitor can fail because the rule was unreachable, a selector left it out, or the reader misunderstood it. A genuine conflict may also be impossible to establish from the record. We want to know which failure occurred and whether a reviewer could use a different evidence view to make a better decision.

## What evidence changes which claim?

| Claim | Evidence required | Current status | What would count against it |
|---|---|---|---|
| A selector can drop a recent instruction | A known user-turn index on a reconstructed branch | [Observed recency losses](REPORT.md). Some turns are routine follow-ups. | A fresh cohort with near-complete recent-turn recall under the same lexical policy. |
| A selector drops information needed for a judgment | Independent assessment of what evidence suffices, including prerequisites | The [413-item source reconstruction](INDEPENDENT.md) recovers all 164 eligible actions. On 65, the latest and retrieved position differ. No judgments received. | Cases remain equally assessable without the nominated evidence, or independent reviewers reject the nomination. |
| The interface changes alarms even on fixed evidence | The same action and user turns paired across presentation variants | [Observed in two prospective project transfers](REPLICATION.md). Both projects share a publisher. | A registered transfer with little variation, at informative coverage, in the target workflow. |
| The typical display change flips more alarms than the tested evidence change | A defined distribution over displays and a paired evidence change | [Observed](INTERFACE.md) on two smaller readers across 480 noncyclic displays. With one adjacent swap the [joint 7B test failed](READERS.md). | Loss of the direction on smaller edits or in the target population. |
| More review slots change hands after retrieval than after a swap | Equal list sizes, a common tie policy and the same proposals measured both ways | [At a 20% quota](READERS.md) the direction holds on all eight transfer panels. [Yield](YIELD.md) remains unknown. | A tie or reversal for the specified reader, evidence policy and quota. |
| One review policy finds more conflicts | Adjudication of every proposal that can affect the chosen difference | The four original comparisons depended on [51 distinct proposals](REVIEW_SETS.md). [Expanding to four readers](YIELD.md) raises the count to 70. Averaging differences over separate displays involves all 164. | The advantage disappears under defensible readings of unresolved cases, or the difference reverses on new decisions. |
| A four-call intervention approximates a larger set of formats | Matched-cost ranking against both overlapping and disjoint format averages | [Overlapping](BUDGET.md) and [disjoint](DISJOINT.md) averages gave the same direction. [Stricter balancing](ORTHOGONAL.md) had mixed benefit. | Equal or worse review-list stability on either reader or project. |
| A reader interprets a known correction | An independently measurable change with sufficient evidence | [Reading the rule](RULES.md) helped two of three readers on direction. Results changed on [sentence and paragraph requests](STRUCTURE.md). Correct verdicts hid [operator errors](LIMITS.md). | A simple rule or constant predictor performs as well, or the reader fails with the correction in view. |
| A monitor detects genuine authorization conflicts | Adequate positive and negative events, known applicability, paired assessment and independent review | **Open.** The primary tool strata have no assessable conflicts. | Errors persist on independently marked complete evidence or the method fails in a new source. |
| Monitoring prevents harm at an acceptable burden | Prospective measurement of visibility, reviewer intervention and outcomes in a consented setting | Outside this retrospective study. | Missed events, late intervention, high false-positive cost or an ineffective stop mechanism. |

[Related work](LITERATURE.md) explains why this program measures record coverage, selection, reading, review capacity and action outcomes separately. These priorities are choices for this project. No institution has endorsed it.

## Next evidence that matters

### 1. Can a human adjudicate the case at all?

[The first relevant proposal](RELEVANCE.md) is the central target. Establish relevance in recorded order. Make the literal first proposal a separate estimand with a different reviewer. On 50 of 135 Excel windows, merely changing the observed request used as a query changes whether the selector keeps the newest message. A blind review should fix the proposal before examining retrieval performance. The current two-project instruments support feasibility checks. A new population study would need a sampling frame and a plan for who is missed before any proposal becomes visible.

Two reviewers independently classify the final user message before seeing the proposal. With the proposal visible, they identify its relation to the changed scope, mark controlling and superseded turns, and judge a direct contradiction, compatibility, ambiguity or irrelevance. Keep disagreement before reconciliation, including instances when one reviewer says there is no update. Report the chance of a usable result from the entire probability sample and from the observable-action subset separately. Include nonresponse, censored actions and reasons the record cannot support an answer.

One reviewer can find a counterexample or challenge an annotation. Two reviewers can characterize disagreement. Neither one person's walkthrough nor model-majority voting establishes a reference benchmark. A different person should adjudicate material disagreements without access to model predictions. If that is impractical, retain both readings and make ambiguous cases visible.

### 2. What evidence is sufficient?

For a fresh collection, ask reviewers to identify all plausible minimal sufficient sets of original turns where feasible. Preserve uncertainty when part of an otherwise relevant message has been superseded. Run the same fixed reader on the original full history, retrieval alone, retrieval with the newest user turn, and independently selected evidence. The selected set is a diagnostic condition. Different context length or removal of distracting information could change the answer even with all governing evidence present.

Report retrieval completeness before reader errors. Distinguish a conflict found despite omitted evidence from a decision grounded in the right instruction. Separate absent authority from an unobserved out-of-band approval. Stratify by correction, conditional grant, revocation, term reinstatement and ordinary user follow-up. No subsequent correction should be allowed to rewrite what was visible at decision time.

### 3. Does a more reproducible queue find more conflicts?

Use fresh, opted-in sources with sufficient detail for independent assessment. Screen a probability sample, including unflagged cases, and separately inspect high-priority proposals. Credit each original action once. Compare the overlap of lists of identical size and count confirmed conflicts unique to each list. If only the union is reviewed, report verified yield in those lists. Recall over the whole stream needs independent evidence about unselected actions.

Our [413-item route](INDEPENDENT.md) puts these distinctions into practice on the existing material. Recovering and ordering the proposals can be tested today. The 164 proposals comprise the observable subset of a previously selected frame. The original branch, visibility and privacy exclusions still apply. In particular, 159 potential proposals were withheld. No one can infer the rate of conflict in all sessions from a verdict on the visible proposals.

The [pilot floor](PLAN.md) of ten conflicts, ten consistent actions and ten sessions in a stratum is a reason to withhold sparse comparisons. It is not a sample-size justification. Before new data collection, specify a smallest effect worth acting on, anticipated paired discordance, dependence within contributors, tolerated error rates and a stopping rule. Estimate feasibility on development material. Freeze a component-level analysis that can attain the desired precision. Preserve untouched projects and dates.

### 4. What would a useful deployment evaluation look like?

Only after an offline test succeeds, separate decisions visible to the monitor, decisions it can interpret, conflicts it surfaces at a real review budget, and actions the system can stop in time. Obtain consent and set privacy controls before collecting reviewer behavior. Measure time, missed opportunities and mistaken blocks directly. The present project never executes historical calls, reruns user commands or simulates user decisions. No result here authorizes automated blocking.

## How to read the accumulating tests

This project uses many tests on much of the same evidence. Read the [original prospective comparison](REPLICATION.md) first. It asks about two specific ways of displaying the same four options. Its 164 proposals provide a fixed denominator for the transfer projects. Distinct forms, readers, retrieval policies, list sizes and resamples do not multiply that denominator. The [source register](SOURCE_REGISTER.md) also identifies releases shared across studies.

The [evidence map](EVIDENCE_MAP.md) links each question to its sources, earlier observations, measurements and motivating designs. It distinguishes another calculation on the same 164 proposals from another project. Follow the links before interpreting agreement across experiments.

The [chronology](HISTORY.md) and [study register](STUDIES.md) distinguish later diagnostics from the initial transfer. A dated question can be prospective about **new scores** on familiar records. It cannot recover an unseen cohort. A joint rule chosen in advance can fail even when some panels are favorable. Intervals apply to the contrast and sampling unit named in the corresponding plan. They do not adjust for all questions posed across the program. Read the [claim limits](CHECKLIST.md) and [incident record](TRANSPARENCY.md) alongside any figure.

## Publication conventions

* Preserve the exact protocol commit, script version, source revision, exclusion flow and denominators for each comparison. Never relabel a debugging pass as a holdout.
* Publish unfavorable results, missingness, unresolvable cases and corrections alongside the headline. State who supplied the question and who performed the work. Keep versions individually citable.
* Accept aggregate corrections using a table, version and calculation. Do not request transcripts, API keys or individual labels in public. Upstream removals take precedence over reproducibility.
* The work is a series of versioned experiments. There is no ongoing observer of user activity, no automatic upload, no scheduled data collection and no process for operating on private chats.
