<!-- markdownlint-disable -->

## Overview

Add an optional `stream_interval` field to `GenerateRequest` so Rust frontend gRPC clients can request larger token batches from `vllm.Inference.GenerateStream`. This addresses the stream interval item in #67552. A gRPC client can set `stream_interval: Some(4)` on a Rust `GenerateRequest` passed to `generate_stream`.

## Claims

- With an effective interval of 4, `GenerateStream` groups ten single-token outputs into batches of `[1, 4, 4, 1]`.
- Omitting `stream_interval` uses the server's configured interval. Supplying a positive value uses the larger of the request and server intervals.
- Both `Generate` and `GenerateStream` reject an explicit `stream_interval` of zero with gRPC status `INVALID_ARGUMENT`.
- Rust gRPC uses the same token batching as the Rust HTTP Chat, Completions, and Generate routes (#60589).
- As in the Python frontend, a request can raise the server's stream interval while the server sets the minimum (#49754).

## Validation

Four focused Rust tests passed at PR commit `42f4d6bc18`. They cover token batching, the final partial batch, zero rejection, and the server minimum when the request interval is omitted or set.

I applied 16 behavioral mutations one at a time. The tests caught all 16.

<details>
<summary>Behavioral mutations caught</summary>

- Discard every validated gRPC interval before submitting the request.
- Replace every positive gRPC interval with four.
- Treat an omitted gRPC interval as an explicitly supplied zero and reject the request.
- Silently treat an explicitly supplied zero as an omitted interval.
- Reject one even though it is the smallest valid gRPC interval.
- Truncate the requested interval to 16 bits before validation.
- Return an internal server error for a zero interval.
- Skip stream interval validation on unary `Generate` requests so an explicit zero succeeds.
- Allow a request to lower the configured server interval.
- Use one for omitted intervals even when the server is configured with a larger interval.
- Select the smaller of the request and server intervals when the request asks for larger batches.
- Buffer the first engine output until the token threshold is reached.
- Wait for more than the requested number of tokens before sending a batch.
- Count engine outputs instead of generated tokens when deciding whether to flush a batch.
- Leave a partially buffered final batch undelivered when generation finishes below the threshold.
- Keep the previous batch's token count after flushing so later batches are sent too early.

</details>

I also checked protobuf compatibility between the PR commit (`42f4d6bc18`) and its parent (`6d779a4ff1`). The parent schema ignored the new field. The PR schema recognized omission by an older client and decoded explicit values of 0, 4, and 65,536 from field 20 using varint encoding.

<details>
<summary>Test commands and exact results</summary>

Run from `rust/`.

```bash
cargo test --locked -p vllm-server --lib stream_interval
cargo test --locked -p vllm-llm --test generate stream_interval
```

```text
test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 800 filtered out; finished in 0.10s
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 17 filtered out; finished in 0.07s
```

From the repository root, the existing Python output-processor test also verified the server minimum.

```bash
.venv/bin/python -m pytest -q --tb=line tests/v1/engine/test_output_processor.py::test_request_stream_interval_raises_but_not_below_engine_default
```

```text
1 passed in 5.37s
```

</details>

## Details

Long-running requests can use larger chunks and still report progress. The original use case included generations where waiting for a single response could take over 15 minutes. [Discussion in #49754](https://github.com/vllm-project/vllm/pull/49754#issuecomment-5073458775)

The protobuf field is optional so the gRPC handler can distinguish omission from an explicit zero. It forwards positive values to `SamplingParams.stream_interval` and reuses the Rust frontend's existing batching logic. Larger intervals reduce the number of output messages and can increase the wait between them. An older server accepts the new request and ignores the field. Rust clients that regenerate bindings and use exhaustive request literals must supply the new field or use `..Default::default()`.

#56776 proposes a JSON field for all sampling parameters, while this PR exposes only `stream_interval` as a typed protobuf field.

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
