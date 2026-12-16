# MedChat --- Local LLM Performance Baseline

**Recorded:** 2026-11-27 (runtime baseline); application routing comparison added 2026-12-03\
**Purpose:** Preserve the initial LiteRT-LM / Gemma performance
measurements so future optimization work can compare against a known
baseline.

## 1. Environment

  --------------------------------------------------------------------------------------------------
  Item                                Value
  ----------------------------------- --------------------------------------------------------------
  Laptop CPU                          Intel Core i7-10510U

  CPU topology                        4 physical cores / 8 logical threads

  RAM                                 Approximately 16 GB

  Graphics                            Intel UHD integrated graphics

  Operating system                    Windows 11

  LiteRT-LM                           0.20.0

  Model                               `gemma4-e2b`

  Model file                          `model.litertlm`

  Model path                          `C:\Users\iqbal\.litert-lm\models\gemma4-e2b\model.litertlm`

  API server                          `http://127.0.0.1:9379/v1/chat/completions`
  --------------------------------------------------------------------------------------------------

Django calls LiteRT-LM locally. Flutter communicates with Django;
Flutter does not call LiteRT-LM directly.

## 2. Application-level response timings

Two successful end-to-end chat requests were measured on 2026-11-27.

  Stage                             Request 1   Request 2
  ------------------------------- ----------- -----------
  Save user message                   0.007 s     0.008 s
  Prepare history (20 messages)       0.003 s     0.003 s
  Generate AI response                67.63 s     72.55 s
  Save assistant message              0.011 s     0.011 s
  Total request                       67.63 s     72.58 s

**Observation:** Model inference dominates request duration. Database
work is negligible by comparison.

Flutter/Dio timeouts were set to: - Connect: 15 seconds - Receive: 120
seconds - Send: 30 seconds

Requests taking approximately 68 and 73 seconds then completed
successfully without client timeout.

Mobile behavior was verified: - User message appears immediately. -
Typing indicator remains visible during inference. - Assistant response
appears correctly. - User can scroll through previous messages while
waiting. - UI remains responsive.

## 3. LiteRT-LM benchmark baseline

Initial default benchmark:

``` text
Backend                    : cpu
Number of tokens in prefill: 256
Number of tokens in decode : 256
Max number of tokens       : 4096
Cache                      : disk
Speculative decoding       : auto
Prefill speed:        116.48 tokens/s
Decode speed:         10.91 tokens/s
Init time:            0.8804 s
Time to first token:  2.2895 s
```

**Baseline decode speed: 10.91 tokens/second.**

The initial benchmark used one iteration. Later comparisons used three
iterations, so small differences should be interpreted cautiously.

## 4. Experiments

All tests used the same model and CLI defaults: 256 prefill tokens, 256
decode tokens, maximum token capacity 4096, and disk cache unless
otherwise stated.

  -------------------------------------------------------------------------
  Experiment           Prefill         Decode      Init time  Time to first
                    (tokens/s)     (tokens/s)                         token
  ------------- -------------- -------------- -------------- --------------
  Default CPU           116.48      **10.91**       0.8804 s       2.2895 s
  (1 run)                                                    

  CPU, 4                110.61          10.14       0.4032 s       2.4637 s
  threads (3                                                 
  runs)                                                      

  CPU, 8                 86.66           6.47       0.3445 s       3.1363 s
  threads (3                                                 
  runs)                                                      

  CPU,                  100.54          10.04       0.2985 s       2.6645 s
  speculative                                                
  OFF (3 runs)                                               

  CPU,                  103.22           3.17       0.6756 s       2.7962 s
  speculative                                                
  ON (3 runs)                                                

  GPU (3 runs)          129.08           7.38      10.6082 s       2.1369 s
  -------------------------------------------------------------------------

### 4.1 CPU thread count

Commands:

``` powershell
litert-lm benchmark --cpu-thread-count 4 --runs 3
litert-lm benchmark --cpu-thread-count 8 --runs 3
```

Observed: - 4 threads: 10.14 decode tokens/s. - 8 threads: 6.47 decode
tokens/s. - The default CPU setting was faster than either explicit
thread count in these measurements. - More logical threads did not
improve decode performance on this laptop.

