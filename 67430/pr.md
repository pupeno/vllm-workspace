<!-- markdownlint-disable -->

### Motivation

When a decode worker cannot load transferred KV, the scheduler ends the request without attaching its cause or retryability. EC failures and uncovered metadata-only inputs have the same problem, so gRPC returns `INTERNAL` and gateways cannot identify which dependency needs rebuilding. Fixes #67430.

### Modifications

Preserve all observed cache-failure reasons in `RequestError` across Python and Rust. Keep missing encoder input distinct from an encoder-cache size mismatch. An error is retryable only when all its failures are retryable. Existing validation errors take precedence.

Both gRPC Generate methods return one `google.rpc.ErrorInfo` with domain `vllm.ai`, reason `CACHE_LOAD_FAILED`, and a JSON array in `metadata["reasons"]`. Connector interfaces and local recovery policies are unchanged.

When the first engine update is a zero-token error, `GenerateStream` skips the prompt frame so gateways can retry `UNAVAILABLE` before committing headers. This complements #73131, which handles errors after token generation.

The Python output processor records completion metrics and traces for execution failures, updates the running LoRA request count and reports first-token latency only if a token arrived.

### Result

- EC, KV and missing-input failures return `UNAVAILABLE`. Size mismatches remain non-retryable, including alongside EC failure.
- Before the HTTP response starts, the Python and Rust servers now return HTTP 503 instead of 500 for retryable KV and EC load failures. Once a stream has started on `/v1/completions` or `/v1/chat/completions`, the HTTP status remains 200 and the server reports the failure in a server-sent event (SSE) with `error.code` set to `503`.
- Unary and streaming clients receive both reasons when EC and KV fail together. Engine-pause and validation errors do not acquire cache details.
- Successful zero-token streams still send prompt metadata first, as do streams where the first token arrives with an error.
- 460 targeted Python tests, the server metrics test and 1,108 Rust tests passed. Tests caught all 20 behavioral mutations. See below for the GPU and tokenizer limitations.

---

### Details

#67604 adds retryability for connector failures. This change also carries multiple reasons through gRPC, covers uncovered metadata-only inputs, and tests the Python–Rust and gRPC boundaries.

Finer connector causes, such as timeout versus failed read, were considered but deferred to avoid expanding connector reporting interfaces. They can be added separately if needed. The four reason names and retry semantics are documented in `docs/features/disagg_prefill.md`.

The test and mutation results cover the production code in `f8a51a398373eb7a1942c95381c991f8155d773c`. The tested tree (`590b4613933cb8ccb80d756ca2158bbf5ae4fbf3` with `rust/src/server/src/grpc/tests.rs` at blob `3c8c0e8205e4c1a4f1d51a8ba7232113430a9306`) differs only in the use of an inline array for the same three gRPC test cases. The server test used Python 3.12.16 and an RTX 3090.

<details>
<summary>Tests before and after the change</summary>

Activate the virtual environment once from the repository root.

```bash
source .venv/bin/activate
```

With `Qwen/Qwen3-0.6B` cached, run the test that starts a Python server, simulates a failed KV transfer and checks the HTTP responses and Prometheus metrics.

```bash
CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q --tb=short tests/entrypoints/e2e/serve/instrumentator/test_metrics.py::test_cache_load_failure_metrics
```

On the merge base `57b3937344f18c045d7d1fdefc9eeb91950fc631` with only the PR's `test_metrics.py` copied in, the client received a generic failure.

```text
E   AssertionError: Regex pattern did not match.
E     Expected regex: 'KV_LOAD_FAILED'
E     Actual message: 'Error code: 500 - Internal server error'
1 failed in 21.97s
```

On the PR, the client received HTTP 503 with `KV_LOAD_FAILED` and the metrics assertions passed.

```text
1 passed in 21.51s
```

</details>

<details>
<summary>Test commands and results</summary>

Run the scheduler, KV recovery, output and affected output processor tests from the repository root with the test models cached.

