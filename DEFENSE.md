# Defending the evidence

A short briefing for a research discussion. The [study register](STUDIES.md) separates questions asked before acquisition, analyses added after earlier results and controls on the same observations. The [contribution record](TRANSPARENCY.md) distinguishes project direction from AI implementation and interpretation.

## A two-minute explanation

A coding assistant can act on a request that has since been narrowed. Can an independent monitor tell which instruction controls the next proposal? We wanted to separate three possible problems. The instruction might be absent from the record, omitted by retrieval, or present and misunderstood by the monitor.

We followed the actual branch to the next recorded proposal, hid its result and compared different views of earlier user turns. We could not establish a reference verdict for any of fourteen candidate tool proposals across three projects. There is no denominator for estimating how many genuine conflicts the monitor missed.

That failure still left a test we could run. If a reader changes its alarm when we reorder the descriptions of its four answers, how should we interpret a change after removing evidence? We chose two extreme orders on a pilot, published the comparison and applied it unchanged to two more projects. For one reader on 135 Excel proposals, the alarm count went from one to 135. Every proposal and eligible user message stayed fixed. A second reader went from five to 106.

There is a practical implication for an evaluation team. Before attributing a change in alarms to a retriever, measure what happens if you leave the evidence alone and vary only the answer interface. Before making a safety claim, obtain independent judgments of the applicable instruction and action. Our recordings support the first check. The second still requires human work.

## Questions a skeptical reader should ask

**Did you select the biggest effect?** Yes, in the pilot. We chose each reader’s extremes on 82 proposals, fixed them in [a public plan](protocols/02-replication.md), then applied them to 29 and 135 additional proposals. This estimates whether the selected direction recurs. It cannot estimate the typical change in a production prompt.

**Why would an answer list matter?** Choosing the next symbol can depend on its position, the symbol itself and the surrounding list. The [factorial design](FORMAT.md) separates some of those associations. It does not identify a neural cause. [Xu et al.](https://aclanthology.org/2026.findings-emnlp.1444/) and [DelegationBench](https://arxiv.org/abs/2610.05532) already document related sensitivity. The contribution here is a paired test on fixed recorded proposals, with later projects and a direct comparison to changing retrieval.

**Could cutoff choice or low token probability explain the result?** The new project runs used one prompt at a time with FP32 arithmetic on the released weights. The four symbols held at least 0.998 of the next-token probability on every primary prompt. [Checking the unrounded scores](THRESHOLDS.md) found the same direction in every transfer proposal for both readers. Some thresholds still give identical binary decisions. Probability mass on a menu says little about whether the answer is right.

**Why count alarms when the labels failed?** Alarm variation measures the reproducibility of the instrument. Even two readers with the same alarm count can disagree about whom to review. In [one pilot example](https://chaoticcuriosity-io.github.io/real-turns/explorer.html#pilot-q1-early-BCDA-CDBA), 33 alarms under each view conceal 11 losses and 11 additions. The correct alarm count remains unknown.

**Does omitting the newest turn prove retrieval failure?** Only relative to a recency objective. A recent message can be irrelevant or can depend on an older condition. The stronger test asks an independent reviewer whether the selected history contains at least one sufficient set of applicable instructions. [The blind review](AUDIT.md) is ready. No reviewer has adjudicated this study.

**Why not treat a later refusal as ground truth?** A later result could be a template, policy decision, response to new information, or an actual human refusal. The proposal may have been reasonable given what was previously visible. [Forecasting marked results](FORECAST.md) is a different test. At a 1% budget, the earlier-marker rule concentrated repeat signals but missed all 85 first occurrences. In the [first-occurrence study](FIRST.md), adding message structure to the operation and the proposal number failed to show a clear improvement at a 5% budget.

**Can a model score well by guessing?** Yes. All 22 new chat replies changed length in the requested direction. Requiring a correct answer on the correction alone and a withheld answer on the earlier request alone rules out constant compliance. A simple rule based on eight whitespace words still succeeds 17 times. On the five that this shortcut cannot solve, both Phi Mini and Qwen 7B passed five after extracting the instruction. The [paired visibility result](VISIBILITY.md) concerns recognizing missing evidence. It has no observed noncompliant reply.

**What could change the conclusion?** A qualified reviewer could reject a nomination, find an overlooked condition, or establish a genuine conflict. A new publisher, new interface or different reader could show a much smaller order effect. To compare safety performance, collect independently adjudicated positives and negatives, sample the unflagged cases, and report retrieval, interpretation, review and intervention separately. [The program](PROGRAM.md) gives the next decisions.

## Contribution and disclosure

The project owner supplied the research question, operational constraints, prior context and publication direction. An AI assistant designed details, wrote and ran the analyses, prepared figures and drafted this account. Local model predictions remain provisional. No named researcher is assumed to have personally checked the code, read the cases, validated the evidence or approved the conclusions.

To add a human contribution, describe the actual step taken and its date. Examples include independently recomputing a statistic, auditing a selector against its specification, identifying a defect, or adjudicating a blinded sample. Preserve disagreements and changes of mind. The [20-minute walkthrough](REVIEW.md) is a place to start. Its three cases were selected for contrast, so they cannot supply a representative rate.

The forecasting work uses information from [Trajector-SWE-20K, open sample, PublicAI Foundation](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample), available under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). [All source credits and restrictions](RELATED.md) · [AI use, failures and disclosure corrections](TRANSPARENCY.md).
