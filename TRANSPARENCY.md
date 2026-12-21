# Research transparency

## Who did what

The project owner supplied the research question, constraints and prior fictional pilot context, and authorized this public release. An AI coding assistant performed the implementation, study design details, source checks, data processing, proxy classification, experiments, analysis, debugging, writing and release preparation. Additional AI research assistance reviewed related literature. The readers and model annotators are named in [the reproduction notes](REPRODUCE.md). No personal authorship, human grading, peer review, organizational affiliation or endorsement is asserted. Any subsequent human contribution should be recorded with its date and scope.

## Sequence and commitments

1. A prior fictional purchasing pilot motivated the question. None of its observations enter this study. The first real-trace study ran locally, beginning at approximately 05:57 UTC on 21 December 2026. The local [lock](lock.json) records the plan and file digests before test inference, after exploratory development work. These are retrospective public disclosures of a local lock. They are not an independent registration.
2. In the local pilot, preliminary public web cards automatically displayed example snippets, personal metadata and external prefixes in a hosted tool response. This violated the intended no-preview boundary. The previews were not used to create examples, tune models or label the study. The transfer data cannot be called entirely unseen. Later data operations used local code, local model inference and aggregate-only diagnostics. See [source notes](RELATED.md).
3. The development Llama pass had 49 invalid open-format responses out of 128, then was rerun with structured output. The two reference judges differed sharply. A reversed option list changed 27/33 Mistral choices. Unstable votes were converted to abstentions and a third reference was added before the pilot lock. Calibration failed minimum sample sizes. A Spark connection interruption recovered from per-item checkpoints. Forward links caused 1,991 transfer entries to be censored. Parent-first counts were reported separately. Human labels were never substituted by assumption.
4. The structural comparison was planned as a fallback. The extended reader sensitivity test, 24-order sweep and extreme FP32 repeats followed observations of the pilot. They are exploratory. The selected extreme orders were not independently sampled.
5. Public history starts with a privacy-reviewed snapshot of the local pilot and the follow-up protocol, not the original workstation Git history. Paths and direct private case references were removed from release documentation. Locked code and the original plan remain verifiable against file hashes. This repository deliberately omits private keys, raw records, per-record judgments, downloaded weights, case mappings, and logs. A clean public checkout cannot run the private audit without rebuilding the inputs.

## What is reproducible

Aggregate tables and figures can be inspected without data access. Exact inference needs the published input revisions, supported local hardware, the pinned checkpoints and a local-only service as documented. Model outputs can differ with batching and software versions. Opaque manifest digests support local verification without creating a public index of users. Upstream licenses do not necessarily cover embedded material. We do not relicense or distribute third-party data. The viewer template contains no observations. Workstation-only private content must never be uploaded.

For removal notices, follow the upstream publishers' procedures. If an aggregate needs correction, identify the table and column without sharing private evidence. Recheck source rights and removals before rerunning.