```bash
HF_HUB_OFFLINE=1 .venv/bin/python -m pytest tests/test_outputs.py tests/v1/core/test_scheduler.py tests/v1/core/test_async_scheduler.py tests/v1/kv_connector/unit/test_kv_load_failure_recovery.py tests/v1/engine/test_output_processor.py::test_execution_failure_finishes_running_lora_request tests/v1/engine/test_output_processor.py::test_cache_failure_trace_first_token_latency tests/v1/engine/test_output_processor.py::test_request_rejected_by_engine -q --tb=short --deselect=tests/v1/core/test_scheduler.py::test_diffusion_read_deferral_keeps_a_longer_pp_wait
```

```text
460 passed, 1 deselected in 99.41s (0:01:39)
```

The deselected diffusion test requires three GPUs. This machine has two. It failed with the same `ParallelConfig` validation error on the base revision.

The broader run included the entire output processor file. All changed cases ran, but 34 other cases failed during setup because Hugging Face returned HTTP 401 for the gated `meta-llama/Llama-3.2-1B` tokenizer.

```bash
.venv/bin/python -m pytest tests/test_outputs.py tests/v1/core/test_scheduler.py tests/v1/core/test_async_scheduler.py tests/v1/kv_connector/unit/test_kv_load_failure_recovery.py tests/v1/engine/test_output_processor.py -q --tb=short --deselect=tests/v1/core/test_scheduler.py::test_diffusion_read_deferral_keeps_a_longer_pp_wait
```

```text
486 passed, 1 deselected, 34 errors in 241.92s (0:04:01)
```

For Rust checks, enter `rust/` once.

```bash
cd rust
```

Run both library suites, formatting and Clippy.

```bash
cargo test --locked -j 8 -p vllm-server -p vllm-engine-core-client --lib
cargo fmt --all -- --check
cargo clippy --locked -j 8 -p vllm-server -p vllm-engine-core-client --all-targets -- -D warnings
```

```text
test result: ok. 193 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.58s
test result: ok. 915 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 24.35s
```

Clippy and pre-commit passed.

</details>

<details>
<summary>Mutation testing — 20 caught</summary>

Verified each mutation independently. The relevant suite (19 Python tests or six Rust tests) passed before each edit and after restoring the source.

- Drop the KV failure report. The KV-only request no longer terminates correctly, and the overlapping error loses KV.
- Drop the EC failure report. EC-only termination fails and combined errors lose the EC reason.
- Replace earlier reasons with EC. The overlap loses KV, and EC incorrectly makes a simultaneous size mismatch retryable.
- Classify missing encoder input as a size mismatch. The metadata-only request fails the expected-reason assertion.
- Treat encoder-cache size mismatch as retryable. The scheduler and output tests reject the resulting retryable error.
- Treat an empty reason set as retryable. The output test receives RetryableRequestError for an unclassified failure.
- Omit the structured error from the terminal engine response. Scheduler tests receive error=None.
- Overwrite a grammar validation error with a cache failure. The request reports `cache_load_failed` instead of `validation_error`.
- Skip completion accounting for cache failures. The running LoRA request produces no completion record and neither trace case produces a span.
- Always report first-token latency. A trace for a zero-token cache failure contains `gen_ai.latency.time_to_first_token`.
- Omit gRPC error details. The client receives no structured details. The decoded status code is 0 instead of 14.
- Serialize only the first reason. The gRPC client loses KV from a combined EC/KV failure.
- Return UNAVAILABLE for non-retryable errors. The gRPC size-mismatch case receives UNAVAILABLE instead of INTERNAL.
- Attach cache ErrorInfo to errors without cache reasons. The engine-pause control receives an incorrect cache-recovery signal.
- Check only for nonempty reasons. A validation error with reasons acquires cache details.
- Check only the cache error code. An empty reason list produces a spurious `ErrorInfo`.
- Always send the pending prompt. A zero-token error sends `prompt_info` before the status.
- Suppress the prompt on every zero-token finish. A successful stop loses its prompt metadata.
- Suppress the prompt on every initial error. An error carrying the first token returns `INTERNAL` before the prompt.
- Discard reasons while decoding engine errors. The gRPC client loses the details despite the engine supplying them.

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
