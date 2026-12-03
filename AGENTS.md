# Agents

## Workspace layout

The project root at `/workspaces/vllm/` is a plain directory containing two sibling Git repositories:

- `/workspaces/vllm/vllm/` is the vLLM repository. Run source Git commands, inspect diffs, and make source changes there.
- `/workspaces/vllm/workspace/` owns the devcontainer configuration, documentation, and local experiments. Experiments live directly in this repository and do not belong to the vLLM repository unless a task explicitly moves the work there.

`setup.sh` links configuration from the workspace repository into the project root. The script defines which links are managed.

Keep the two repositories as siblings; do not turn the source checkout into a submodule or nest it inside the workspace repository.

## Devcontainer setup

Install tools, toolchains, and dependencies. Keep setup quick, safe to rerun, and clear about progress. Prefer cached image layers or Features for tools; use `postCreateCommand` for checkout-dependent installation. Reuse existing environments and caches.

Our workspace policy: builds, tests, benchmarks, and application startup are manual developer commands, including any hidden in install scripts. Keep them out of container lifecycle hooks. Follow the [official lifecycle reference](https://containers.dev/implementors/json_reference/#lifecycle-scripts) when choosing hooks.

## README work overview

Place **Work overview** after the introduction, before Setup or commands. Order subsections: **Open pull requests**, **Actioned pull requests**, **Open issues**, **Closed issues**. Omit empty subsections; omit the overview when all are empty. Keep linked entries brief and current, connect PRs to issues, and verify status before moving entries. Preserve history.

## README common commands

Keep a copyable **Common commands** cheat sheet in the README (the workspace README when separate from upstream), ordered by workflow: environment activation and required preparation, initial build and rebuilds, running, tests and checks, then benchmarks where relevant.

Introduce each README command block with a short description in plain text. Keep the block free of comments so it can be copied directly. Use Markdown headings only when a group of commands needs its own section. Mention prerequisites or timing in the description when they matter. Update the cheat sheet alongside workflow changes, including commands moved out of container setup.

## Runnable scripts

Give each standalone script an appropriate shebang (for example, `#!/usr/bin/env python` for Python) and set its executable bit with `chmod +x`. Show the direct invocation, such as `./script.py`. If the script needs a virtual environment, include activation in the once-per-shell setup.

## Reproduction scripts

Start with the example the user points to, or the closest existing reproducer. Match how it starts the server and runs the client. For a teaching repro, write the smallest request that shows the issue through the normal API, print the observable result, and stop there. Add a fixture, helper, CLI option, or launcher only when a specific requested observation needs it.

Put the server command at the top of the script on one directly copyable line that works from the user's usual working directory. Check the literal command as written. Omit environment setup the user already has.

## Presenting commands to the user

Separate setup (working directory, environment activation, persistent exports) from repeatable work in separately labeled code blocks. Distinguish once-per-environment preparation from once-per-shell setup; omit setup already satisfied. Keep command-specific environment assignments with the work command.

Put descriptions, prerequisites, and explanations outside code blocks. Snippets should contain only commands, without comments, so the copy button copies exactly what the user should run. Repeating work with shell history should not repeat setup.

## Running utilities

If a required command is missing, use a workaround to complete the task. Afterwards, report the missing tool so it can be added to devcontainer setup.

## vLLM build

For vLLM, install the Rust toolchain during setup; document `./tools/build_rust.sh --debug` as the manual build command.
