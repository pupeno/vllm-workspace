# Pablo's vLLM Contributing Workspace

This repository is Pablo's development workspace for contributing to [vLLM](https://github.com/vllm-project/vllm).

It keeps the devcontainer configuration, experiments, and documentation together.

## Work overview

### Open pull requests

- [#68252 - [Test] Test parallel sampling output kinds in both engine APIs](https://github.com/vllm-project/vllm/pull/68252): fixes [#21948](https://github.com/vllm-project/vllm/issues/21948).
- [#70560 - [Bugfix][Tool Parser] Preserve Step3 argument text when tool properties are malformed](https://github.com/vllm-project/vllm/pull/70560): fixes [#70542](https://github.com/vllm-project/vllm/issues/70542).
- [#71969 - [Rust Frontend] Use `extra_args` instead of `vllm_xargs` in sampling parameters](https://github.com/vllm-project/vllm/pull/71969) builds on [#71961](https://github.com/vllm-project/vllm/pull/71961), aligning Rust sampling field names with Python.
- [#72235 - [Feature][Rust Frontend] Report cache failure reasons over gRPC](https://github.com/vllm-project/vllm/pull/72235): fixes [#67430](https://github.com/vllm-project/vllm/issues/67430).
- [#73770 - [Rust Frontend] Support parallel sampling over gRPC](https://github.com/vllm-project/vllm/pull/73770) fixes [#65841](https://github.com/vllm-project/vllm/issues/65841).

### Actioned pull requests

- [#71961 - [Rust Frontend] Forward `extra_args` over gRPC](https://github.com/vllm-project/vllm/pull/71961) merged on 2026-12-16, addressing the `extra_args` part of [#67552](https://github.com/vllm-project/vllm/issues/67552).
- [#71663 - [Rust Frontend] Support repetition detection over gRPC](https://github.com/vllm-project/vllm/pull/71663) merged on 2026-12-04, addressing the repetition detection part of [#67552](https://github.com/vllm-project/vllm/issues/67552).
- [#70662 - [Rust Frontend] Support per-request `stream_interval` over gRPC](https://github.com/vllm-project/vllm/pull/70662) merged on 2026-12-01, addressing the stream interval part of [#67552](https://github.com/vllm-project/vllm/issues/67552).
- [#70674 - [Rust Frontend] Return weight-version spans over gRPC](https://github.com/vllm-project/vllm/pull/70674) merged on 2026-12-01, addressing the `FinishInfo.weight_versions` part of [#67552](https://github.com/vllm-project/vllm/issues/67552).

### Open issues

- [#76058 - Preserve encoder cache failure reasons when connectors report unavailable requests](https://github.com/vllm-project/vllm/issues/76058).
- [#76059 - Let HTTP clients identify retryable cache failures during generation and streaming](https://github.com/vllm-project/vllm/issues/76059).
- [#76061 - Offline `LLM.embed()` raises a detokenizer assertion after a KV cache load failure](https://github.com/vllm-project/vllm/issues/76061).

## Setup

Complete NVIDIA's [host driver and container-toolkit setup](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html) to expose the GPU.

Clone the workspace and run its setup script:

```bash
mkdir vllm
git clone https://github.com/pupeno/vllm-workspace.git vllm/workspace
vllm/workspace/setup.sh
```

Open the outer `vllm/` directory in an editor with devcontainer support, then reopen it in its devcontainer.

For parallel workspaces, give each outer directory a distinct name, such as `vllm` and `vllm-2`. The same devcontainer configuration derives its display name, hostname, and home volume from that directory name (`vllm-home` and `vllm-2-home`). Both containers use `/workspaces/vllm` internally, so the commands below work in either workspace. Keep the outer directory name stable to reuse its home volume.

## Common Commands

Enter the vLLM checkout.

```bash
cd /workspaces/vllm/vllm
```

Bash and Zsh in the devcontainer load Cargo and activate the Python venv automatically. For manual setup, run:

```bash
source "$HOME/.cargo/env"
source .venv/bin/activate
```

Update local `main` from upstream and refresh the editable vLLM install.

```bash
git switch main
git pull --ff-only upstream main
VLLM_USE_PRECOMPILED=1 uv pip install -e . --torch-backend=auto
```

Refresh build, lint, and CUDA test dependencies after their requirements change.

```bash
uv pip install -r requirements/build/rust.txt -r requirements/lint.txt -r requirements/test/cuda.in --torch-backend=auto
```

Build or rebuild the Rust frontend in debug mode.

```bash
CARGO_BUILD_JOBS="${MAX_JOBS:-8}" ./tools/build_rust.sh --debug
```

For C++ or CUDA changes, follow the [incremental build instructions](https://docs.vllm.ai/en/latest/contributing/incremental_build/).

Serve a model.

```bash
vllm serve Qwen/Qwen2.5-1.5B-Instruct
```

Serve the same model with the Rust frontend and gRPC enabled.

```bash
VLLM_USE_RUST_FRONTEND=1 vllm serve Qwen/Qwen2.5-1.5B-Instruct --host 127.0.0.1 --grpc-port 50051
```

Run a test file.

```bash
python -m pytest tests/test_version.py -v
```

Run all lint hooks.

```bash
pre-commit run --all-files
```
