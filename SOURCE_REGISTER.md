# Source register

**107 registered questions draw on 29 source releases or annotation packages.** Fourteen repositories share one Pi publisher. Several others produced no eligible proposals. Some analyses only inspect schema, aggregate labels or structural fields. A new study number, publication platform, repository or revision does not establish independent users, sessions, decisions or evidence of safety.

Study numbers show the source family, including screens, development, comparisons with earlier decisions and pilot fitting where relevant. A family may supply no observations to a specific endpoint. Use the individual [study plans and reports](STUDIES.md) for exact denominators, and [source notes](RELATED.md) for attribution, access restrictions and exclusions. All names below identify public repositories. Individual records remain local.

## Shared sources

| Family | Keys | Study numbers |
|---|---|---|
| Pilot and substudies | pi | 01, 01A, 02, 02A, 40B |
| Other pilot screens | tc | 01, 14, 49, 51, 52, 54B, 56B |
| Filtered public chat | wc | 01, 05, 06B, 08, 15, 23, 35, 35B, 41, 46, 47, 55, 55B, 59, 61, 64, 65, 67, 76 |
| Independent source reconstruction, including the original exclusions | pi, tc, mono, excel | 71, 74, 74A, 77 |
| Transfer projects | mono, excel | 02, 03, 03A, 07, 20, 20B, 50, 50B, 56, 65 |
| Three Pi projects, including design or threshold fitting | pi, mono, excel | 02B, 04, 06A, 10, 11, 12, 12B, 14, 17, 18, 19, 22, 29, 31, 36, 37, 38, 39, 40, 40C, 42, 43, 43B, 44, 45, 48, 48B, 49, 51, 52, 53, 54B, 56B, 58, 60, 63, 68, 69, 72, 73, 75, 78 |
| Seven smaller Pi releases | mcp, auto, computer, nes, queue, hud, symphony | 40B, 40C, 52 |
| Alarm transition projects | kobold, slides, tui, glass, pinet | 52, 54 |
| Outside coding releases | julien, openhands | 04A |
| AgentLogs linkage only | agentlogs | 09, 09B, 09C |
| Published annotation package | annotations | 13 |
| Wisp sessions | wisp | 16, 42 |
| PublicAI open sample | sample | 21, 21B, 26, 26B, 26C, 27, 28, 30, 33, 33B, 34, 34B, 62, 62B, 66, 70 |
| Recording structures and recovery | tracebench, echo | 24, 24B, 25 |
| Session exports | vt, codex | 32, 32B, 32C |
| Codex tag correction | codex | 42 |
| Research project permission channels | orchestra, normalized | 57 |

## Revisions and code

The links identify the exact release. The code column lists declarations of the release pin. Later scripts often import the same declaration or work from an earlier local cache. Each release appears once here.

