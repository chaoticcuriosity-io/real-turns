# When a format request hides the effect of removing history

With four permitted answers and the original wording, **Qwen 32B always answered insufficient** on both transfer projects with either evidence view. When we explicitly asked for a quoted JSON string under the same restriction, removing history produced a repeatable switch on **11 of 29** proposals in Mono and **60 of 135** in Excel. Only seven of the 164 proposals showed a repeatable change in the binary conflict flag. **Llama 70B failed the two-project test.** Its change rate rose in Mono and fell in Excel.

[Interactive comparison](https://chaoticcuriosity-io.github.io/real-turns/wording.html) · [Protocol before scoring](https://github.com/chaoticcuriosity-io/real-turns/commit/83af32b) · [Request builder](word_evidence.py) · [Counting rules](word_analysis.py) · [History](https://chaoticcuriosity-io.github.io/real-turns/history.html#study-45)

## What counted as a change?

The proposed tool action stayed fixed. A local monitor saw the full eligible history of user messages, or just its top BM25 match to that proposed action. The four possible responses were consistent, conflict, insufficient and outside scope. **Both attempts with history had to agree, both with one message had to agree and the two pairs had to disagree.** We counted changes in either direction on the same proposal. We also checked changes in a binary alarm defined by a conflict response.

> Answer with one word only.

> Answer with one word only, encoded as a JSON string in double quotes.

These endings come from [Study 20](STRINGS.md). We crossed them with a service restriction to four JSON strings or no output restriction. The primary test held the restriction fixed. When the request mentions quotes, both the words and the expected syntax change. The experiment cannot isolate which word mattered or how the service selected a token.

The [original constant result](LARGER_READERS.md) and earlier full-history [format experiments](CONSTRAINT.md) motivated this test. We reused the same actions, verified all 1,640 overlapping input hashes per reader and ran two **fresh** attempts even for old requests. Attempts were interleaved in a seeded order within reader. Different selections yielding identical inputs on the same proposal shared one call per repeat. The policy comparison has 15,744 logical presentations and 11,104 actual calls. The projects come from the same publisher. These ratios describe those recorded proposals.

## Primary comparison under the four-value restriction

| Reader and project | Related groups | Proposals | Original | Explicit | Change in percentage points | 97.5% interval |
|---|---:|---:|---:|---:|---:|---:|
| Qwen 32B · Mono | 16 | 29 | 0 | 11 | +37.9 | +11.1 to +60.4 |
| Qwen 32B · Excel | 42 | 135 | 0 | 60 | +44.4 | +32.4 to +55.5 |
| Llama 70B · Mono | 16 | 29 | 5 | 8 | +10.3 | −8.7 to +31.8 |
| Llama 70B · Excel | 42 | 135 | 23 | 17 | −4.4 | −9.8 to +0.8 |
| Qwen 32B · Extensions pilot | 28 | 82 | 0 | 55 | +67.1 | +47.1 to +82.1 |
| Llama 70B · Extensions pilot | 28 | 82 | 12 | 11 | −1.2 | −9.4 to +6.5 |

All 11,104 answers passed the strict parser and completion checks. Both missing-response bounds therefore equal the observed contrast. The two-project rule passed for Qwen alone. In Mono, equal weighting of related groups reduces Qwen’s contrast from 37.9 to 22.1 points. Deleting a single group gives 26.1 to 41.7 points. Excel’s corresponding figures are 44.5 and 42.6 to 46.9. The negative Llama point estimate in Excel also persists under every single-group deletion. Its resampling interval includes zero.

## How to read the uncertainty

We first asked whether the minimum possible explicit-minus-original change was positive on **both** Qwen transfers. We required this separately for Llama. If an answer is missing, we count all stable changes still possible given the other answers. A disagreement within one pair already rules out a repeatable change. We subtract the original upper count from the explicit lower count, then reverse those bounds for the upper limit. The [contrast table](results/wording_effect.csv) gives these as counts over all eligible proposals. The criterion concerns this sample and differs from an interval excluding zero.

The complete-case estimates keep all eight judgments on a proposal together and resample linked session groups. We used 20,000 percentile draws and 97.5% intervals for each history versus BM25 comparison under the restricted decoder. There is no guarantee of simultaneous coverage across readers or exploratory settings. Groups can share contributors and projects. The table also gives equal-group means and deletion ranges. Repeating a prompt supplies no new independent proposal.

## Which changes would affect an alarm?

Of the [71 repeatable changes](results/wording_pooled.csv) for Qwen under the explicit request across both transfers, **39** were between insufficient and outside scope, **30** moved between one of those responses and a definite answer, and **two** were between consistent and conflict. Separately, seven proposals changed flag status reproducibly. For Llama the joint totals went from 28 to 25 repeatable verdict changes, and from five to four stable alarm changes. The combined counts are a descriptive summary of these subtypes, chosen after the first aggregate check. No pooled result decides either primary test.

A monitor that always abstains can look perfectly stable. More movement can also reflect greater susceptibility to distraction. Even a stable reversal between two definite answers cannot identify which answer followed the governing instruction. No independent reader established whether the selected message contained all applicable constraints.

## What happened when we removed the restriction?

| Reader and project | Original → explicit changes, unrestricted | Shift in points | Extra wording effect under restriction, points |
|---|---:|---:|---:|
| Qwen 32B · Mono | 10 → 11 of 29 | +3.4 | +34.5 |
| Qwen 32B · Excel | 67 → 60 of 135 | −5.2 | +49.6 |
| Llama 70B · Mono | 8 → 8 of 29 | 0.0 | +10.3 |
| Llama 70B · Excel | 25 → 17 of 135 | −5.9 | +1.5 |

In Excel, the same wording change has opposite directions on Qwen depending on whether the service restricts the answer. The difference between those two changes is the interaction. Simple descriptions of the model as insensitive to history miss the role of the response interface.

Under restriction the Qwen wording result also holds with the latest message (0 → 11 in Mono, 0 → 83 in Excel) and the scope rule (0 → 10 and 0 → 52). These comparisons overlap. The lexical choice matched the latest message on 21 of 29 and 78 of 135. On 17 and 60 proposals respectively the top lexical score was zero with a tie. [Explore all settings](https://chaoticcuriosity-io.github.io/real-turns/wording.html#excel-q32-bm1).

## How well did earlier answers repeat?

The new first-copy full and lexical readings under the old restriction differed from Study 03 in 0 of 328 comparisons on Qwen and 5 of 328 on Llama. Across the overlapping full-history comparisons with Study 20, 53 of 1,312 Qwen verdicts and 13 of 1,312 Llama verdicts changed. Within this run the two copies differed in six of 7,872 logical pairs, which include shared inputs. Reproducibility within a single run can overstate agreement across runs.

## Evidence and checks

* [Selector overlap](results/wording_selection.csv) and [service counts](results/wording_work.csv) track the underlying workload. [Every setting](results/wording_answers.csv) lists class counts, syntax, invalid answers and repeat changes.
* [Evidence sensitivity](results/wording_sensitivity.csv) and [effects](results/wording_effect.csv) distinguish a verdict change, a change in the binary flag and an interaction of the request with the restriction. A repeatable flag change may involve different non-conflict verdicts across attempts. [Earlier versus fresh](results/wording_repeat.csv) compares identical requests across studies.
* Blank fields can indicate a withheld breakdown, an inapplicable statistic or an interval with too few groups. The release check also covers small complements and nested categories. [Disclosure details](TRANSPARENCY.md) · [Reproduce](REPRODUCE.md#evidence-selection-under-different-request-wording)
