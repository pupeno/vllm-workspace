<!-- markdownlint-disable -->

### Motivation

The Rust HTTP API accepts custom sampling arguments through `vllm_xargs`. A direct gRPC client could not encode those arguments in `GenerateRequest`, and the Rust frontend returned HTTP 400 when a request with custom arguments was routed to a remote worker. This addresses the `extra_args` item in #67552.

### Modifications

Add the optional `GenerateRequest.extra_args_json` field. The Rust HTTP frontend forwards `vllm_xargs` as JSON text, following the gRPC schema convention for free-form objects. The worker parses the object into the engine's sampling arguments. Dedicated KV and EC transfer parameters take precedence on matching keys.

### Result

- An HTTP completion delivered a list containing a string, `u64::MAX` (the largest unsigned 64-bit integer), and the float `1.0` to the engine unchanged.
- A direct gRPC request preserved its custom arguments with and without dedicated transfer parameters. Malformed JSON and non-object values returned `INVALID_ARGUMENT`.
- A gRPC client sent custom arguments directly to a running vLLM server, requested at most one new token, and received one.

All 877 tests passed across the three affected targets. The tests caught all seven behavioral mutations.

### Details

A server using the upstream schema ignores the new field. Direct clients set `extra_args_json` to a string containing a JSON object.

<details>
<summary>Reproduce with the worker gRPC API</summary>

From the vLLM repository root, build the worker and start the Rust frontend. The live run used an RTX 3090.

```bash
cargo build --locked --manifest-path rust/Cargo.toml -p vllm-cmd --bin vllm-rs
```

```bash
VLLM_USE_RUST_FRONTEND=1 VLLM_RUST_FRONTEND_PATH="$PWD/rust/target/debug/vllm-rs" vllm serve Qwen/Qwen2.5-1.5B-Instruct --host 127.0.0.1 --grpc-port 50051 --max-model-len 1024 --gpu-memory-utilization 0.35 --enforce-eager
```

From the repository root in another terminal, send a request using the checkout’s schema.

```bash
grpcurl -plaintext -import-path rust/proto -proto inference.proto -d '{"tokenIds":{"ids":[21,43]},"stopping":{"maxNewTokens":1},"extraArgsJson":"{\"example_extension\":\"blue\"}"}' 127.0.0.1:50051 vllm.Inference/Generate
```

With the schema from `98c7ff9739`, grpcurl 1.9.4 reports this before sending the RPC.

```text
Error invoking method "vllm.Inference/Generate": error getting request data: message type vllm.GenerateRequest has no known field named extraArgsJson
```

With the patched schema and server, the response reported `numOutputTokens: 1` and `finishReason: LENGTH`.

</details>

<details>
<summary>Test commands and results</summary>

Tested the revised working tree based on `497b8fb8fe` (upstream `98c7ff9739`). Run from `rust/`.

```bash
cargo test --locked -j 8 -p vllm-server --lib --quiet
cargo test --locked -j 8 -p vllm-remote-llm --lib --quiet
cargo test --locked -j 8 -p vllm-cmd --test remote_generation --quiet
```

```text
test result: ok. 864 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 22.77s
test result: ok. 10 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.04s
test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.13s
```

Clippy and pre-commit passed. The protocol crate packaged and compiled successfully.

</details>

<details>
<summary>Mutation testing — 7 caught</summary>

- Omit `extra_args_json` from the outgoing gRPC request. The engine loses the custom arguments.
- Ignore `extra_args_json` on the worker. A direct request loses its map.
- Require `kv` to read custom arguments. Requests that omit `kv` lose their map.
- Keep the generic KV value on a collision. It overrides the dedicated decode setting.
- Keep the generic EC value on a collision. It overrides the dedicated encode setting.
- Start a fresh map when merging KV parameters. The unrelated `custom` entry disappears.
- Ignore a JSON parsing error. The server accepts an invalid request.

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
