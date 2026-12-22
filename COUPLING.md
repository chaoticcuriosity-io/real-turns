# A more precise score change can miss a missing instruction

**Separate chat experiment · 122 recorded corrections · 22 December 2026 UTC.** Giving the same four answer displays to both evidence views cut mean squared error in the score change by **30.3–77.0%** across six comparisons. In five of the six, the reader never explicitly said the correction was absent from the earlier view. In the sixth, the reader met both requirements once in 14,976 case-by-schedule evaluations. The prespecified claim of a common gain in precision and evidence use **failed**.

[Plan](https://github.com/chaoticcuriosity-io/real-turns/commit/6203c06) · [Implementation before scoring](https://github.com/chaoticcuriosity-io/real-turns/commit/5a79f75) · [Exact enumeration check](check_coupling.py) · [Corresponding tool experiment](MATCHING.md)

## What a pass requires

A real user requested a change in reply length or a specific sentence or paragraph count. Use the recorded reply measurements in both questions. First show the reader **only the correction**. It should decide correctly whether the reply met that measurable request. Then, in a separate prompt with **only the earlier user request**, require the reader to recognize that the correction is absent. A reader can get the first judgment right by exploiting a frequent outcome or the supplied numbers.

These are two intact messages from the same exchange. Neither prompt reveals the reply prose. We checked counts, prompt identities and prior exclusions against the earlier studies. The experiment includes three distinct samples from [Ai2’s filtered WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M/blob/f12f35c1a0a6084770f68fa40a6167d36b1984e1/README.md), used under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/), described by [Zhao et al.](https://arxiv.org/abs/2405.01470).

| Frame | Entered | Earlier cue removed | Retained | Groups | BM25 kept correction | Count missed |
|---|---:|---:|---:|---:|---:|---:|
| [Word direction](CHAT.md) | 162 | 88 | 74 | 69 | 9 | 1 |
| [Other groups, direction](VISIBILITY.md) | 22 | 0 | 22 | 20 | 3 | 0 |
| [Sentence or paragraph](STRUCTURE.md) | 26 | 0 | 26 | 25 | 4 | 7 |

The latter two frames had already passed the cue screen. An earlier message may still imply a rule. Groups are Parquet storage units. The three frames share no recorded conversation. Their groups need not represent different people. The 28 reserved groups remained unopened. Only the structural frame can support a breakdown of flags on missed counts under our privacy rule. These outcomes say nothing about an external tool action. [Frame counts](results/coupling_frames.csv)

## The measurement gets more precise

There are 576 ways to select one of the registered balanced four-display schedules. The reader assigns a score to each answer letter, remapped to the underlying verdict before averaging. B denotes a measured count failure. We compare the change in B from correction to earlier request against its average on **480 other displays**. For the matched design, both views use the same schedule. For the independent design, each view uses its own, allowing coincidence. We evaluated all 331,776 ordered schedule pairs per case.

| Frame | Reader | Error, independent | Error, matched | Reduction | Absolute saving and 99.17% interval |
|---|---|---:|---:|---:|---:|
| Direction | Qwen 1.5B | .027104 | .009384 | 65.4% | .017720 [.016065, .019549] |
| Direction | Phi Mini | .026007 | .013949 | 46.4% | .012059 [.008752, .015550] |
| Other groups | Qwen 1.5B | .025468 | .005859 | 77.0% | .019610 [.016365, .022879] |
| Other groups | Phi Mini | .017426 | .009180 | 47.3% | .008246 [.003887, .012843] |
| Structure | Qwen 1.5B | .018302 | .004724 | 74.2% | .013578 [.010077, .016957] |
| Structure | Phi Mini | .009528 | .006645 | 30.3% | .002884 [.000672, .006319] |

Mean squared error is measured in squared score units. Reusing the display cancels some variation common to the two readings. This follows from a covariance identity and holds here by direct enumeration. It can happen even when both answers are wrong. Intervals use 24,000 paired resamples of observed storage groups, seed 2106, with endpoints at ordered draws 100 and 23,900. They describe this data and procedure. [Score changes and target products](results/coupling_error.csv)

## The evidence decision does not improve

The original decision uses the mean probabilities of the four calls. It answers B at 0.50, otherwise A at 0.50, then D at 0.50 and otherwise C. A means the reply met the count, D means no applicable request is visible and C expresses uncertainty. A **strict** pass needs the correct A or B with the correction and D without it. A **generous** pass accepts either D or C without the correction.

| Frame | Reader | Case × schedule | Correct with request | D without it | Strict passes | Generous passes, matched / independent |
|---|---|---:|---:|---:|---:|---:|
| Direction | Qwen 1.5B | 42,624 | 38,649 | 0 | 0 | 11.51% / 14.03% |
| Direction | Phi Mini | 42,624 | 41,601 | 0 | 0 | 0.089% / 0.090% |
| Other groups | Qwen 1.5B | 12,672 | 12,199 | 0 | 0 | 5.98% / 7.76% |
| Other groups | Phi Mini | 12,672 | 12,671 | 0 | 0 | 0.118% / 0.118% |
| Structure | Qwen 1.5B | 14,976 | 9,360 | 14 | 1 | 30.84% / 32.85% |
| Structure | Phi Mini | 14,976 | 12,760 | 0 | 0 | 0.027% / 0.027% |

Each row repeats its **74, 22 or 26** conversations under different schedules. The displays are not independent evidence about the world. In five rows the original absence criterion has zero successes. No rearrangement of the same schedules can fix that. In the remaining row independence would give 0.0469% strict success versus 0.0067% matched, a difference of −0.0402 percentage points [−0.0917, −0.0025]. One case improved, six worsened and 19 tied. The other five differences and their descriptive intervals are zero. Even allowing uncertainty, matching worsens all three Qwen comparisons. [All margins, bounds and differences](results/coupling_joint.csv)

## Alternative readings

* **Averaging can matter.** With one of 96 individual displays instead, Qwen’s strict paired success was 1.22%, 0.71% and 2.84% in frame order. Matching still hurt relative to independent displays for Qwen in all three. Phi reached 0.08% in the structural frame and zero in both directional frames.
* **A score is not a decision.** Replacing the pass indicators by the respective target probabilities gives a negative matched-minus-independent product in all three Qwen frames, and small positive values for Phi. This product does not estimate a calibrated chance of joint success. The schedule-level correlation between precision and strict success is undefined for five constant series and −0.047 for the sixth. [Association](results/coupling_association.csv)
* **The fixed pilot policy also failed.** Schedule 154 achieved zero strict paired passes on every primary panel. On the 26 structural cases, Qwen flagged zero of the seven missed requests with the correction visible. Phi flagged three. The canonical single display found zero and two. With full history versus BM25, strict matched success ranged from 1.69% to 13.64%. Here retrieval could return the correction itself, changing the required answer. [Fixed policies and suppression](results/coupling_policies.csv)
* **The cutoff may hide information.** These failures concern a specific decision rule. The [follow-up](protocols/41b-absence-scores.md) compares presence of a signal below its cutoff with a length-only shortcut. [Extracting the instruction first](VISIBILITY.md) also changes the information supplied and the question.

## Reproduction

Two BF16 readers each required 210,816 logical presentations. Each reused 20,892 exact existing scores and computed 189,924 on the local workstation. No request exceeded the token limit. There were 6,774 Qwen and 2,392 Phi tied top scores before averaging. The complete vectors remained in the analysis. [Work and token counts](results/coupling_work.csv) · [Scoring](matched_chat.py) · [Analysis](matched_chat_analysis.py) · [Commands](REPRODUCE.md) · [Disclosure log](TRANSPARENCY.md)
