<!-- markdownlint-disable -->

### Motivation

When a decode worker cannot load transferred KV, the scheduler ends the request without attaching its cause or retryability. EC failures and uncovered metadata-only inputs have the same problem, so gRPC returns `INTERNAL` and gateways cannot identify which dependency needs rebuilding. Fixes #67430.

### Modifications

Preserve all observed cache-failure reasons in `RequestError` across Python and Rust. Keep missing encoder input distinct from an encoder-cache size mismatch. An error is retryable only when all its failures are retryable.

Both gRPC Generate methods return one `google.rpc.ErrorInfo` with domain `vllm.ai`, reason `CACHE_LOAD_FAILED`, and a JSON array in `metadata["reasons"]`. Connector interfaces and local recovery policies are unchanged.

### Result

- EC, KV and missing-input failures return `UNAVAILABLE`; size mismatches remain non-retryable, including alongside EC failure.
- Retryable KV and EC load failures previously returned HTTP 500. Both the Python and Rust HTTP servers now return 503 (Service Unavailable) for these failures.
- Unary and streaming clients receive both reasons when EC and KV fail together. Engine-pause and validation errors do not acquire cache details.
- 413 Python tests and 1,052 Rust tests passed. Tests caught all 12 behavioral mutations.

---

### Details

#67604 adds retryability for connector failures. This change also carries multiple reasons through gRPC, covers uncovered metadata-only inputs, and tests the Python–Rust and gRPC boundaries.

Finer connector causes, such as timeout versus failed read, were considered but deferred to avoid expanding connector reporting interfaces. They can be added separately if needed. The four reason names and retry semantics are documented in `docs/features/disagg_prefill.md`.

<details>
<summary>Tests before and after the change</summary>

The new tests were run against the original production files from `c13fd3a3d4016292d189b35f1640b03a78ff7161`, then against the restored changes. Run from the repository root.

```bash
.venv/bin/python -m pytest tests/v1/core/test_scheduler.py -q --tb=short -k 'cache_load_failures or metadata_only'
```

Before, the six changed cases failed because the terminal response omitted its structured error:

```text
assert output.error is not None
E   AssertionError: assert None is not None
6 failed, 1 passed, 333 deselected in 3.78s
```

After:

```text
7 passed, 333 deselected in 3.45s
```

</details>

<details>
<summary>Test commands and results</summary>

Tested commit `affdc62fa2d8e2ee85e0677dd4aadbc948f2a048`. Commit `e6ee182e78e43b13f1a7d6aa9818b0038d1e0a55` has the identical source tree; only a duplicate sign-off was removed from the commit message. Run from the repository root.

```bash
.venv/bin/python -m pytest tests/test_outputs.py tests/v1/core/test_scheduler.py tests/v1/core/test_async_scheduler.py tests/v1/kv_connector/unit/test_kv_load_failure_recovery.py -q --deselect=tests/v1/core/test_scheduler.py::test_diffusion_read_deferral_keeps_a_longer_pp_wait
```

```text
413 passed, 1 deselected in 143.33s (0:02:23)
```

The deselected diffusion test requires three GPUs; this machine has two. It failed with the same `ParallelConfig` validation error on the base revision. No test was changed to bypass that failure.

The focused new and modified cases also passed:

```bash
.venv/bin/python -m pytest tests/test_outputs.py tests/v1/core/test_scheduler.py tests/v1/kv_connector/unit/test_kv_load_failure_recovery.py -q -k 'cache_error or cache_load_failures or metadata_only or encoder_cache_rejects_mismatched or failed_receive_completion'
```

```text
16 passed, 348 deselected in 5.99s
```

For Rust checks, enter `rust/` once.

```bash
cd rust
```

```bash
cargo test --locked -j 8 -p vllm-server -p vllm-engine-core-client --lib
cargo clippy --locked -j 8 -p vllm-server -p vllm-engine-core-client --all-targets -- -D warnings
```

```text
test result: ok. 188 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.61s
test result: ok. 864 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 18.75s
```

Clippy and pre-commit passed. Existing Python and Rust CI suites select these tests. A local `RemoteOpenAIServer` run with Qwen2.5-1.5B-Instruct on an RTX 3090 and an injected KV-load failure also verified the complete Python-engine-to-gRPC path:

```text
gRPC status: UNAVAILABLE
Message: Cache dependency failed: KV_LOAD_FAILED
grpc-status-details-bin: present
ErrorInfo: vllm.ai CACHE_LOAD_FAILED
Reasons: ['KV_LOAD_FAILED']
```

</details>

<details>
<summary>Mutation testing — 12 caught</summary>

Verified independently on `affdc62fa2d8e2ee85e0677dd4aadbc948f2a048`. After restoring the source, all 16 focused Python tests and 127 gRPC tests passed.

- Drop the KV failure report. The KV-only request no longer terminates correctly, and the overlapping error loses KV.
- Drop the EC failure report. EC-only termination fails and combined errors lose the EC reason.
- Replace earlier reasons with EC. The overlap loses KV, and EC incorrectly makes a simultaneous size mismatch retryable.
- Classify missing encoder input as a size mismatch. The metadata-only request fails the expected-reason assertion.
- Treat encoder-cache size mismatch as retryable. The scheduler and output tests reject the resulting retryable error.
- Treat an empty reason set as retryable. The output test receives RetryableRequestError for an unclassified failure.
- Omit the structured error from the terminal engine response. Scheduler tests receive error=None.
- Omit gRPC error details. The client receives no structured details; the decoded status code is 0 instead of 14.
- Serialize only the first reason. The gRPC client loses KV from a combined EC/KV failure.
- Return UNAVAILABLE for non-retryable errors. The gRPC size-mismatch case receives UNAVAILABLE instead of INTERNAL.
- Attach cache ErrorInfo to errors without cache reasons. The engine-pause control receives an incorrect cache-recovery signal.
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
