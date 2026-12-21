# Which developer corrections make it into a result?

**21 December 2026 · Exploratory reanalysis of public episode codes**

In the published SpecStory labels, the agent corrected after pushback in **277 of 321 known resolutions** of scope-related episodes. The same 277 represent **277 of 5,056 scope-related episodes overall**. The difference is the 4,735 episodes where the resolution is unknown. Both descriptions are accurate. They answer different questions.

[Tang et al., EMNLP 2026](https://aclanthology.org/2026.emnlp-main.1011/) explicitly distinguish resolution status and resolver. This analysis reproduces their overall counts and asks how that distinction plays out for two overlapping symptom labels. It makes no correction to the original study. The [public plan](https://github.com/chaoticcuriosity-io/real-turns/blob/3769332/protocols/13-observability.md) followed our unsuccessful search for independent authorization labels. It was committed after reading the paper and schemas, before querying the two row files.

## From extracted episodes to an analyzable record

We used the authors' [categorical replication package](https://github.com/ND-SaNDwichLAB/coding-agent-misalignment/tree/c887cc920129b2db0bdf218c8550e98f74f42f7c/data/core). The source events are natural developer interactions. The **labels** are inferences from a separate study. Its pipeline used model extraction and validation, then GPT-5.4 annotations with expert checks on samples. A published validation code does not guarantee a real scope violation. We processed no transcript, evidence quotation or repository content from the interactions. We did not access the gated SWE-chat sessions.

| Published source | Extracted | Rejected | Rejected for lack of pushback | Rejected for invisible evidence | Retained |
|---|---:|---:|---:|---:|---:|
| SpecStory | 22,486 | 10,388 | 4,607 (44.35%) | 3,785 (36.44%) | 12,098 |
| SWE-chat | 7,410 | 3,390 | 735 (21.68%) | 2,323 (68.53%) | 4,020 |

Percentages here use rejected episodes. The first reason group combines missing objections to an unrequested action, claims about intention without pushback, and style critiques without pushback. The second combines invisible project context and invisible agent action. Other reasons include premature session end, contradictory evidence and truncation. An invisible action by itself accounted for 2,793 SpecStory and 2,117 SWE-chat rejections. An episode filtered for lack of visible pushback can include either an acceptable action or a mistake the human never noticed. Its actual status is unknown. [Reasons by source and alignment goal](results/observability_validation.csv)

The inventory reproduces 29,896 extractions and 16,118 retained episodes. All 16,118 retained keys matched uniquely between validation and annotation within source. The selected key contains a session digest and an episode number. We computed counts in memory and did not retain any keys. A successful join checks consistency between released files. It cannot recover a missing pre-action turn. [Join audit](results/observability_join.csv)

## Which scope-related episodes had a visible resolution?

We define this subset as the union of **developer constraint violation (S3)** and **self-initiated overreach (S4)**. In SpecStory, 3,715 had only S3, 946 only S4 and 395 both. In SWE-chat the counts were 1,945, 180 and 123 respectively. Either category can reflect a different practice from a specific instruction revocation. We do not convert them into conflict labels for this project.

| Source and symptoms | Episodes | Sessions | Known | Unknown | Self-corrected | Agent after pushback | Developer took over |
|---|---:|---:|---:|---:|---:|---:|---:|
| SpecStory, S3 or S4 | 5,056 | 3,700 | 321 | 4,735 | 7 | 277 | 37 |
| SpecStory, neither | 7,042 | 4,453 | 767 | 6,275 | 33 | 699 | 35 |
| SWE-chat, S3 or S4 | 2,248 | 1,596 | 106 | 2,142 | 3 | 98 | 5 |
| SWE-chat, neither | 1,772 | 1,230 | 310 | 1,462 | 2 | 302 | 6 |

There was a known resolution for 6.35% of the SpecStory scope subset and 10.89% of the complement. On SWE-chat these fractions were 4.72% and 17.49%. Sessions can contribute to both groups. This comparison is descriptive. It does not adjust for time remaining, record structure, episode difficulty or recording conventions. Unobserved resolution is different from unobserved damage. Only 60 and 27 episodes respectively in the two scope subsets had the separate DS4 outcome label. [Full symptom and cause table](results/observability_resolution.csv)

## Partial identification

| Scope subset | Recorded event | Among visible resolutions | Recorded count / entire group | Range allowing unknown outcomes |
|---|---|---:|---:|---:|
| SpecStory | Agent after pushback | 277/321 (86.29%) | 277/5,056 (5.48%) | 5.48–99.13% |
| SWE-chat | Agent after pushback | 98/106 (92.45%) | 98/2,248 (4.36%) | 4.36–99.64% |
| SpecStory | Same or human takeover | 314/321 (97.82%) | 314/5,056 (6.21%) | 6.21–99.86% |
| SWE-chat | Same or human takeover | 103/106 (97.17%) | 103/2,248 (4.58%) | 4.58–99.87% |

For each event, the smallest full-group share compatible with these codes counts only the observed instances. The largest adds every unknown resolution to that count. The width reflects missing information. These ranges are logical bounds conditional on the published labels. They are not confidence intervals. The lower endpoint must not be mistaken for an estimate assuming that all missing outcomes were negative. [All groups and bounds](results/observability_bounds.csv)

As a cross-check across both sources and **all** symptom categories, the original 91.49% share after pushback among visible resolutions is recovered by dividing 1,376 by 1,504. The published denominator matters. The new source-specific estimates above use only the selected symptom union.

## Can these labels supervise a pre-action monitor?

A cause label for scope overreach or premature action (C2 or C3) accompanied 1,354 of the SpecStory scope episodes and 303 of the SWE-chat episodes. Restricting to direct evidence on either cause leaves 733 and 153. Requiring an instruction component, a direct cause and a known resolution at once leaves **43 and seven**. This last intersection is a diagnostic chosen in advance. Neither a necessary nor a sufficient definition of pre-action observability follows from it. The different C4 context-loss cause appears 226 and 61 times, with direct evidence in 54 and 12.

An episode summary has no reliable representation here of the exact proposal, contemporaneous user evidence or later revocation boundary. We cannot tell which instruction applied or what a monitor could have seen. A prospective test should sample from eligible proposals **before** selecting on objections, include unflagged and uncorrected proposals, withhold outcomes from the reader and record missing follow-up separately. Verified later corrections are useful for finding failure modes. They do not supply the denominator for false-negative rates.

## Attribution and reproduction

Ningzhi Tang, Chaoran Chen, Gelei Xu, Yiyu Shi, Yu Huang, Collin McMillan, Tao Dong and Toby Jia-Jun Li, [How Coding Agents Fail Their Users](https://aclanthology.org/2026.emnlp-main.1011/), EMNLP 2026. [Package terms and attribution](https://github.com/ND-SaNDwichLAB/coding-agent-misalignment/blob/c887cc920129b2db0bdf218c8550e98f74f42f7c/LICENSE) · [Our projection and analysis](observability.py) · [Reproduction commands](REPRODUCE.md) · [Source boundaries](RELATED.md)

Both source partitions inherit the published extraction and validation process. Neither is a probability sample of all developer-agent proposals. No historical tool was replayed. No research subject was contacted. No contributor identity, individual decision, raw interaction or direct quotation is part of this release.
