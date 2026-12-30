<!-- markdownlint-disable -->

## Overview

Expose output-token weight-version spans in Rust gRPC `FinishInfo`. This addresses the `weight_versions` item in #67552 and extends the Rust HTTP support from #61070 to gRPC.

## Claims

- `Generate` and the final `GenerateStream` response report which weight version sampled each range of output tokens, including tokens generated before a pause or abort.
- Clients read `outputs.finish_info.weight_versions.spans`. Each span has a version label and half-open output-token offsets `[start, end)`.
- Zero output tokens produce an empty span list. When tokens were generated without labels, the field is absent.

## Validation

On Qwen2.5-1.5B-Instruct, a 128-token gRPC stream was paused after output began, relabelled through `Control.UpdateWeightVersion`, and resumed. Its terminal response returned `default [0, 3)` and `step-2 [3, 128)`. A subsequent four-token unary request returned `step-2 [0, 4)`.

Two Rust gRPC tests cover a weight update, terminal-only delivery and the empty/unlabelled cases. From `rust/`:

```bash
cargo test --locked -p vllm-server --lib grpc::tests::weight_versions
```

```text
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 801 filtered out; finished in 0.10s
```

The full `cargo test --locked -p vllm-server --lib` suite passed on commit `21ac712aeb`. The focused tests caught all 11 behavioral mutations applied individually.

<details>
<summary>Behavioral mutations caught</summary>

- Omit weight versions from every terminal response.
- Discard the collected weight versions when building the unary response.
- Discard weight versions when converting the final streaming delta.
- Return only the most recent weight version after an update.
- Replace each reported version label with the engine's initial default label.
- Restart every span at output token zero after a weight update.
- Encode the last included token index as the exclusive end of each span.
- Report the length of each span in place of its absolute end offset.
- Omit the span list when a request finishes before generating any tokens.
- Send an empty span list when tokens were generated without weight labels.
- Omit weight-version metadata when a request is aborted.

</details>

## Details

gRPC returns spans automatically on the final response to match the HTTP Generate contract in #54443. Chat and Completions made spans opt-in because they serve many non-RL clients (#61347). The Rust PR that added that switch also tested Generate’s automatic behavior (#64218).

Both RPCs already receive the spans collected by the Rust text layer (#66780). The shared gRPC converter now copies them into `FinishInfo`. An optional protobuf message wrapping the list preserves the difference between an empty list and an absent field. Older clients can ignore the added field.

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
