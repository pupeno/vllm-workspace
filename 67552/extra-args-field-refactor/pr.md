<!-- markdownlint-disable -->

### Motivation

Rust Render emitted custom arguments as `sampling_params.vllm_xargs`. Python Generate silently dropped them because it expects `sampling_params.extra_args`.

### Modifications

Rename the Rust sampling field to `extra_args` to match Python. Accept `vllm_xargs` as an input alias for existing token Generate clients.

### Result

Rust Render now emits `sampling_params.extra_args`, so Python Generate preserves custom arguments.

<details>
<summary>Validation</summary>

I tested commit `1275ffae7f`. Run from `rust/`.

```bash
cargo test --locked --workspace --all-features --no-fail-fast -j 8
cargo test --locked --workspace --all-features --lib --no-fail-fast -j 8 -- --ignored --test-threads=1
cargo clippy --locked --workspace --all-targets --all-features -j 8 -- -D warnings
cargo fmt --all -- --check
```

All 3,516 enabled workspace tests passed. All 13 opt-in library tests passed separately. Clippy, formatting and pre-commit checks on the PR files passed.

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
