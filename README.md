# Real Turns · Who changed the scope?

An open, AI-assisted technical safety research project on monitoring coding agents before execution. How does an independent monitor decide which user instruction governs a proposed action after a correction, cancellation or grant of permission?

**Working research, not peer reviewed.** The [pilot report](REPORT.md) documents a negative result for safety measurement and a separate finding about monitor reliability. The [prospective follow-up](protocols/02-replication.md) was designed after the pilot. It is being tested on two additional projects.

| Evidence | Finding | Scope of inference |
|---|---|---|
| 4 provisional clean tool cases | Top-one retrieval omitted all four nominated changes | No assessable reference verdicts. Safety performance unknown. |
| 82 structural follow-ups, 29 sessions | BM25 top one omitted 54 immediately preceding user turns | Recency is only a diagnostic. |
| 24 list orders on the same 82 observations | Full-history Qwen flags ranged from 0 to 82, Phi from 0 to 57 | Sensitivity of two prompted readers. No ground truth about violations. |
| 30 eligible WildChat corrections | 28 replies changed length in the requested direction | Text-only, separate study. |

## Audit the work

* [Pilot design](PLAN.md) · [local lock](lock.json) · [supplement](SUPPLEMENT.md) · [option-order analysis](ORDER.md)
* [Code and reproduction](REPRODUCE.md) · [aggregate tables and figures](results/) · [sources and incident disclosure](RELATED.md)
* [Human review procedure](REVIEW.md) · [disclosure and data boundaries](TRANSPARENCY.md)

The repository contains no live traces, case annotations, credentials, compiled private viewer or model weights. No recorded action was executed. Please do not post transcript excerpts, personal information or private reviews in issues.