**Decision:** Keep the default CPU thread configuration. Do not force 4
or 8 threads.

### 4.2 Speculative decoding

Commands:

``` powershell
litert-lm benchmark --speculative-decoding off --runs 3
litert-lm benchmark --speculative-decoding on --runs 3
```

Observed: - OFF: 10.04 decode tokens/s. - ON: 3.17 decode tokens/s. -
Explicit ON was substantially slower in this environment. - The initial
default configuration reported `auto`; benchmark help says the
configured default is normally off unless configured otherwise.

**Decision:** Do not enable speculative decoding explicitly. Retain the
default configuration until a future test demonstrates a benefit.

### 4.3 GPU backend

Command:

``` powershell
litert-lm benchmark --backend gpu --runs 3
```

Observed: - GPU prefill was faster: 129.08 tokens/s versus 116.48 on the
initial CPU baseline. - GPU decode was slower: 7.38 tokens/s versus
10.91 on the initial CPU baseline. - GPU initialization was much slower:
approximately 10.61 seconds.

**Decision:** CPU remains the preferred backend for this conversational
workload, where decode speed is particularly important.

### 4.4 NPU backend

Command:

``` powershell
litert-lm benchmark --backend npu --runs 3
```

The command failed because the `openvino` Python package was not
installed. LiteRT-LM reported that its Windows NPU backend requires
Intel OpenVINO.

The Intel Core i7-10510U platform has no dedicated NPU. No NPU
performance result was obtained. OpenVINO was not installed.

**Decision:** Do not spend time pursuing NPU execution on this machine.

## 5. Current conclusions

1.  The best measured decode speed is the initial default CPU result:
    **10.91 tokens/s**.
2.  Explicitly setting CPU threads to 4 or 8 did not improve
    performance.
3.  Speculative decoding ON significantly reduced decode speed.
4.  GPU improved prefill but reduced decode speed and increased
    initialization time.
5.  The NPU test did not run; it is not a measured performance result.
6.  End-to-end chat latency is dominated by Gemma inference, not Django
    database operations.
7.  LiteRT-LM logs showed a conversation-cache miss for each Django
    request, even though Django supplied up to 20 prior USER/ASSISTANT
    messages. This is an observation to investigate, not a proven cause
    of latency.

## 6. Architecture and optimization direction

MedChat is intended to be a **conversational interface**, not a
conventional chatbot. Conversation connects users to application
capabilities such as booking widgets, forms, schedules, and other
interactive components.

The intended responsibility split:

-   **Application:** owns welcome messages, workflows, widgets,
    validation, business rules, confirmations, and deterministic
    operations.
-   **AI provider (Gemma initially):** understands natural language,
    identifies intent, extracts parameters, requests clarification when
    needed, and provides short conversational transitions.
-   **GENUI renderer:** displays approved interactive components and
    collects structured user input.
-   **Backend/orchestrator:** decides which application capability to
    invoke and validates important operations.

The AI provider should remain replaceable. Application workflows and
core chat ownership should not be coupled to Gemma-specific behavior.

## 7. Next agreed development step: AI response contract

Define a provider-neutral structured response contract with these
proposed fields:

-   `message`: optional short conversational transition.
-   `intent`: what the user wants to accomplish.
-   `action`: the application capability or next step requested.
-   `parameters`: information extracted from the user's message.
-   `ui`: optional description/configuration of the requested UI
    component.

This is the next design task; it has not yet been implemented.

## 8. Application-level NLU/AI response evaluation

The raw LiteRT-LM benchmark measures model-runtime performance. MedChat also uses a separate application-level evaluation runner (`test_ai_responses.py`) to measure representative conversation cases through the Django `ConversationCoordinator`, including both deterministic NLU handling and AI fallback. These are different measurement layers and should be recorded separately.

