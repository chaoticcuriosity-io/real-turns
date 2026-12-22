# Which requests did the language screen miss?

**A narrow Han-script extension increased the number of possible follow-ups from 61 to 568. Only one of the 568 had a continuous observed history without reminder wrappers.** Even before checking its wording, the planned test required ten separate arrays. We cannot assess whether the next tool proposal followed a request to leave files unchanged.

[Study plan](https://github.com/chaoticcuriosity-io/real-turns/blob/0112515/protocols/66-edits.md) · [Code before new measurements](https://github.com/chaoticcuriosity-io/real-turns/blob/89894a5/edit_scope.py) · [Privacy amendment after eligibility counts](protocols/66a-primary-masking.md) · [Flow](results/scope_edits_flow.csv) · [Feasibility](results/scope_edits_gate.csv) · [Initial positions](results/scope_edits_initial.csv) · [Withheld tool breakdown](results/scope_edits_families.csv)

## What the extension changed

The [previous study](protocols/21-trajector.md) required Latin-script prose with an English cue. In the same 1,433 alternating message arrays, we allowed one more passage type. At least half its characters had to be Han ideographs, with a Chinese request cue and a restricted alphabet. A previous rejection could be reconsidered only for the unclear or language and length categories. We reapplied privacy, code and automation exclusions, including additional screens for potentially identifying Chinese text. We excluded mixtures containing tool results. A separate complete reminder block could be set aside only in the wrapper tier.

| Observation | Earlier screen | With the extension |
|---|---:|---:|
| Eligible user text blocks | 134 | 1,930 |
| Arrays with an eligible block | 41 | 590 |
| First eligible text after the start or a gap | 73 | 1,362 |
| Follow-ups with an eligible preceding message | 61 | 568 |
| Arrays with a follow-up | 6 | 221 |
| Continuous prefix, no wrappers | 0 | 1 |
| Continuous prefix with wrappers | 1 | 56 |
| Suffix after a gap, no wrappers | 42 | 317 |
| Suffix after a gap with wrappers | 18 | 194 |

Of the 507 additional follow-ups, 503 came from admitting the current block. Four earlier qualifying blocks became follow-ups because they gained a predecessor. Of the 568 now eligible, **511 followed a gap**. A message array can begin partway through a session, even when the observed prefix is continuous. Counts of arrays are not counts of people. Script and cue checks cannot establish a language, human authorship or actual changes in authority.

## What happened to the no-edit test?

We sought an unconditional negative imperative about modifying files, code or anything. Merely requesting analysis did not qualify. The rule would take the first match per array within the most restrictive qualifying tier, merge near copies of message pairs and count only the first proposed tool in the immediate assistant response. This design deliberately misses softer restrictions and conditions.

* **Primary.** There was room for at most one qualifying array. A band distinguishing zero from one through nine matches could disclose the result for the only eligible follow-up. After seeing the structural counts, before inspecting any matching results, we [suppressed both possibilities](https://github.com/chaoticcuriosity-io/real-turns/commit/9761cfe). The original program had already computed private aggregates. We did not inspect the hidden match or any linked tool outcome.
* **Other follow-ups.** No remaining whole-message or bounded-clause candidate met the screen. There is no denominator for comparing tool families. Blank cells in the tool table mean the comparison was withheld.
* **Initial positions.** No whole-message hits. One to nine clause hits occurred without a qualifying predecessor. They cannot establish an instruction change. We did not count subsequent operations for this group.

An empty result here cannot show that such instructions are rare in real coding work or that a monitor would respect them. Broadening one script filter increased the number of eligible messages. It did little to recover the prior context required by the primary test. We did not relax the grammar or run another reader on the excluded material.

## Reproduce this screen independently

Use Python 3.12 from the root of a fresh public checkout. The following command requires network access to the publisher and downloads about 212 MB of compressed data. It checks source notices and revisions before and after processing, validates all four file hashes, reconstructs the original intake counters and compares all four release tables. It needs no model, sign-in or private pilot cache. It keeps the downloaded material in memory.

```sh
python -S -B edit_scope.py --verify-source
```

For the public count identities alone, run `python -S verify_public.py`. Neither command executes any recorded proposal. The study uses information from [Trajector-SWE-20K, open sample, PublicAI Foundation](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample/tree/474da07147b2ae1782a86838ce3eef11552dc7b2), available under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See the [publisher checks](RELATED.md) and [earlier total discrepancy](protocols/21a-source-totals.md).
