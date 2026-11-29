# Pablo's vLLM Contributing Workspace

This repository is Pablo's development workspace for contributing to [vLLM](https://github.com/vllm-project/vllm).

It keeps the devcontainer configuration, experiments, and documentation together.

## Open Pull Requests

- [#68252 - [Test] Test parallel sampling output kinds in both engine APIs](https://github.com/vllm-project/vllm/pull/68252): fixes [#21948](https://github.com/vllm-project/vllm/issues/21948).
- [#70560 - [Bugfix][Tool Parser] Preserve Step3 argument text when tool properties are malformed](https://github.com/vllm-project/vllm/pull/70560): fixes [#70542](https://github.com/vllm-project/vllm/issues/70542).

## Setup

Complete NVIDIA's [host driver and container-toolkit setup](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html) to expose the GPU.

Clone the workspace and run its setup script:

```bash
mkdir vllm
git clone https://github.com/pupeno/vllm-workspace.git vllm/workspace
vllm/workspace/setup.sh
```

Open the outer `vllm/` directory in an editor with devcontainer support, then reopen it in its devcontainer.

## Common Commands

Pull vLLM from upstream:

```bash
cd /workspaces/vllm/vllm
git pull upstream main
```

Serve a model:

```bash
cd /workspaces/vllm/vllm
vllm serve <model-name>
```

Refresh lint and CUDA test dependencies after updating the source checkout:

**Setup (once per shell):**

```bash
cd /workspaces/vllm/vllm
source .venv/bin/activate
```

**Run (each time):**

```bash
uv pip install -r requirements/lint.txt -r requirements/test/cuda.in --torch-backend=auto
```

Run a specific test:

```bash
cd /workspaces/vllm/vllm
.venv/bin/python -m pytest tests/path/to/test_file.py -v
```

Run all lint hooks:

```bash
cd /workspaces/vllm/vllm
pre-commit run --all-files
```

For C++ or CUDA changes, follow vLLM's
[incremental compilation workflow](https://docs.vllm.ai/en/latest/contributing/incremental_build/).
