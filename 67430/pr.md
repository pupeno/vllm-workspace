<!-- markdownlint-disable -->

### Motivation

A gateway needs to know whether to repeat prefill, rerun encoding or report a permanent failure. When the scheduler ends a request with a generic error, the gRPC status `INTERNAL` gives the gateway no way to distinguish a failed key/value (KV) cache transfer from an encoder cache (EC) size mismatch detected by the scheduler or an engine bug. Fixes #67430.

### Modifications

- The scheduler sets `error.retryable = true` when the only failures are KV loads under `kv_load_failure_policy="fail"`, EC loads or unavailable encoder inputs. If neither cache covers a metadata-only item and there is no original input to encode, the reason is `ENCODER_INPUT_UNAVAILABLE`. Grammar compilation errors take precedence. Connector interfaces and recovery policies stay unchanged.
- Rust returns structured reasons from `vllm.Inference.Generate` and `GenerateStream`, including through `--remote-generation-url`. The streaming handler holds the prompt until it sees the first decoded update. A zero-token error on that update sends no response message. Successful streams still send the prompt first.
- Python keeps cache failures on the normal generation output path. That preserves sibling samples in `RequestOutput`, remote prefill cache accounting, tracing and LoRA cleanup. HTTP handlers can still fail the whole request if a sample fails.
- The Python server and Rust library count generation and pooling cache failures as finished errors when processing engine outputs. They exclude requests rejected for pause, shutdown or validation. A cache failure before the first token contributes no first-token latency sample.

### Result

Gateways can identify cache failures by checking for a `google.rpc.ErrorInfo` detail with domain `vllm.ai` and reason `CACHE_LOAD_FAILED`. Its `metadata["reasons"]` value is a JSON array encoded as a string, for example `["EC_LOAD_FAILED","KV_LOAD_FAILED"]`. A cache failure returns `UNAVAILABLE` only if every reason is retryable. If the scheduler reports `ENCODER_CACHE_SIZE_MISMATCH`, the entire failure is non-retryable.

The table covers generation requests sent directly to a worker. The HTTP columns apply before the response starts. HTTP status alone cannot tell a gateway whether to rebuild cache data.

| Failure | gRPC status | Python HTTP | Rust HTTP | Retryable? | Possible recovery |
| --- | --- | ---: | ---: | --- | --- |
| `KV_LOAD_FAILED` | `UNAVAILABLE` | 500 | 500 | Yes | Rerun prefill |
| `EC_LOAD_FAILED` | `UNAVAILABLE` | 500 | 500 | Yes | Rerun encode |
| `ENCODER_INPUT_UNAVAILABLE` | `UNAVAILABLE` | 500 | 500 | Yes | Restore the missing input or cache data |
| `ENCODER_CACHE_SIZE_MISMATCH` | `INTERNAL` | 500 | 500 | No | Check the cache identifier and embedding count |
| Request rejected during pause | `UNAVAILABLE` | 503 | 503 | Yes | Retry after the engine resumes |
| Request rejected during shutdown | `UNAVAILABLE` | 503 | 503 | Yes | Retry on another instance |
| Grammar compilation failed | `INVALID_ARGUMENT` | 400 | 400 | No | Correct the request |

A mismatch detected inside a connector can have a different result. If a producer advertises the wrong number of embedding rows and no local input is available, `ECCPUConnector` reports only the unavailable request ID. The scheduler returns `EC_LOAD_FAILED`. Retrying may require a fresh encoding and new transfer information.

Both HTTP frontends preserve the existing generation error behavior. Once `/v1/completions`, `/v1/chat/completions` or `/inference/v1/generate` has sent HTTP 200, a server-sent event reports the cache failure with `error.code` set to 500.

I tested with Qwen3-0.6B on an RTX 3090 and a simulated KV load failure. Both gRPC methods returned `UNAVAILABLE` with `KV_LOAD_FAILED`. The streaming client received zero messages before the error. On all three HTTP endpoints, both frontends returned 500 for ordinary requests and an error event with code 500 after HTTP 200 for streaming requests.

---

### Details

<details>
<summary>Compatibility, pooling and metrics</summary>

Requests rejected during pause or shutdown also return `UNAVAILABLE` without cache details. The `abort` and `wait` user pause modes reject new requests. The `keep` mode queues them. Check for `CACHE_LOAD_FAILED` before rebuilding cache data. A gRPC client may receive initial metadata before a failure, so withholding the prompt message cannot guarantee an automatic retry.

Python’s asynchronous `/v1/embeddings` endpoint returns HTTP 503 for a retryable cache failure and can serve the next request. Rust’s `Llm::encode` library method returns the engine error with its details. The Rust HTTP server does not support the pooling runner.

Python metrics and traces share queue, prefill, decode and inference durations for all completions. Missing or reversed timestamps give a zero duration. When a cache failure carries scheduler events but no tokens, Python processes the events without adding a first-token or inter-token latency sample.

