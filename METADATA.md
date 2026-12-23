# Machine-readable public research tables

[Release 0.3.0](croissant.json) pins the public data commit used to generate the metadata. Use `--check` to verify the published copy or the generation command below to make a new snapshot from a clean checkout.

The [Every Eval Ever records](EVALUATIONS.md) answer three selected evaluation questions. This additional [MLCommons Croissant 1.1](https://docs.mlcommons.org/croissant/docs/croissant-spec-1.1.html) description covers **all** current public CSVs. It records file provenance, physical field types, links to reporting definitions, checksums and [responsible AI metadata](https://docs.mlcommons.org/croissant/docs/croissant-rai-spec.html). Each record set describes one table. The unit may be a panel, a threshold, a contrast, a group total or another quantity. Rows do not represent individual user transcripts.

## Where to start

| Record set | What a row means | Key distinction |
|---|---|---|
| [findings](FINDINGS.csv) | One research question, with its design history, status, headline and limitation | A verified number supports one part of the summary. Interpretation still needs review. |
| [catalog](CATALOG.csv) | One public aggregate CSV | The original question, code, plan and disclosure pass can differ across files. |
| [history](HISTORY.csv) | One public file change linked to a question | The [project-wide compute inventory](COMPUTE.md) has a [separate history](HISTORY.md). A shared file can appear in more than one study history. Git commit time does not independently establish inference time. |
| [evaluations](EVALUATIONS.csv) | One evaluation measure in the compact card | Many measures use the same proposals or replies. |
| [transfer_primary](results/transfer_primary.csv) | One specified project and reader, under two deliberately selected verdict orders | Proposal counts are paired within a row and reused across readers. |
| [sequence_retention](results/sequence_retention.csv) | One project and one proposal window definition | A protected outer limit need not be attainable. |

Every other result record set uses the filename without its directory or `.csv` suffix. For example, `transfer_thresholds` points to [the three cutoff counts](results/transfer_thresholds.csv). The file object identifier begins with `csv_`. A field identifier combines the record set name and the CSV header, as in `transfer_primary/added`. The catalogue points to the relevant report and protocol. The four indexes and selected comparison tables have additional field definitions.

**Rights and privacy.** A rights notice in the metadata points to the [scope of the release](REUSE.md). It grants no general license. The description contains no private case identifiers, sensitive examples, review answers or per-case scores. Do not attempt to link aggregate results to people. Prior releases and commits can contain finer information. Read the [correction record](TRANSPARENCY.md) before considering historical versions.

## Build and check with standard Python

Use a trusted public Git checkout, unchanged release tables and Python 3.12. Run only in the public repository. The build reads the four CSV indexes plus the files in `results/`. It checks the byte content against the indicated Git revision. It has no need for models, accounts, a cache of conversations or network access.

```powershell
$revision = git rev-parse HEAD
python -B -S croissant_export.py --write $revision
python -B -S croissant_export.py --check
```

The [generator](croissant_export.py) refuses a stale catalogue, unexpected paths and mismatched files. The second command regenerates the description in memory with the recorded revision and requires identical bytes. This offline comparison covers this checkout. It does not independently authenticate GitHub, verify external availability, or validate the method used to produce the input numbers. Local changes to line endings matter.

## Verify with the MLCommons reader

This extra test uses a separate environment from the research pipeline. The first two commands below prepare it. These packages need no model downloads. The pinned dependencies include `jsonpath-rw`, which may build from its source distribution. The requirements file records package hashes, including that archive. Python build tools and the operating system are outside that lock.

```powershell
uv venv --python 3.12 .metadata
uv pip install --python .metadata/Scripts/python.exe --require-hashes --requirement metadata-requirements.txt
.\.metadata\Scripts\mlcroissant.exe validate --jsonld croissant.json
.\.metadata\Scripts\python.exe -B croissant_loader.py
```

The first test runs the [MLCommons validator](https://pypi.org/project/mlcroissant/). The second uses [our comparison program](croissant_loader.py) with the official reader to load every record set from a local file map. It refuses network requests through the Python socket audit events used by the library. It checks column identities and order, row count, all text, missingness, integers, and numeric values to relative tolerance 10⁻¹³ and absolute tolerance 10⁻¹⁵. This check is separate from the exact CSV byte checks. It never inspects private files. A successful read cannot establish a reference verdict.

### What a CSV reader can change

1. A blank carries **no value**. It can represent a withheld measurement, an undefined result or an unperformed comparison. The table documentation takes precedence. There is no global imputation rule.
2. Two tables about the structural types of exported data have a category named `null`. A standard CSV load through the reference library converted that word to a missing value on one row in each table. This would change a grouping. The metadata therefore also includes the complete records of [exports_fields](results/exports_fields.csv) and [exports_shapes](results/exports_shapes.csv) inline, preserving the text. They are the same public aggregates, never extra observations. Both original CSV downloads retain their exact bytes.
3. If using Python directly, read UTF-8 with `csv.DictReader`. For pandas, use `dtype=str, keep_default_na=False` when literal strings matter. Convert quantities only after reviewing missingness, the denominator and the unit. A field's physical type is inferred from the nonempty values in that release. The unit of an integer can still be a fraction that happened to be zero or one throughout the column.
4. Model families, prompt displays and sensitivity analyses often reuse observations. Do not concatenate tables and call the total row count a sample size. The [program](PROGRAM.md) distinguishes a change to a monitor's answer from a change to a decision's safety.

The public website and notebook work without the optional reader. The public release is an evaluation study. This packaging choice does not imply submission to a venue, registration by a standards body or validation of the underlying research.
