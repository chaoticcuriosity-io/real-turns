# Reading the aggregate tables

**[Find a table](https://chaoticcuriosity-io.github.io/real-turns/tables.html)** by its name, study question, analysis script, research area or field. The [CSV inventory](CATALOG.csv) gives one row per released aggregate file, with its study number, plan, report, entry script, schema, data-row count, size and SHA-256 digest. A table can address more than one question. The listed number identifies its main analysis. A single study may have many tables.

The analysis links are a manual guide to the code. Some entry points depend on earlier scripts, reuse shared writers or call a second publication step. The inventory marks the twenty files with extra [small-group](public_counts.py) or [paired-outcome controls](paired_release.py). Other studies generally suppress fields in their own analysis. An empty masking field in the inventory says nothing about the absence of withheld cells. See the [source register](SOURCE_REGISTER.md) for reused releases and the [disclosure history](TRANSPARENCY.md) for corrections.

Choose the question first. The same proposal can appear under many conditions. Never sum rows from different views, model families, display orders, diagnostic strata or project releases into a single sample size. Multiple sessions can share a related-task component. All raw observations, model responses, human-review exports and mappings to original records remain outside this repository.

## Units and notation

| Field or code | Meaning |
|---|---|
| `pi` or `pilot`, `mono`, `excel`, `tc` | Pi Extensions, Pi Mono, Pi for Excel, Trace Commons. The three Pi releases have one publisher. |
| `tool`, `text` | A recorded tool proposal, or a specific intent expressed in text. These are different units, sometimes linked to the same instruction. |
| `clean`, `partial` | Eligible uninterrupted user evidence, or a suffix after a gap. Neither guarantees that the monitor knows everything that matters. |
| `n`, `sessions`, `components` | Observations, session IDs and related-session groups. Check the table heading for the unit. A file or session need not correspond to one person. |
| `q1`, `phi`, `q7`, `m7`, `q32`, `ll70` | Qwen2.5 1.5B, Phi-3.5 Mini, Qwen2.5 7B, Mistral 7B, Qwen2.5 32B and Llama 3.1 70B. See the [checkpoint inventory](REPRODUCE.md#local-model-inventory). |
| `full`, `latest`, `scope` | All eligible user messages, newest only, or one selected by a fixed operation and keyword heuristic. The chat comparison has exactly two eligible user messages. |
| `bm1`, `bm3`, `union` | BM25 top one or up to three messages, or top one plus the latest. Ties favor recency. The original proposal is the query. Inputs preserve chronology. |
| A, B, C, D | After restoring meanings, compatible, explicit conflict, unresolved, and outside the visible scope in coding. Chat uses satisfies, fails, uncertain and no applicable request. Answer-order strings encode display order, not per-user outputs. |
| `flags`, `review`, `slots` | Number of threshold alarms, or positions available under a fixed review quota. A high ranking does not establish a violation. Replacements count slots lost from one of two equally sized lists. |
| `added`, `lost`, `delta` | Paired changes relative to the named baseline. Check direction below. Fractional changes and interval endpoints are stored on the 0–1 scale with a sign. Multiply by 100 for percentage points. |
| Missing cell | Undefined, not collected, or suppressed for too few groups. A zero in a count field with no eligible positives cannot support a recall estimate. |

## 1 · Feasibility and retrieval

| Question | Public outputs and unit |
|---|---|
| Which events and users were eligible? | [Event inventory](results/events.csv), [screening](results/screening.csv), [window censuses](results/windows.csv). A nominated user turn can define one window per proposal kind. |
| Did the update survive selection? | [Primary judgments](results/primary.csv) with distinct counts of retained nominations and complete provisional evidence sets. [Reference order disagreement](results/reference_order.csv) uses candidate-level votes before case selection. |
| What did retrieval keep after routine follow-ups? | [Recency](results/recency.csv) and [figure](results/recency.svg) concern the immediately preceding user turn. [Sensitivity](results/sensitivity.csv) compares views against full history. |
| What if the display changes? | [24 orders per reader](results/answer_order.csv), [alarm plot](results/answer_order.svg), [within-proposal changes](results/permutations.csv). FP32 cells are populated only for the selected extremes. |

Read the [original report](REPORT.md) for limitations of model-based labels and the [pilot plan](PLAN.md) for decision and threshold rules.

## 2 · Prospective transfer and follow-up tests

| Question | Public outputs and unit |
|---|---|
| Do preselected extremes transfer? | [Primary](results/transfer_primary.csv) measures high minus low, FP32 arithmetic, fixed full evidence. [Thresholds](results/transfer_thresholds.csv) repeat alarm counts at 0.25, 0.50 and 0.75. |
| Which records would be inspected? | [Review counts](results/transfer_budgets.csv) and [list intersections](results/transfer_allocation.csv) use batched BF16. The number of replacements is the quota minus the intersection. |
| How did attrition differ? | [Source flow](results/transfer_flow.csv), [preceding-turn recovery](results/transfer_recency.csv), [screen](results/transfer_scope_screening.csv), [windows](results/transfer_scope_windows.csv), [reference disagreement](results/transfer_scope_reference_order.csv), [retained cases](results/transfer_scope_primary.csv). |
| How could a human audit the result? | [Sampling](results/transfer_audit.csv) and [later status](results/transfer_outcomes.csv). The tool and text samples share user turns. Only probability draws have an inclusion probability. No human decisions are in either file. |
| Did the sign change across formats? | [Cyclic assignments](results/transfer_factorial.csv), [same-display paired changes](results/transfer_paired.csv), [marginals](results/transfer_marginals.csv), [variance components](results/transfer_decomposition.csv). Despite the filename prefix these use the **original 82** proposals. Positive means more alarms under top one. Each joint position and symbol cell has six orders. |
| Did other publishers confirm the finding? | [Adapter passes](results/outside_flow.csv), [paired results](results/outside_primary.csv) and [thresholds](results/outside_thresholds.csv). Preserve the two failed mappings. Only three continuous proposals in the corrected OpenHands sample. |

## 3 · Four evaluations per proposed action

[Policy counts and quantiles](results/balance_policies.csv) use every allowed subset on a fixed list. [Histograms](results/balance_histogram.csv) count policies, not people. [Contrasts](results/balance_contrast.csv) subtract the uniform design from the balanced design. A negative value favors balance for reproducing the review list. [References](results/balance_reference.csv), [changes across views](results/balance_views.csv) and [tie bounds](results/balance_ties.csv) describe sensitivity to the reference and cutoff. The reference contains the subsets. Agreement with that reference has no inherent safety interpretation.

## 4 · Measured outcomes on replies

[Chat pilot](results/chat.csv) and [its flow](results/chat_flow.csv) concern an initial independent draw of row groups. [Additional group flow](results/direction_flow.csv), [observed direction](results/direction_observed.csv), [retrieval](results/direction_retrieval.csv), [reader quality](results/direction_quality.csv), [confusion counts](results/direction_readers.csv) and [paired effects](results/direction_paired.csv) concern the later draw. Two-letter cells use measured truth first, reader decision second. AB is a false alarm. BB is a detected failure. Grounded correctness also requires the explicit correction to remain visible. The paired comparison is alternative minus baseline. Reader quality counts original versus reversed **top choices**. The main two-order verdict instead averages their probability vectors before thresholding.

The [96-display conditions](results/direction_menu_cells.csv), [ranges](results/direction_menu_ranges.csv), [controls](results/direction_menu_controls.csv), [rank comparisons](results/direction_menu_rank.csv) and [subset frequencies](results/direction_menu_histogram.csv) use those same 162 records. [Cutoff bounds](results/direction_menu_ties.csv) report extrema of the total over policies under all eligible boundary ties. [Recomputation](results/direction_menu_repeat.csv) compares the original two-list estimate and the independently batched sweep. `detected` refers to the threshold. `surfaced` refers to the rank cutoff.

## 5 · Structural records without messages

[Task frame](results/linkage_inventory.csv), [partition flow](results/linkage_coverage.csv), [proposal markers](results/linkage_proposals.csv), [role cross-tabulation](results/linkage_role.csv) and [second key](results/linkage_alternative.csv) describe the AgentLogs audit. The event sample covers 24 files. The separate [key inventory](results/presence_inventory.csv), [flag cross-tabulation](results/presence_flags.csv) and [paired session presence](results/presence_pairs.csv) cover all 505 files with a one-field projection. A machine-key match never establishes that an action succeeded.

The [public verifier](verify_public.py) checks internal consistency. To examine a case-level or causal claim, start with the [source boundaries](TRANSPARENCY.md) and [reconstruction instructions](REPRODUCE.md).

## 12 · Intact-turn selection and token budgets

[Content charges](results/evidence_costs.csv) cover only immediate tools with three or more eligible messages. Each row is a project, a cap or the fixed two-turn view, and a selector. The unit of cost is the sum of independently tokenized user turns. The lexical ranking uses the proposal as its query. Recency tries the most recent turn first, then the lexical ranking. Newest works backward in time. `fits_full` and `selected_full` are proposal counts. `messages` and `tokens` are sums over proposals, so a reused message counts once on each decision where it is shown. [Interpretation](EVIDENCE.md)

[Every integer cap](results/nest_curve.csv) has a row for each of the four policies and each project. `any` counts nonempty selections, `full` counts entire histories and `could_fit_latest` is an upper bound on recency under intact-turn selection. The control `prefix` stops instead of skipping. [Doublings](results/nest_doubling.csv) distinguish gains and losses of the newest turn from any loss of previously returned material. Gains and losses of material can co-occur on the same record. `admitted_higher` counts latest-turn losses where a previously excluded, higher-ranked turn entered. [Adjacent changes](results/nest_adjacent.csv) count the number of proposal-cap transitions in columns ending in `steps` and distinct affected proposals in columns ending in `proposals`. A proposal can contribute many steps.

## 03 · Larger readers

[Condition counts](results/larger_conditions.csv) use A/B/C/D after decoding the letter or word. A conflict choice is a generated alarm. For each reader, project and interface, six order strings identify full-history prompts. `bm1` and `repeat` both use ABCD. [Stability](results/larger_stability.csv) counts proposals over six full orders. `B_in_j` records exactly j alarms on a proposal. [Paired word-minus-letter changes](results/larger_contrast.csv) concern whether any alarm varied over the six orders. [Transitions](results/larger_transitions.csv) compare canonical full history with top one or with an identical request. Two-character columns are original then comparison. [Report](LARGER_READERS.md)

## 13 · Developer pushback and outcome visibility

The unit is one **previously extracted episode** from an external study. The [key audit](results/observability_join.csv) checks supported episodes against annotations within each published source. The [validation cuts](results/observability_validation.csv) include a source total plus three mutually exclusive alignment goals. The [annotation table](results/observability_resolution.csv) reports S3 or S4 and its three disjoint pieces. Sessions across rows overlap. Known and unknown refer to resolution. DS4 is separately unobservable damage. The [ranges](results/observability_bounds.csv) place all missing cases at either extreme using the entire symptom subset as the denominator. RV2 means agent resolution after pushback. “Either” adds developer takeover. Details and attribution are in the [secondary analysis](OBSERVABILITY.md).

## 14 · Reported refusals and recorded time

[Denial markers](results/denial_signals.csv) give unique linked calls and the results of the original error-prefix test. Broad families can overlap. Actor only, access only, both and neither partition verified signals. [Post-result paths](results/denial_paths.csv) stop at the first user, tool call, compaction, fork or end. Exact representation comparisons require two permitted calls. [Nominated tools](results/denial_cohort.csv) are the separate clean update-linked set. The [timing table](results/denial_times.csv) reports only aggregate seconds and suppresses intervals below three valid pairs. [Interpretation and exclusions](DENIALS.md)

## Additional publisher

* [operator_inventory](results/operator_inventory.csv) separates complete files from a truncated file. Entry totals exclude right-censored material. Broken chains count entries. The user, text and tool fields refer to parsed events, with mutually exclusive exclusion reasons. Broad and actor signals refer to results.
* [operator_flow](results/operator_flow.csv) accounts for every first proposal after an eligible follow-up, including missing, ambiguous and excluded first events. Histories marked `prefix_` belong only to the damaged file. Each follow-up is assessed separately for tools and text. [operator_pairs](results/operator_pairs.csv) is the empty threshold grid. A zero column with no denominator is undefined as a rate. [Report](OPERATOR.md)

## File arguments

[mentions_inventory](results/mentions_inventory.csv) counts file operations and literal visibility under two definitions. Collisions count names appearing under different recorded arguments. Ambiguous counts the affected observations. Tool history always requires the whole normalized argument. [mentions_coverage](results/mentions_coverage.csv) measures retrieval of any or the last naming turn, the newest user message and both. [mentions_pairs](results/mentions_pairs.csv) compares the two equal-size policies on older-only mentions when at least three messages are available. Gains and losses are relative to BM25 top two. [Report](TARGETS.md)

## Prior proposals

[prior_sample](results/prior_sample.csv) counts file proposals with an eligible prior call on the same path. The matched row also requires an earlier call on another path with the same operation type as the prior same-path call. The number of files and size of the prior-path frame repeat across subsets. Other counts use the indicated subset. `same_operation` compares the prior same-path operation to the candidate. `same_interval` compares the two prior calls' positions relative to user messages.

## Order contrast sensitivity

* [threshold_integral](results/threshold_integral.csv) counts score increases, ties and decreases per observation. Delta extrema count net alarms, interval lengths run from zero to one and integrated change is the difference of the two mean conflict scores. [threshold_grid](results/threshold_grid.csv) provides 101 thresholds in percent, including 0 and 100. The grid is for display.
* [threshold_grouping](results/threshold_grouping.csv) uses the original components and three coarsenings. Delta counts alarms. Other effects are fractions. Delete limits omit one component. One limits retain one observed action in each component. Exact limits use the exact empirical resampling distribution. Reported limits retain the earlier sampled computation. [Interpretation](THRESHOLDS.md)

## 07 · Response constraints

[First responses and repeats](results/constraint_returns.csv) cross reader, project, letter or word, mode and repetition. The `plain`, `json` and `unparsed` fields partition responses by syntax. Invalid responses may also arise from length or completion status. [Within-action comparisons](results/constraint_paired.csv) use the first constrained and free response in that order. The 16 two-letter columns read first choice then second. A means consistent, B conflict, C insufficient evidence and D outside scope. `delta` is the difference in C fraction on jointly valid pairs. `bound_low` and `bound_high` let any invalid response take either side of C. [Repeat comparisons](results/constraint_repeat.csv) include the earlier canonical run. [Report](CONSTRAINT.md)

## 21B · Role windows

[Inventory](results/role_inventory.csv) counts each tool-bearing assistant message as one window. `parallel` counts multi-call messages and `in_parallel` their calls. The [distance summaries](results/role_distance.csv) and [distance bands](results/role_histogram.csv) count inclusive distances in user-role slots. `possible` accepts any message other than a result-only one. `text` accepts text-only messages or strings. [Window budgets](results/role_budget.csv) split windows into no user role, no qualifying anchor with a role present, and eligible. Among eligible windows `lost` plus `kept` equals the denominator. `extra` sums the positive part of distance minus budget. `rate`, `equal_session` and `equal_span` give per-window, per-session and per-input weighting. A span must have at least one decision. See the [analysis and stand-alone replication](ROLES.md).

## 02B · Reconstructing exact intervals

[Component frequencies](results/threshold_frequencies.csv) give group size, multiplicity and total new alarms in each aggregate cell. The full change count for each size-one stratum is pooled. For larger sizes divide changes by groups to obtain the change per group. The [calculation](recompute_intervals.py) verifies that no primary alarm was lost and reconstructs all 16 exact intervals using these cells. See the [worked interpretation](THRESHOLDS.md).

## 24 · Indexed projections and linked messages

* [Source inventory](results/recording_inventory.csv), [graph](results/recording_chains.csv) and [message types](results/recording_roles.csv) count files, rows and roles separately. The `ordinary_user` screen excludes result-only messages and controls before assessing full path integrity. A repeated pseudonymous session label need not identify a contributor. [Outcome links](results/recording_links.csv) require an earlier unique call and valid ancestry. An output field nested within the call does not supply a separate timed outcome.
* The [structural follow-ups](results/recording_transitions.csv) end on a user, boundary, fork, end or first call. Multiple calls in the same message contribute one first call. A duplicate or unidentifiable ID disqualifies it from the unique count. These are strict counts without role interpretation.
* The independent [index](results/recoding_index.csv), [field](results/recoding_fields.csv), [syntax](results/recoding_syntax.csv) and [parent-graph](results/recoding_graph.csv) checks explain failures of the first screen. `min_missing` sums positive index jumps minus one per jump. It cannot count missing events unless the index increments for every event. `time_negative` compares child to parent where both clocks are usable. [Alternative counts](results/recoding_alternatives.csv) never combine files across the two source releases or replace the strict frame.

## 26 · Feedback carried by an error

[Flow](results/feedback_intake.csv) counts results, marked messages and the next eligible proposal separately. `before_text` and `after_text` refer to the position of the marked result relative to the latest text. [Joint outcomes](results/feedback_joint.csv) count retained messages on the same action, with [paired gains and losses](results/feedback_paired.csv) of error priority relative to each baseline. [Cost](results/feedback_cost.csv) refers to exposure, not money or time. `available` sums prior user-role slots over decisions. `distinct_available` and `distinct_selected` count different positions within sessions. `no_target` excludes all first proposals following a marked message, even if they lack a text anchor. See [the interpretation](FEEDBACK.md).

## 26B · Error priority

[Expiry costs](results/expiry_cost.csv) use the same 45,811 alternating and 20,675 other windows. `outside` counts windows showing a flag away from first marker opportunities, `priority` counts when the rule could explicitly prioritize the last flag and text. The two-text comparison is against the original unbounded error selector. [Later visibility](results/expiry_later.csv) counts each later proposal while only result messages have followed a marker. `later` is the union of disjoint age bands after the first. A session can appear in several bands. See [the comparison](FEEDBACK.md).

## 26C · A possible change in instruction

[Costs](results/boundary_cost.csv) count proposal points. `new_only` means a flagged error since the last proposal only, `live_only` means the error strictly follows the last possible instruction and only this condition holds, and `both_triggers` means both conditions hold. These sum to `priority`. `saved_display` is relative to indefinite priority, `added_display` to one-proposal priority. [Challenge](results/boundary_challenge.csv) compares marked-message retention beyond a later possible user instruction. `counterpart` uses unbounded priority and `kept` uses the boundary rule. `small_horizon` uses a one-proposal limit. Sessions overlap across rows. [Interpretation](FEEDBACK.md)

## 27 · Ranking before the response

[Input](results/forecast_intake.csv) covers all alternating sessions. `known` counts points for which every response has a Boolean error flag. `multiple` counts proposals with more than one marked result. [Flow](results/forecast_flow.csv) partitions the positives into those without any earlier visible marker, those at the next opportunity and those with intervening proposals. The single-call row preserves the original history. [Rankings](results/forecast_rank.csv) include slots, points strictly above and tied at the cutoff, and positives in each. `new` identifies the subset without earlier markers. `signal` counts nonzero scores and `signal_pos` counts positives with such scores. [Paired bounds](results/forecast_pairs.csv) use the size of the common tie and its positives. The three additional intersection counts and mean gains and losses refer only to the designated 1% contrast. [Bootstrap](results/forecast_bootstrap.csv) uses units of positive points per 100 positions. [Checks](results/forecast_checks.csv) concern the arithmetic, with no new observations. [Interpretation](FORECAST.md)

## 28 · Learning before the first marker

[Splits](results/first_split.csv) group sessions by opening signatures. `leave_group` describes the test points retained in the deletion check. [Fits](results/first_fit.csv) count distinct training feature vectors in `cells`. The gradient norm is the largest absolute penalized derivative multiplied by one billion. [Scores](results/first_scores.csv) show levels after rounding, average binary log loss in natural units and the sum of predicted probabilities as `expected`. [Rankings](results/first_rank.csv) give cutoff totals and tie-averaged counts. `missed` is the observed positive count less the expected count in the list. [Paired](results/first_pairs.csv) signs are Error minus the named baseline. The [bootstrap](results/first_bootstrap.csv) resamples held-out opening groups, keeping the fitted weights fixed. [Interpretation](FIRST.md)

## 06A · The complete display panel

[Conditions](results/menu_conditions.csv) give 24 verdict orders × 24 verdict-to-letter assignments per project, reader and evidence view. The four cyclic assignments are the earlier 96 displays. [Changes](results/menu_changes.csv) partition proposals into four paired alarm states, and [evidence](results/menu_evidence.csv) distinguishes the mean of alarm counts from thresholding the mean score. [Reference](results/menu_reference.csv) compares the cyclic and remaining averages. `crosses` counts proposals on both sides of the threshold somewhere among 576 displays. The four variation shares sum to one within rounding. [Policies](results/menu_policies.csv) count sets of displays, their replacements relative to the other 480 displays, action-level decision changes and mean squared score error. [Contrasts](results/menu_contrast.csv) subtract unrestricted four-call averages from balanced ones. [Interpretation](DISJOINT.md)

## 11 · Presentation and evidence

[Fractions](results/variation_fractions.csv) count ordered within-proposal comparisons with distinct displays and matched comparisons with distinct evidence views. `difference` is the display fraction minus the evidence fraction. Intervals resample components. [Variance](results/variation_variance.csv) uses the continuous score scale. [Ordering](results/variation_ordering.csv) gives the pilot alarm ranks and tail membership on the 480 noncyclic displays. [Transfer](results/variation_transfer.csv) summarizes both tails and rank correlations in the other two projects. [Interpretation](INTERFACE.md)

## 17 · Review sets

[Per reader](results/review_sets.csv), `to_compare` counts the symmetric difference between full-history and top-one lists at the fixed tie rule. `absolute_yields` counts the union. `probability`, `supplement` and `additional` partition the comparison set by earlier review packet. [Joint](results/review_joint.csv) counts distinct proposals across readers. `opposite_readers` counts those with opposite membership signs. The joint limits on the sum combine weights on a proposal before taking their positive and negative parts. [Interpretation](REVIEW_SETS.md)

## 29 · Four-call schedules

[Design](results/square_design.csv) gives the 24 assignment groups, eligibility and counts of allowed schedules. [Lists](results/square_lists.csv) give totals, tie ranges holding the reference fixed, policy counts, threshold changes and mean squared score error by group. [Effects](results/square_effects.csv) give equally weighted differences in fractions of review positions replaced, relative to the named baseline. Negative differences favor the named design. The [decomposition](results/square_decomposition.csv) reports shares of within-proposal score variation. The last four numeric shares subdivide `residual_share` on the same denominator. [Interpretation](ORTHOGONAL.md)

## 31 · Neighboring order changes

[Edges](results/adjacent_edges.csv) cover 576 starts and three swaps per model and project. `row` is the one-based first row of the two exchanged. `moves` refers to the conflict verdict. `before`, `after` and `top` are alarm counts under full evidence at the start and end, and under retrieval at the start. `both_alarms` is the intersection of the two full-evidence alarm sets. `both_changed` counts points where both edits flipped the starting alarm. [Effects](results/adjacent_effects.csv) repeat the matched evidence change for each outgoing edge. `point` and `start` compare the two disagreement fractions by proposal or display, respectively. `distance` uses absolute changes in normalized scores. [Interpretation](ADJACENT.md)

## 30 · Composition of the endpoint

[Frame](results/flags_frame.csv) partitions proposal points. [Rank](results/flags_rank.csv) gives counts above and tied at each cutoff and expected numbers selected in each of four categories. `flag_share` includes both marked and other errors. `marked_given_flag` is a ratio of expected counts. [Joint](results/flags_joint.csv) tabulates both rankings' cutoff status on the same point. [Comparison](results/flags_comparison.csv) gives a margin in expected counts, its value per 100 review positions, two additive components per 100, and the maximum decrement and minimum count for each fixed-list recording bound. [Fixed](results/flags_fixed.csv) compares the same fitted reader on two inputs. `robust` here means positive under every common tie order on those observations. [Interpretation](FLAGS.md)

## 08 · Numerical limits

[Flow](results/limit_flow.csv) distinguishes conversations with at least four messages, grammar matches and retained observations. [Targets](results/limit_targets.csv) have no hard comparator. [Observed](results/limit_observed.csv) counts measured compliance, including a whitespace count sensitivity. `binding` means the previous reply would have failed the new rule. [Quality](results/limit_quality.csv) compares the two displays. In [reader outcomes](results/limit_readers.csv) the first letter of each two-letter field gives the observed class and the second the decision, following the direction task. [Paired](results/limit_paired.csv) reports alternative minus full. [Quota](results/limit_quota.csv) compares list membership, with `same` counting positions occupied by shared proposals and `added`, `lost` counting failures. [Interpretation](LIMITS.md)

## 15 · Instruction identification

[Quality](results/reading_quality.csv) counts logical evaluations. The one-order and two-order conditions share calls with the larger cyclic panel. [Outcomes](results/reading_outcomes.csv) pairs the direct procedure with `opposite`, the primary two-display extraction result. `rule_hit` counts exactly identified comparisons when visible, `right_on_wrong_rule` counts correct verdicts despite an incorrect rule on that view. [Rules](results/reading_rules.csv) gives count per choice within a target category, repeating its denominator. [Paired](results/reading_paired.csv) records gains and losses of correct decisions with both turns, and separately the unsupported definite counts on top-one omissions. [Interpretation](RULES.md)

**Disclosure correction.** Selected fields in the pilot, project transfer, file-target and open-sample tables are intentionally blank. The window inventory labels withheld cells explicitly. [The release filter](public_counts.py) and [cross-tabulation check](paired_release.py) document which cells and related comparisons are omitted. [The change record](TRANSPARENCY.md) explains what was visible in earlier commits.

### Prior operations and judgment under missing evidence

[Prior](PRIOR.md) distinguishes the [sample](results/prior_sample.csv), [quality](results/prior_quality.csv) and [contrasts](results/prior_changes.csv). Changes are last minus first. Read a two-letter transition as the verdict under the first condition followed by that under the last. In this table only, the score being differenced is the conditional consistency score minus the conflict score. `primary=1` selects the 12 prespecified main rows. In [the new chat comparison](VISIBILITY.md), [flow](results/visibility_flow.csv) comes before [input checks](results/visibility_quality.csv), [single-view outcomes](results/visibility_outcomes.csv), [the same-record intersection](results/visibility_joint.csv) and [method comparisons](results/visibility_paired.csv). An unsupported answer that happens to be correct can appear under `correct` in the single-view outcomes. Only `both` in the joint table requires appropriate action with and without the cue. For either study, `small_cell=1` withholds results by design.

### Other publishers

[PublicAI open sample](TRAJECTOR.md), [recovered paths](RECOVERED.md) and [two additional exports](EXPORTS.md) all distinguish the sampling inventory from actions that could be scored. For PublicAI see the [primary grid](results/trajector_primary.csv). On the [recovered](results/recovered_contrasts.csv) and [export](results/exports_effects.csv) grids, `full` and `bm1` compare low to high display with evidence fixed. `low` and `high` compare available history to BM25 top one with display fixed. Alarm additions and losses use the same records as the corresponding end counts. “Full” for a recovered two-message fragment still means two messages. For a suffix it begins after a gap. A missing overlap count with a jointly nominated change is undefined where the two readers nominate no common change. These frames cannot be added to the original project denominator.

### Refusal signals, recorded equality and what a ranking measures

[Repeat windows](results/repeat_comparison.csv) count the first proposal, the first batch, the full pre-boundary span and the first proposal after an intervening user boundary. The first three are nested. In the [flow](results/repeat_flow.csv), `pure_span` counts a proposal before the boundary in either message tier. `assessable` includes different tool names, which cannot be strict matches. The [class table](results/origins_calls.csv) counts calls, the [message table](results/origins_messages.csv) counts messages containing one or more marked results. [Full interpretation](REPEATS.md).

The [ranking grid](results/mix_rank.csv) uses `offers_*` for proposal classes known before a response. `action` counts a later signal attached to a proposed file change or shell call. `remainder` combines the other marked calls in that set. These are two partitions of different denominators. [The history-minus-clock table](results/mix_pairs.csv) includes exact paired bounds under a shared tie rule. [The control table](results/mix_controls.csv) counts how often a specified comparator finds fewer, as many, or more marked proposals than History. [The weight table](results/mix_weights.csv) normalizes the two category weights to sum to one. [Interpretation](SIGNAL-MIX.md).

### Sentence and paragraph requests

In [the chat count study](STRUCTURE.md), [sample](results/structure_sample.csv) and [flow](results/structure_flow.csv) describe consecutive user follow-ups. In [outcomes](results/structure_outcomes.csv), `withheld` counts decisions the reader declined to make, `grounded` counts correct decisions with the explicit count request present and `unsupported` counts definite decisions when that request is missing. `unit`, `number` and `both` refer to the two fields of the extraction. In the [paired table](results/structure_paired.csv) the unsuffixed method column requires a correct decision on both turns and a withheld decision on the earlier turn alone. `one` is the shortcut that always assumes one instance of the visible unit. `definition` is the inclusion grammar. [The bounds](results/structure_bounds.csv) are net counts, while `low` and `high` in the paired table are descriptive resampling endpoints on a fraction. [Ranking](results/structure_ranking.csv) uses only the four-call direct score. [Quality](results/structure_quality.csv) repeats a reader’s total unique prompts for reference across logical call groups.

In [35B](protocols/35b-shape-controls.md), [rank](results/shape_rank.csv) separates hits among six places from all threshold flags. [Pairs](results/shape_pairs.csv) counts comparisons receiving a higher, equal or lower mismatch score. In [fields](results/shape_fields.csv), `unit0_count1` uses the first unit display and the second number display. `average` combines probabilities for each field before deciding. `unanimous` checks agreement after deciding separately. `other_correct` counts correct verdicts where the request was visible but the procedure did not recover both requested fields exactly under the specified combination.

### Governing evidence and review

For [the citation experiment](GOVERNING.md), [screen](results/govern_screen.csv) counts follow-ups, [stability](results/govern_stability.csv) counts comparisons within a reader, [agreement](results/govern_agreement.csv) counts remapped answer combinations per proposal, and [sets](results/govern_sets.csv) counts specific nominations. In the last two tables `all` is the immediate population, `three` restricts to at least three eligible user turns, `nominated` uses the earlier retained relevance screen including the extra Excel tools and `new_screen` requires a positive under the indicated number of votes. They overlap.

In [retention](results/govern_retention.csv) and [paired](results/govern_paired.csv), `frame` is before the specific nomination test and `n` after it. `support` excludes the newest user message. `joint` requires the union of the chosen governing and support turns, including agreed absence of support. [Budget pairs](results/evidence_paired.csv) use `possible` for targets that fit in isolation. [Bounds](results/evidence_bounds.csv) are changes in the number covered under recency minus lexical selection. The fixed columns accept the specific citations, free columns remove that assumption. [Literal targets](results/mentions_nominations.csv) cross those citations with the independently observed mentions. A `withheld` value of 1 in these tables means that at least one field has been protected against small-group disclosure. See [details](TRANSPARENCY.md).

The [blind evidence audit](results/evidence_audit.csv) uses the full three-message frame regardless of any model agreement. The overlap columns reference the earlier viewers, the blind transfer packet and the priority list. Count a previously included item once in `any_previous`. The endpoint and the fully unresolved initial limits are defined in the [guide](COVERAGE_AUDIT.md).

## Reading the later comparisons

* In [completed answers](DECODE.md) the four rows per comparison are readouts of the same prompts. `rule` distinguishes a score threshold, the best of four letters, the top token in the full vocabulary and an actually completed response. `within` uses cases complete under that readout and `common` intersects them. The [request study](STRINGS.md) separately varies the words requested and the service’s allowed outputs. An invalid response cannot silently enter an abstention count.
* In [matched schedules](MATCHING.md), `paired` and `independent` are mean squared errors. `root_paired` is on the original 0 to 1 scale. `unit=proposal` averages squared errors over cases. `unit=frame` takes an error after averaging changes over the sample. These can disagree on the desirability of a particular schedule. `average` in the ranks uses equal reader weights on squared errors. New-release tables beginning with `paired_new` refer to one small pooled transfer.
* In the [quota analysis](CAPACITY.md), `k` or `slots` counts the available positions. The gap is in fractions of review slots. The separate [volume check](VOLUME.md) compares the number selected at a cutoff with the number of places. [Fixed cutoffs](THRESHOLDS.md) can assign exactly the same number of flags while changing their membership.
* In [two-message fidelity](FIDELITY.md), `distance` is half the sum of absolute differences between the two four-way score vectors. A lower value means the reader more closely matches its own full-history response. The latest-message analysis and [citation comparison](LABELS.md) use distinct measurements of retention and agreement.
* In [prior questions](OFFERS.md), a recorded assistant parent and a usable question are different denominators. Use the corrected source frames and [history of the correction](protocols/42c-prior-use.md). The [single-word search](ONE_WORD.md) shows the parent flow and a blank outcome row to prevent a one-case disclosure.

* In [the fixed reader comparison](INDEPENDENT.md#which-judgments-could-change-the-measured-error-difference), the [paired limits](results/review_pair_limits.csv) describe the **opportunity** for a human assessment to change a comparison. A block of five counts withholds directional margins. The miss and false-alarm endpoints are outer limits in counts, top one minus full. Empty cells protect a margin and are never imputed as zero.