The Rust relay preserves structured cache failure details for supported requests. It still rejects multimodal inputs. The EC relay tests inject worker errors. Upgrade the Rust frontend before its workers. An older frontend can discard cache details and translate the worker's `UNAVAILABLE` into HTTP 503.

</details>

<details>
<summary>Regression tests and live server results</summary>

I ran the regression and live server tests with Python 3.12.16 on the working tree before committing [these changes](https://github.com/vllm-project/vllm/commit/062e46eb0746db68fc54676c11eab12f5f06b39c). I used that commit as the baseline for the mutation tests.

Activate the environment once from the repository root.

```bash
source .venv/bin/activate
```

Check parallel samples, streaming input, cache accounting, timing and engine rejections.

```bash
HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q --tb=short tests/v1/engine/test_output_processor.py -k 'cache_failure or execution_failure or request_rejected or streaming_input_abort_error'
```

The parallel sampling test returns both `stop` and `error` in either completion order. The rejection tests cover shutdown for generation and pooling.

```text
18 passed, 58 deselected in 1.77s
```

Build the Rust server. The following tests require Qwen3-0.6B in the local cache.

```bash
cargo build --manifest-path rust/Cargo.toml --locked --bin vllm-rs
```

Run the Python embedding and generation tests, then the Rust generation test. Each test starts a server and simulates a failed KV load.

```bash
CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1 VLLM_USE_RUST_FRONTEND=0 .venv/bin/python -m pytest -q --tb=short tests/entrypoints/e2e/serve/instrumentator/test_metrics.py::test_pooling_cache_load_failure tests/entrypoints/e2e/serve/instrumentator/test_metrics.py::test_cache_load_failure_metrics
CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1 VLLM_USE_RUST_FRONTEND=1 VLLM_RUST_FRONTEND_PATH="$PWD/rust/target/debug/vllm-rs" .venv/bin/python -m pytest -q --tb=short tests/entrypoints/e2e/serve/instrumentator/test_metrics.py::test_cache_load_failure_metrics
```

For generation, both servers returned 500 for the cache failure and 503 for a pause rejection. For embeddings, the Python server returned 503 with `KV_LOAD_FAILED`, then served a valid embedding. All three tests observed one finished error, one end-to-end latency sample and no first-token latency sample for the failure.

```text
2 passed in 35.59s
1 passed in 18.02s
```

To reproduce the embedding failure on [upstream main](https://github.com/vllm-project/vllm/tree/82ff36623d62340cf534b4618781bd98492c0536), apply only the change to `tests/entrypoints/e2e/serve/instrumentator/test_metrics.py` and run the embedding test. Without the structured error the output processor treats a missing pooling tensor as a generation result.

```bash
CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1 VLLM_USE_RUST_FRONTEND=0 .venv/bin/python -m pytest -q --tb=short tests/entrypoints/e2e/serve/instrumentator/test_metrics.py::test_pooling_cache_load_failure
```

```text
E     Actual message: 'Error code: 500'
    assert req_state.detokenizer is not None
AssertionError
1 failed in 16.87s
```

</details>

<details>
<summary>Mutation testing — 33 caught</summary>

I tested one change at a time against [this revision](https://github.com/vllm-project/vllm/commit/062e46eb0746db68fc54676c11eab12f5f06b39c). For each change, the relevant tests passed on clean source, failed for the reason listed below and passed again after restoration. Each change counts once, even when multiple tests caught it.

**Scheduler and retry decisions**

- Drop the KV failure. A KV-only request stays running and a combined failure loses its KV reason.
- Drop the EC failure. An EC-only request stays running and a combined failure loses its EC reason.
- Replace earlier reasons with the EC failure. A simultaneous size mismatch disappears and the request becomes retryable.
- Report missing encoder input as a size mismatch. The metadata-only request returns the wrong reason.
- Allow retries on size mismatches. The output test receives `RetryableRequestError` even when a size mismatch accompanies an EC load failure.
- Allow retries with no reasons. An unclassified failure becomes a `RetryableRequestError`.
- Omit the terminal request error. The scheduler returns a failed output with `error=None`.
- Let a cache failure override a grammar error. The request reports `cache_load_failed` instead of `validation_error`.

**Generation, pooling and HTTP**

- Raise an exception for generation cache failures. The caller loses the successful sibling sample in either completion order and the live Python server returns HTTP 503 instead of 500.
- Skip prefill accounting for failed samples. The failed sample reports zero cached prompt tokens instead of two.
- Send a pooling cache failure through the generation path. The Python embeddings endpoint hits a detokenizer assertion and returns HTTP 500 instead of 503.
- Map all retryable engine errors to HTTP 503 in Rust. A local cache failure on `/v1/messages` returns 503 instead of 500.
- Ignore structured cache errors from remote workers. The relay drops the gRPC details and remote chat returns HTTP 503 instead of 500.
- Treat a remote worker’s permanent cache failure as retryable. The relay changes `INTERNAL` to `UNAVAILABLE`.

**Metrics and tracing**

- Skip completion accounting for failed generation samples. The LoRA request has no completion record and only one of two parallel samples is counted.
- Always report first-token latency. A zero-token trace contains `gen_ai.latency.time_to_first_token`.
- Exclude pooling cache failures from Python metrics. The embeddings test records zero finished errors and zero latency samples instead of one each.
- Count shutdown rejections in Python. Generation and pooling each record a rejected request as a finished error.
- Ignore scheduler events when no tokens arrive. The recorded queue time falls from seven seconds to zero.
- Subtract incomplete timestamps. A missing scheduling event produces a queue time of -100 seconds.
- Skip completion metrics on Rust pooling errors. The finished error count and latency sample count both stay at zero.
- Treat cache failures as rejections in Rust. A failed KV load contributes no finished error.
- Count shutdown rejections in Rust. The error counter increases by one during shutdown.

**gRPC details and streaming**

- Omit gRPC error details. The direct client receives no structured cache reasons.
- Serialize only the first reason. The client loses `KV_LOAD_FAILED` from a combined EC and KV failure.
- Return `UNAVAILABLE` for permanent errors. A size mismatch with an EC failure loses its `INTERNAL` status.
- Attach cache details to every engine error. A paused engine sends a false cache recovery signal.
- Check only the reason list. A validation error with reasons acquires cache details.
- Check only the error code. An empty reason list produces a spurious `ErrorInfo`.
- Always send the pending prompt. A zero-token failure emits a prompt before the error.
- Suppress the prompt on every zero-token finish. A successful stop loses its prompt metadata.
- Suppress the prompt on every initial error. A first update carrying a token and an error yields `INTERNAL` before the prompt.
- Discard reasons while decoding engine errors. The gRPC client loses the structured details supplied by the engine.

</details>

<details>
<summary>Broader coverage and limits</summary>

Check which pause and shutdown cases reject requests and verify that the asynchronous output processor excludes these rejections from completion metrics.

```bash
HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q --tb=short tests/v1/engine/test_engine_core.py::test_pause_or_shutdown_rejects_new_requests tests/v1/engine/test_output_processor.py::test_request_rejected_by_engine
```

```text
17 passed in 3.31s
```

Run the scheduler, KV recovery and output checks, including a MessagePack round trip that verifies Python request errors remain hashable.

```bash
HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q --tb=short tests/test_outputs.py tests/v1/kv_connector/unit/test_kv_load_failure_recovery.py tests/v1/core/test_scheduler.py::test_cache_load_failures_report_all_reasons tests/v1/core/test_scheduler.py::test_grammar_compile_error_takes_precedence_over_cache_failure tests/v1/core/test_scheduler.py::test_ec_connector_cache_miss_fails_metadata_only_item tests/v1/core/test_scheduler.py::test_ec_connector_cache_miss_computes_locally tests/v1/core/test_scheduler.py::test_encoder_cache_rejects_mismatched_embed_count tests/v1/core/test_scheduler.py::test_encoder_cache_rejects_mismatched_embed_count_within_request
```

```text
65 passed, 4 warnings in 30.92s
```

Run the Rust library suites and the pooling integration tests from the repository root.

```bash
cargo test --manifest-path rust/Cargo.toml --locked -j 4 -p vllm-engine-core-client -p vllm-remote-llm -p vllm-server -p vllm-llm -p vllm-text --lib --no-fail-fast
cargo test --manifest-path rust/Cargo.toml --locked -j 3 -p vllm-llm --test encode
```

1,388 Rust library tests and seven pooling integration tests passed. The pooling tests verify that a cache failure records one finished error and one end-to-end latency sample, while a validation rejection records neither. One existing network-dependent tokenizer test was ignored. Ruff, Rust formatting and Clippy passed.

The tests exercise shutdown rejection and frontend accounting separately. I did not race a live request against server shutdown. NIXL was unavailable, so I covered EC failures with scheduler and scripted engine tests.

</details>

---

<details>
<summary> Pull Request Checklist </summary>

- [x] I used vLLM's `/pr-checklist` skill. (Mandatory for agents, optional for humans).
- [x] AI assistance was used during the creation of this PR.

- [x] **Design Fit:** Minimizes impact on core components, reuses existing functionality, and justifies added complexity.
- [x] **Testing and Validation:** Validates the change and ensures any added tests are meaningful and reliable, with CI coverage or documented CI resource constraints and validation performed outside CI.
- [x] **Code Quality and Style:** Keeps code and comments clear and concise, and updates relevant documentation and examples.
- [x] **Pull Request Contents:** Includes a brief summary and relevant links, supports claims with evidence, explains root causes and implementation trade-offs, and follows the contributing guide.
</details>

**BEFORE SUBMITTING, PLEASE READ <https://docs.vllm.ai/en/latest/contributing>** (anything written below this line will be removed by GitHub Actions)