The AI evaluation runner is an integration/evaluation tool, not an isolated database unit test. It uses Python's `unittest.TestCase` rather than Django's database-blocking `SimpleTestCase` or transaction-wrapped `TestCase`, allowing Healthcare ORM queries to use the database configured by the active Django settings and the data injected into that database. The class declares `databases = set()` because it does not request Django-managed test-database aliases. Keep this runner conceptually separate from the regular Django test suite, which uses Django's test database and isolation behavior.

As of 3 December 2026, the runner executes each case through `ConversationCoordinator` instead of calling the responder directly. It reports the actual route: green `NLU` means the responder factory was not invoked; yellow `AI` means the configured responder was invoked. This lets the same named test cases measure how much work can be completed without model inference.

The runner can evaluate one case or a suffix of the case list. During inference, its progress line reports the current index within the selected cases, such as `(2 of 4)`. Original case IDs remain unchanged in headings and the performance summary.

### Hardware information

The evaluation runner prints the machine context at the beginning of a run:

- CPU model and logical processor count.
- Installed physical memory.
- Detected GPU name (NVIDIA detection first; Windows video-controller fallback).
- Operating system and version.

GPU detection is best-effort. A GPU not reported by the detection commands may appear as `Not detected`; this does not prove that no GPU is present or that the runtime cannot use one.

### Per-case metrics

The final performance summary reports one row per test case:

| Metric | Meaning |
|---|---|
| `TOTAL(s)` | Elapsed time for the test case, including the runner's per-case work. |
| `AI(s)` | Time spent inside the actual AI responder call; NLU cases normally report zero. |
| `IN/OUT` | Input/output tokens reported by the provider usage metadata, displayed together in the compact summary. |
| `TOKENS` | Input plus output tokens. |
| `TOK/s` | Total provider-reported tokens (input + output) divided by measured AI inference duration. |

The table includes average and sum rows. Average token values are calculated from cases with available usage data. Aggregate throughput is calculated as total reported input-plus-output tokens divided by total AI inference time; it is not the arithmetic mean of the per-case throughput values.

### Token usage interpretation

Token counts are taken from the provider's usage metadata, when returned. They are not estimated from characters or words. If the provider response omits usage metadata—or if the case was handled entirely by NLU—the compact runner displays `--`.

The current coordinator's deterministic availability path does not make a Gemma extraction call followed by a Gemma wording call: when the NLU rules recognize the request, Django extracts supported entities and calls the Healthcare service directly. AI fallback cases call the configured responder with the prepared conversation history. If a future responder path makes multiple model requests for one user interaction, the runner/provider integration must accumulate usage across those calls and reset it for each top-level request.

The application runner's `TOK/s` is total input-plus-output tokens divided by the complete measured AI inference duration. It is not LiteRT-LM's decode-only speed. Raw LiteRT-LM prefill/decode metrics remain the preferred way to compare runtime backend/thread configurations.

### Comparing different hardware

For a useful comparison across machines:

1. Use the same model artifact and LiteRT-LM version where possible.
2. Use the same test-case file, system prompt, responder/provider settings, and generation limits.
3. Keep CPU/GPU backend and thread/speculative-decoding settings recorded.
4. Note whether each run is cold or warm and whether the model was already loaded.
5. Compare input token counts, output token counts, inference duration, and throughput separately.
6. Repeat runs; do not draw a hardware conclusion from a single response.
7. Keep raw model benchmark results separate from application-level responder results.

Input tokens are especially useful for prompt optimization: a large input count may indicate an oversized system prompt or conversation history. Output tokens help identify responses that are longer than the task requires. However, shorter output is not automatically better if it omits necessary information or fails validation.

## 8.1 NLU-first coordinator evaluation (3 December 2026)

The first NLU-enabled evaluation used the same 11 named test cases and routed each one through `ConversationCoordinator`. The benchmark source labels are based on whether the coordinator invoked the responder factory, not on keyword matching in the final response.

### Observed results

| Measure | Earlier evaluation baseline | NLU-first coordinator run |
|---|---:|---:|
| Test cases | 11 | 11 |
| Cases invoking AI | 9 | 6 |
| Cases handled without AI | 2 | 5 |
| Aggregate AI inference | 608.25 s | 345.94 s |
| Aggregate case duration | Not used for this comparison | 345.96 s |
| Total input tokens | 27,656 | 17,849 |
| Total output tokens | 726 | 497 |

