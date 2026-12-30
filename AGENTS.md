# Agents

## Workspace layout

Keep our development environment separate from upstream contributions by using two sibling Git repositories in a plain outer directory.

- `workspace/` holds our dev container configuration, editor settings, setup scripts, notes and local experiments. Apply this file’s coding and documentation conventions only in this repository.
- `vllm/` is the source repository. Make upstream changes here. Before starting a contribution, read the applicable `AGENTS.md` and `CONTRIBUTING.md` files. Follow the project’s instructions and match the conventions of similar files.

In the source repository, follow this file’s contribution workflow wherever the upstream project leaves the choice to us.

`workspace/setup_third_party_workspace.py` manages links from the outer directory to files in the workspace repository. Do not nest the source repository inside the workspace repository or add it as a submodule.

## README.md

Keep the README a short guide for developers working on the project. Include common commands and brief explanations. Leave out decision records, architectural details and work logs.

### Work overview

Place **Work overview** after the introduction and before setup or commands. List **Open pull requests**, **Actioned pull requests**, **Open issues** and **Closed issues** in that order. Omit empty subsections and omit the overview when empty.

Only list issues and pull requests submitted by Pablo (`pupeno`). Verify authorship before adding entries and status before moving them. Keep entries brief, link to the original issue or pull request and preserve history. Link related issues from pull requests, including issues opened by others.

### Commands

Organize commands into separate sections in workflow order: **Initial setup**, **Development**, **Tests and checks** and **Benchmarks**. Omit sections that don't apply. Include only commands developers run manually.

Separate one-time setup, per-shell setup and repeatable work. Use headings only for groups of commands. Introduce each copyable block briefly, noting prerequisites and timing when useful. Warn about destructive effects immediately before the command. Update commands when workflows change.

## User files

The project’s `tmp/` belongs to the user. Never use it for scratch work or intermediate output, even if it already exists.

When the user explicitly requests a file that doesn’t belong in version control, save it in the project’s `tmp/` unless they specify another location. Put only the requested files there. Leave existing files and directories untouched unless asked to change them.

## Runnable scripts

Start each standalone script with a shebang for its interpreter and make it executable with `chmod +x`.

## Code organization

Order functions and methods from high-level orchestration to implementation details. Place helpers after the functions that call them, so reading a file from top to bottom reveals the big picture first.

## Commit and PR drafts

Write short, self-contained commit messages and PR descriptions for upstream maintainers. When drafting a PR, fetch and use the current upstream PR template if one exists. Follow the style of similar accepted contributions.

Give reproduction steps that readers can run from the upstream repository. Leave out workspace paths, links to local files, private scripts and personal investigation notes.

Report local tests in the first person and past tense (“I ran the command twice. I saw the error on the second run.”). Keep these observations separate from reproduction steps. Describe incidental inputs and environment details as part of your test setup. Generalize beyond that run or identify a cause only when the evidence supports it.

## vLLM build

For vLLM, install the Rust toolchain during setup; document `./tools/build_rust.sh --debug` as the manual build command.

## Learning repository

If the outer folder contains a separate `learning/` checkout, follow `learning/CODEX_ENTRYPOINT.md` for teaching tasks.
