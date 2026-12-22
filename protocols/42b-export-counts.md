# 42B · A different inventory and ambiguous identities

> **Corrected 22 December 2026.** Both releases were previously examined. The Codex tag accounts for the file totals. See [42C](42c-prior-use.md) for the correction and new eligibility checks. The original language below records what the analysis assumed at the time.

**21 December 2026 UTC.** After the [file-level exclusion](42a-record-integrity.md) the second run completed the Wisp parser and stopped at the check for 73 sessions in the [Codex export](https://huggingface.co/datasets/RangaPrasath/coding-sessions/blob/9745612dbb84733bd9da15544e7ca8cebaa82c2a/README.md). No outcome or adjacency tables had been written or inspected. A separate integrity pass counted stream containers, message objects, identifiers and whole-array fingerprints at the verified revision. It returned only totals.

| Quantity | Data card | Pinned JSONL |
|---|---:|---:|
| Session arrays | 73 | 79 |
| Message objects | 22,528 | 22,876 |
| Distinct session identifiers | Unspecified | 70 |
| Distinct arrays by whole-message fingerprint | Unspecified | 79 |

Five identifiers each referred to more than one distinct array. The 14 affected arrays contained 5,356 messages. The remaining 65 contained 17,520. We cannot tell whether the conflicts represent different captures, branches, reused identifiers or another export feature. The counts alone cannot explain the card discrepancy.

Use the observed inventory as an explicit guard. Carry all 79 through structural accounting. Before measuring an adjacency drop **all** arrays with ambiguous identifiers as planned. Do not merge, keep the longest, deduplicate by text fragment or substitute a different export. Keep this frame exploratory and separate even if its apparent yield is higher than that of verified trees. None of it can satisfy the distinct-publisher criterion in [42](42-question-answer.md).
