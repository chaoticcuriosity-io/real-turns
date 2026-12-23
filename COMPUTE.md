# What did an evaluation cost?

**The [ledger](results/compute_ledger.csv) accounts for 2,684,827 saved model readings.** Across 17,029 score files, the project recorded 722,214,377 input tokens and 382,908 generated tokens. There were 0 skipped readings. These totals include scheduled repeats and multiple readings of the same material. They exclude verification runs outside the retained caches.

An evaluation here is a saved model reading. A person, an instruction change, a proposal, an evaluation and a review slot all have different denominators. The project used the owner's RTX 3090 Ti and the owner's configured DGX Spark. There were no paid model calls or rented accelerators for scoring. We did not measure electricity, elapsed human work, hardware depreciation or total research cost.

## Which number answers the resource question?

| Question | Example from the released measurements |
|---|---|
| How many different actions were compared? | [The main transfer](results/transfer_primary.csv) held 29 Mono and 135 Excel actions fixed across both monitors and both orders. That is 164 actions even after 656 separate readings. |
| How many comparisons were specified? | [One-message selection](results/positions_work.csv) used 187 actions and all 1,247 eligible positions. Across the reference and comparison views this yielded 24,378 presentations per reader. |
| How many new inputs needed a model? | After exact reuse within the position comparison, 19,601 requests remained per reader. For Qwen 1.5B they used 4,481,047 recorded input tokens. An earlier matching request deliberately read again to measure numerical variation counts as another evaluation. |
| What was reused? | [In the separate chat comparison](results/coupling_work.csv) 20,892 of 210,816 presentations per reader reused earlier readings. The cache therefore holds 189,924 new evaluations per reader. No additional user reply was created. |
| What does one generated verdict cost? | [The completed-answer check](results/completed_returns.csv) reports the initial prompt, the generated tokens including termination, and the prefix lengths processed during decoding. The ledger counts each prompt once, even where the implementation passed the prefix to the model several times. |
| What would verification cost? | [The FP32 replay](REPRODUCE.md#completed-fp32-replay-on-22-december-2026-utc) made another 656 calls. The verification result is reported separately and does not double the primary observations or the saved research ledger. |

## How the ledger works

[The local inventory](workload.py) enumerates a closed list of score files. It counts predictions inside each saved batch, every separately scored order, control and intended repeat. A saved value reused by a later analysis incurs no new evaluation. Matching text evaluated in a new batch counts again. The file count includes the per-proposal array archives used for the monitor state audit. An archive can hold readings for multiple forms.

* `rows` counts intended readings present in those files. `evaluations` counts the ones actually run. A retained overflow or over-budget marker increments `skipped` instead. Each row satisfies `rows = evaluations + skipped`.
* `tokens` sums recorded prompt lengths for evaluated inputs. `generated` counts output tokens where the engine actually generated a sequence. Next-token probabilities do not count as generated text. Service and workstation tokenizers differ.
* `format` is the scoring format. Some weights originally distributed at reduced precision were cast to FP32 for the reference run. Converting them cannot recover information discarded before distribution.
* The counts omit preflight parsing, tokenization-only checks, padding, caching inside the inference engine, downloads, unsaved attempts, discarded development variants, non-neural baselines and AI coding assistance. They do not measure training compute. They cannot establish the minimum amount of computation needed to reach the same result.

## Why some rows combine work

The first review of the inventory covered 119 model and stage combinations with completed outputs. It was possible to disclose additional information about small screens by specifying the number of requested third opinions too narrowly. The public inventory therefore groups some stages. Group membership is fixed in [the pooling function](workload.py). Pooling preserves the format totals for every resource field. It never adds a judgment. No per-prompt length, request identifier, review file or score enters this release.

| Group | What it includes | What stays separate |
|---|---|---|
| `early_reading` | Initial and transfer screens, provisional referees, early readers, attribution and neighboring evidence checks | Arithmetic format |
| `other_coding` | Other-source order checks, operation-only readings, recovered-record and export screens | Arithmetic format |
| `direct_chat` | The initial direction and limit readers | Model |

The other rows identify the study stage and model. The ledger requires at least 100 evaluated requests in each released row. This is a threshold for computational accounting, with no implication that 100 people or distinct actions contributed. A single message can generate many readings.

## Independent arithmetic checks

[The public checker](compute_check.py) uses a separate list of expected model and file combinations. It reconstructs fixed grid sizes and reconciles selected calls, input tokens and generation totals against the public cost tables. For example, nine rows for one reader in [the structural chat study](results/structure_quality.csv) each report the same total input count. That total is counted once. Summing the nine occurrences would count the same work repeatedly.

The partial check before completing the remaining studies reconciled 87 numerical quantities on 49 of 90 combined rows. The other rows received structural and inventory checks. The final check compared 155 quantities on 79 of the 120 rows, in addition to the inventory and design checks. Attribution is limited to the saved records. An interrupted request may have run again before its result was saved. Neither test proves every physical token was billed or computed correctly by the hardware. Both use measurements collected by the same project.
