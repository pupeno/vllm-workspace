<!-- markdownlint-disable -->

### Motivation

The Rust gRPC worker rejects `num_sequences > 1`, so gateways have to send the same prompt once per completion. Fixes #65841.

### Modifications

Set `sampling.num_sequences` to request multiple outputs from one prompt. Both RPCs reuse the Rust frontend’s parallel sampling and enforce the same sequence limit as HTTP. Until #67065 is fixed, both still reject `num_sequences > 1` with `kv_transfer_params`.

- `Generate` returns all `sequences` in index order. Existing clients still get the first result in `outputs`.
- `GenerateStream` sends prompt information once and returns each indexed chunk in both `outputs` and `sequences`. Each sequence finishes independently.
- With `--enable-prefill-progress`, `PrefillProgress.index` matches `SequenceOutput.index` so clients can track each sequence independently.

The streaming work overlaps with #66078. This PR supports both RPCs with the same `sequences` field.

### Result

- I tested `num_sequences=2` with Qwen2.5-1.5B-Instruct on my RTX 3090. Both RPCs returned `INVALID_ARGUMENT` at `80f6b93738` and sequence indices 0 and 1 at `55c1ebb71e`.
- Both RPCs cancel unfinished sequences on error or disconnect, even when an earlier sequence is still pending.
- All 1,031 Rust server and remote client library tests passed both in parallel and serially. All three remote generation integration tests passed. The parallel sampling tests caught 14 mutations.

---

### Details

<details>
<summary>Reproduce with the worker gRPC API</summary>

From the repository root with the vLLM environment active, start the Rust frontend at commit `55c1ebb71e`.

```bash
CUDA_VISIBLE_DEVICES=0 cargo run --locked --manifest-path rust/Cargo.toml -p vllm-cmd --bin vllm-rs -- serve Qwen/Qwen2.5-1.5B-Instruct --host 127.0.0.1 --port 8001 --grpc-port 50052 --max-model-len 1024 -- --gpu-memory-utilization 0.25 --enforce-eager
```

In a second terminal, run both requests from the repository root with `grpcurl` and `jq`. The order of streamed chunks can vary.

```bash
for rpc in Generate GenerateStream; do
  grpcurl -plaintext -import-path rust/proto -proto inference.proto \
    -d '{"tokenIds":{"ids":[21,43]},"temperature":1,"sampling":{"numSequences":2},"stopping":{"maxNewTokens":1}}' \
    127.0.0.1:50052 "vllm.Inference/$rpc" |
    jq -cs --arg rpc "$rpc" '{rpc: $rpc, indices: [.[].sequences[]? | .index // 0]}'
done
```

```text
{"rpc":"Generate","indices":[0,1]}
{"rpc":"GenerateStream","indices":[0,1]}
```

</details>

<details>
<summary>Cache accounting</summary>

`Generate` builds `PromptInfo` once using sequence 0’s prompt token IDs and logprobs. Like Python, it takes both cache counts from the sequence with the fewest cached tokens. Ties use the lowest sequence index to keep the response deterministic. Python uses the first sequence observed. `GenerateStream` reports the first available counts so it can send the prompt immediately.

</details>

<details>
<summary>Test commands and results</summary>

I ran the following commands from the repository root at `55c1ebb71e412459358afbe17355ae6e8f57e95d`. The six parallel sampling tests and the single-sequence unary test passed.

```bash
cargo test --locked --manifest-path rust/Cargo.toml -p vllm-server --lib -- grpc::tests::parallel_sampling:: grpc::tests::unary_generate_returns_collected_text
```

```text
test result: ok. 7 passed; 0 failed; 0 ignored; 0 measured; 1005 filtered out; finished in 0.29s
```

I ran both library suites serially and with the default parallelism. Both runs passed. The results below are from the parallel run.

```bash
cargo test --locked --manifest-path rust/Cargo.toml -p vllm-server -p vllm-remote-llm --lib -- --test-threads=1
cargo test --locked --manifest-path rust/Cargo.toml -p vllm-server -p vllm-remote-llm --lib
```

```text
test result: ok. 19 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.04s
test result: ok. 1012 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 31.84s
```

I also ran the remote generation integration tests.

```bash
cargo test --locked --manifest-path rust/Cargo.toml -p vllm-cmd --test remote_generation
```

```text
test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.15s
```

</details>

<details>
<summary>Mutation testing — 14 caught</summary>

I applied each change separately and ran the affected parallel sampling test.

- Reject requests for more than one sequence.
- Share a sampling mask across streamed sequences.
- Ignore the configured sequence limit in `GenerateStream` and use the default.
- Return `INTERNAL` for a limit violation.
- Skip sorting unary results before reading sequence 0’s prompt.
- Omit `outputs` from unary responses.
- Report cached and newly cached token counts from different sequences.
- Label every streamed output chunk with index zero.
- Send the prompt again when another sequence starts.
- Drop requested prompt token IDs from `Generate`.
- Label every prefill progress update with index zero.
- Always take both unary cache counts from sequence 0.
- Drop requested prompt logprobs from `Generate`.
- Allow multiple sequences with `kv_transfer_params`.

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
