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

For vLLM, install the Rust toolchain during setup; document `./tools/build_rust.sh --debug` as the manual build command.

## README work overview

Place **Work overview** after the introduction, before Setup or commands. Order subsections: **Open pull requests**, **Actioned pull requests**, **Open issues**, **Closed issues**. Omit empty subsections; omit the overview when all are empty. Keep linked entries brief and current, connect PRs to issues, and verify status before moving entries. Preserve history.

## README common commands

Keep a copyable **Common commands** cheat sheet in the README (the workspace README when separate from upstream), ordered by workflow: environment activation and required preparation, initial build and rebuilds, running, tests and checks, then benchmarks where relevant.

Introduce each README command block with a short description in plain text. Keep the block free of comments so it can be copied directly. Use Markdown headings only when a group of commands needs its own section. Mention prerequisites or timing in the description when they matter. Update the cheat sheet alongside workflow changes, including commands moved out of container setup.

## Runnable scripts

Give each standalone script an appropriate shebang (for example, `#!/usr/bin/env python` for Python) and set its executable bit with `chmod +x`. Show the direct invocation, such as `./script.py`. If the script needs a virtual environment, include activation in the once-per-shell setup.

## Presenting commands to the user

When providing commands for the user separate the setup command from the work command into two sections. For example, this is correct:

```bash
cd /work/directory
``` 

```bash
run_the_the_thing
``` 

While this is incorrect:

```bash
cd /work/directory
run_the_thing
``` 

The heruisting is that if the user is going to run the command many times, pressing arrow up should get the command to re run, not any setup necessary like getting in the right directory, that should be run once.

Any documentation about the command should not be in the snippet. For example, this is correct:

Run the thing

```bash
run_the_thing
```

while this is not:

```bash
# Run the thing
run_the_thing
```

The heuristic is that the user doesn't want to copy and paste comments into the console, just the command to run.

The user has a button to copy the whole snippet and it's the most convenient way of copying it.

## Running utilities

If you attempt to run a command or program that is not present, find a workaround like you normally do to achieve your immediate goal, but after you have achieved the goal, give a report about the missing commands.

The goal of this is that they'll be installed and then added to the devcontainer setup, so the next time you need it it won't be missing.