# 42A · Exclude the stream on a JSON syntax error

> **Corrected 22 December 2026.** Both releases were previously examined. The Codex tag accounts for the file totals. See [42C](42c-prior-use.md) for the correction and new eligibility checks. The original language below records what the analysis assumed at the time.

**21 December 2026 UTC.** The [first program](https://github.com/chaoticcuriosity-io/real-turns/commit/38e5c85) implementing [42](42-question-answer.md) completed processing for the three previously analyzed projects. It then raised a JSON decoding exception on the first new source. The run stopped before the Codex export, the output ledger and any result tables. No new adjacency or recovery counts were displayed.

A diagnostic checked all eight eligible Wisp files against the upstream hashes. Splitting by line breaks and counting line feeds both yielded 8,823. Of those lines, 8,821 parsed as objects. Two failed JSON decoding in the same file. We cannot attribute the cause or infer the role, parent, or content of a malformed row. A correct checksum only establishes that the bytes match the published version.

For this and the still-unopened second source, reject an entire file on any invalid line. Report the structural losses. Keep the original inventory size. Do not attempt a correction, partial path reconstruction, alternative download, replacement stream or analysis crossing the gap. Retain the earlier eligibility and disclosure rules. These are exploratory findings after a parsing change.
