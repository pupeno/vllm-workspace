<!-- markdownlint-disable -->

### Motivation

vLLM uses `vllm_xargs` in its OpenAI-compatible API and `extra_args` internally. Rust sampling parameters still used `vllm_xargs`. This PR builds on #71961.

### Modifications

Rename the Rust sampling field to `extra_args` to match Python. Accept `vllm_xargs` as an input alias for existing token Generate clients.

### Result

Rust Render now emits `sampling_params.extra_args`, matching Python Generate’s field name.

<details>
<summary>Validation</summary>

Tested the refactor on top of `72fb127057`, the head of #71961. Run from `rust/`.

```bash
cargo test --locked --workspace --all-features --no-fail-fast -j 8
cargo test --locked --workspace --all-features --lib --no-fail-fast -j 8 -- --ignored --test-threads=1
cargo clippy --locked --workspace --all-targets --all-features -j 8 -- -D warnings
```

The workspace suite passed all 3,199 enabled tests. All 13 opt-in library tests passed in a separate run. Formatting, pre-commit and Clippy passed.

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
