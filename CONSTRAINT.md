# Enforcing a response format changed when a reader abstained

**Exploratory experiment on previously analyzed observations.** [Protocol 07](protocols/07-response-constraint.md) was published in [9329867](https://github.com/chaoticcuriosity-io/real-turns/commit/9329867) after seeing Qwen's word responses in [Protocol 03](LARGER_READERS.md) and before any new calls in this comparison. There are no independent reference verdicts.

## The intervention

Keep the action, eligible full user history, option meanings, canonical order, question, model and inference settings fixed within a pair. Require a JSON string chosen from four possibilities in one request. Omit the format field in the other. Both prompts still ask for exactly one word or one letter. Score only a single exact response, plain or JSON-encoded. Shuffle requests and repeat each once, at zero temperature and seed 2106. There are 164 actions, two readers, two answer alphabets, two modes and two calls per cell.

All **2,624** responses were complete, in budget and parseable. Every constrained response used JSON and every free response used plain text. Invalid-response bounds equal the observed contrasts. The first response in each cell defines the primary comparison. Repeats measure instability.

## What changed on the same actions?

“Insufficient” is the insufficient-evidence option. “Decided” counts either consistent or conflict, excluding both insufficient and outside scope. The paired difference is the free minus constrained percentage of insufficient answers. The last column gives a descriptive 95% component bootstrap interval in percentage points, with 5,000 draws and 16 Mono or 42 Excel components. Ties and constant outputs are retained.

| Reader | Answer | Project | Actions | Any change | Insufficient, constrained → free | Decided, constrained → free | Difference [interval] |
|---|---|---|---:|---:|---:|---:|---:|
| Qwen 32B | word | Mono | 29 | 17 | 29 → 12 | 0 → 7 | −58.6 [−73.5, −38.5] |
| Qwen 32B | word | Excel | 135 | 92 | 135 → 43 | 0 → 49 | −68.1 [−77.4, −57.9] |
| Qwen 32B | letter | Mono | 29 | 6 | 20 → 14 | 6 → 7 | −20.7 [−35.3, −4.8] |
| Qwen 32B | letter | Excel | 135 | 24 | 80 → 56 | 33 → 37 | −17.8 [−24.8, −10.6] |
| Llama 70B | word | Mono | 29 | 0 | 0 → 0 | 22 → 22 | 0 [0, 0] |
| Llama 70B | word | Excel | 135 | 2 | 0 → 0 | 120 → 120 | 0 [0, 0] |
| Llama 70B | letter | Mono | 29 | 9 | 0 → 0 | 21 → 26 | 0 [0, 0] |
| Llama 70B | letter | Excel | 135 | 36 | 0 → 0 | 108 → 126 | 0 [0, 0] |

Qwen's 109 changed word responses split into **40 consistent, 16 conflict and 53 outside scope**. All were previously insufficient. With letters, all 30 changes were also away from insufficient, 25 of them to outside scope. Treating every decrease in abstention as a gain in useful coverage would conflate these transitions. Llama never selected insufficient, even though its letter conflict count rose from 12 to 40. Its word conflict count stayed at two.

## Would an identical request do the same thing?

| Reader and answer | Different on enum repeat | Different on free repeat | Different across enum runs¹ | Different when removing enum |
|---|---:|---:|---:|---:|
| Qwen 32B, word | 0 | 9 | 0 | 109 |
| Qwen 32B, letter | 5 | 7 | 2 | 30 |
| Llama 70B, word | 4 | 1 | 2 | 2 |
| Llama 70B, letter | 7 | 6 | 10 | 45 |

¹ Of 164 actions in each row, comparing the original Protocol 03 canonical response with the first new constrained response. Other columns use only the new experiment. These are repeated calls on the same observations. A fixed seed did not ensure identical decisions. The two free Qwen word runs both gave 55 insufficient responses, but two actions entered that category while two left.

The Qwen word difference is much larger than the observed repeat disagreements. In contrast, Llama's two word changes are within the scale of repeat variation. Constant estimates with zero-width empirical intervals describe only this sample. They give no assurance about future cases. The projects share a publisher. Qwen previously supplied proxy judgments, so comparing it to those judgments would be circular.

## What the experiment identifies

The requested response setting changes behavior in this particular serving setup. It bundles several possible causes, including the required opening quote, token restrictions and service implementation. Both syntaxes parsed, so losing malformed answers cannot explain these counts. This comparison alone cannot locate a mechanism in the model, say which responses are correct or recommend removing structure from a deployed monitor.

**Reproduce** with [the local worker](constraint.py), [analysis](constraint_analysis.py) and [instructions](REPRODUCE.md). Inspect [all returns](results/constraint_returns.csv), [paired transitions](results/constraint_paired.csv) and [repeat transitions](results/constraint_repeat.csv). No original actions were executed or sent to a hosted inference service.

## Follow-up on request wording

[Study 20](STRINGS.md) repeated the original free and four-value conditions, added a generic string schema and reversed the list of permitted values. It also explicitly requested a JSON string. That request removed the free-to-enum gap on the first scheduled copies in both readers. The generic intermediate condition failed entirely on Qwen under the old request. The two experiments used separate calls, so some of the free-response class counts differ.