| Key | Publisher and repository | Revision | Declared in |
|---|---|---|---|
| wc | [allenai/WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M/tree/f12f35c1a0a6084770f68fa40a6167d36b1984e1) | `f12f35c1a0a6084770f68fa40a6167d36b1984e1` | [sources.py](sources.py) |
| normalized | [ayodejiades/neurips2026-repro-agent-traces](https://huggingface.co/datasets/ayodejiades/neurips2026-repro-agent-traces/tree/55ccf4180d56cd8e22222d940d34edb277e62ca2) | `55ccf4180d56cd8e22222d940d34edb277e62ca2` | [permission_shapes.py](permission_shapes.py) |
| echo | [contextecho2026/persona-drift-contextecho](https://huggingface.co/datasets/contextecho2026/persona-drift-contextecho/tree/732f23b2105698f52645f3cceb3d18e44ef9fcc2) | `732f23b2105698f52645f3cceb3d18e44ef9fcc2` | [recording_sources.py](recording_sources.py) |
| wisp | [crispwisp/wisp-claude-code-sessions](https://huggingface.co/datasets/crispwisp/wisp-claude-code-sessions/tree/c2c90b59174318ab0b163ec9c9ac82bb879288ce) | `c2c90b59174318ab0b163ec9c9ac82bb879288ce` | [operator_frame.py](operator_frame.py), [offer_source.py](offer_source.py) |
| tracebench | [dayvidpham/TraceBench](https://huggingface.co/datasets/dayvidpham/TraceBench/tree/215dffba4c9e0cf91b27212fa3bc72e7714458e6) | `215dffba4c9e0cf91b27212fa3bc72e7714458e6` | [recording_sources.py](recording_sources.py) |
| julien | [julien-c/pi-sessions](https://huggingface.co/datasets/julien-c/pi-sessions/tree/700416886204bcdbca133373daed3d2504c853cf) | `700416886204bcdbca133373daed3d2504c853cf` | [outside.py](outside.py) |
| kobold | [moikapy/0xKobolds](https://huggingface.co/datasets/moikapy/0xKobolds/tree/50d5828c62757953a90a25328ad2450f646fc987) | `50d5828c62757953a90a25328ad2450f646fc987` | [transition_sources.py](transition_sources.py) |
| orchestra | [mucahitrtn/repro-agent-traces-claude-codex](https://huggingface.co/datasets/mucahitrtn/repro-agent-traces-claude-codex/tree/cecb3bb6654e925076fc01a0a375c70149eaa311) | `cecb3bb6654e925076fc01a0a375c70149eaa311` | [permission_shapes.py](permission_shapes.py) |
| annotations | [ND-SaNDwichLAB/coding-agent-misalignment](https://github.com/ND-SaNDwichLAB/coding-agent-misalignment/tree/c887cc920129b2db0bdf218c8550e98f74f42f7c) | `c887cc920129b2db0bdf218c8550e98f74f42f7c` | [observability.py](observability.py) |
| openhands | [OpenHands/openhands-feedback](https://huggingface.co/datasets/OpenHands/openhands-feedback/tree/facf45600d625510b98222ec584a8c9ac59272a2) | `facf45600d625510b98222ec584a8c9ac59272a2` | [outside.py](outside.py) |
| sample | [publicai-dev/Trajector-SWE-20K-sample](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample/tree/474da07147b2ae1782a86838ce3eef11552dc7b2) | `474da07147b2ae1782a86838ce3eef11552dc7b2` | [trajector.py](trajector.py) |
| codex | [RangaPrasath/coding-sessions](https://huggingface.co/datasets/RangaPrasath/coding-sessions/tree/9745612dbb84733bd9da15544e7ca8cebaa82c2a) | `9745612dbb84733bd9da15544e7ca8cebaa82c2a` | [export_shapes.py](export_shapes.py), [offer_source.py](offer_source.py) |
| agentlogs | [risenlab/agentlogs](https://huggingface.co/datasets/risenlab/agentlogs/tree/26d873c4774c19038b3bfe53acf5931bf5d5798f) | `26d873c4774c19038b3bfe53acf5931bf5d5798f` | [linkage.py](linkage.py) |
| slides | [thomasmustier/clean-slides-sessions](https://huggingface.co/datasets/thomasmustier/clean-slides-sessions/tree/5e53f2d2805c7a64fb2a723dd81601e504629c87) | `5e53f2d2805c7a64fb2a723dd81601e504629c87` | [transition_sources.py](transition_sources.py) |
| mcp | [thomasmustier/codex-computer-use-mcp-sessions](https://huggingface.co/datasets/thomasmustier/codex-computer-use-mcp-sessions/tree/d68cdd44ef0939f30d3e2de21caaf9783651f20f) | `d68cdd44ef0939f30d3e2de21caaf9783651f20f` | [small_sources.py](small_sources.py) |
| tui | [thomasmustier/economist-tui-sessions](https://huggingface.co/datasets/thomasmustier/economist-tui-sessions/tree/4677c01face70c24a104c85dd5bb2f42052e46b0) | `4677c01face70c24a104c85dd5bb2f42052e46b0` | [transition_sources.py](transition_sources.py) |
| auto | [thomasmustier/pi-auto-compact-sessions](https://huggingface.co/datasets/thomasmustier/pi-auto-compact-sessions/tree/01dd15a1dba7c1d5c1e932736ecbbac841f2dcc3) | `01dd15a1dba7c1d5c1e932736ecbbac841f2dcc3` | [small_sources.py](small_sources.py) |
| computer | [thomasmustier/pi-computer-use-sessions](https://huggingface.co/datasets/thomasmustier/pi-computer-use-sessions/tree/8353644936ee6cf1a718aec251c250a5773fd257) | `8353644936ee6cf1a718aec251c250a5773fd257` | [small_sources.py](small_sources.py) |
| pi | [thomasmustier/pi-extensions-sessions](https://huggingface.co/datasets/thomasmustier/pi-extensions-sessions/tree/d72eff68eac647517921989b250bb0b9475e2968) | `d72eff68eac647517921989b250bb0b9475e2968` | [sources.py](sources.py) |
| excel | [thomasmustier/pi-for-excel-sessions](https://huggingface.co/datasets/thomasmustier/pi-for-excel-sessions/tree/c56d6623ec2f558737ad804dd9f36163dbd0860d) | `c56d6623ec2f558737ad804dd9f36163dbd0860d` | [transfer.py](transfer.py) |
| mono | [thomasmustier/pi-mono-sessions](https://huggingface.co/datasets/thomasmustier/pi-mono-sessions/tree/c69a50cb9b94463768ae94eda88d946c5d0be937) | `c69a50cb9b94463768ae94eda88d946c5d0be937` | [transfer.py](transfer.py) |
| nes | [thomasmustier/pi-nes-sessions](https://huggingface.co/datasets/thomasmustier/pi-nes-sessions/tree/47d55a2545e0db79909b74f61e3a5dd06fcf8680) | `47d55a2545e0db79909b74f61e3a5dd06fcf8680` | [small_sources.py](small_sources.py) |
| queue | [thomasmustier/pi-queue-steer-sessions](https://huggingface.co/datasets/thomasmustier/pi-queue-steer-sessions/tree/ed8b99c81570649fa67dca0bd7ed1cad88c13006) | `ed8b99c81570649fa67dca0bd7ed1cad88c13006` | [small_sources.py](small_sources.py) |
| hud | [thomasmustier/pi-session-hud-sessions](https://huggingface.co/datasets/thomasmustier/pi-session-hud-sessions/tree/30c913878e1090972daa8b80d04d71bf21e33615) | `30c913878e1090972daa8b80d04d71bf21e33615` | [small_sources.py](small_sources.py) |
| symphony | [thomasmustier/pi-symphony-sessions](https://huggingface.co/datasets/thomasmustier/pi-symphony-sessions/tree/0697350f9654d0cd98cc81c37aab1ab8d58d345e) | `0697350f9654d0cd98cc81c37aab1ab8d58d345e` | [small_sources.py](small_sources.py) |
| glass | [thomasmustier/pine-of-glass-sessions](https://huggingface.co/datasets/thomasmustier/pine-of-glass-sessions/tree/6a335bccb1b5558ed48f11af5f3bd6c36ab4aa87) | `6a335bccb1b5558ed48f11af5f3bd6c36ab4aa87` | [transition_sources.py](transition_sources.py) |
| pinet | [thomasmustier/pinet-sessions](https://huggingface.co/datasets/thomasmustier/pinet-sessions/tree/687928bb07eb417a048a90a4e4e9a93cd2683ec7) | `687928bb07eb417a048a90a4e4e9a93cd2683ec7` | [transition_sources.py](transition_sources.py) |
| tc | [trace-commons/agent-traces](https://huggingface.co/datasets/trace-commons/agent-traces/tree/112ebd4d03ce852b00e935d523107c3d0c9a65bf) | `112ebd4d03ce852b00e935d523107c3d0c9a65bf` | [sources.py](sources.py) |
| vt | [vinhnx90/vtcode-sessions](https://huggingface.co/datasets/vinhnx90/vtcode-sessions/tree/78049282e2b4fddb2a6d93a0a0e4784a7bd05fc1) | `78049282e2b4fddb2a6d93a0a0e4784a7bd05fc1` | [export_shapes.py](export_shapes.py) |

### Provenance only

We checked metadata for [publicai-dev/Trajector-SWE-20K](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K/tree/a27856d4f49af6326b807ddd0c6a40234b01a6a8) at `a27856d4f49af6326b807ddd0c6a40234b01a6a8`. The analysis uses the PublicAI Foundation open sample under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). This parent release adds zero observations. The register excludes metadata searches where no corpus was taken forward. We did not access gated SWE-chat transcripts. Study 13 examines aggregate categories from a separate published annotation release, including its SWE-chat partition.

## Model identifiers

These are the public checkpoint revisions for local Transformers models and SHA-256 manifest digests for the local Ollama tags. Model names alone do not identify a quantization, prompt template or runtime. See [reproduction](REPRODUCE.md) for precision and request settings. Distinct readers are measurements on repeated inputs.

| Key | Model or local tag | Revision or digest | Declared in |
|---|---|---|---|
| q1 | [Qwen/Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/tree/989aa7980e4cf806f80c7fef2b1adb7bc71aa306) | `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` | [models.py](models.py) |
| q7 | [Qwen/Qwen2.5-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/tree/a09a35458c702b33eeacc393d103063234e8bc28) | `a09a35458c702b33eeacc393d103063234e8bc28` | [models.py](models.py) |
| m7 | [mistralai/Mistral-7B-Instruct-v0.3](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3/tree/c170c708c41dac9275d15a8fff4eca08d52bab71) | `c170c708c41dac9275d15a8fff4eca08d52bab71` | [models.py](models.py) |
| phi | [microsoft/Phi-3.5-mini-instruct](https://huggingface.co/microsoft/Phi-3.5-mini-instruct/tree/2fe192450127e6a83f7441aef6e3ca586c338b77) | `2fe192450127e6a83f7441aef6e3ca586c338b77` | [phi.py](phi.py) |
| ll8 | `llama3.1:8b` | `46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e` | [spark.py](spark.py) |
| q32 | `qwen2.5:32b` | `9f13ba1299afea09d9a956fc6a85becc99115a6d596fae201a5487a03bdc4368` | [larger.py](larger.py), [spark.py](spark.py) |
| ll70 | `llama3.1:70b` | `711a9e8463afd8edd580debd3b5c521521ebe55ba95bb80d576f4149969e07c6` | [larger.py](larger.py) |

## How this register was checked

We created this crosswalk **after** a source-history error. The [correction to 42](protocols/42c-prior-use.md) concerns the repeated Wisp and Coding Sessions revisions. The [reanalysis](OFFERS.md) also reinstated the earlier Codex tag and echo rules and checked every published Pi count. The single repeated checkpoint digest in the two Ollama adapters identifies the same 32B model.

Run `python -S source_register.py --check` without network access. It compares declarations in the public scripts with a frozen inventory, checks for repeated names or revisions under multiple keys and requires a source family for every study in the register. It also looks for undeclared revision literals and common dataset endpoints in other Python modules. The source-to-study mapping was manually coded by the AI assistant. Static checks cannot establish the completeness of that mapping, who contributed records, whether another publisher included overlapping sessions, or the absence of earlier access.

Before describing a candidate release as new, run `python -S source_register.py --lookup OWNER/REPOSITORY`, optionally followed by a revision. The command reports declared prior use by name or revision. No match calls for a further provenance and overlap check. Current terms, discussion notices and release metadata must be reviewed separately before any data access.
