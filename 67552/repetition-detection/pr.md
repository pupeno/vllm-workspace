<!-- markdownlint-disable -->

### Motivation

HTTP clients can ask vLLM to stop generation when a token pattern repeats. Gateways that send tokenized prompts over gRPC had no way to request the same behavior (#67552).

### Modifications

Set `GenerateRequest.decoding.repetition_detection` to use the engine’s existing detector over gRPC. The Rust gateway forwards the rule to the worker. When the rule fires, both `Generate` and `GenerateStream` return `REPETITION` in the final response and preserve any stop detail from the engine.

### Result

With `repetition_detection` set to `{"min_pattern_size": 1, "max_pattern_size": 1, "min_count": 3}` and only token ID `7` allowed, the gRPC worker before this PR ignored the rule and reached the eight-token limit (`LENGTH`). After this PR, the same request returns `[7, 7, 7]` with finish reason `REPETITION`.

All 129 focused Rust tests passed. The tests caught all 22 behavioral mutations.

### Details

Detection is opt-in. Older workers ignore the new field, so upgrade workers before enabling it in a gateway. This change uses a typed protobuf field for repetition detection. #56776 proposes a general JSON field for sampling parameters.

<details>
<summary>Reproduce with the worker gRPC API</summary>

From the vLLM repository root, build and start the Rust frontend. The validation run used Qwen2.5-1.5B-Instruct on an RTX 3090.

```bash
cargo build --locked --manifest-path rust/Cargo.toml -p vllm-cmd --bin vllm-rs
VLLM_USE_RUST_FRONTEND=1 VLLM_RUST_FRONTEND_PATH="$PWD/rust/target/debug/vllm-rs" vllm serve Qwen/Qwen2.5-1.5B-Instruct --host 127.0.0.1 --grpc-port 50051 --max-model-len 1024 --gpu-memory-utilization 0.27 --enforce-eager
```

From the PR checkout root in a second terminal, send the same request to either revision using the PR’s schema.

```bash
grpcurl -plaintext -import-path rust/proto -proto inference.proto -d '{
  "tokenIds": {"ids": [21, 43]},
  "decoding": {
    "allowedTokenIds": [7],
    "repetitionDetection": {"minPatternSize": 1, "maxPatternSize": 1, "minCount": 3}
  },
  "stopping": {"maxNewTokens": 8},
  "response": {"outputTokenIds": true}
}' 127.0.0.1:50051 vllm.Inference/Generate
```

The generated tokens are in `outputs.tokenIds`. The reason generation ended is in `outputs.finishInfo.finishReason`. The live comparison used these frontend revisions before the rebase.

| Frontend revision | `tokenIds` | `finishReason` |
| --- | --- | --- |
| Parent (`3d7020db2e`) | `[7, 7, 7, 7, 7, 7, 7, 7]` | `LENGTH` |
| Feature (`9571664b1f`) | `[7, 7, 7]` | `REPETITION` |

</details>

<details>
<summary>Test commands and results</summary>

Run from `rust/` at commit `073ae043a1` to exercise the worker gRPC service, remote client, and gateway.

```bash
cargo test --locked -p vllm-server --lib grpc:: --quiet
cargo test --locked -p vllm-remote-llm --lib --quiet
cargo test --locked -p vllm-cmd --test remote_generation --quiet
```

```text
test result: ok. 119 passed; 0 failed; 0 ignored; 0 measured; 737 filtered out; finished in 3.84s
test result: ok. 6 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.04s
test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.18s
```

</details>

<details>
<summary>Mutation testing — 22 caught, 4 outside behavioral coverage</summary>

**Behavioral mutations caught**

1. Use the minimum pattern size for the maximum in the gateway request.
2. Send the maximum pattern size as the repeat count from the gateway.
3. Restore the old gateway rejection of requests with repetition detection.
4. Drop the repetition settings when forwarding a request to the worker.
5. Enable repetition detection by default on gateway requests that omitted it.
6. Use the maximum pattern size as the minimum at the worker.
7. Silently accept an invalid repeat count of one by rounding it up to two.
8. Drop the detection settings before worker validation and engine submission.
9. Report an engine repetition stop as ABORTED.
10. Misreport a genuine client abort as REPETITION.
11. Invent an EOS token from the last output token when a repetition stop has no detail.
12. Drop an explicit stop string when encoding a repetition finish.
13. Interpret the worker's REPETITION response as a normal STOP in the gateway.
14. Discard the repetition stop detail in the gateway response.
15. Discard the configuration when the client omits the minimum pattern size, even though zero means one.
16. Discard an explicit stop token ID when decoding the worker response.
17. Expose the worker's EOS token as an explicit stop token in the gateway.
18. Drop an explicit token ID only when encoding a repetition stop.
19. Always send one as the minimum pattern size from the gateway.
20. Always send the smallest valid repeat count from the gateway.
21. Decode a normal worker STOP as repetition after refactoring the shared stop-detail logic.
22. Drop gateway detection for single-token patterns by requiring a maximum pattern size greater than one.

The client and server in these tests build from the same schema. The following four wire-format changes passed the behavioral tests.

23. Move the decoding message's repetition settings from protobuf tag 14 to 15.
24. Move min_count from nested protobuf tag 3 to 4.
25. Encode max_pattern_size as fixed-width instead of a protobuf varint.
26. Change the protobuf numeric value of REPETITION from 4 to 5.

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