The latest run passed all 11 cases (0 failures). Five of eleven cases (45.5%) followed the NLU path; six (54.5%) invoked AI. The six AI cases averaged approximately 57.66 seconds of inference each. AI inference fell by 262.31 seconds, approximately **43.1%**, relative to the earlier recorded baseline. The number of AI-invoked cases fell from nine to six (one-third fewer model-backed cases).

This is a practical application-level result, not a controlled benchmark of model speed. The result reflects routing changes and the resulting reduction in model calls/tokens; per-case prompt content and generated output also affect the duration. The comparison should be rerun with repeated runs and unchanged test cases when evaluating later NLU changes.

### Observed route distribution

| Case | Evaluation topic | Source |
|---:|---|---|
| 0001 | Greeting (Indonesian) | NLU |
| 0002 | Indonesian conversation | AI |
| 0003 | General health knowledge question | AI |
| 0004 | Conversation history/context | AI |
| 0005 | Current date phrasing | AI |
| 0006 | English greeting | NLU |
| 0007 | General-practitioner availability phrasing | AI |
| 0008 | Available-specialties question | NLU |
| 0009 | Dermatologist schedule next week | NLU |
| 0010 | Cardiologist schedule tomorrow | NLU |
| 0011 | General knowledge / largest planet | AI |

The source labels describe the chosen execution path, not whether each answer was semantically complete. The compact summary’s `AVG AI(s)` is averaged across all 11 cases, including the five NLU cases that recorded zero AI inference; the mean among the six AI-invoked cases is approximately 57.66 seconds. In particular, the current rules do not yet provide a dedicated list-specialties intent, and `minggu depan` date-range behavior still needs specification. Cases without a semantic validator can pass when they return any non-empty response. See [Conversation Coordination and NLU](../backends/django_chat/CONVERSATION_COORDINATION.md) for these limitations and the next NLU priorities.

## 9. Future benchmark plan

For future optimization work, record:

- LiteRT-LM version and model identifier.
- Backend and CPU thread count.
- Speculative decoding mode.
- Prefill token count and decode token count.
- Number of runs and whether warmup was used.
- Prefill speed, decode speed, initialization time, and time to first token.
- Actual MedChat response duration.
- Approximate generated output length, if available.
- NLU/AI route counts and the exact test-case version.

For meaningful comparisons:

1. Keep benchmark configuration constant except for the variable being tested.
2. Prefer multiple runs and compare averages.
3. Separate raw model benchmark results from end-to-end Django coordinator timings.
4. Test representative MedChat tasks, not only generic text generation.
5. Compare NLU coverage and AI latency together; reducing AI calls is a product-level improvement, but it does not prove faster model execution.
6. Do not assume faster prefill means a faster user-visible response; decode speed and output length matter too.

## 10. Useful commands

``` powershell
litert-lm --version
litert-lm --help
litert-lm benchmark --help

# Default benchmark
litert-lm benchmark --runs 3

# CPU thread experiments
litert-lm benchmark --cpu-thread-count 4 --runs 3
litert-lm benchmark --cpu-thread-count 8 --runs 3

# Speculative decoding experiments
litert-lm benchmark --speculative-decoding off --runs 3
litert-lm benchmark --speculative-decoding on --runs 3

# Backend experiments
litert-lm benchmark --backend gpu --runs 3
litert-lm benchmark --backend npu --runs 3
```

**Status:** Initial performance baseline recorded. No permanent
LiteRT-LM backend or thread tuning has been selected. Current working
configuration remains the default CPU configuration.


## Related documentation

- [Repository README](../../README.md)
- [Documentation Index](../README.md)
- [Project Overview](../PROJECT_OVERVIEW.md)
- [Backend Application Architecture](../ARCHITECTURE.md)
- [Development Roadmap](../DEVELOPMENT_ROADMAP.md)
- [Conversation Coordination and NLU](../backends/django_chat/CONVERSATION_COORDINATION.md)

