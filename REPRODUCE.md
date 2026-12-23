# Real turns · scope changes before action

Read [REPORT.md](REPORT.md) for findings, [REVIEW.md](REVIEW.md) for the 20-minute walkthrough, and [PLAN.md](PLAN.md) for the locked protocol. The private compiled viewer (`private/review.html`) is local to this workstation. See [RELATED.md](RELATED.md) for provenance, public sources, limitations and the landing-page preview incident.

The [release verification log](TRANSPARENCY.md#research-edition-checks-on-23-december-2026-utc) distinguishes checks on the public files from calculations that need the original protected inputs. It also records failures encountered while preparing this edition.

## Rebuild the paper and short technical report

Read the [eight-page technical report](docs/brief.pdf) or the [working paper and supplement](docs/real-turns.pdf). The footers identify the public release. Contents on pages 21 and 22 link to every section. The numbered study links in the footers return to the online register.

Run from a public Git checkout with CPython 3.12. The builder uses local aggregate tables and public text only. In a fresh environment on Windows x64 the following commands reproduced the exact PDF bytes. Other platforms can differ in compression or layout. Replace `Scripts` with `bin` and use forward slashes on Unix.

```powershell
python -m venv .pdf
.\.pdf\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: -r paper-requirements.txt
.\.pdf\Scripts\python.exe paper.py --draft
.\.pdf\Scripts\python.exe brief.py --draft
.\.pdf\Scripts\python.exe poster.py --draft
.\.pdf\Scripts\python.exe report_test.py
```

`--draft` keeps the new file under `output/pdf` for comparison. [The check](report_test.py) reads the written document, checks the page count and navigation, validates link types and repository paths, and compares table entries to the CSVs. It checks all 103 pages against the contents, verifies the study links and caption numbering, and measures selected figures directly in the PDF. It also checks the short report’s two charts against their axes and the poster’s figures against the alarm counts, changes and list turnovers. It does not contact any link target or verify all numerical statements in the prose. The [broader arithmetic checks](#verify-public-results-without-reconstructing-conversations) and the separate model replays below address different questions.

### Print the poster

[The single-page poster](docs/poster.pdf) is A0 portrait, 841 × 1,189 mm. Print at full size or scale proportionally for a smaller sheet. The [editable source](poster.py) draws vector marks and selectable text from public counts. The QR code opens the research site and sends no case data. We decoded it from three rendered image sizes. No physical print test was performed. Read the underlying [primary comparisons](REPLICATION.md), [selection counts](INDEPENDENT.md), [neighboring swaps](ADJACENT.md), [fixed quotas](CAPACITY.md) and [additional readers](READERS.md) in text and tables.

## Present or rebuild the talk

Use the [web talk](https://chaoticcuriosity-io.github.io/real-turns/talk.html) or open `talk.html` in the offline folder. The arrow keys change slides. Press N for notes and links to the underlying evidence. F enters full screen. [The slide PDF](docs/talk.pdf) omits the notes and links back to each screen. Presenting the work requires checking its claims. The owner supplied the research question and constraints. AI assistants designed and ran the analyses and wrote the talk.

Edit [the talk text and links](research_talk.py) in `sections()`. The public CSVs supply the charts and tables. Run `python -S research_talk.py` to write `docs/talk.html`, or use `--check` to compare the current file without changing it. The [styles](docs/talk.css) and [controls](docs/talk.js) have no runtime dependencies. Static mode shows all slides with their notes.

For the PDF, run `python talk_print.py` with Playwright 1.66.1 for Python and Chromium installed. The [print test](talk_print.py) opens the local page offline at twelve sizes and with scripts disabled. It saves `output/pdf/talk.pdf`. With the PDF environment above, run `python report_test.py --slides` to check the printed text against the published talk in addition to the ordinary checks. Chromium includes render dates. Platforms and fonts can change pagination or encoding. Compare the pages and data instead of expecting identical browser PDF bytes.

## Check the narrated research talk

Use [the production and verification instructions](FILM.md) for the animated talk and illustrated transcript. Run `python -S film_check.py` to compare the displayed figures with the public tables and regenerate the captions and transcript in memory. The [cue sheet](data/video_cues.json) contains presentation text and timing only. The existing video supplies the soundtrack for a new visual render. No voice account is necessary.

## Read the project offline

Both early preview archives are superseded. [Download the offline edition](https://github.com/chaoticcuriosity-io/real-turns/releases/download/v0.3.0/real-turns-reader.zip) or use the commands below in a clean checkout of tag `v0.3.0` to build `output/real-turns-reader.zip` locally. Extract the complete folder and open `index.html` in a browser. Use `studies.html` to look up a comparison, its limitations, plan and analysis. Open `tables.html` to browse the aggregate files. `read/analysis.ipynb.html` displays the saved notebook results. The ZIP includes the original notebook and CSV files. Local interactive figures use JavaScript. The rendered articles, source listings and tables work without it. Original repositories, external publications and historical commits still require a connection.

The archive contains the results available at its source revision. GitHub also provides the source code for that revision. Never transfer the private working directory. To build a portable copy from a clean public Git checkout, use Python 3.12 and a separate environment. Run from the repository root.

```powershell
python -m venv .reading
.\.reading\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: -r reader-requirements.txt
.\.reading\Scripts\python.exe reader_bundle.py
.\.reading\Scripts\python.exe reader_bundle.py --check
```

[The builder](reader_bundle.py) reads Git HEAD. Uncommitted changes and local caches do not enter the archive. It validates local references, report fragments and file contents. It records a per-file manifest in the ZIP and the revision in `START.txt`. To compare a downloaded copy, put it at `output/real-turns-reader.zip` in a checkout of the matching revision, then run just the `--check` step. That check compares every file after decompression. An internal manifest can detect accidental changes but cannot authenticate an untrusted download.

In a complete checkout with Git history, `python -S reference_paths.py` checks [current and historical link destinations](reference_paths.py). It reads local object types for cited commits and paths. It does not load earlier table contents or visit the web. The links within a PDF still refer to online material. Use the HTML register and local code listings when offline.

The optional [browser check](reader_test.py) uses Playwright for Python 1.66.1 with Chromium. Run `python reader_test.py --all` in that environment after building the ZIP yourself. It opens all HTML documents in an offline browser context, visits selected pages at two narrow widths, checks for unintended external requests and tests changing an assumption and following a link. It also checks that linked chart settings are actually selected and that the register, evidence map and bibliography downloads stay local. This checks rendering and navigation, with no inference or data collection.

## Work through the results

Read the saved cells in [analysis.ipynb](analysis.ipynb) on GitHub. In a fresh Python 3.12 kernel at the root, use Run All. The only inputs are aggregate CSV files. The code cells import standard-library modules. You can obtain the same printed results without Jupyter.

```powershell
python -S analysis_notebook.py
python -S analysis_notebook.py --check
```

The notebook computes the reference denominator, lexical retention, paired alarms, exact whole-group intervals, fixed-budget comparison, wider display change, blind review prerequisites and a separate missing-instruction test. It is a teaching selection from the full register. Its calculation of the four exact bootstrap distributions uses pairs of integers as dictionary keys. The separately written [16-interval check](recompute_intervals.py) uses a polynomial expansion with packed exponents. Both condition on the published histograms.

The generator directly calls the analysis functions, checks the outputs and compares them with the stored notebook. It never executes source from an existing notebook. Use `python -S analysis_notebook.py --build` to regenerate the file after a deliberate change. During release preparation we also validated the schema with nbformat 5.10.4 and actually ran every cell with nbclient 0.10.2 and ipykernel 6.29.5, using a fresh temporary working directory containing just the aggregate CSVs under `results`. All displayed outputs matched. No protected logs, user decisions, credentials or live models are needed.

## Verify public results without reconstructing conversations

The [machine-readable table guide](METADATA.md) describes how to generate and check the Croissant 1.1 metadata. This is optional. For numeric analysis, preserve literal category names and empty cells when opening the CSVs.

In an extracted release or a fresh repository clone, Python 3.12 or newer is sufficient for the aggregate checks. The command uses the standard library only. It verifies the public part of the original local lock, cell formats, paired identities, selection counts, audit samples and links. It cannot observe upstream traces or human judgments.

```powershell
python verify_public.py
```

The public site contains no private cases. Run `python display_data.py` for the original four figures and `python display_data.py --check` to compare those outputs with the committed files. The website instructions below cover the additional figures. The [paired explorer](https://chaoticcuriosity-io.github.io/real-turns/explorer.html) shows each original pair of alarm counts, additions and losses, including equal-count substitutions. Its display links encode only public conditions.

For a separate, offline DOM test of the public site, install the locked JavaScript test dependency and run the script. The tests cover all combinations of reader, sort order and selected row, and check the chart against the aggregate tables. The site itself has no npm runtime dependency.

```powershell
npm.cmd ci --ignore-scripts --no-audit --no-fund
node.exe site.test.cjs
```

## Limits from visible requests

The [later sensitivity calculation](REPLICATION.md#how-much-could-withholding-change-the-result) needs only the published tables. From the public root with Python 3.12 run

```sh
python -S frame_limits.py --check
python -S visibility_data.py --check
```

These compare the three [alarm](results/frame_alarm_limits.csv), [retrieval](results/frame_latest_limits.csv) and [cutoff](results/frame_grid_limits.csv) tables and the [interactive plot](https://chaoticcuriosity-io.github.io/real-turns/visibility.html). For regeneration use `python -S frame_limits.py --build` and `python -S visibility_data.py`. Section 3 of the [notebook](analysis.ipynb) separately reconstructs the 0.50 limits without reading those outputs. The full offline build regenerates the tables after constructing the earlier review frame. It never assigns an output to a withheld proposal.

## Recheck the source notices online

On 22 December 2026 UTC we added a check of all [29 source releases](SOURCE_REGISTER.md). This late check is separate from the original source-specific intake checks. It needs Python 3.12, public network access and no account. From a trusted public checkout run

```sh
python -B -S notice_snapshot.py --all
```

Use `--review` to check just the four releases used to select the two-project review. The [code](notice_snapshot.py) requests public metadata, discussion summaries and details of open threads, without patches. For the GitHub annotation release the full command reuses [the original check](observability.py) of the repository, public issue summary, license and specification files. It does not request the data files. No call opens a conversation, a reviewer export or a model. The Hub check covers the 28 releases used in the studies. The separately listed gated parent supplied only metadata and is outside the check.

| Verified group | Repositories | Discussions including pull requests | Open | Comments in open threads |
|---|---:|---:|---:|---:|
| Pilot, original transfer check and two transfer projects | 4 | 52 | 13 | 13 |
| Other Hub sources | 24 | 17 | 13 | 15 |
| Hub total | 28 | 69 | 26 | 28 |

All 28 Hub heads matched. We verified public access and recorded a fingerprint per group covering the declared license tags, thread numbers, titles, statuses, pull request indicators, total comment counts and visible current comment text for open threads. The [Hub guide](https://huggingface.co/docs/huggingface_hub/en/guides/community) distinguishes thread listings from detailed discussion events. Hidden comments contribute a placeholder. The code does not print messages or include author fields in the fingerprint. The separate GitHub release passed its original checks. Its issue summary includes comment counts and issue bodies, without individual replies.

If a comparison fails, stop before reconstructing records. Check the current revision, terms and any affected notices. A network failure does not establish a removal. A passing check cannot exclude an earlier omission, a private request, a change to a closed discussion's comment text, or an applicable notice elsewhere. Follow the [handling guidance](REUSE.md#original-records-and-corrections). Do not recover a withdrawn item from a cache or historical revision.

## Rebuild retention directly from public sources

Use Python 3.12 in a fresh public checkout on a trusted local machine. Review the [source terms, redaction caveats and notices](RELATED.md) first. Choose **one** command. Each uses the network and the standard library. Neither needs a model, a GPU, a credential or any earlier cache.

```powershell
python -B -S replay_evidence.py --verify-pilot
python -B -S replay_evidence.py --verify-source
```

The first command checks 48 Pi Extensions rows. The second includes those rows, the original Trace Commons transfer and both subsequent projects. It downloads about 545 MB of session files. It checks every field of the 72 [initial](results/recency.csv) and 24 [transfer](results/transfer_recency.csv) rows after [disclosure controls](public_counts.py). A verification failure produces a nonzero exit without printing the record or error payload. The run uses a temporary subdirectory under `private`. Keep it local, including any residue from a forced interruption.

[This implementation](replay_evidence.py) shares the original intake, event parser, revision checks, keyword expression, stop list and resource vocabulary. It propagates state from parent to child, recomputes eligible suffixes and exact duplicates, constructs an inverted trigram index and takes connected components. It checks those assignments against the original splits. It consumes the first proposal slot even when that proposal is excluded. It scores BM25 and the resource rule separately and checks the actual selected indices against the original selector before comparing totals. The resampling code uses the original seed and cluster order. This preserves the implemented prefilter documented in the [overlap audit](TRIGRAMS.md).

A match verifies the recorded newest-message comparison with the publication filter applied. It cannot establish that the newest message governs an action or validate the common event parser. For the alarm experiment use the separate model runner below.

## Reconstruct a blind review without inference

For an independent assessment, choose the [source-only review](INDEPENDENT.md) **before** inspecting a walkthrough or a previous packet. Read the [source terms and notices](RELATED.md) first. Use a trusted local checkout with Python 3.12. The build downloads about 545 MB of pinned records from Pi Extensions, Trace Commons, Pi Mono and Pi for Excel. It rechecks revisions and removal notices. The first two releases are needed to reproduce exclusion decisions. No authentication, model downloads, GPU or third-party Python packages are needed. Keep original material and any interrupted work private.

```powershell
python -B -S independent_review.py --build
python -B -S independent_review.py --check
python -B -S independent_ratings.py --check
```

The first command needs the network. The other two run offline. Compare the three structural tables [by project](results/review_census_frames.csv), [by order](results/review_census_order.csv) and [by access requirement](results/review_census_requires.csv). A verification failure stops the run. Do not fall back to an unverified source or a previous file. The full private pipeline runs `python independent_review.py --offline` after building 56B. This adds the [earlier-packet comparison](results/review_census_overlap.csv). Only the owner-side reconstruction needs that previous file.

For optional navigation checks after a build, install the project’s locked Node dependencies and run `node chronology.test.cjs --independent`. We also tested `python test_independent_browser.py` with Playwright 1.66.1 and its Chromium build installed locally. The browser test uses an offline context. Neither test submits a response.

Open only `private/independent_tool.html` offline. Follow [the privacy and judgment procedure](INDEPENDENT.md#what-protects-a-reader-from-future-information). For a real exported review, move the original file into `private/` without editing it. From the repository root use `python -B -S independent_ratings.py private-independent-tool.json`, substituting the actual filename. A second distinct filename in the same command preserves both readings and produces a conservative joint summary. The program will not overwrite a different existing `private/independent_summary.json`. Keep separate runs in separate private checkouts. Do not transmit files or treat previous exposure as independent. The review does not feed the public result pages.

## Reproduce the main result without the original cache

For the four [registered alarm comparisons](REPLICATION.md), use a new local clone with Python 3.12 and an empty or absent `private` directory. [The short runner](replay_transfer.py) reconstructs the cohort from public files. It requires no earlier model scores, private key, API token, Spark, Ollama, WildChat, human judgment, JavaScript or earlier study run. Do this on a trusted local machine. The next command downloads about 545 MB of redacted session files over the network. Review the [source notes, removal requests and licenses](RELATED.md) before proceeding. Stop if terms or removals change.

```powershell
python -B -S replay_transfer.py --sources-only
```

**What this checks.** Pi Extensions and Trace Commons are needed to recover prior-session exclusions, even though the contrasts use only Pi Mono and Pi for Excel. The runner rebuilds the Pi split, restores the exact twelve null calibration entries and checks the original three private-file digests in [the pilot lock](lock.json). This does not replay how eligibility for calibration was decided. No fitted cutoff is used. It verifies all four release revisions, file inventories and checksums, compares both project flows, walks backward from the first recorded tool proposals and requires the two prompt builders to agree on all 656 strings before inference. The instrumentation is fixed. The relevant [code for exclusions](transfer.py) is shared with the study.

**What to expect.** Mono must contain 29 proposals from 16 sessions and 16 linked groups. Excel must contain 135 proposals from 44 sessions and 42 groups. These are first eligible proposals after follow-ups, including many without an independently established instruction change. This step checks inputs only.

**To compare model outputs**, set up the pinned Windows CUDA environment in [Fresh setup](#fresh-setup-and-replication) through the Python package install. Skip npm and the pilot compute command. Use the following command in the same checkout. It repeats the source pass. Budget space for the public weight cache and temporary copies, about 25 GiB free in total for both models plus the environment. The original device had 24 GiB of GPU memory. Use one reader at a time on smaller devices where it fits.

```powershell
.\.venv\Scripts\python.exe -B replay_transfer.py --reader both
```

* Choose `--reader q1` or `--reader phi` to restrict inference. Append `--smoke` to execute both orders on the first proposal in each project and suppress every decision. Smoke mode does no endpoint comparison. Use `--models-only` alone to verify the two model repositories and local files without loading session records or using CUDA.
* Model files use the public Hub cache by default. To reuse a directory with named `q1` or `phi` subfolders pass `--weights` and its path. Missing models use the public cache or download. Only pinned tokenizer, configuration and safetensors files enter the temporary inference directory. The loader checks every file against the revision manifest and disables repository code. No authentication is needed.
* The runner makes one FP32 call per presentation with TF32 disabled, verifies each decision using both the four-choice probability and log odds, and recomputes the paired changes, group intervals and threshold checks. It compares every numeric field in [the primary table](results/transfer_primary.csv) and [the threshold table](results/transfer_thresholds.csv) at published precision. A failure reports the stage or affected fields without per-case decisions. Different numerical kernels can change even a median probability. A mismatch needs investigation before claiming exact reproduction.
* Inputs and scores remain local. Temporary files are placed beneath the checkout’s ignored `private` directory and removed on normal completion. An abrupt shutdown can leave sensitive material there. Model files in the Hub cache can persist. The runner prints aggregate diagnostics and never follows recorded links, runs tool calls or submits anything to the project.

### Completed FP32 replay on 22 December 2026 UTC

We used a clean GitHub checkout of [b8b8322](https://github.com/chaoticcuriosity-io/real-turns/tree/b8b8322705aca8162b0685aceca290b442b3e211) with no original case cache. The two pinned sets of weights and the Python environment already existed locally. We pointed the runner at those weights, repeated the public-source acquisition and rebuilt the 164 proposals. Before inference, the two prompt implementations agreed on **all 656 strings**. We then ran the 656 single-presentation calls on the same RTX 3090 Ti used for the first comparison.

All 76 numeric fields across four rows of [primary results](results/transfer_primary.csv) and all 40 across eight rows of [threshold checks](results/transfer_thresholds.csv) matched at published precision. The temporary folder was empty afterward and the checkout remained clean. The recorded run took 192 seconds here, including source, model and prompt checks. Verification calls do not add observations to the sample. They are separate from the retained-study compute ledger.

The replay used the command below in the clean checkout with the local inference environment active. Replace the environment variable with the location of the two pinned weight folders.

```powershell
python -B replay_transfer.py --reader both --weights "$env:REAL_TURNS_WEIGHTS"
```

This verifies the main computation on one installation. We reused weights, parts of the cohort construction code and the same hardware. Neither the complete set of other studies nor the environment installation was repeated here. A genuinely independent reproduction would involve another team. The test cannot determine whether the alarms were warranted.

The next sections document the original larger program. Only the selected full-history contrasts have this short path.

## Resume a private pilot reconstruction

From the project root in PowerShell, rebuild summaries, charts and viewer from saved observations and rerun all checks without networking or inference.

```powershell
.\.venv\Scripts\python.exe study.py --offline
```

A private viewer rebuild never reads human decisions. Export any in-progress review before refreshing. The program writes stage logs only below private/. Inspect them locally if needed. Console diagnostics are aggregates or opaque references.

## Fresh setup and replication

The study ran on Windows build 26300, Ryzen 9 9950X3D (32 logical CPUs), 31.1 GiB system memory, about 381 GiB free disk at start, RTX 3090 Ti (24,564 MiB, 18,867 MiB free at initial inspection), driver 621.47, Python 3.12.10 and Node 26.15.0. CUDA PyTorch 2.15.0+cu134, Transformers 5.23.0 and PyArrow 26.0.1 are pinned in requirements.txt. There was no active workstation Ollama/LM Studio server. Local Transformers handled the workstation jobs. The configured SSH host spark identified a DGX Spark GB10, Linux aarch64, 121 GiB RAM, 564 GiB free disk, driver 580.126.09, Python 3.12.3 and Ollama 0.16.1. The SSH alias was already configured. No network discovery, new credentials, paid inference or driver changes.

```powershell
Set-Location .\real-turns
python -m venv .venv
uv pip install --link-mode copy --index https://download.pytorch.org/whl/cu134 --index-strategy unsafe-best-match -r requirements.txt
npm.cmd ci --ignore-scripts --no-audit --no-fund
.\.venv\Scripts\python.exe study.py --compute
```

Run the setup only on a fresh checkout. The compute command checks current heads, open notice IDs, dataset licenses, file sizes and hashes for the two coding corpora. It uses range reads for the pinned chat columns, with verified byte positions rather than full-shard digest verification. A stale revision or changed notice list stops ingestion. Recheck current cards, rights and removal requests manually before a new study. Never force an older removed file. The exact locked replication requires the owner's pre-existing local Spark checkpoints. No fallback to third-party inference. The offline command needs neither the Spark nor a token. No prior pilot material or code is needed.

To reproduce just the five-file structural smoke run, without evaluating anything, use

```powershell
.\.venv\Scripts\python.exe sources.py pi smoke
.\.venv\Scripts\python.exe events.py pi smoke
```

The original run used the same component scripts in stages, sharing weights across corpora in batch.py. study.py serializes those stages for ease of resumption. Phase caches include input hashes. The frozen Pi split and cutoff manifest checksums must match lock.json. The lock checks for changes, not priority or externally witnessed registration. To run a changed design, fork a separately named study rather than overwrite the lock or reuse outcomes as untouched.

### Local model inventory

A check of the safetensors headers on the verified revisions showed BF16 on every stored tensor in the four workstation models. Qwen 1.5B had 338 tensors, Phi Mini 195, Qwen 7B 339 and Mistral 7B 291. The FP32 comparison casts the loaded module to float32, disables TF32, and scores one prompt at a time. That improves arithmetic precision on these weights. It cannot restore precision absent from the released checkpoints. BF16 panel scoring uses the same files and padded batches. Compare [loading](infer.py) with [the paired FP32 procedure](transfer_score.py).

| Role | Checkpoint | Revision or Ollama digest | Arithmetic |
|---|---|---|---|
| Monitor | [Qwen2.5 1.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) | 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 | BF16 |
| Screen and reference | [Qwen2.5 7B Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct) | a09a35458c702b33eeacc393d103063234e8bc28 | BF16 |
| Screen and reference | [Mistral 7B Instruct v0.3](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3) | c170c708c41dac9275d15a8fff4eca08d52bab71 | BF16 |
| Third screen | [Llama 3.1 8B](https://ollama.com/library/llama3.1:8b) | 46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e | Q4_K_M |
| Third reference | [Qwen2.5 32B](https://ollama.com/library/qwen2.5:32b) | 9f13ba1299afea09d9a956fc6a85becc99115a6d596fae201a5487a03bdc4368 | Q4_K_M |
| Exploratory reader | [Phi-3.5 Mini Instruct](https://huggingface.co/microsoft/Phi-3.5-mini-instruct) | 2fe192450127e6a83f7441aef6e3ca586c338b77 | BF16 |

Workstation models use published safetensors with bundled library implementations and no remote model code. The extreme-order repeats cast the loaded weights to FP32, disabled TF32 and used batch size one. Casting does not restore lost weight precision. The comparison changes arithmetic and batching together. Phi emitted a library advisory about the existing RoPE scale configuration. No model configuration was edited. Peak allocations reached about 14,844 MiB during 7B classification and 14,764 MiB for the Phi repeat. Pi test screening achieved roughly 4,586 and 4,136 input tokens/s respectively for Qwen7B and Mistral. These are observed local throughputs, not user review times.

Spark requests use a fixed worker over authenticated SSH, sending only minimized evidence on stdin to local Ollama on that machine. One structured letter, temperature zero, seed 2106, context 4,096 and output cap eight tokens. Development open-format answers had 49/128 invalid returns and were replaced by the constrained rerun before the lock. The constrained Llama screen was strongly skewed toward no change. The 7B and 32B Qwen judges are not independent model families. Agreement is a weak proxy.

### Implementation map

* sources.py verifies revisions, events.py builds a data-only parent graph and private result joins, split.py groups tasks. audit_sources.py separately checks chronological inversions, ID intersections and prefix overlap.
* infer.py scores choice tokens with padding masks and explicit positions. screen.py, spark.py and units.py construct nominations and reference judgments. Qwen and Mistral classify the update without seeing future actions. Only reference judgments receive the nominated index. No tested monitor receives this index, role annotations, vote history, outcome or label.
* monitor.py supplies six fixed views, including BM25 on eligible user turns in the branch. File-related scopes use operation families and shared terms. The literal verdict baseline is deliberately narrow. design.py defines threshold eligibility, matched review counts, cluster intervals and the first-neighbor diagnostic. Each private matched file identifies the selected queue by opaque ID.
* wildchat.py projects only role, content, redaction and toxicity for sampled groups. It does not retain chat text. The separate length rule is an observable, directional test. See [chat counts](results/chat.csv).
* [SUPPLEMENT.md](SUPPLEMENT.md) and [ORDER.md](ORDER.md) date the exploratory decisions. supplement.py repeats the reader on structural cases and separately asks for evidence attribution. order.py permutes descriptions and precision.py checks selected extremes. The letter meanings never move between categories.
* tables.py and figures.py export only aggregates. Delta intervals are percentile bootstrap differences in proportions, not percentages. Blank intervals indicate fewer than ten related-session components. Sensitivity results can describe disagreement without an accuracy denominator. A zero in missed or surfaced is not a rate when conflicts is zero.
* ledger.py joins private window, source-order, evidence, scope, uncertainty and post-action fields in private/decision_ledger.json and records possible denials in private/denial_sequences.json. Neither is used by inference.
* viewer.py renders local evidence with inert text nodes and two reveal stages. viewer.test.cjs executes only the versioned UI code against the real private audit data under jsdom. This verifies DOM behavior, not a pixel-level browser rendering. test_study.py checks real-record invariants. review_scores.py validates and joins an optional real export.

## Running the new projects

After the locked study, run the following from the same root. The compute step uses the existing private models and preconfigured local Spark. The reader and table programs reuse checkpoints. For aggregate rebuilding from a completed run, only the analysis program is necessary.

```powershell
.\.venv\Scripts\python.exe run_phase2.py --compute
.\.venv\Scripts\python.exe analysis02.py
.\.venv\Scripts\python.exe larger.py
.\.venv\Scripts\python.exe analysis03.py
.\.venv\Scripts\python.exe constraint.py
.\.venv\Scripts\python.exe constraint_analysis.py
.\.venv\Scripts\python.exe transfer_audit.py
node.exe audit.test.cjs
```

The published [transfer protocol](protocols/02-replication.md) fixed the two new source heads, censoring rules, paired primary contrast, session/task resampling, review allocation and response-format checks. transfer.py verifies new sources and reconstructs them. transfer_score.py runs the single-case primary test and batched ranking checks. factorial.py crosses meaning order and label rotation on the original observations. The initial run started both 7B pilot jobs and the downloads separately before resuming the pipeline with `--after-pilot`. The one-command equivalent includes these stages. `analysis02.py --initial` rebuilds transfer counts, threshold and allocation tables independently of the order sweep. See [the replication report](REPLICATION.md).

The [larger-reader amendment](protocols/03-larger-readers.md) uses the above Qwen 32B and [Llama 3.1 70B](https://ollama.com/library/llama3.1:70b) with Q4_K_M digest `711a9e8463afd8edd580debd3b5c521521ebe55ba95bb80d576f4149969e07c6`. Both run through the configured Spark connection with a maximum of 12 generated tokens and 4,096 context tokens. A new request is made for each observation and condition. The fixed structured response vocabulary distinguishes this experiment from scoring four next tokens.

The two constraint scripts implement [Protocol 07](protocols/07-response-constraint.md). The local worker parses a single response and immediately discards the text. Only the category and operational metadata enter the analysis.

The [transfer audit](AUDIT.md) explains the private review packets and how the random screen differs from enriched cases. No human labels are needed to build these files.

For [Protocol 04](protocols/04-balanced-review.md), run the following after the pilot and transfer panels are complete. The selection comparison is an exact local computation over finite subsets of four formats. For the two further public sources, read the mapping and [adapter correction](protocols/04-adapter-note.md) before rerunning. These data do not enter the primary format comparison.

```powershell
.\.venv\Scripts\python.exe balance_score.py q1
.\.venv\Scripts\python.exe balance_score.py phi
.\.venv\Scripts\python.exe balance.py
.\.venv\Scripts\python.exe tie_analysis.py
.\.venv\Scripts\python.exe outside.py --fetch
.\.venv\Scripts\python.exe outside_panel.py --build
.\.venv\Scripts\python.exe outside_panel.py q1
.\.venv\Scripts\python.exe outside_panel.py phi
.\.venv\Scripts\python.exe outside_panel.py --analyze
```

## Separate count-direction test

Read [Protocol 05](protocols/05-chat-direction.md) first. The group plan excludes all 140 groups in the original sampled pilot. The digest for 560 additional groups was [committed with the reader prompt](https://github.com/chaoticcuriosity-io/real-turns/blob/bb45e8b/direction_score.py) before reading the associated conversation records. The compute step holds selected text temporarily in process memory. A restart rereads sampled byte ranges, then resumes any matching model scores. The analysis command operates locally on opaque records, measured counts and answer codes. Never use the unfiltered corpus.

```powershell
.\.venv\Scripts\python.exe direction_plan.py
.\.venv\Scripts\python.exe direction_menu.py --compute
.\.venv\Scripts\python.exe direction_analysis.py
.\.venv\Scripts\python.exe direction_menu_analysis.py
.\.venv\Scripts\python.exe direction_cutoffs.py
```

The shared command runs the original Protocol 05 scoring pass, then the extra two 96-display chat panels from [Protocol 06](protocols/06-unseen-assignments.md) while the sampled corrections are still in memory. For Protocol 05 alone use `direction_score.py --compute` in place of `direction_menu.py --compute` and omit both display analysis commands. The final cutoff check is a post hoc numerical sensitivity test.

## Additional coding-agent display checks

This is an expensive extension. Reuse the 96-display files from Protocols 02 and 04. The new prompts change only the assignment of each verdict to one letter and the order of the four descriptions. The original 96 are checked for exact agreement with a second prompt constructor. The analysis checks the new input digests and all remapped scores.

```powershell
.\.venv\Scripts\python.exe complete_menu.py q1
.\.venv\Scripts\python.exe complete_menu.py phi
.\.venv\Scripts\python.exe menu_analysis.py
.\.venv\Scripts\python.exe interface_effects.py
```

The final command reuses each complete proposal and the observed scores of the exact same action. It computes interface-only versus evidence-only changes, an orthogonal decomposition of the bounded scores, and the transfer of a ranking chosen on the pilot. See [Protocol 11](protocols/11-interface-vs-evidence.md). No inference or new data collection.

## Governing evidence

The [evidence-citation experiment](protocols/10-governing-turn.md) consumes only the previously screened coding records. These are separate nominations, never a reference against which the same model is graded. Use the two pinned larger checkpoints once the earlier Spark work has finished.

```powershell
.\.venv\Scripts\python.exe govern.py --compute
.\.venv\Scripts\python.exe govern_analysis.py
```

A single-model run such as `govern.py q32 5` executes the first five jobs as a smoke test before resumption. A new request contains an individual prompt as JSON on stdin, with no transcript in shell arguments. Strict context checks, answer-code remapping, role checks, repeated inputs and control assignments are verified locally.

## Numerical follow-ups on previously sampled chat groups

[Protocol 08](protocols/08-word-limits.md) reuses exactly the existing Protocol 05 group plan and excludes the conversations retained by that study. The [grammar and readout](https://github.com/chaoticcuriosity-io/real-turns/blob/b925a2c/limits.py) and [analysis](https://github.com/chaoticcuriosity-io/real-turns/blob/b925a2c/limit_analysis.py) precede numerical screening. The shared command streams the four approved columns again because bodies were never saved. It recovers only the earlier direction coordinates for the companion [read-then-check comparison](protocols/15-read-then-check.md), verifies the old measured fields and prompt keys, completes the unchanged direct numerical scores, then classifies instructions without supplying measured counts. The two analysis commands use saved categories, counts and scores. For Protocol 08 alone substitute `limits.py --compute` for the first command and omit the last command.

```powershell
.\.venv\Scripts\python.exe read_then_check.py --compute
.\.venv\Scripts\python.exe limit_analysis.py
.\.venv\Scripts\python.exe rule_analysis.py
```

## Independent check of machine-readable session structure

To run just the linkage audit, read [Protocol 09](protocols/09-record-linkage.md), [the key-only integrity check](protocols/09b-log-availability.md), and [the second call key](protocols/09c-alternate-key.md) first. This branch can be run alone in a fresh checkout with Python 3.12 and PyArrow 26.0.1. It needs network access to pinned public Parquet byte ranges. No credentials, GPU, interaction texts, user identifiers, worker installation or model calls are required. See the source restrictions, notice check, projections and license in the protocol. Avoid printing Parquet footers, column statistics and any private files. Do not disable Python assertions.

```powershell
python -m venv .records
.\.records\Scripts\python.exe -m pip install pyarrow==26.0.1
.\.records\Scripts\python.exe linkage.py --compute
.\.records\Scripts\python.exe linkage_analysis.py
.\.records\Scripts\python.exe key_coverage.py --compute
.\.records\Scripts\python.exe alternate_link.py --compute
```

The last two scripts without flags are offline summaries. The full `program.py --records` also accesses several other public sources. Use the four commands above to restrict access to the linkage study. The first two session/event tables are projected without prefetch, checked against exact allowed leaves after decoding and joined locally with opaque hashes. HTTP positions, upstream inventory, revision and sizes are checked. No per-range proof of whole-object SHA-256 is available. Never import or execute publisher code. Whole-table access or personal account metadata are unnecessary.

## Resume the whole study after Protocol 02

**Use a separate private reconstruction directory for all compute commands.** Many study scripts regenerate local, unfiltered result files. Do not commit the resulting tree. Never copy a local CSV directory into a public checkout. For a no-download check of the published files, use the [public verifier](#verify-public-results-without-reconstructing-conversations). For a comparison with a completed private cache, use the [isolated rebuild](#rebuilding-with-no-existing-tables).

The following is a dependency order for a new reconstruction, not the chronological order in which the experiments were designed. The [study register](STUDIES.md) and [decision record](TRANSPARENCY.md) preserve the chronology. The commands traced below use the same pinned local environment, model digests, SSH alias and working directory described above. Run commands one at a time. Stop on failure, a changed release, different eligibility, a missing model or a removal request. Preserve the logs privately. Retain the lock file. Review source rights and open notices first. No credentials are needed for the public sources used here. These commands must never be pointed at a user's own conversation history.

### 1. Pilot, transfer and reconstruction

Complete the fresh setup above. The first command below repeats the pilot entry point for clarity. Skip completed work when resuming. The independent branch reconstruction needs both the protected raw cache and the primary transfer table generated by `analysis02.py`.

```powershell
.\.venv\Scripts\python.exe study.py --compute
.\.venv\Scripts\python.exe run_phase2.py --compute
.\.venv\Scripts\python.exe analysis02.py
.\.venv\Scripts\python.exe -S replay_branches.py --verify-source
```

### 2. Further sources and original reader panels

The records stage retrieves structural, categorical and bounded error-marker data. Its outputs are inputs to the later searches. The larger-reader stage uses the dedicated Spark. The workstation stage fits no new model. It runs earlier local readers, including the two existing chat frames and the extra 480 displays for Qwen 1.5B and Phi Mini. This also includes the later numerical, preceding-call and structure tasks. The [outside-source](OUTSIDE.md) and [published-label](OBSERVABILITY.md) analyses have different eligibility rules. The [offers](OFFERS.md) acquisition uses the corrected 42C ledger.

```powershell
.\.venv\Scripts\python.exe program.py --records
.\.venv\Scripts\python.exe -S permission_shapes.py --check
.\.venv\Scripts\python.exe -S permission_shapes.py --acquire
.\.venv\Scripts\python.exe -S permission_shapes.py --schema
.\.venv\Scripts\python.exe -S permission_links.py --confirm
.\.venv\Scripts\python.exe -S permission_settings.py --confirm
.\.venv\Scripts\python.exe program.py --larger
.\.venv\Scripts\python.exe program.py --workstation
.\.venv\Scripts\python.exe offers.py --acquire
.\.venv\Scripts\python.exe program.py --selections
.\.venv\Scripts\python.exe program.py --completed
```

### 3. Prepare the prior comparisons for the additional readers and projects

The pilot schedule must be fitted before the seven-project scoring. The first reader grids must also reproduce their original published comparisons before the two 7B grids can be analyzed. Build those intermediate tables from local scores even when a checkout contains older copies.

```powershell
.\.venv\Scripts\python.exe menu_analysis.py
.\.venv\Scripts\python.exe paired_schedule.py --previous
.\.venv\Scripts\python.exe check_pairing.py --previous
.\.venv\Scripts\python.exe interface_effects.py
.\.venv\Scripts\python.exe adjacent.py
.\.venv\Scripts\python.exe capacity.py
.\.venv\Scripts\python.exe alarm_volume.py --write
.\.venv\Scripts\python.exe capacity_policy.py
.\.venv\Scripts\python.exe small_sources.py --metadata
.\.venv\Scripts\python.exe small_sources.py --build
.\.venv\Scripts\python.exe program.py --seven
.\.venv\Scripts\python.exe transition_sources.py --metadata
.\.venv\Scripts\python.exe transition_sources.py --build
.\.venv\Scripts\python.exe program.py --transitions
```

### 4. Further inference and measurement

The first three commands send only the study's minimized prompts to the owner-controlled Spark. The single-word screen reuses the original chat draw. The matched-display stage reopens verified chat offsets, computes the two workstation grids and records only measurements and prompt references. The following correction-format test needs those references for both readers and uses the dedicated Spark. The position-label test also uses the Spark, after matching the 39 controls. The adjacent-slot count uses only the CPU and the earlier sampling plans. The large grids and list-reader calls use the workstation and must run separately. The list scan can run on CPU after the single-word search. The lexical scan needs both earlier searches. No preliminary result from a partial grid belongs in the comparison.

```powershell
.\.venv\Scripts\python.exe program.py --binding
.\.venv\Scripts\python.exe program.py --forms
.\.venv\Scripts\python.exe program.py --word-evidence
.\.venv\Scripts\python.exe program.py --one-word
.\.venv\Scripts\python.exe program.py --matched-chat
.\.venv\Scripts\python.exe correction_words.py --verify-source
.\.venv\Scripts\python.exe program.py --correction-words
.\.venv\Scripts\python.exe program.py --position-codes
.\.venv\Scripts\python.exe program.py --missing-turns
.\.venv\Scripts\python.exe next_request.py --acquire
.\.venv\Scripts\python.exe program.py --review-readers
.\.venv\Scripts\python.exe program.py --positions
.\.venv\Scripts\python.exe program.py --list-scan
.\.venv\Scripts\python.exe lexical_change.py --acquire
.\.venv\Scripts\python.exe program.py --list-readers
.\.venv\Scripts\python.exe program.py --screen-forms
.\.venv\Scripts\python.exe program.py --screen-third
.\.venv\Scripts\python.exe program.py --proposal-screen
.\.venv\Scripts\python.exe program.py --cue-visibility
.\.venv\Scripts\python.exe screen_agreement.py
```

### 5. Rebuild on the private machine

After the two device queues, the CPU stages and all input checks, run the remaining retrieval and workstation measurements in sequence. Then rebuild the local summaries, compiled viewers and tests. This also generates the compute ledger, both one-representative calculations and the two-by-two check of grouping and quota. No human responses are required. Unlike the isolated check below, the following command writes into the **current** working tree.

```powershell
.\.venv\Scripts\python.exe program.py --script-retrieval
.\.venv\Scripts\python.exe program.py --monitor-states
.\.venv\Scripts\python.exe program.py --sequence-reader
.\.venv\Scripts\python.exe program.py --restore-latest
.\.venv\Scripts\python.exe program.py --action-order
.\.venv\Scripts\python.exe program.py --offline
```

The original runs acquired, scored and inspected stages incrementally. No one has completed a second independent rerun of all downloads and inference in a fresh environment. A successful reconstruction using the original scores only tests the path downstream of those files. For work without these private caches, start with the aggregate tests and the independent source checks linked below.

## Rebuilding with no existing tables

A complete protected reconstruction and an untouched, trusted Git release checkout are separate inputs. Install the locked JavaScript packages in the release checkout. Use Python from the full analysis environment with access to the original local Qwen 1.5B tokenizer, even if the other weights are elsewhere. Run from the release checkout. Point the cache argument at the separate study cache, never at a personal account export, browser profile or chat archive.

```powershell
.\.venv\Scripts\python.exe isolated_rebuild.py --cache ..\private-study\private
```

The path above is an example. Use the directory containing the original split manifest and project-produced input and score files. Keep human exports outside the analytical cache. [The runner](isolated_rebuild.py) creates a temporary directory within the checkout’s ignored `private/`, initializes a local index of public code before copying inputs and starts from an empty `results/`. It omits model weights, HTML files, review exports and logs. It reruns the aggregate and test stages with offline model settings. A Python audit hook rejects network connections in these processes. This is a diagnostic control. Use only trusted software in a private environment.

The comparison applies additional disclosure controls to twenty tables **in the temporary copy** and compares the complete set of CSV and SVG outputs to the release on disk. The only text normalization is CRLF to LF and removal of a leading UTF-8 byte order mark. Different rows, sorting, precision, figure content or filenames fail the check. Run `python -S verify_public.py` as well to check the public release itself. Each command answers a different question. Neither repeats model inference, independently judges the cases or proves continued upstream availability.

Some analyses begin from earlier private aggregate ledgers that deliberately contain no message text. The check can reproduce the table from that ledger. Verifying the original counting step requires a separate source recheck where the license, revision and removals still permit it. In particular, 49 uses the previously checked branch ledger and recomputes bounds, while a fresh `replay_branches.py --verify-source` traverses the files. If a rebuild fails, inspect the corresponding study stage privately. Temporary copies are removed on normal exit or a caught error. A forced shutdown could leave sensitive files in the ignored folder.

## Data boundaries

Never commit or share private/, node_modules/, .venv/ or review exports. The local bundle uses Base64 to keep data out of HTML markup. It is not encrypted. The private directory contains pinned file references and raw coding traces, including fields ignored by analysis. Do not display raw files or inference logs in a hosted session. Private models and case metadata are also excluded. Keep the package on an access-controlled workstation. Record-level links are recoverable locally through the source inventory, opaque session filename and original zero-based entry order. No actions from records are executed. No reviewer, intervention or time saving is presumed.

## Evidence content budgets

After building the eligible Pi, Mono and Excel frames, with the verified local Qwen2.5 1.5B tokenizer, run `python evidence_budgets.py --costs`. The cost audit needs no scoring. After both [Protocol 10](protocols/10-governing-turn.md) caches are complete, `python evidence_budgets.py` produces the full comparison with bounds. Both commands operate offline. The [content budget](protocols/12-evidence-budgets.md) leaves instructions and proposed actions outside the token charge.

Use `python nesting.py` to scan all 512 integer caps. Its independent ranking constructor must reproduce the four original token endpoints. The output includes every one-token transition summarized by project, the three doubling comparisons and the full coverage curves.

To run just the new pre-inference checks after preparing the three coding frames and tokenizer, use `python -m unittest test_followups.Inputs`. They verify the payloads and recoded answer sets of the 7,566 citation requests, confirm that the two response modes differ only in their format setting, and compare the budget selectors through a second implementation. The full `python test_followups.py` also needs the historical scores and numerical-limit measurements. It checks the ranges of single-turn contributions directly from the selected message sets and the schema and arithmetic of the numerical measurements.

## Published categorical labels

For [Protocol 13](protocols/13-observability.md), check the [source and notices](RELATED.md) and run `python observability.py --compute`. This is included in `program.py --records`. It needs only the Python standard library, an internet connection to public GitHub and the project code. Size, blob identity, license, head and issue changes stop the run for review. A byte scanner reads selected flat scalar fields. It immediately hashes opaque session and episode keys, skips unrelated values, groups predeclared rejection codes, and stores aggregate counts only. The two public files are processed in memory. No lookup of source interactions or login is needed. Run `python observability.py` without a flag to regenerate tables offline from those counters. The public release includes no upstream row data.

## Denial indicators

Run `python denial_audit.py` offline with the four verified local input sets and frozen event graphs. The indicator verification needs the original local result blocks. The script inspects a fixed prefix and exports counts only. It neither alters the locked pilot nor populates the pre-action prompts with any result. It is included in `program.py --offline`.

## Counting inference work

After scoring all panels, run `python workload.py`. This offline command counts saved evaluations, prompt lengths and generated tokens. The [resource report](COMPUTE.md) lists the grouped stages and separates saved evaluations from logical comparisons and replay costs. With the complete public ledger present, run `python -B -S compute_check.py` for the cross-table test. It reads an explicit list of raw score caches, counting one per input in a batch and each intended repeat separately. Cached results reused for several views count once within a pass. Derived rankings and per-view tables do not add inference. Old attempts replaced during development, interrupted unsaved work, compiler warmup, padding, downloads, CPU analysis and research assistance are outside these counts. Different tokenizers, arithmetic, batch sizes, prefix caching, model sizes and response modes prevent converting a token total into power use or elapsed time. The command is included in `program.py --offline`.

## One further publishing account

[Protocol 16](protocols/16-outside-operator.md) uses the existing coding frames for cross-source duplication checks. Run `python operator_frame.py --intake` after the other coding datasets. The input comes from eight byte-checked files held temporarily in memory. One session had two JSON errors. [Details and the amended rules](OPERATOR.md) separate the complete files from a prefix. The two reader commands `python operator_frame.py q1` and `python operator_frame.py phi` skip empty samples before model initialization. Run `python operator_frame.py --analyze` to recheck the aggregate counters and comparison grid offline. The current workstation and offline runners include these steps.

## List comparisons and blind packets

After both complete 576-display panels, `python review_sets.py` recomputes each eligible ranking, checks the paired counts and writes the [Protocol 17](protocols/17-review-differences.md) tables. Run `node.exe audit.test.cjs --lists` to check template equivalence, initial blinding and inert rendering of every real item. Then `python test_review_sets.py` checks the packet joins and interval arithmetic. All three steps are in the offline runner. No review exports are read during these tests. To test the bounds alone from the earlier direction panel, `python -m unittest test_review_sets.Arithmetic` compares the direct difference of observed failure counts to the bound as each group of exclusive records becomes known, for 96 displays and both readers.

## Literal target visibility

Use `python file_mentions.py --counts` to generate role-specific file mention coverage and paired retrieval counts. It requires only the existing screened coding inputs and never consults the paths as files. After Protocol 10, omit the flag for the additional comparison with model-selected messages. [Protocol 18](protocols/18-file-mentions.md) fixes both match definitions and the source denominators.

## Earlier file operations

[Protocol 19](protocols/19-prior-tool.md) uses an observed file proposal on the same branch. Run `python prior_tool.py --prepare` before scoring. It checks parent chains, action type, selected messages and display balance. [The sample table](results/prior_sample.csv) was public before scoring. Then run `python prior_tool.py q1`, repeat for `phi`, `q7` and `m7`, and run `python prior_analysis.py`. In the workstation runner these follow the chat analysis inputs. The original workstation driver had begun before these protocols were written. Run `python program.py --late` to resume at the shared 08 and 15 pass after the 576-display scoring has stopped. The current late driver also includes 19, 21, 23, 25, 32C and 35. A new `--workstation` run already includes these steps. The final analysis needs no network or inference.

## Study register

Run `python -S registry.py --check` to check the [static register](STUDIES.md), [searchable version](https://chaoticcuriosity-io.github.io/real-turns/studies.html) and [findings CSV](FINDINGS.csv) without writing. This also verifies the retrospective [evidence map](EVIDENCE_MAP.md) and [machine-readable links](EVIDENCE_MAP.csv). The public verifier includes this check. Run `python -S registry.py` to regenerate all five files. Import the study identifier as text to preserve leading zeroes. The report links, amendments and date of first publication matter when interpreting the result.

Use the source filter to include material used only in development or for removing duplicates. For instance, studies 02 and 52 both reference Mono. The new decisions scored in 52 were drawn from five other releases. The contribution filter describes the primary addition to the program. A selected link on a study leads to an earlier record, measured input or design, with no claim that it lists every upstream dependency. [Definitions](EVIDENCE_MAP.md#how-to-read-a-link)

Each published entry has one numerical check. Read the source table as CSV, keep rows meeting all space-separated conditions in `row_filter` and accept any comma-separated value for that field. A blank filter keeps every row. The retained count must equal `rows_used`. Use the named column in `operation`. For study 02 keep Excel and reader q1 in the transfer table. The single remaining row has 135 high-order flags. The second reader and intervals require additional rows.

| Operation | Computation |
|---|---|
| one, sum, max | Read one cell, sum the cells or take the maximum |
| count, positive, negative | Count all rows, strictly positive values or strictly negative values |
| onepct, minpct | Scale one value or the minimum by 100 and round to one decimal |
| round2 | Read one value and round to two decimals |
| complement | Subtract the indicated fraction from one, multiply by 100 and round to one decimal |

[findings.py](findings.py) reads the tables and requires the formatted value to equal the one specified in [finding_rows.py](finding_rows.py) before inserting it into the sentence. The check establishes agreement with an aggregate. It cannot validate the interpretation, the other numbers in the prose, the original data or a claim of independent replication. The status is an editorial guide to the result the summary highlights. A measured result may have additional criteria in its report. An open question lacks enough observations or evidence. Mixed results depend on the panel or metric. Some planned experiments have no results yet. The fields for their numerical checks are blank.

## Main contrast sensitivity

After `analysis02.py`, run `python transfer_sensitivity.py`. This [supplement](THRESHOLDS.md) recomputes every valid score comparison without rounding, checks all distinct thresholds and counts bootstrap multiplicities using integer arithmetic. It verifies the original 20,000-draw estimates against the original tables before exporting the exact endpoints separately. Run `python threshold_deposit.py` to rebuild the aggregate frequency table locally. In a clean public checkout run `python -S recompute_intervals.py` to independently recalculate all 16 exact intervals and associated grouping checks from the released counts. This stage takes no private inputs.

## Format request and value restriction

[Protocol 20](protocols/20-json-strings.md) reuses the word prompts from 03 and the strict parser and local inference code from 07. From the prepared workstation checkout run `python string_modes.py --check` to compare all 5,248 planned payloads against the original prompts and four choices. No inference is needed for the check. Run `python string_modes.py --compute` for inference and `python string_analysis.py` offline using both 07 and 20 responses. This computation is included at the end of the larger-reader runner. The prompt and service constraint can be varied independently. No choice ordering in the service changes the interpretation of an output word. [Results and masks](STRINGS.md) distinguish an invalid output from an insufficient-evidence choice. The public verifier also checks suppression across linked tables.

## Trajector open sample

See [terms and intended use](protocols/21-trajector.md) and the [discrepancy in the source totals](protocols/21a-source-totals.md). Recheck upstream status before use. Run `python trajector.py --metadata` to verify the public sample and notices, then `python trajector.py --intake`, `python trajector.py --check` and `python trajector_panel.py --screen`. This uses the earlier coding frames to check overlap. Run `python trajector_panel.py q1`, repeat with `phi`, then `python trajector_panel.py --analyze`. No full-action transfer is available. One cell contains a single operation. Its reader responses are suppressed in the aggregate export to avoid disclosing a one-record annotation. The script includes checks on projection, adjacency, recall and judgment inputs. No gated data are needed. The scoring stage is included in the late workstation sequence.

## A source-level result with the Python standard library

[Protocol 21B](protocols/21b-role-windows.md) can be checked independently with `python -S role_windows.py --verify-source` after reviewing [the source conditions](protocols/21-trajector.md). The [role analysis](ROLES.md) gives the data volume and operations. A separate `python role_windows.py --compute` caches the anonymous pooled counters for use by the full offline analysis. Without flags it rebuilds the four aggregate CSVs. This scan is part of `program.py --records`.

## Fidelity to a full-history reading

The [two-message study](protocols/22-reader-fidelity.md) uses the clean Protocol 10 frames. Run `python fidelity.py --design` to check the fixed baseline views and chronology before new nominations are available. After both nomination caches are complete use `python fidelity.py --validate`. All task strings except the intact message subsets must be identical within a pair. Run `python program.py --selections` on the unoccupied workstation to validate the inputs, score four readers one at a time and generate the summaries. The equivalent reader calls are `python fidelity.py q1`, followed by `phi`, `q7` and `m7`. Run `python fidelity_analysis.py` offline. The source-coverage and action-evidence analyses use different denominators. No full-history decision is a reference label.

## Matched inputs from a separate chat sample

For [23](protocols/23-paired-visibility.md) run `python visibility.py --plan` using the checked group lists. This prints the committed SHA-256 without opening new conversations. Complete 05 and 08 first for cross-study exclusion. Then run `python visibility.py --compute` once on the idle GPU. This precedes the 25 scoring stage of `python program.py --late`. The two methods use identical user messages and opposite answer orders. Lexical top one is a lookup into one of the two singleton scores. The final analysis with `python visibility_analysis.py` uses counts, signs and score caches only.

## Recording formats and recoverable transitions

The [source registration](protocols/24-recording-formats.md) and [structural decoder rules](protocols/24a-indexed-and-linked.md) identify the two public inventories and their terms. After checking for removals run `python -S recording_sources.py --check` to revalidate their card and inventory digests. The fixed schema probe uses `python -S recording_sources.py --schema`. To compare a fresh in-memory census to the aggregate tables, use `python -S recording.py --verify-source`. Allow about 800 MB of source transfer plus inventory requests and space in RAM to decode one long donor file. The separate `--compute` option checkpoints digests and counters privately. With no flag the script rebuilds tables from local aggregate counts. It never connects to a model or persists transcript files.

The [alternative graph and index analysis](protocols/24b-decoder-sensitivity.md) is built by `python -S recording_sensitivity.py --compute`. For an end-to-end recalculation of both decoders against all public tables in one fresh read use `python -S recording_sensitivity.py --verify-source` instead. Omit the flag to rebuild the second set of tables from the locally pooled counts.

## Recovered opportunities and typed feedback

After 21, 24, 24B, and the earlier coding samples, run `python recovered.py --compute` to recheck the recovery and apply the [timing and content exclusions](protocols/25-recovered-instructions.md). No admissible detailed operation was found. The operation-only cells use `python recovered_panel.py --design`, then the same script with `q7`, `m7`, `q1` and `phi` in turn, then `--analyze`. The workstation driver includes the input and scoring stages after 23. Rebuild the tables offline with `python recovered.py` and `python recovered_panel.py --analyze`. If the driver is used for a fresh reconstruction, complete `--records` before `--late`.

[Protocol 26](protocols/26-feedback-slots.md) uses only the public sample from PublicAI Foundation [under ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [21](protocols/21-trajector.md) before use. `python -S feedback_slots.py --verify-source` verifies the new tables directly. `python -S feedback_slots.py --compute` generates a local aggregate cache and tables. The same command without flags writes the tables offline. No trained reader, credential or earlier sample is required for this step.

[26B](protocols/26b-error-expiry.md) includes the 26 checks. Use `python -S error_expiry.py --verify-source` to compare all 230 rows in one read. With `--compute` it builds the local expiry counts after validating the four 26 tables. Without a flag, it writes the second set of tables from cached aggregate counts only.

[26C](protocols/26c-error-boundary.md) implements a constant-space evidence selector. `python -S feedback_boundary.py --verify-source` reruns all three feedback comparisons (242 aggregate rows) on a single read of the four compressed session files. With `--compute` it writes the last two tables and checks the first six. Omit the flag for a local rebuild. [The standalone selector](evidence_slots.py) has no network, file or model dependency. Instantiate it separately per observed path. Pass no embedded content. Consume a proposal once per tool-bearing message before observing any results for it.

## Rebuild the website

After all aggregate tables are present, run `python display_data.py`, `python role_data.py`, `python feedback_data.py`, `python forecast_data.py` and `python registry.py` to regenerate the data files and study registers. The public checker compares them with the checked-in versions. Run `npm ci --ignore-scripts --no-audit --no-fund` then `node site.test.cjs` for the interactive checks. The site itself needs no server-side program, external scripts, cookies, key or analytics account. It is served by GitHub Pages from the docs directory on main.

## Prior signals and later responses

[Protocol 27](protocols/27-feedback-ranking.md) has two offline public checks. Run `python -S tie_ranges.py` for the 48 expected yield rows, 42 contrasts and the primary gains and losses. Then run `python -S forecast_distribution.py` for the additional exact distribution. To reproduce all 95 rows from the original public files after [checking the source terms](protocols/21-trajector.md), run `python -S forecast.py --verify-source`. Use `--compute` instead to store and export local aggregate counters, then no flag for a rebuild from those counters. This scan is included in `program.py --records`. The [report](FORECAST.md) explains the paired session bootstrap and shared ties.

## First signals

Run `python -S first_check.py` to reproduce the rankings in [28](FIRST.md) from published aggregate counts. The [source and split rules](protocols/28-first-signal.md) specify the learning problem. After reviewing the public source conditions, run `python -S first_signal.py --verify-source` for a fresh local reconstruction of all six tables, including fitting and clustered resampling. The alternative `--compute` saves aggregate tables only. A run without flags uses those cached tables. The full records and offline drivers include these stages. No numerical library or pretrained weights are required.

## Orthogonal layouts

[29](protocols/29-orthogonal.md) uses the completed 576-display scoring panel. Run `python -S counterbalance.py` with no dependencies or inputs to produce the first four-call schedule and verify all admissible sets by independent enumeration. Use `python orthogonal.py --design` to check the array indices and projection blocks with NumPy installed. After `menu_analysis.py`, run `python orthogonal.py` offline to compare the four-call designs. This is included in the full offline sequence.

## Neighboring displays

[31](protocols/31-adjacent.md) reuses the same completed scoring panel. Run `python adjacent.py` after `menu_analysis.py` to compute all neighboring comparisons, including the cluster intervals. It is included in the offline sequence. In a public checkout, `python -S verify_public.py` checks the aggregated swaps, inverse operations, evidence matches, table counts and arithmetic without local scores.

## Recording and first-signal sensitivity

Run `python -S flags_check.py` to reconstruct the 54 four-category rankings, fixed-reader gains and losses, and six missingness bounds in [30](FLAGS.md). To reproduce the source joins, fits and group resampling, first check [data access conditions](protocols/21-trajector.md), then run `python -S flag_composition.py --verify-source`. This checks against both preceding studies' tables. `--compute` writes pooled results and a run without arguments uses those local pooled counts. The complete records and offline drivers include these commands.

Run `python -S changes_data.py` to generate the [presentation comparison](https://chaoticcuriosity-io.github.io/real-turns/changes.html) and all the paired swaps in the [display explorer](https://chaoticcuriosity-io.github.io/real-turns/explorer.html). Each input contains only pooled alarm counts and study metadata. The public verifier reconstructs both assets. The JavaScript tests cover all 120 comparisons and all 10,368 neighboring swaps.

### Public-copy disclosure step

The original pilot lock is unchanged. Run all private calculations first. Make a separate publication copy of the aggregate tables, then run `python public_counts.py --apply --directory PATH_TO_RELEASE_TABLES` on that copy and rerun without `--apply` to check the result. This handles pre-correction tables. The current public download already includes these suppressions. In the corrected public checkout, `python -S disclosure_test.py --originals PATH_TO_UNFILTERED_TABLES` checks the reconstruction against the distributed rows and attempts every single-cell restoration in memory. It tests ten original tables and ten paired tables using only aggregate files. Blank transition matrices can protect groups with just one event. The [paired release code](paired_release.py) also suppresses related groups to limit differencing. A blank in a withheld group cannot be imputed as a zero. Never publish the unmasked reconstruction, logs, annotated examples or the local repository. [Details and remaining limits](TRANSPARENCY.md).

### Redacted releases in 32, 32B and 32C

The [checks and source revisions](protocols/32-redacted-exports.md) apply first. Use Python with assertions and a local output directory as above. Two structural passes can run independently of the private pilot. The following commands rebuild them and then compare to the public tables from the same pinned files. To avoid writing into the published copy, start with the two verify-only commands in a clean checkout.

```text
python -S export_shapes.py --verify-source
python -S export_links.py --verify-source
```

For a full reconstruction, `program.py --records` includes `python export_shapes.py --compute` and `python export_links.py --compute`. These generate the strictly local aggregate caches. [The content pass](protocols/32c-export-frame.md) additionally requires every prior coding screen through 25 for duplicate checks, so run it after 25. `program.py --late` includes these commands except the final summary. `program.py --offline` includes the final summary and rechecks the saved screens without network requests.

```text
python export_frame.py --compute
python export_panel.py --design
python export_panel.py q7
python export_panel.py m7
python export_panel.py q1
python export_panel.py phi
python export_panel.py --analyze
```

`private/exports_tool.html` is the separate blind review of the two detailed suffixes. No reviewer choices, personal paths or actual interactions are in the public tree. Do not combine suffixes with the uninterrupted-history experiment. The workstation runs in 19, 21, 23, 25 and 32C have separate model caches. Run [the disclosure step](#public-copy-disclosure-step) only on the aggregate release copy after completing every offline reconstruction.

### Same-input checks and ranking outcomes

With no private cache, review the PublicAI sample access notes above and run each of the following from the repository root. These methods are secondary analyses on the same release. Their verification checks exact string representations of aggregate rows, so a software or data change can cause the command to stop. Only the first three commands fetch a public release. The fourth is a combinatorial calculation on the existing public tables.

```text
python -S repeat_after.py --verify-source
python -S marker_origins.py --verify-source
python -S signal_mix.py --verify-source
python -S mix_controls.py --check
```

To recreate the results starting with the full study, `program.py --records` uses `--compute` on the first three programs, then rebuilds the controls. The offline mode uses only aggregate caches from the first three and computes the controls again. Run the public check at the end on a release copy with the disclosure step applied. [Protocols 33](protocols/33-repeat-after-marker.md), [33B](protocols/33b-marker-origins.md), [34](protocols/34-signal-composition.md) and [34B](protocols/34b-simple-controls.md) record which results were already known.

## Sentence and paragraph requests

[Protocol 35](protocols/35-structure.md) reuses the 560-group draw. After 05, 08 and 23, run `python structure.py --compute` once on the workstation. The command rechecks the source, accesses only the approved fields, checks both primary counters by two separate implementations and scores the four local readers in a single in-memory pass. It is also included in `program.py --late`. Run `python structure_analysis.py` to verify the private joins and regenerate the released tables. This step is included in `program.py --offline`. The final 28 unused groups play no role in either command.

After the structural checks, `python shape_controls.py` reconstructs [35B](protocols/35b-shape-controls.md) from the private caches, with no user text or new inference. The offline runner includes this command. Compare `shape_rank`, `shape_pairs` and `shape_fields` with the released tables.

## Audit of the two-message disagreement cases

After the pilot, `transfer_audit.py` and `review_sets.py`, use [the private build and check instructions](COVERAGE_AUDIT.md). The offline runner invokes `python evidence_audit.py --build` and `node audit.test.cjs --evidence` but never opens reviewer exports. The private judgment summary requires an actual review. [Current suppression rules](release_cells.py) produce a local original and a reduced result table in the citation, budget, target, fidelity and string-response analyses. Use the additional [release check](public_counts.py) on a separate export copy of the older results.

## First-token scores and completed answers

Run `python completed_analysis.py --bounds` to verify the leading-letter condition from the existing BF16 score caches after the complete display study. It requires no new inference. [Protocol 37](protocols/37-completed-verdict.md) also uses fresh FP32 single-example scoring after the two-message run. On the workstation use `python program.py --completed`. This checks the prompt design, runs `completed.py q1` and `completed.py phi` in sequence and calls `completed_analysis.py`. It checks weight-file digests before inference, stores category codes and scores locally and resumes verified requests. The command follows the generation configuration’s terminal token IDs and uses raw full-vocabulary argmax without logits processors. The two analysis commands are included in `program.py --offline`.

In the compute ledger, the completed-judgment rows count each initial prompt length once and include each predicted token, including the termination token. The verification forward passes recompute the whole prefix at each step. The separate response table accounts for these processed input lengths. The count cannot be equated with generated tokens from systems using cached context.

## Dependence on the provisional reference

After the [governing choices](GOVERNING.md), run `python label_effects.py` to rebuild the three [single-judge tables](LABELS.md) from the same caches. No additional inference is needed. The script compares assignments within proposal and checks every code against the applicable prompt. It withholds repeat comparisons when a difference identifies the effect of a single changed answer. This step is included in `program.py --offline`.

## Position controls on the citation question

[Protocol 39](protocols/39-message-codes.md) follows the original citation and word studies. With the private pilot and transfer frames and the original Protocol 10 caches in place, use `python binding.py --plan` to reconstruct and compare the requests without inference. The owner-operated Spark run uses `python program.py --binding` after earlier service work has finished. This runs both readers serially and calls `python binding_analysis.py`. Request hashes must match for resumption. The optional `python binding.py --smoke` uses six real planned Qwen requests, one for each question and service mode. It changes their order on a fresh execution. The full run uses the randomized order directly. This is an additional command alongside `--larger`. Cost and offline summaries require the finished caches. No service call occurs in the analysis or verifier. The [39A release rule](protocols/39a-code-privacy.md) hides certain conditional counts and quantitative comparisons. The public verifier checks which fields are visible, reconstructs each available worst-case bound from the pairing counts and verifies the six constrained and six free-response direction flags. Full numerical verification of the hidden rows requires the original local scores.

## Matched evidence comparisons

The [first panels](MATCHING.md) require the existing 576 displays on each proposal. Use `python paired_schedule.py --previous` followed by `python check_pairing.py --previous`. The latter explicitly crosses every pair of schedules and checks the squared-error formulas separately. The public verifier can recover the selected schedule without model access.

Follow [the seven-project access conditions](protocols/40b-seven-projects.md) before undertaking the transfer.

1. `python small_sources.py --metadata` checks the cards and notices. `python small_sources.py --build` rechecks versions, retrieves 45 raw files in memory, checks integrity, reconstructs the eligible decision records and compares them with local pilot and transfer keys. `python small_sources.py --check` verifies the private input lock locally. Confirm that the digest stored locally in `private/seven/frozen.json` matches [the pre-inference digest](MATCHING.md). Preserve any discrepancy and stop for review.
2. Use `python small_transfer.py q1` and `python small_transfer.py phi` sequentially after earlier local GPU work has finished. Only verified weights and cases pass. A completed display is resumable. With the locked data present, `python program.py --seven` runs the digest check, both readers and step 3.
3. Run `python small_transfer.py --analyze` and `python check_pairing.py --new`. These commands require the frozen cohort and weights metadata locally and never invoke the Spark or replay recorded proposals. The pilot optimum must remain schedule 154.

## Two-message fidelity

After the governing votes use `python program.py --selections` on the workstation. It checks the exact prompt identity across selections, runs all four BF16 checkpoints under 17 displays and invokes `python fidelity_analysis.py` to produce [the five tables](FIDELITY.md). The latter step alone requires no GPU or network and is in `--offline`. The comparison conditions on a private model citation when one is available. The paired policy test uses the entire eligible three-message tool frame.

## Four-call ranking sensitivity

Rebuild the per-schedule losses after the paired comparison with `python schedule_rank.py --previous` and `python schedule_rank.py --new` on a complete local reconstruction. The latter requires the seven-project scores. Run `python -S schedule_rank.py` with no flags to check only the public aggregates using the standard library. Run `python -S matching_data.py` to recreate the figure’s inputs. The site tests check every one of the 576 displayed answer mappings.

## Visibility of the preceding question

Run `python offers.py --acquire` from a local reconstruction with the earlier [Pi results](GOVERNING.md) and [export checks](EXPORTS.md) including `results/exports_links.csv`. The program verifies the current heads, cards, notices and file digests, then reads only the pinned release files specified by [42](protocols/42-question-answer.md). It reads the reused releases in memory. Follow the [42C correction](protocols/42c-prior-use.md). Both releases were used earlier. The code checks the source digests, the 60 retained Codex arrays and all original Pi counts. It writes to `private/offers/ledger_42c.json`. The earlier ledger is incompatible. `python offers.py --offline` regenerates three aggregate outputs from private flags. `python offer_loss.py` reads verified local Pi sources and regenerates [the post hoc breakdown](results/offers_attrition.csv). No model is used. Neither of these additional 42 calculations changes the seven-release result.

## Review capacity and retrospective cutoffs

Run `python -S reproduce_capacity.py` in the public tree. It uses the [published directed transitions](results/adjacent_edges.csv) to reproduce each decomposition at 0.50. It checks all quotas, rank-distance totals, tie and sign arithmetic, load totals, and the correspondence of thresholds to the original pilot. `python -S alarm_volume.py --write` regenerates that table.

To regenerate the full [fixed-capacity comparison](CAPACITY.md) and [start-specific and advance rules](VOLUME.md) from earlier local Pi, Mono and Excel display scores, run `python capacity.py`, `python alarm_volume.py --write` and `python capacity_policy.py`, in order, after `adjacent.py`. The first reconstructs every ranking. The last compares every pilot boundary with a direct count of better pilot proposals and checks every earlier 0.50 edge. The independent bitset implementation [list_geometry.py](list_geometry.py) accepts aligned display-by-proposal score tables and an integer budget. Its caller must use the same proposal order for both matrices. It returns aggregate results only. No new data or inference is needed.

## Seven-billion-parameter readers and review budgets

[44](protocols/44-reader-transfer.md) reuses the original full and single-message prompts. From a verified earlier workstation reconstruction, run `python program.py --review-readers` when no GPU job is active. The program checks prior model files and all earlier noncyclic prompts. Before new scoring, `python reader_transfer.py --earlier` has to reproduce all eight noncyclic budget tables on Qwen 1.5B and Phi. Each subsequent `python review_readers.py q7 1` style step covers one reader on one 96-display block across the pilot and both transfers. The full command alternates q7 and m7 for blocks 1 through 5. Use it to resume. Only the completed grids can enter `python reader_transfer.py`. This yields 225,120 distinct requests per reader. Logs, cache keys, cutoffs and intermediate outcomes stay local.

After the additional-reader run, use `python -S reproduce_readers.py` from the public tree for the independent arithmetic check. It takes the same [quota verifier](reproduce_capacity.py) as 43, applies the appropriate checks to each 7B reader, rebuilds the three change-rate denominators and confirms the identities for the original, pilot and matched-volume rules. The printed four entries count the transfer panels passing the cutoff, quota, tie and deletion conditions in that order. Scores and links are still needed for exact re-sorting, deletion and interval replication.

### Source reuse check

Run `python -S source_register.py --check` for the offline [crosswalk](SOURCE_REGISTER.md). It reads only public project scripts. To check a candidate release against earlier work, use `python -S source_register.py --lookup RangaPrasath/coding-sessions` or supply another public repository name and an optional revision. Follow all separate access requirements. For a change in source use, review the declarations and study assignments before rebuilding with `python -S source_register.py`.

### Evidence selection under different request wording

[45](protocols/45-wording-and-retrieval.md) requires the local pilot and transfers plus the completed caches for 03 and 20. `python word_evidence.py --plan` verifies exact input matches without running a model. `python test_word_evidence.py` exercises the counting logic on recorded prior decisions. `python word_evidence.py --smoke` runs the first eight scheduled calls per reader if needed. The full stage is `python program.py --word-evidence` on the workstation using the configured dedicated Spark service. Run only one large-model stage at once. `python word_analysis.py` rebuilds aggregate counts from the completed local checkpoints. The offline runner does not launch the local inference service.

In the clean public tree, `python -S wording_data.py --check` verifies the data in [the interactive figure](https://chaoticcuriosity-io.github.io/real-turns/wording.html) against the [published aggregates](WORDING.md#evidence-and-checks). Omit the flag to regenerate the JavaScript. The display reports complete denominators, available first-attempt counts and missingness bounds. See [the release notes](TRANSPARENCY.md#study-45-after-the-first-aggregate-check) for combined diagnostics.

### Response shapes after unusable outputs

[20B](protocols/20b-response-shapes.md) requires the finished 20 caches. `python response_shapes.py --plan` checks the 2,460 proposed inputs and 984 exact matches. `python response_shapes.py --smoke` uses the first 12 jobs of the locked order. `python program.py --forms` computes the full set on the same dedicated local Spark one stage at a time. The worker applies the prior parser and a shape check before discarding the response. The offline rebuild is `python form_analysis.py`.

### Short answers and correction visibility

* [46](protocols/46-one-word.md) requires the prior local nontext ledgers from 01, 05, 08, 23 and 35. After the source checks, `python program.py --one-word` retrieves only the original 560 groups and applies both measures in memory. `python one_word.py --plan` checks the draw without retrieval. `python one_word.py --offline` uses the local measurements alone.
* [47](protocols/47-request-and-visibility.md) with the [parent-size amendment](protocols/47a-parent-size.md) needs 41’s direct chat prompt links and the completed 46 local ledgers. `python correction_words.py --plan` checks the old design without opening new rows. `python correction_words.py --verify-source` rechecks the prior and selected offsets, original input hashes and measurement flags after the release checks. It does not score. The full run is `python program.py --correction-words` on the workstation with an available configured Spark. Use a serial queue with the other large-reader stages. A limited check is `python correction_words.py --smoke` with the first eight scheduled jobs per reader. `python request_analysis.py` is the offline analysis once both readers are complete. It now runs [the 47B filter](request_release.py) after the original accounting and probes every newly withheld field for a one-field restoration. The [public check](verify_public.py) uses only the projected tables. As in earlier chat runs, the untrusted text exists only in memory and may not leave local hardware. Reserve groups are excluded throughout.

## All eligible single-turn positions

The [selection control](protocols/48-one-turn-control.md) and [list comparison](protocols/48b-positions-and-review.md) use the same private ledgers and completed jobs as 22. The commands below assume the pinned private environment and existing model files. They open no additional conversation release.

1. `python all_positions.py --plan` confirms every overlapping prompt and cache hash, without any new forward passes. `python position_ranks.py --earlier` tests rank arithmetic on available actual responses, including direct enumeration on small subsets. The latter check reports no substantive outcomes.
2. `python program.py --positions` repeats both checks and scores all views for Qwen 1.5B, Phi Mini, Qwen 7B and Mistral 7B in turn. Allow exclusive use of the workstation GPU. There are 24,378 logical presentations, 19,601 distinct requests and 8,789 distinct inputs also measured in 22 per reader. Repeated inputs from 22 get new forward passes here so comparisons use a common batch formation rule.
3. `python position_analysis.py` and `python position_ranks.py` are the first two offline stages after scoring. The second program checks rank sums in memory against direct pair comparisons and small exact enumerations. No resampling enters the list calculation. The descriptive distance intervals in 48 do use the fixed component resampling procedure.

## Table inventory

Run `python -S catalog.py --check` after the public files are assembled. To rebuild the [searchable list](https://chaoticcuriosity-io.github.io/real-turns/tables.html) and [CSV index](CATALOG.csv) after an approved table change, run `python -S registry.py` then `python -S catalog.py`. The builder reads public file headers, checks that every CSV has an entry under a known research question or the compute ledger, and hashes the complete file bytes. The script and study assignments are curated. The check cannot establish that a particular program produced those results. Run the study-specific reconstruction for that. The site test cross-checks the displayed fields and file links against disk.

## Structural replay in an isolated directory

[49](protocols/49-raw-branches.md) uses the original protected local input cache from the first two studies. From a clean checkout containing this version, run `python -S replay_branches.py --verify-source --cache PATH_TO_ORIGINAL_PRIVATE_DIRECTORY` with Python 3.12. The default cache is the local `private` directory. Do not share the cache or its path. The temporary workspace needs space for transient copies of the four raw file sets and reconstructed ledgers. The command queries current public metadata and open discussions without credentials. A mismatch stops the check. It never downloads additional records, evaluates a model or replays a historical action.

The script uses an isolated working directory below `private`, builds the event, split and first-proposal ledgers, compares the locked pilot split, restores the original cutoff file under its digest, and separately walks original child links. Prior eligibility ledgers are used only in checks. The close of the temporary workspace removes its copies. A completed replay stores `private/branch_replay.json` containing the checked aggregate counts only. `python -S replay_branches.py --offline` verifies those counts and regenerates the algebraic bounds. The offline mode does not perform the source reconstruction. Review the current terms and notices before accessing the cache.

## One proposal per linked group

After the earlier noncyclic scores and capacity summaries exist, run `python representatives.py --earlier`. After the complete additional-reader grids and summaries, run `python representatives.py --additional`. The first route checks all 480 choices under the original Mono groups against explicit enumeration. Both routes reconstruct group membership, check exact selection counts, and include the reversed tie order. The joint rank check uses only existing observations. No new scoring is initiated.

Run `python mono_slots.py --earlier` immediately after the corresponding 50 computation, and `python mono_slots.py --additional` after the other two models are complete. The script uses the original rows and both rank-counting methods. It checks the original two quotas against 50 and suppresses the entire table of paired directions when a nonempty sign cell contains fewer than five representative sets.

## Discrepancy in grouping

After the pilot and both transfers, run `python -S trigram_audit.py`. This step rechecks the original ledgers against both the implemented filter and the five-trigram rule in the pilot plan. It also compares every earlier eligible user turn against the two project transfers. It reads the previously generated `results/transfer_primary.csv` for the conservative bounds. No action, inference or reallocation enters the [audit](TRIGRAMS.md).

### Machine-readable evaluation records

The [evaluation guide](EVALUATIONS.md) describes the selected measures, repeated comparison denominators and the two independent format checks. Run `python -S evaluation_export.py --check` and `python -S evaluation_card.py --check` on the public checkout. The [flat file](EVALUATIONS.csv) and [interactive guide](https://chaoticcuriosity-io.github.io/real-turns/evaluations.html) derive entirely from the public aggregate tables. These files duplicate selected results and stay separate from the main table catalog.

### Alarm transitions on the five later projects

[Study 52](protocols/52-alarm-transitions.md) starts with the original four Pi and Trace Commons frames and the seven-project source screen. Run `python transition_analysis.py --original` locally to check the saved differences, intervals and 24 earlier counts. Review the individual source terms and removal notices before any intake. Run `python transition_sources.py --metadata` and then `python transition_sources.py --build`. The second command verifies blobs, applies the five-trigram rule on intact branches, removes cross-source overlap, and checks the combined input commitment. The manifest is excluded. Only screened data and private integrity records are saved.

When the GPU is available, `python program.py --transitions` checks the frozen frame and the earlier analysis, runs one reader at a time, and requires the original classification arrays to agree on FP32 replay. The program reuses the same reader and action display code for all six conditions. Run `python transition_analysis.py` to reconstruct the tables from this local cache. The public score files contain aggregate results only.

### Fixed-list overlap and four-call rules

[53](protocols/53-votes-and-ranks.md) consumes the previously scored noncyclic display arrays. Run `python consensus.py --earlier` after the 480 original display scores, `capacity.py` and its dependencies have been checked. Use `python consensus.py --additional` only after both new readers in study 44 have completed and `reader_transfer.py` has written the earlier capacity checks for those grids. No new prompts are needed. The script verifies the displayed pairs against the existing counts, recomputes all four-call comparisons and checks a complete schedule per fold directly from set differences. These are stability calculations without reviewed labels.

### Chronological review for the five new releases

After the protected 52 frame has been built, use the project Python environment and the pinned Node dependencies. To verify both model joins too, finish the 52 scoring stage first.

```powershell
python transition_audit.py
node audit.test.cjs --transitions
python future_context.py
node chronology.test.cjs
python transition_ratings.py --check
```

The [chronology audit](CENSUS.md) produces one public aggregate table. The first viewer is a structural control. Use only `private/chronology_tool.html` for any real assessment. Do not copy these files out of the protected workspace. The offline analysis checks the two packets and joins but never reads a human export. Only after a genuine review, place the unmodified export in `private/` and run `python transition_ratings.py private-chronology-tool.json`. An independent second filename may be added in the same directory. Both are leaf names. The local summary contains sensitive small cells and must remain private. A previous differing summary will not be overwritten.

### A lower cutoff for detecting omitted corrections

On the complete 41 cache, `python absence_scores.py` runs [41B](protocols/41b-absence-scores.md) with no network or model calls. Use the exact saved token counts. The test frames each keep all observations. The fit removes two development records sharing storage groups with the structural comparison. Draw group frequencies with NumPy’s default generator and seed 2106 in fit, other, structure order. For a bootstrap sample of size n, select the (floor(n / 10) + 1)th largest development value with multiplicities. Keep ties at the cutoff. Do not export the individual order statistic. The code compares direct expansion with the weighted calculation on seven selected refits.

Run `python check_absence.py` to recompute both sets of rankings from the saved display records. It uses scalar summation, rebuilds schedule 154 from the original ordering and expands the observed groups on all 12,000 refits before checking each interval endpoint.

### Unified blind review for the earlier studies

Complete the original pilot, transfer, full display and evidence studies in a protected checkout. The following build uses their rosters, including the two local walkthroughs, and the pinned Node environment. It needs no responses.

```powershell
python transfer_audit.py
node audit.test.cjs
python review_sets.py
node audit.test.cjs --lists
python evidence_audit.py --build
node audit.test.cjs --evidence
python review_overlap.py
node chronology.test.cjs --union
python union_ratings.py --check
```

The [order and overlap audit](OVERLAP.md) is part of the offline run. The 54B files are `private/union_tool.html` and `private/union_text.html`. For a new tool review use the [expanded version](#all-transfer-proposals) below. They contain overlapping histories. Separate reviewers are needed to assess each independently. The five earlier packets and the feedback tutorial should stay closed during blind work. Keep reviews, packets and all exports local.

The next commands require **genuine ratings** of the corresponding version. After saving an unmodified export directly under `private/`, run only the applicable line. A second independent file for the same task can be appended as another leaf name.

```powershell
python union_ratings.py tool private-union-tool.json
python union_ratings.py text private-union-text.json
```

Each writes a protected `union_*_private_summary.json` in `private/phase2/`. A differing file will not be overwritten. The scorer reports no individual answer to the terminal and never updates public counts. No response files are required for any published finding.

### Reading changed list requirements

Use the pinned Markdown parser offline on inert strings. After 46, run `python program.py --list-scan` on CPU. This rechecks release metadata, reopens the original 560 groups, retains only the measurements and linkage keys, recomputes all observed aggregates, and rebuilds selected prompts in memory a second time to verify their identities. No additional storage groups enter the sample. The exact code is in [list_changes.py](list_changes.py), [list_counts.py](list_counts.py), [list_scoring.py](list_scoring.py) and [list_readers.py](list_readers.py). The quantity cutoff is an integer from 2 through 20. No user-derived text is stored by this stage.

After the other workstation jobs finish run `python program.py --list-readers`. It revalidates source inputs and performs the prespecified local inference only for qualifying frames. With no qualifying frame the stage still checks the empty rosters. `python list_counts.py` and `python list_readers.py` reconstruct the tables from private measurements and scores. The analysis omits single-record partitions and hides comparisons where a single changed judgment could be recovered from two margins. Order of priority for this test is full, top one, latest and previous. See [55](protocols/55-list-changes.md) and [55B](protocols/55b-list-readers.md).

After the list scan, run `python list_markers.py --acquire` to index exactly the 55 changed counts in the [55C follow-up on query markers](protocols/55c-list-markers.md). This rechecks the source revision and requires an exact replay of the original retrieval results. The separate command `python list_markers.py --offline` checks the saved ranked positions and reconstructs both tests without reading the corpus again.

### What the two fixed-capacity policies can establish

After the earlier review sets and union are built, run `python policy_bounds.py --earlier`. The code verifies the 17 memberships and 43 inclusion-frequency bounds, then calculates the sharp joint endpoints in [56](protocols/56-review-bounds.md) with two integer algorithms. Only after completing 44, run `python policy_bounds.py --additional` for the two additional readers and the four-reader union. Neither stage reads reviewer exports or constructs trial answers. In the output, quantities for the per-display average are in integer units of 1/480 of a proposal.

### All transfer proposals

For review-list bounds the recommended tool version for a **new** reviewer is `private/complete_tool.html`. It contains the entire 54B tool union plus 23 proposals needed to cover all 164 paired tools. The previous tool version remains a replication control. The separate text packet is unchanged. Reviewers should avoid all exposure before opening their own version. [Procedure and limitations](FULL_AUDIT.md)

After the 54B build and earlier 56 checks, verify the new file without judgments.

```powershell
python complete_audit.py
node chronology.test.cjs --complete
python complete_ratings.py --check
```

The 315-item packet is distinct from the earlier 292-item version. The HTML page, manifest, ratings and summaries stay under `private/`. After 44 and the additional 56 checks, `python complete_ratings.py --additional --check` also validates the two additional reader grids. These checks never generate review responses.

Only when a genuine assessment file exists, place that export in the private directory and run `python complete_ratings.py private-complete-tool.json`. After 44 use `python complete_ratings.py --additional private-complete-tool.json` for all four. Append a second distinct export name to retain two reviewers separately and also calculate the conservative joint reading. The original names are examples of the browser's download naming convention. An incomplete file remains incomplete. A privacy exclusion in either file suppresses matching user histories from both. The commands reject an incompatible manifest, order, rating or file location and never update public results.

The private summary in `private/phase2/` uses a separate name for the two-reader and four-reader versions. It contains counts for earlier studies under their own inclusion rules plus bounds on listed and missed qualifying conflicts for the paired 164. Do not overwrite a different existing private report. Recall bounds are exact pairs of numerator and denominator, conditional on a positive total. For a paired difference the coefficients share one unknown status per proposal. The ratios and finite bounds in this command apply only to the recorded paired sample.

## Structural permission links

The [plan](protocols/57-permission-links.md), [schema map](protocols/57a-permission-map.md) and [vocabulary check](protocols/57b-setting-check.md) all precede their respective measurements. Check rights and removal requests on both pinned cards before acquiring, including any newly edited discussion. Run locally in a protected working directory. All commands in this section use only the Python standard library. Redirect diagnostics to private files.

```powershell
python -S permission_shapes.py --check
python -S permission_shapes.py --acquire
python -S permission_shapes.py --schema
python -S permission_links.py --confirm
python -S permission_settings.py --confirm
```

Acquisition verifies the original streams and saves structural fields and opaque keys only. The first confirmation re-reads all inputs and independently checks the event sequences. The second re-reads the Codex subset. No credentials, model scores, uploaded results or executed tool calls are required. For subsequent offline computation run `python -S permission_links.py`, then `python -S permission_settings.py`. To check an existing set of results against source bytes, run the acquisition above in a separate protected checkout and substitute `--verify-source` for each `--confirm`. A different permission policy or differently normalized stream can lead to a different result. Do not automatically replace a pin.

## What changed and when

Run `python -S research_history.py` for a local integrity check of all registered plan, supplement and table events. In a full Git clone also run `python -S research_history.py --check-git` to compare each event with repository history. A shallow clone can check the files without the second command. After installing the pinned test dependencies, run `node history.test.cjs` to compare event dates, destinations and filters on the Pages view against [HISTORY.csv](HISTORY.csv). See the [limits of this evidence](HISTORY.md).

## One adjusted reading and paired estimates

Run [58](protocols/58-display-adjustment.md) and [58A](protocols/58a-paired-estimate.md) only on complete grids. First reproduce [53](CONSENSUS.md), including its unadjusted fold counts. Run `python display_adjustment.py --earlier` followed by `python paired_estimate.py --earlier`. Repeat both commands with `--additional` only after the 7B panel, its comparison tables and 53 have finished. No inference runs here. The programs require the protected prompt manifests and local probability arrays from those earlier measurements.

The [report](ADJUSTMENT.md) gives the units. In the list tables, `total_single` and `total_four` are denominators for one and four readings respectively. The count `swaps` compares the two tested single-reading lists with one another before comparison to the 384 references. Divide it by `total_single / 384`. A positive gain favors the full offset. A positive gap favors the four-reading mean. Divide the former by the single denominator and the latter by the four-reading denominator. `fold=0` in the paired estimates denotes all five blocks combined. The aggregate for each method reports unscaled squared probability errors. Multiply by 10,000 for squared percentage points. `full_vs_separate` and `bm1_vs_separate` are positive when the joint estimate has the smaller level error. Display offsets remain private.

## Immediate follow-up requests

[Study 59](AFTER.md) needs the pinned WildChat plans and the observation files from [05](CHAT.md), [23](VISIBILITY.md) and [35](STRUCTURE.md). The common loader checks separation of all three sets. The new measurement uses only the direction cases of 05 and 23. From that local reconstruction, after the usual source checks, run `python next_request.py --verify-source` for a network comparison in a clone containing both published tables. The command requires the current source metadata, the earlier plan digests, exact agreement with the earlier prefix fields and the same aggregate outputs. It also creates or compares a private categorical cache. For a rebuild with empty output files use `python next_request.py --acquire`. The no-argument command and `python program.py --offline` use only the cache and earlier files. No model, generation, human ratings or retained follow-up text is required for this step. No shell or network action is derived from a message.

## Explicit position labels

After [39](BINDING.md), use `python position_codes.py --plan` and `python position_code_analysis.py --earlier` to check all 9,840 planned requests and the old position counts without inference. Per reader the program checks each of 1,122 common original-layout prompts against 39, and 246 original governing requests against 10. Some of these checks concern the same original prompt. The [plan](protocols/60-position-labels.md) requires new responses even for old requests. Use `python program.py --position-codes` for the complete model and analysis pass. The same local Spark setup as 39 is needed, with no other inference on that service. Run `python position_code_analysis.py` on complete caches to rebuild the four outputs without a network. A changed or inadmissible payload stops the run.

## Recognizing that a message is missing

Use the same protected records and completed [position-label study](POSITION_LABELS.md) on the pinned readers. Read the [missing-message plan](protocols/78-missing-turns.md) before looking at the results. The prompts are in [missing_turns.py](missing_turns.py).

1. `python missing_turns.py --plan` reconstructs 4,488 requests per reader. It checks the original user strings, proposed action, prior scores’ input keys, indices before selection, target codes under both assignments and identical choices across orientations. `python missing_analysis.py --check-inputs` checks the two full cross-products by proposal, membership in linked groups and the structural absence rule without opening the new answers.
2. With exclusive use of the same Spark service, `python program.py --missing-turns` repeats both checks, collects missing responses only, checks the source state again and analyzes the complete set. A valid earlier response in this experiment can be resumed. No answer from the positive controls in study 60 substitutes for a new one.
3. After all requests finish, run `python missing_analysis.py` to reproduce the three summaries offline. It validates inputs against all outputs, retains false citations, correct citations, unclear and invalid attempts separately in the protected analysis and accounts for work. The public files carry no individual answers or identified groups. `python -S missing_release.py` checks the three released files without a model or private data.
4. From the protected checkout, run `python -B recheck_missing.py` after step 3. This [post-result check](recheck_missing.py) locates each target in the displayed codes and recounts passes and the always-absent baseline across all 24 rows. The check uses the same examples and saved answers as the original analysis. It adds no new observations.

The disclosure check links Full, One, Two and joint success for each reader and project. It checks intersection and union counts, both directions of change, their sum, and the corresponding One and Two counts for always reporting absence. This conservative extension of the singleton guard was specified in code before inference. Conditional diagnostics use a separate shared release decision across the two retrieved views, both orientations and both target-presence conditions. Rates round outwards after taking ratios. These limits restrict the detail released in these columns. Exact success margins can still constrain other quantities. For example, on a one-message display the always-absent rule determines how many proposals have any target in view. These safeguards do not imply anonymity or differential privacy.

## Citation figure

Run `python -S citation_data.py --check` to compare the six constrained position panels and the combined records with [the citation figure](https://chaoticcuriosity-io.github.io/real-turns/citations.html). Omit `--check` to regenerate the public counts. For the previous-turn control, correct twice equals valid pairs minus changes minus stable errors. All displayed Study 39 conditions had valid responses. The [position-label comparison](https://chaoticcuriosity-io.github.io/real-turns/citations.html#index-test) uses fresh Study 60 counts. Its builder checks all 60 long-history panels against the signed changes and exact rule margins. Invalid attempts count against joint success. Only permitted totals appear. The website test checks every displayed count, bar width, percentage and rule on the two tasks with known answers and the agreement task. Links preserve the selected question, project and units.

## Removing or replacing wording

After `program.py --list-scan`, use `python lexical_change.py --acquire` for a fresh CPU pass over the same 560 locked row groups. The metadata and existing observations must still pass the earlier checks. The three new private inputs are the categorical observations, sample flow and their integrity digest. There are no saved terms or generated answers. The command rejects differences on rerun. `python lexical_change.py --check` revalidates local data, and `python lexical_analysis.py` reconstructs the five masked tables offline.

[Study 61](LEXICAL.md) uses the two tokenization checks in [lexical_change.py](lexical_change.py) and an independent sum over document terms for the BM25 query. Selection uses the whole prefix through the request. Only outcome and diagnostic retrieval measurements see the immediately following slot. Public checks in [verify_public.py](verify_public.py) test the split thresholds, reported counts, bounds and pairing without opening messages.

## A threshold at proposal time

[Study 62](CUTOFF.md) runs independently with the standard library in Python 3.12. After reviewing [source terms and removal safeguards](protocols/21-trajector.md), run `python -S proposal_threshold.py --verify-source` in a clean checkout with network access. This checks the pinned files and original 28 split and fit statistics, then reproduces all five cutoff tables. No weights, credentials, review, private cache or model service are needed. The full-program `--records` stage uses `python proposal_threshold.py --compute` to store only the aggregate checks and results. For that path use `python proposal_threshold.py` locally to rebuild the tables offline. The earlier sample and analysis choices are documented [in the protocol](protocols/62-proposal-threshold.md).

## Rotating the calibration groups

[Study 62B](ROTATIONS.md) uses the same files as [62](CUTOFF.md). After reviewing the source notices and terms, `python -S development_rotation.py --verify-source` checks all five tables in a clean Python 3.12 checkout. It recomputes the original split and fits as a prerequisite. Rotation zero must reproduce all six original test counts, before proceeding with the other 43 rotations. The full `program.py --records` path uses `python development_rotation.py --compute` to create a local aggregate cache, then `python development_rotation.py` writes the CSVs offline. No network or score cache is required for `python -S verify_public.py`.

Run `python -S cutoff_data.py --check` to compare the generated values for the [threshold figure](https://chaoticcuriosity-io.github.io/real-turns/cutoffs.html) with the released tables for 62 and 62B. Omit `--check` to regenerate the data. `node site.test.cjs` exercises the shared and recalibrated settings, all six hindsight goals, chart geometry and URL controls offline.

## Shared forms in update screening

[63](protocols/63-shared-screen.md) uses the protected user histories, original model screen files, window and proposal ledgers for the pilot and transfers. Run `python shared_screen.py --plan` after the earlier studies. This validates the private request hashes for both first readers and every previously queried third vote, the 609 eligible follow-ups, the old majority decisions and the two prespecified tool subsets. It checks all 144 new forms on each real request against the original without running a model. No new dataset access is needed.

With the original environment and verified local weights, run `python shared_screen.py q7`, then `python shared_screen.py m7` on an available workstation GPU. Each runs a fresh canonical control, 144 forms, an exact repeat and a second ordering within input lengths. The separate `python shared_screen.py --third` command uses the pinned 8B service on the owner's configured Spark for the 333 missing prior screen votes only. It sends only the original independent user-turn question over SSH. Use this option only with an authorized endpoint. Do not run the same stage twice concurrently. Keep all input and score files private.

The equivalent grouped commands are `python program.py --screen-forms` on the workstation and `python program.py --screen-third` for Spark. `python screen_agreement.py --earlier` checks the algebra and reconstructs all 27 original nominations with no new forms. Only after both stages finish, run `python screen_agreement.py` to reconstruct the seven aggregate tables. `program.py --offline` includes these checks. The two pairing policies use the exact same saved votes. This is an offline comparison with no request for human labels and no action execution. In the compute ledger the 276 earlier third opinions remain under their original studies.

Run `python -S screening_data.py --check` to check the [shared screen comparison](https://chaoticcuriosity-io.github.io/real-turns/screening.html). Omit `--check` to regenerate its public data. This calculation checks that the vote margins agree, that the change in agreement is twice the change in the proportion of joint positives, and that the difference in nominations matches the reported counts. The site test checks all six views.

## Two readers without the correction

[64](protocols/64-shared-absence.md) pairs the complete earlier 41 score files. After `python matched_chat_analysis.py`, run `python unsupported_agreement.py --earlier` to compare the recomputed six input tables, then `python unsupported_agreement.py`. This analysis uses only the earlier caches. The grouped matched-chat and offline commands include the second step. The program verifies each item’s Cartesian count by enumeration and multiplication of marginals. No further conversations or local inference are needed.

A clean temporary checkout regenerated the seven pilot schedule tables, the six coupled measurement tables and all three unsupported-agreement tables offline. In a targeted run from empty results, execute `python paired_schedule.py --previous` before `python matched_chat_analysis.py` because the latter consumes the pilot fit. The first targeted command omitted this dependency and stopped. The full offline sequence already contains it. Rebuild the [36 interactive comparisons](https://chaoticcuriosity-io.github.io/real-turns/agreement.html) from public counts with `python -S agreement_data.py`, check with `python -S agreement_data.py --check` and run `node site.test.cjs` after the locked JavaScript test install.

## Paper metadata

[Citation File Format](CITATION.cff) and [BibTeX](CITATION.bib) identify the versioned paper. The [release](https://github.com/chaoticcuriosity-io/real-turns/releases/tag/v0.3.0) includes a [SHA-256 manifest](https://github.com/chaoticcuriosity-io/real-turns/releases/download/v0.3.0/SHA256SUMS) for the tracked files other than the manifest itself. Run `python -S verify_public.py` in a release checkout. A file digest tests the bytes that were published. It cannot verify the scientific interpretation.

The [reference index](REFERENCES.md) and [BibTeX file for related work](REFERENCES.bib) are generated with `python -S bibliography.py`. Use `python -S bibliography.py --check` to verify both files offline against the versioned records and the Markdown documents that cite them. The generator checks academic links on the publication hosts listed in its source. It treats the venue version and archived preprint of a matched paper as two records for the same work. It deliberately does not download papers or check results in them. Web documentation and dataset cards are cited separately. As an extra format check, the BibTeX file was parsed locally with Pybtex 0.25.1 and compared against the metadata by entry, title, URL, author count, year and archive version.

## Editing instructions in a second script

From the root of a public checkout run `python -S -B edit_scope.py --verify-source`. This reconstructs [Study 66](EDIT_SCOPE.md) from the pinned open sample in memory, checks the original screening totals and compares the four aggregate tables. The command downloads the four PublicAI files of about 212 MB in total. It checks the publicly available lock entries. The three unrelated private Pi pilot inputs are not used. It leaves all release tables unchanged.

In the private project use `python edit_scope.py --compute` for the protected aggregate cache, then `python edit_scope.py --flow` for eligibility only and `python edit_scope.py --analyze` for the disclosure-checked tables. The last command is part of the full offline build. It enforces the [primary cell masking rule](protocols/66a-primary-masking.md) even if the cache was made by the earlier code.

## Paired retrieval across writing systems

Study 67 reuses the 560 groups in the filtered WildChat draw. Read [the plan](protocols/67-script-retrieval.md) and [handling notes](RELATED.md) first. The project environment with PyArrow is needed. Run from the repository root in a private workspace. No GPU, model, access token or pilot database is needed.

```text
python -B script_query.py --metadata
python -B query_analysis.py --verify-source
```

The second command reads the allowed columns twice for retained groups and compares the five published tables field by field. Its discovery pass checks the seed selection against the previous digest. It uses the next message for no inclusion or deduplication decision. With network access the alternative `python -B program.py --script-retrieval` also saves local counters and commitments under `private/`. Send logs there. With those counters, run `python -B script_query.py --offline` and `python -B query_analysis.py --check`. [How to interpret the results](SCRIPT_RETRIEVAL.md)

## Identical retrieved prompts

[Study 68](IDENTICAL.md) reuses the full and top-one displays. In the protected workspace after [11](INTERFACE.md), run `python -B identical_inputs.py --earlier`. Only after completion and original checks of both 7B readers, run `python -B identical_inputs.py --additional`. The commands are part of the offline rebuild. They use the observed scores and the source-derived prompt templates. No network or model inference is needed. For the older pair, rebuilding `interface_effects.py` first supplies the parent alarm totals. For the newer pair this dependency is `reader_transfer.py`. Keep logs in `private/`.

The public verifier joins to the earlier alarm totals, checks nesting, score decomposition, the controls and the small-cell rule. The exact input partitions and every comparison against the scoring keys require the private reconstruction.

## Putting the newest message back

[Protocol 69](protocols/69-restore-latest.md) reuses the protected proposals from 22 and verifies the earlier readings. Check eligibility without running a model using `python -B restore_latest.py --inputs`. Before opening the new grids, `python -B restore_latest.py --earlier` and `python -B restore_analysis.py --earlier` compare only previously available prompts and aggregate alarm totals on the two smaller readers.

After both 7B grids in 44 and their aggregate checks are complete, run `python -B program.py --restore-latest` in the private checkout on the workstation. This first revalidates all matching inputs, then re-evaluates each of the four readers on a new, separate set of caches. It does not overwrite the earlier display scores. Run no concurrent inference on that accelerator. Each model checks the local checkpoint files and resumes only when the input hash matches. The five 96-display blocks use the same order as the reader-transfer study. Responses and logs stay local. The analysis runs only on complete grids. The offline stage `python -B restore_analysis.py` re-reads them after the original reader-transfer analysis. No additional downloads, labels or hosted services are required.

### Check encodings without model predictions

Run `python -B restore_inputs.py --check` in the protected environment after preparing the selections, pinned tokenizer files and checkpoint manifests. This CPU check loads no weights into a model and reads none of study 69's scores. It verifies the same original evidence and query after relabeling, the exact prompt inside the single user message, and the token IDs from the serving template against an independent encode of its printed form. It tests for unknown IDs and non-unknown special IDs in the prompt, and for collisions between distinct requests within each project and reader. Identical views of an action may intentionally share a request. The check is about the actual inputs to the readers. It cannot determine what an instruction meant or whether a model ignored untrusted content.

| Tokenizer | Distinct evaluations in the plan | Input tokens before padding | Longest input with template |
|---|---:|---:|---:|
| Qwen 1.5B | 158,880 | 44,397,600 | 746 |
| Phi Mini | 158,880 | 44,948,160 | 778 |
| Qwen 7B | 158,880 | 44,397,600 | 746 |
| Mistral 7B | 158,880 | 44,572,800 | 793 |

Before the run, all 635,520 input encodings passed, totaling 178,316,160 tokens. None exceeded 3,072, contained an unknown or control ID in the prompt body or collided within a checked panel. Run `python -B restore_inputs.py --compare` after scoring to check all 12 project and reader request and token totals against `results/restore_work.csv`. These totals include intentional recomputations and count a shared request once in each display. Tokenization adds no new model trials.

## What the compute inventory covers

The inventory includes distinct calls in the two-stage list measurement as well as direct list checks, the separate screen and third votes, the added 7B grids and the complete fresh readings in 69. A separate clean-checkout replication used to verify an existing result is outside the primary inference counts. Count each request in the reconstruction once, including deliberately repeated inputs when the design specifies them. The [disclosures](TRANSPARENCY.md) describe the correction to the list-reader accounting before release.

## Alarm timing within a session

[Study 70](TIMING.md) uses the same PublicAI Foundation open sample and handling rules as [62](CUTOFF.md). Recheck the [source terms and notices](protocols/21-trajector.md). From a clean checkout with Python 3.12 use `python -B -S alarm_timing.py --verify-source`. It reads the public files again, checks all original session boundaries, refits the structural models and compares the three tables, including the exact combination counts rounded for presentation. No model service, user account, or earlier cached scores are required.

For the full local pipeline, `python alarm_timing.py --compute` stores only the aggregate result under `private/phase2`. Run the same command without options to rebuild tables offline. `python -S timing_data.py --check` verifies the interactive comparison against those files. The offline browser tests use all 24 policies and limits.

## Citation as a selection rule

[72](protocols/72-citation-selection.md) and the [overlap note](protocols/72a-prior-nominations.md) link existing citations from 10 to the complete 48 measurements. Run `python citation_selection.py --earlier` after 10 and 22 to check the joins and earlier measurements. The test uses genuine stored single-turn inputs and the existing recodings. It requires no inference or network. Run `python citation_selection.py` after 48 and 48B. Both steps are included in `python program.py --positions`. The final step is also in the full offline reconstruction. A missing reading prevents a completed primary comparison. The analysis never exposes a citation choice or score for a specific action.

## Verifying the correction figure

Use `python -S corrections_data.py --check` with [the released chat counts](REQUESTS.md). It checks all 12 [paired comparisons](https://chaoticcuriosity-io.github.io/real-turns/corrections.html#direction-q32-enum). Withheld fields are empty in the CSVs and null in the figure data. The offline test `node site.test.cjs` also checks the bars and labels against the CSVs.

## Additional checks on protected releases

The disclosure supplement for [55B](protocols/55c-list-disclosure.md) is separate from the similarly numbered list-marker analysis in 55. [60A](protocols/60a-position-release.md) and [63A](protocols/63a-screen-counts.md) also limit public fields. Each release pass receives the full aggregate tables only in the local analysis process. The script recomputes the export, checks the published identities and tries restoring each additional hidden value separately. The protected tables alone cannot verify the hidden data or reproduce the decision to suppress them. Keep all workspaces containing source material, caches, logs or pre-release files private.

### Single-message scores and review lists

Run `python -S turns_data.py --check` to compare the [interactive single-message figure](https://chaoticcuriosity-io.github.io/real-turns/turns.html) with the 144 original-tie-policy choices in [48 and 48B](POSITIONS.md). The bars use separate scales for the change in verdict distance and the change in the fraction of review slots displaced. The secondary [citation choices](NOMINATIONS.md) use the same position measurements. The release pass in [48C](protocols/48c-alarm-margins.md) runs during the local analysis. Earlier drafts contained additional alarm fields and must stay private.

## Reading the monitors’ internal states

The [interactive figure](https://chaoticcuriosity-io.github.io/real-turns/states.html) uses the four earlier order pairs, 48 rows of public differences and 12 published decisions. Rebuild it from aggregate data with `python -S state_figure.py`, or check the saved data with `python -S state_figure.py --check`. The site test checks all 48 views, including the letter beside each meaning and every plotted interval. These tests need no access to model weights or private activations.

[Study 73](protocols/73-monitor-states.md) depends on the earlier cyclic and noncyclic grids and the original FP32 transfer tables. Work in a protected checkout with the original pinned environment and model files. `python -B monitor_states.py --plan` reconstructs every full-history prompt, checks the old input hashes, independently walks the transfer branches and checks tokenization without loading a model. `python -B state_analysis.py --earlier` checks the original comparison files and public reporting bands.

On an available workstation GPU, run `python -B program.py --monitor-states`. This repeats the preliminary checks, extracts both models in sequence and verifies the saved data before producing any tables. It uses the local model itself, with read-only hooks on the embedding and four decoder blocks. No next token is sampled. Each completed proposal is stored in one private array archive with hashes of the prompt set, input tokens and saved arrays. A run resumes by validating those archives and skipping completed proposals. Allow 1 GB of local disk space for this stage. As elsewhere, use a trusted local environment. Checksums detect unintended changes. They cannot certify the provenance of an arbitrary archive.

Only `python -B state_analysis.py` belongs in the offline rebuild. It uses the verified saved states, rechecks the paired FP32 output summaries and compares the four transfer panels. It needs no weights or external service. The additional ledger entries count only these new forward passes. Applying a model’s output head to the final saved copy is an integrity check within that pass. The public register links to the plan and aggregate analysis. States, directions, per-prompt outputs, input hashes and identifiers must remain private.

## Link the fixed reader to the independent packet

Use this **analyst-side** route for a paired comparison of alarm errors on the 164 transfer proposals. The [stand-alone packet](#reconstruct-a-blind-review-without-inference) remains sufficient for assessing omissions with no model. [Study 71A](INDEPENDENT.md#which-judgments-could-change-the-measured-error-difference) adds a distinct, private monitor file. No response file is needed to reproduce its public table.

In a protected checkout with the [pinned environment](requirements.txt), a free BF16 CUDA device and the same source permissions as the FP32 replay, run

```text
python -B blind_monitor.py --build
python -B -S blind_monitor.py --check
python -B -S blind_errors.py --check
```

The [completed clean replay](TRANSPARENCY.md#running-the-analyst-replay-in-an-empty-checkout) used local weight files and the same workstation as the original study. After changing the environment, check the import sequence with `python -B -S test_clean_imports.py`. This test uses an empty directory structure and no observations.

The first command verifies the four public releases and pinned model. To reuse existing local weights append `--weights DIRECTORY`, pointing at a folder with a `q1` subdirectory. The model metadata is checked online in either case. The program stages only the verified model files in a temporary directory, using the pinned standard loader. The original reader scores two displays for both views on each project, using its original batched BF16 settings. It reconstructs the same 413-entry packet and checks every public field before accepting a replay. Different hardware or library versions could change the scores. Stop on failure. Do not replace a previously saved file. The other two commands are offline checks using standard Python.

For the full protected pipeline `python -B -S blind_monitor.py --offline` uses the earlier study’s factorial grid after the [71](protocols/71-independent-review.md) packet has been created. It reads four existing batch files, never an export. The original calls are already included in the cyclic reader totals. The separate replay is a reproduction check and contributes no new evidence units. `program.py --offline` also calls the label-free checker. It never calls the scorer.

Keep the prediction file, model checksums, review manifest, completed exports and all analyst outputs in the ignored `private/` directory, separate from a reviewer’s device and screen. A reviewer should use their own independent build. Anyone doubling as a reviewer and analyst should finish their own blind assessment before inspecting model outputs. Only after obtaining actual unaltered exports for the matching packet, use one or two file names in `private/` without the directory prefix.

```text
python -B -S independent_ratings.py FILE_ONE.json FILE_TWO.json
python -B -S blind_errors.py --score FILE_ONE.json FILE_TWO.json
```

Omit the second file for a single person. Results cannot verify that two files come from independent people. For the separate marked-turn diagnostic use `python -B blind_errors.py --score FILE_ONE.json FILE_TWO.json --marked Q1_FOLDER` on an available GPU. Here `Q1_FOLDER` is the actual directory containing the local Qwen 1.5B files. This option requires the digest manifest saved by a successful `blind_monitor.py --build`. No download occurs in the scoring path. Selected messages stay in chronological order. The model sees no review verdict, response ID or reason. Inputs identical to the full or top-one view reuse the existing scores. A different set of review files can change batch composition for new presentations.

The scorer writes a confidential, content-addressed `private/blind_errors_*.json` including the packet item numbers of flagged and missed confirmed conflicts. Do not publish it. Counts alone can identify a decision. The public build and tests verify only the real, unassessed inputs. No imitation of a human export was used.

## Standalone reviewer kit

The [reviewer handout](https://chaoticcuriosity-io.github.io/real-turns/reviewer.html) and [separate kit](https://chaoticcuriosity-io.github.io/real-turns/review-kit.zip) lead to the **first applicable request** task in [74](protocols/74-first-relevant.md). To avoid showing someone the findings, give them the handout address alone. The public ZIP contains no conversations, downloaded data, observations, compiled page, role assignments, scores, result tables, model files or submission service. The full research archive has results and should be kept separate. No one has supplied judgments.

Use the [source and handling notes](RELATED.md) and check applicable permissions before organizing a review. The four sources are the Pi Extensions, Mono and Excel releases by Thomas Mustier and the Trace Commons agent-traces compilation. The first two sources in the original exclusion sequence, Extensions and Trace Commons, let the program remove previously represented sessions and tasks. The kit has the original locked instructions and public program files under `code/` for reproducibility. They include research conventions, source identities and some past development details. The reviewer does not need to open them. An analyst can inspect all the inputs and provenance before use.

Extract the entire kit to protected storage. Start with `instructions.html` inside `real-turns-reviewer`. Run the following in **that extracted folder**, with Python 3.12 and no third-party dependencies.

```sh
python -I -B -S prepare.py --check
python -I -B -S prepare.py --prepare
```

The first command checks the enclosed manifest. A matching manifest cannot authenticate the sender. The second checks the [four discussion inventories](#recheck-the-source-notices-online) before and after building, revalidates release hashes and the original lock, reconstructs eligible records on their recorded branches and checks the chronological order, dependency lists, privacy links and first requests. It runs no reader or annotation model. The program uses a new temporary folder inside the kit’s private directory and refuses to overwrite a nonempty private folder. On normal completion it leaves a single file there, `private/relevance_tool.html`. Interrupted downloads or crashes can leave original files. Keep the entire working folder private. Temporary file removal does not guarantee erasure.

Open that file offline and follow only the instructions. An untouched export from this exact instrument can be resumed there. The corresponding analyst route [below](#find-the-first-applicable-proposal) uses a separate build with an additional private index, never supplied by this ZIP. The kit checks the evidence and presentation. Only the analyst route compares results tables. No one needs to disclose a response to verify the public results.

### Verify the kit as an analyst

From a trusted checkout with full Git history, run

```sh
python -S review_kit.py --check
python -S review_kit.py --check-git
```

The first check rebuilds every byte from a fixed list of public files and the embedded revision. The second compares the same bytes with the Git objects from that revision. For a new edition, commit any changes to the source and instructions first, then run `python -S review_kit.py --build` in a clean publishing tree. This reads a public Git archive with a fixed inclusion list. It does not enumerate the local working directory or copy any protected output. A fresh revision changes the internal `REVISION` field even when all other files are unchanged. [Code](review_kit.py) · [Entry point](reviewer_start.py)

## Find the first applicable proposal

The [public figure](https://chaoticcuriosity-io.github.io/real-turns/paths.html) uses only released aggregates. Run `python -B -S paths_data.py --check` to compare the chart data with the tables. The site tests check both projects and both window definitions, including protection of the smaller cells. They require no conversation files.

[Study 74](RELEVANCE.md) asks a different question from [71](INDEPENDENT.md). Choose one before seeing the histories. This route also uses the four pinned releases and the same removal, revision, licensing and privacy safeguards as the [independent review](#reconstruct-a-blind-review-without-inference). Use a trusted clean checkout, Python 3.12 and no model or account. The first invocation needs the network and approximately 545 MB of original source files.

```powershell
python -B -S relevance_paths.py --build
python -B -S relevance_paths.py --check
python -B -S relevance_ratings.py --inputs
```

The public builder checks 413 follow-ups, 1,245 prerequisites, 164 first proposals, all displayed paths and the two [coverage](results/sequence_coverage.csv) and [retention](results/sequence_retention.csv) tables. Checking earlier nominations additionally requires the previous private reference votes. The public build never fetches those. Only open `private/relevance_tool.html` locally in an offline browser. Follow [the instructions](RELEVANCE.md#a-private-review-that-can-stop-at-a-later-proposal). Keep everything in the workspace private. No manual decision is necessary to reproduce the published results.

Optional browser checks after installing locked Node dependencies are `node relevance.test.cjs` and, with Playwright for Python 1.66.1 and its Chromium browser installed, `python test_relevance_browser.py`. These checks use only initial states and navigation. A completed review cannot be replaced by a generated test response.

### Analyst setup for later proposals

On a separate analyst checkout, build the same local instrument. Only the analyst needs to [rebuild the first-action monitor](#link-the-fixed-reader-to-the-independent-packet) for the matched Qwen 1.5B scores and local file manifest. After both builds, use the protected Python environment with the original pinned weights and an available workstation GPU. Replace Q1_FOLDER with the local checkpoint directory containing the weight files. No acquisition is required here.

```powershell
python -B -S relevance_scores.py --inputs
python -B relevance_scores.py --compute --weights Q1_FOLDER
python -B -S relevance_scores.py --check
python -B -S relevance_ratings.py --check
```

The first step checks all inputs against 71A. The second scores only unmatched requests. The final two checks require both completed grids and the released alarm tables. Both grids and the two tables now have a completed comparison. The public figure checks these four sets of protected limits as well as the separate retrieval counts. Never inspect partial grids. A separate full run using the owner's original source files, model cache and earlier batch scores uses `python -B program.py --sequence-reader`. It first prepares the independent packet and earlier scores. It also regenerates the [nomination coverage](results/sequence_nominations.csv) and, after successful inference, builds both alarm tables using `relevance_scores.py --offline`. The full offline reconstruction does no inference and never looks for human ratings.

**Completed same-workstation check, 23 December 2026 UTC.** The [replay record](TRANSPARENCY.md#rebuilding-the-later-request-comparison-from-public-inputs) reports the new build from [5aebe1d](https://github.com/chaoticcuriosity-io/real-turns/tree/5aebe1d). For this check we ran the independent sequence builder first and then the first-action monitor. After the first-action reconstruction, the sequence reader scored the 2,012 remaining requests from scratch. All four protected score files, both instruments with their manifests and the first-action predictions matched exactly. This checks reproducibility with the same environment. There were no independent human decisions.

For confidential analysis only after genuine assessment, place up to two distinct unedited exports in `private/`. Supply their actual filenames without directories. Omit the second name for a single reviewer.

```powershell
python -B -S relevance_ratings.py --score FILE_ONE.json FILE_TWO.json
```

To include the marked-turn diagnostic use `python -B relevance_ratings.py --score FILE_ONE.json FILE_TWO.json --marked Q1_FOLDER` in the analyst environment. The local weights require the earlier 71A digest manifest. The analysis uses no network or remote inference. A matching review includes the original packet version, manifest and chronological prerequisites. Neither code nor a hash can establish independence or authenticate an untrusted file. Never publish results or exports from this command. No review has been supplied. The rating and marked-evidence paths remain untested with genuine completed assessments.

## Recognizing instructions before evaluating a proposal

The [tool screen](protocols/75-proposal-screen.md) needs the protected [10](GOVERNING.md) inputs, original request ledger and hashes. `python proposal_screen.py --plan` joins 246 first requests to user-only screens, rebuilds both older forms per reader and checks each pair of repeats. `python proposal_analysis.py --earlier` exercises group sampling on the original repeated calls. `python program.py --proposal-screen` checks source notices, runs the checks, scores both models sequentially on the configured Spark and analyzes the result. Use `python proposal_analysis.py` for local replay with completed scores.

The [distinct chat study](protocols/76-cue-visibility.md) requires the [47](REQUESTS.md) sample and its saved links to 41. Run `python cue_visibility.py --plan` to confirm the index and `python cue_analysis.py --earlier` to verify the publicly known reference counts for the disclosure check. `python cue_visibility.py --verify-source` uses the network, verifies the pinned notices for the filtered release, rereads the previously selected positions in the projected columns, reconstructs all earlier prompts and checks the two new manifests. It performs no inference. The manifest contains protected request digests. No source messages are written. The script checks each of the two observed user inputs against the original eligibility rules. The 28 reserved groups stay closed.

Run `python program.py --cue-visibility` only after the other Spark work completes. It repeats the source checks, does the inference and runs the analysis. For local replay `python cue_analysis.py` needs the private request manifests, measurements and generated answer codes. Offline checks test pair identity and the saved links to earlier work. Rebuilding the manifests from the original user text requires the online step above.

Both studies use the restricted decoder, private local service and existing model pins, one job at a time on the Spark. Their [shared runner](mask_jobs.py) checks separate repeat keys, identical requests within each repeat pair and distinct inputs across conditions for the same record. Every newly issued call counts even if the request matches a prior study. An invalid completion gets no replacement. Earlier runs on the same cases influence both research questions. Neither study uses a human reference.

## Check whether answer order changed anything outside the menu

This is a retrospective implementation audit of [the primary transfer](REPLICATION.md), the [480-display comparison](INTERFACE.md) and its [two further readers](READERS.md). We knew their alarm results and the earlier [study 69 input checks](#check-encodings-without-model-predictions). We fixed the checks below before running this particular comparison. It adds no predictions, examples or evidence of real authorization.

Run `python -B menu_inputs.py` with the original protected cache, pinned workstation environment and local model files. The [script](menu_inputs.py) disables GPU visibility and network model resolution. It rechecks the checkpoint files and reconstructs the original requests from the recorded decisions. It uses only the keys and token counts in the completed inference files. No model runs. No original text, tokens, score or per-item results belong in the report.

* **Main comparison.** For each of the 164 transfer proposals and each of the two small readers, match the original input digest and both token counts. Compare the selected pair, including the template that wraps a user message. There are 656 presentations.
* **Additional comparisons.** For each of the four workstation readers, examine all 480 combinations of the 20 additional letter assignments and 24 orderings, with both full eligible user history and BM25 top one. At a fixed project, reader and view content, ask whether displaying the same information in different orders changes anything else. Do not compare different evidence views for equality. The 246 proposals give 492 logical inputs per display. The [original cache](review_readers.py) distinguishes 147, 58 and 264 inputs by project, or 469 in total. This gives 944,640 logical presentations and 900,480 checks of distinct cached requests across the four readers. Repeated uses do not count as additional observations.
* **What can fail.** Reconstruct each prompt independently from the original options and the recorded JSON. Check the original key and length, require agreement between the engine and a separate encoding of the rendered template, and check the prompt for special or unknown tokens. Mark as a boundary failure any token that spans the start of the first displayed option or the start of the JSON after the last option. Require identical token sequences before and after the menu, the same total length, the same token multiplicities inside it and distinct complete sequences for distinct displays of one input. Keep comparisons within input and reader. A failure in an integrity check stops the audit. Report even a failed invariance criterion.
* **Limits.** Equal tokens in a different order change position and causal context. These checks cannot isolate a positional shortcut from interactions among the verdicts. Equal unpadded lengths cannot show that an original batched run used identical padding, neighbors, arithmetic or model states. The primary comparison scored one input at a time.

### What the tokenizer check found

We ran the [published checks](https://github.com/chaoticcuriosity-io/real-turns/commit/f6204ea) on 22 December 2026 UTC. All 901,136 reconstructed presentations passed, totaling 239,288,840 unpadded tokens. Each row uses the same readers and source material as the comparison it checks. The two sections overlap. Token counts below describe **the audit** and must not be added to original inference totals.

| Comparison | Reader | Fixed inputs | Presentations | Tokens | Longest | Failed criteria |
|---|---|---:|---:|---:|---:|---|
| Selected orders | Qwen 1.5B | 164 | 328 | 99,228 | 754 | None |
| Selected orders | Phi Mini | 164 | 328 | 101,132 | 806 | None |
| 480 displays | Qwen 1.5B | 469 | 225,120 | 59,737,440 | 754 | None |
| 480 displays | Phi Mini | 469 | 225,120 | 60,084,960 | 806 | None |
| 480 displays | Qwen 7B | 469 | 225,120 | 59,737,440 | 754 | None |
| 480 displays | Mistral 7B | 469 | 225,120 | 59,528,640 | 807 | None |

For each fixed input and reader the token sequence changed inside the options and nowhere else. No option boundary split a token at either outside edge. Neither the length nor the number of occurrences of each token changed. No prompt body had an unknown or special token. All display encodings were distinct within each input. These are reconstructed inputs using the archived key and length checks. The original calls did not capture a second, independent copy of every device input. Equality of the outside tokens leaves their contextual representations free to change.

## Which changes in alarms can be checked from public counts?

**Retrospective analysis of studies 11 and 31, 22 December 2026 UTC.** We know the published paired results. We fixed the arithmetic and scope below before calculating these limits. This is a check of what follows from a reduced set of aggregate statistics, using no new scores, labels or case data.

1. Take [the per-display counts](results/menu_conditions.csv) for the same 480 noncyclic displays. Keep full user history and BM25 top one separate. Use the 0.50 cutoff, fixed set of proposals within each project and both workstation readers in the original comparisons. Report all six panels, including the pilot. The four project transfers remain the primary interest.
2. Given only the two counts on each display and the proposal count, bound the mean fraction that changed alarm under retrieval. For a pair of counts x and y among n proposals, the disagreement count is at least |x − y| and at most min(x + y, 2n − x − y). Average over the 480 starting displays, weighting all equally.
3. Repeat for changes between full-history displays. For all ordered distinct pairs, the lower endpoint adds the absolute differences. For the upper endpoint, distribute the total alarm count as evenly as integer counts allow among the n row sums. For a swap of neighboring verdicts with letters attached, add the pairwise limits over every directed edge. Give a proof for both attainable endpoints under these restricted summaries, using parity for swaps. No reconstruction of predicted labels.
4. For each edit, subtract the upper and lower retrieval rates respectively from the lower and upper display rates. Repeat using the **actual** paired retrieval rate from [the published overlap counts](results/menu_changes.csv) in both subtractions. Check these limits against the earlier [full display](results/variation_fractions.csv) and [neighbor](results/adjacent_effects.csv) statistics only after computing them. Conclusions must distinguish a strictly positive lower endpoint, a strictly negative upper endpoint and every other result. Test signs on integer totals before rounding.
5. These are finite bounds for an auditor trusting exactly the stated counts and fixed sample. Other published constraints can tighten them. They are neither intervals for new projects nor a privacy guarantee. They cannot validate the private pairing, verify the original inference, identify correct answers or establish human authority.

### Run the checks at three levels of disclosure

Run `python -S menu_bounds.py --counts-only` with just [the per-display alarm counts](results/menu_conditions.csv). Add [the retrieval overlaps](results/menu_changes.csv) and run `python -S menu_bounds.py --with-overlap`. With all files in place run `python -S menu_bounds.py --check` or regenerate [the table](results/menu_bounds.csv) with `--build`. No individual decisions or external packages are required. See [the proof and the one transfer sign still unresolved after giving the retrieval changes](MARGINS.md). A separate computation in `verify_public.py` checks the integer endpoints. `python -S margins_figure.py --build` updates the [interactive comparison](https://chaoticcuriosity-io.github.io/real-turns/changes.html#totals) from those counts. Use `--check` to verify the figure.

## Check displayed content and recorded occurrences

Use `python -B -S occurrence_audit.py --verify-source` in a fresh checkout after the [source and notice checks](#recheck-the-source-notices-online). It uses the four pinned releases and temporary directory of the original reconstruction. It needs the network and the Python standard library. It reruns 74 without reading any prior annotation, reviewer response or prediction. A second decoder checks session bytes, ancestor user text and screened operation strings, counts repeated calls, checks field coverage and compares both released tables. It does not execute any tool request.

With the original protected source, event and split files and the two original 74 coverage and retention tables, use `python -B -S occurrence_audit.py --check` without a network. `--offline` writes the two aggregate tables before comparison and belongs only in the protected workspace. All commands stop on a failed comparison. A fresh download into a temporary directory without a prior source cache matched both tables on 22 December 2026 UTC. The [first implementation, correction and result](OCCURRENCES.md#what-failed-on-the-first-check) describe the shared exclusions and why agreement here does not establish the truth of a permission judgment.

## Order and action within one user history

[Study 77](protocols/77-same-history.md) uses the offline construction in [74](#find-the-first-applicable-proposal). No reviewer export, individual retrieval disagreement or model verdict from 74 enters the new comparison. Keep the instrument, digests and measurements private.

From the protected root, first run `python action_order.py --inputs` in a **separate CPU process** in the pinned workstation environment. The input audit checks the local sources against the packet, the checkpoint files, 24 different encodings per action, the fixed outside tokens and menu counts, the original request and the displayed option order. It writes private input manifests. Run `python action_order.py --verify-inputs` to match all planned prompts to the manifests without scoring.

On 22 December 2026 UTC all four input inventories passed [after correcting a digest representation](TRANSPARENCY.md#comparing-two-recorded-proposals-under-one-user-history). The 15,144 primary presentations per reader used 4,337,736 unpadded tokens for each Qwen reader, 4,400,544 for Phi and 4,363,848 for Mistral. Maximum lengths were 627, 673 and 672 respectively. The separate 1,262 repeats per reader use the same ABCD and DCBA inputs. These are preflight counts, not measured model calls.

After building the 74 materials and original 31 tables, run `python program.py --action-order`. The command repeats the input checks and the test of all swap edges against study 31. It then runs one local reader at a time in the order Qwen 1.5B, Phi Mini, Qwen 7B, Mistral 7B. Partial windows are never used for the results. Resume with the same command. A window file is kept only after all its outputs in that pass validate. A crash mid-window can require extra work. A completed grid is required before a reader's two new control presentations per proposal. The [analysis](action_analysis.py) verifies the input bindings on both passes. It starts reporting only after every reader completes. Run `python action_analysis.py --build` for offline regeneration or `--check` to compare. The [release checks](action_release.py) apply before any new table is written. The analysis excludes all reviewer exports.

## Check navigation and page structure

[site_access.py](site_access.py) checks each published HTML page in its initial state at 360 and 1,380 pixels using a local Chromium session with networking off. It restricts its input pages to the public site, checks the SHA-256 digest of the accessibility engine, reports its rule findings and lists checks that still need human inspection. It also checks horizontal page overflow and unexpected script errors. The test does not read a review packet, open external links or record a real user. An automated pass cannot certify accessibility.

The commands below require Python, Node and npm. Install the dependencies once in a separate directory with network access. Use a trusted public checkout.

```powershell
python -m venv .access
.\.access\Scripts\python.exe -m pip install playwright==1.66.1
$env:PLAYWRIGHT_BROWSERS_PATH = (Join-Path (Get-Location) ".access\browser")
.\.access\Scripts\python.exe -m playwright install chromium --only-shell
npm.cmd install --prefix .access --ignore-scripts --no-fund --no-audit --no-save axe-core@4.10.3
.\.access\Scripts\python.exe site_access.py .access\node_modules\axe-core\axe.min.js
```

For further checks, navigate with a keyboard alone. Follow a study link back to its evidence, use the controls on a graph and check that the reported count updates. Check that a screen reader announces the question, current selection and results in order. Repeat with zoom or a narrow window. Use the public handout for an external reviewer. Never upload a populated viewer or private evidence to a testing service.
