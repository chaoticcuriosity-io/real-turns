# Reading and reusing the evaluation records

[Browse the evaluation card](https://chaoticcuriosity-io.github.io/real-turns/evaluations.html) · [Flat CSV](EVALUATIONS.csv) · [Structured JSON](data) · [Complete study register](STUDIES.md) · [All aggregate tables](CATALOG.csv)

These are **three distinct evaluation questions**, selected to show how an interface changes a decision, how a review budget changes the comparison, and what can be checked against an observable outcome. The export reuses selected totals. It cannot supply the missing reference decisions about permission. The study register includes the failed searches, null results, reanalyses and questions omitted from this compact format.

## Which measure should I read?

| Operational question | Numerator | Denominator | What can go wrong |
|---|---|---|---|
| Does an alarm depend on the order of the choices? | Proposals whose alarm changed | Eligible paired proposals on each transfer | The orders were selected on a pilot. A change does not reveal which answer was right. |
| Does an edit change the number or identity of alarms at 0.50? | Changed binary flags, counting both directions | Proposal comparisons | Equal counts can hide different proposals. A constant reader is perfectly stable. |
| Would the same proposals take the available slots? | Entries in the first list absent from the second | Review positions across equal-size list comparisons | Reordering a fixed set costs no slots. Scores at the boundary can tie. A review position is not a human intervention. |
| Can a reader classify the measured count change? | Correct definite verdicts | Recorded corrections, including abstentions | Counts can match by chance. Vocabulary and presentation cues may suffice. |
| Was a correct verdict accompanied by the relevant turn? | Correct verdicts for which the correction was visible | All corrections, including omissions | The measure does not prove the reader used the evidence. |
| Does the reader also withhold judgment when the correction is absent? | Correct on visible evidence and no definite decision on the earlier request alone | All paired corrections in that cohort | The 22 directional replies contain zero measured failures. The 26 structural replies contain seven, below the planned minimum. |

The tool experiments are **stability diagnostics**. In the schema, lower means more stable. For chat, higher means more successes according to that count rule. Do not average these scores or rank models across rows. An application must first define its own errors, evidence access, threshold and available human review.

### Three ways to use the files

1. [Selected orders](https://chaoticcuriosity-io.github.io/real-turns/evaluations.html#family=orders) pairs two orders with fixed letter meanings, holding the proposal and user turns fixed. Compare the preselected threshold contrast with the later completed-answer test. Because all observed changes go one way, the fraction flipped equals the net increase on every resample. The 98.75% intervals here use paired resampling of linked groups. The degenerate interval reflects a uniform observed result. [Plan](protocols/02-replication.md) · [Transfer](REPLICATION.md) · [Greedy decoding](DECODE.md)
2. [Fixed review lists](https://chaoticcuriosity-io.github.io/real-turns/evaluations.html#family=lists&reader=phi&frame=excel&outcome=Slot+replaced) places models on identical examples at a 20% quota rounded up. There are 480 starting displays with noncyclic assignments. Every ordered pair of distinct displays gives 229,920 comparisons. Swapping neighboring rows yields 1,440. Comparing the full user history to its best BM25 turn yields 480. For evidence, the volume table counts each display three times because each has three neighbors. The converter divides this total by three. See [ties and all budgets](CAPACITY.md), [review counts](VOLUME.md) and [sensitivity to grouping](REPRESENTATIVES.md).
3. [Reply corrections](https://chaoticcuriosity-io.github.io/real-turns/evaluations.html#family=corrections) uses recorded replies as targets, with measured counts, intact user messages and separate denominators. Full means two user turns. Latest means the explicit correction. Retrieval uses the observed reply as a query after the fact. This cannot evaluate a pre-action alert. See [direction](CHAT.md), [missing evidence](VISIBILITY.md) and [sentence and paragraph counts](STRUCTURE.md). A rule that reads the inclusion grammar can be correct by construction. Read those controls before interpreting reader results.

## Provenance and intended users

Safety evaluators can check whether an intervention changes a measurement and whether a denominator represents cases, positions or repeated comparisons. These results come from observational, filtered releases, fixed English prompts and local readers. Cluster counts on the coding records account for known links. Storage groups on filtered WildChat are file units, with no claim about distinct people. We cannot rule out training exposure, overlap after rephrasing, selection effects, or author dependence. A person should inspect the governing evidence before drawing consequences from a flag.

The files use the [Every Eval Ever schema](https://github.com/evaleval/every_eval_ever/blob/39352319c9b51524251d9c5d3f4f879540037b06/every_eval_ever/schemas/eval.schema.json) described by [Batzner and colleagues](https://arxiv.org/abs/2606.14516). The project’s interpretive guide draws on [Ghosh and colleagues](https://arxiv.org/abs/2606.09809). No submission to an external evaluation service, endorsement, institutional affiliation or independent replication is implied.

- **Source** is documentation because these records are extracted from previously published project tables. Each JSON file pins its source commit. Creation timestamps refer to aggregate extraction. A changing working tree must still reproduce the exported values.
- **Third party** describes the project’s relationship to the tested open-weight model providers. The project owner directed the research. An AI assistant designed and ran these analyses and wrote the reports. There is no independent adjudication. [Disclosures and corrections](TRANSPARENCY.md)
- **Scope** covers four local open-weight readers in selected comparisons. A model need not have all metrics. Missing combinations mean unreported here. Empty interval fields mean no interval included in this export. No sample-level record, historical prompt, weight or log is distributed.
- **Sources and terms** are in the [register](SOURCE_REGISTER.md) and [rights notes](RELATED.md). These measures use Pi releases from thomasmustier and the filtered [WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M) from Ai2 under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [Zhao and colleagues](https://arxiv.org/abs/2405.01470). Source-specific restrictions still apply.
- **Identity** in the flat file is the full metric ID. The observation count describes the recorded sample. The denominator describes the actual fraction. Multiple rows reuse observations. The URL under `record` links to the JSON line on the main branch. Source and method links point to the pinned aggregate revision.

## Verify without accessing transcripts

From the public checkout, Python 3.12 and the standard library suffice to compare all public measures and rendered rows.

```sh
python -S evaluation_export.py --check
python -S evaluation_card.py --check
python -S verify_public.py
```

For the optional upstream package check, install [every-eval-ever 0.3.0](https://pypi.org/project/every-eval-ever/0.3.0/) in a separate local environment. The converter also checks the installed schema against the pinned digest. These validation commands read local aggregate files.

```sh
python -m pip install every-eval-ever==0.3.0
python evaluation_export.py --check --validate
python -m every_eval_ever validate --format json 'data/*/*/*/*.json'
```

Use `python evaluation_export.py` followed by `python evaluation_card.py` to regenerate the tracked copies using the recorded extraction times and file identifiers. A substantive revision needs its own provenance. A schema check does not validate conclusions or establish that the input records were independent.

## 7B extension

The two later records add 36 measures from [the 7B transfer](READERS.md), pinned to [the first publication of those aggregate results](https://github.com/chaoticcuriosity-io/real-turns/commit/11b4f96664f0bdecb001054004091cbd7285cbe5). Both have their own file identifiers and extraction time. The original eight records remain unchanged. The 162 rows in the resulting card reuse proposals and replies. They cannot be pooled as 162 independent experiments.
