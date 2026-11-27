# MedChat --- Local LLM Performance Baseline

**Recorded:** 2026-11-27\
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

## 8. Future benchmark plan

For future optimization work, record: - LiteRT-LM version and model
identifier. - Backend and CPU thread count. - Speculative decoding
mode. - Prefill token count and decode token count. - Number of runs and
whether warmup was used. - Prefill speed, decode speed, initialization
time, and time to first token. - Actual MedChat response duration. -
Approximate generated output length, if available. - Whether the test
used a generic benchmark prompt or a representative MedChat intent task.

For meaningful comparisons: 1. Keep benchmark configuration constant
except for the variable being tested. 2. Prefer multiple runs and
compare averages. 3. Separate raw model benchmark results from
end-to-end Django request timings. 4. Test representative MedChat tasks,
not only generic text generation. 5. Do not assume faster prefill means
a faster user-visible response; decode speed and output length matter
too.

## 9. Useful commands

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
