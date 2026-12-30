<!-- markdownlint-disable -->

### Motivation

The Rust HTTP API accepts custom sampling arguments through `vllm_xargs`. A direct gRPC client could not encode those arguments in `GenerateRequest`, and the Rust frontend returned HTTP 400 when a request with custom arguments was routed to a remote worker. This addresses the `extra_args` item in #67552.

### Modifications

Add the optional `GenerateRequest.extra_args_json` field. The Rust HTTP frontend sends KV and EC transfer parameters in their existing gRPC fields and forwards the remaining `vllm_xargs` as a JSON object in `extra_args_json`. The worker parses the object into the engine's sampling arguments. Dedicated KV and EC transfer parameters take precedence on matching keys. The frontend returns the worker’s transfer metadata from `FinishInfo` in the HTTP completion.

### Result

- An HTTP completion delivered a list containing a string, `u64::MAX` (the largest unsigned 64-bit integer), and the float `1.0` to the engine unchanged. The completion response included the worker’s KV block IDs and encoder-cache hashes.
- A direct gRPC request preserved its custom arguments with and without dedicated transfer parameters. Malformed JSON and non-object values returned `INVALID_ARGUMENT`.
- A gRPC client sent custom arguments directly to a running vLLM server, requested at most one new token, and received one.

At commit `fddc7cfb1e`, all 931 tests passed across the three affected targets and the tests caught all 13 behavioral mutations.

### Details

A worker using the upstream schema ignores the new field and still reads the dedicated KV and EC transfer fields. Direct clients set `extra_args_json` to a string containing a JSON object.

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

Run the three test targets from `rust/`.

```bash
cargo test --locked -j 8 -p vllm-server --lib --quiet -- --test-threads=1
cargo test --locked -j 8 -p vllm-remote-llm --lib --quiet
cargo test --locked -j 8 -p vllm-cmd --test remote_generation --quiet
```

```text
test result: ok. 912 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 27.47s
test result: ok. 16 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.04s
test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.16s
```

Clippy, pre-commit, and protocol packaging were verified on the working tree based on `497b8fb8fe`.

</details>

<details>
<summary>Mutation testing — 13 caught</summary>

- Omit `extra_args_json` from the outgoing gRPC request. The engine loses the custom arguments.
- Ignore `extra_args_json` on the worker. A direct request loses its map.
- Require `kv` to read custom arguments. Requests that omit `kv` lose their map.
- Keep the generic KV value on a collision. It overrides the dedicated decode setting.
- Keep the generic EC value on a collision. It overrides the dedicated encode setting.
- Start a fresh map when merging KV parameters. The unrelated `custom` entry disappears.
- Ignore a JSON parsing error. The server accepts an invalid request.
- Send KV parameters only in `extra_args_json`. The dedicated KV field is absent.
- Send EC parameters only in `extra_args_json`. The dedicated EC field is absent.
- Require KV parameters before forwarding EC. An EC-only request loses its dedicated EC field.
- Copy KV parameters into both fields. A transfer-only request unexpectedly includes `extra_args_json`.
- Drop KV metadata from the worker’s response. The HTTP completion loses the block IDs.
- Drop EC metadata from the worker’s response. The HTTP completion loses the encoder-cache hashes.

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