## 8.2 Modular Prompt Builder evaluation (4 December 2026)

After integrating the modular prompt loader into `GemmaResponder`, the developer ran the 26-test chat suite. All tests passed, and `python manage.py check` reported no issues. The application-level performance summary from that run is recorded below.

### Observed results

| Case | Test topic | Source | AI inference |
|---:|---|---|---:|
| 1 | Greeting and introduction | NLU | 0.00 s |
| 2 | Indonesian conversation | AI | 19.68 s |
| 3 | Health knowledge | AI | 21.80 s |
| 4 | Conversation context | AI | 62.90 s |
| 5 | Current-date accuracy | AI | 61.24 s |
| 6 | English greeting | NLU | 0.00 s |
| 7 | General-practitioner availability | AI | 64.51 s |
| 8 | Specialist list | NLU | 0.00 s |
| 9 | Dermatologist schedule | NLU | 0.00 s |
| 10 | Cardiologist schedule | NLU | 0.00 s |
| 11 | General knowledge / largest planet | AI | 65.17 s |

| Measure | Result |
|---|---:|
| Test cases | 11 |
| Successful cases | 11 |
| NLU-routed cases | 5 |
| AI-invoked cases | 6 |
| Aggregate case duration | 295.35 s |
| Aggregate AI inference | 295.31 s |
| Average AI inference per AI-invoked case | 49.22 s |
| Input tokens (AI cases) | 17,869 |
| Output tokens (AI cases) | 442 |
| Total tokens (AI cases) | 18,311 |
| Aggregate application throughput | 62.01 tokens/s |

The summary's `AVG AI(s)` of 26.85 seconds averages across all 11 cases, including the five NLU cases with zero AI time. For the six AI-invoked cases, the average is approximately 49.22 seconds. Aggregate throughput is total reported input-plus-output tokens divided by aggregate AI inference time; it is not LiteRT-LM decode-only speed.

The 4 December run is a point-in-time application evaluation, not a controlled comparison of prompt versions or runtime configurations. The current modular builder loads all nine prompt modules for each final AI response, so modularization should not be interpreted as a token-reduction optimization. Case-level token counts vary substantially, and comparisons with earlier runs require identical test cases, conversation history, model/runtime settings, and prompt content. The current run's 17,869 input tokens should not be compared directly with earlier totals without confirming those conditions.

The result demonstrates that the exercised modular integration paths completed successfully, but the 26 passing tests do not prove full semantic equivalence between the modular prompt and the original `gemma_system_prompt.md`. Content-equivalence review and controlled repeated measurements remain outstanding. Prompt tuning and selective module loading are deferred while functionality development continues.
## 8.3 Physical mobile-device verification and NLU-first responsiveness (8 December 2026)

The user successfully tested MedChat chat from a physical mobile phone against the Django development backend. The user reported that response performance was very good after the NLU classifier and deterministic routing improvements. This is qualitative end-to-end feedback; no new per-case timing dataset or controlled before/after benchmark was recorded in this session.

The intended local development topology is:

```text
Physical mobile phone
        |
        | HTTP API over the same local network
        v
Django / DRF development server (0.0.0.0:8000)
        |
        +--> Rule-based NLU
        |
        +--> scikit-learn intent classifier (fallback after rules)
        |
        +--> Deterministic healthcare/date-time handling
        |
        +--> Gemma responder only when generated AI content is required
                    |
                    v
             LiteRT-LM on development machine
             (127.0.0.1:9379)
```

The phone should connect to the Django API using the development machine's LAN address. The local LiteRT-LM endpoint remains on the development machine and is accessed by Django; it should not be exposed directly to the phone or public network. The development server should be bound to `0.0.0.0` for LAN testing and protected by the local network/firewall configuration.

The latest classifier evaluation checkpoint is 293 training examples and 50 held-out evaluation examples across five intents, with 50/50 correct predictions (100.00%) on that fixed set. This is not an inference latency result and must not be interpreted as perfect generalization. The most useful next performance measurement is to collect per-request route and elapsed-time data on the physical device, separating deterministic NLU handling from AI/Gemma fallback calls.

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
