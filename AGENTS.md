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

The overview tracks only issues and pull requests submitted by Pablo (`pupeno`). Verify authorship before adding an entry. Investigating, reproducing, or planning to work on someone else’s issue does not make it an overview entry. Link others’ issues as context within Pablo’s PR entries when relevant; keep investigation notes and reproductions in their issue directories.

Place **Work overview** after the introduction, before Setup or commands. Order subsections: **Open pull requests**, **Actioned pull requests**, **Open issues**, **Closed issues**. Omit empty subsections; omit the overview when all are empty. Keep linked entries brief and current, connect PRs to issues, and verify status before moving entries. Preserve history.

## README common commands

The top-level README contains only general workspace commands. Keep issue-specific reproduction, demonstration, experiment, and test commands in the relevant issue directory’s README or scripts. Adding work on an issue must not add commands to the top-level README; the instruction to update the cheat sheet applies only to changes in general workspace workflows.

Keep a copyable **Common commands** cheat sheet in the README (the workspace README when separate from upstream), ordered by workflow: environment activation and required preparation, initial build and rebuilds, running, tests and checks, then benchmarks where relevant.

Introduce each README command block with a short description in plain text. Keep the block free of comments so it can be copied directly. Use Markdown headings only when a group of commands needs its own section. Mention prerequisites or timing in the description when they matter. Update the cheat sheet alongside workflow changes, including commands moved out of container setup.

## Markdown formatting

Match how the rest of the Markdown file wraps paragraphs. If it uses one physical line per paragraph, do the same; do not insert line breaks to satisfy a code line-length limit. For new files, follow the closest comparable Markdown file.

## Runnable scripts

Give each standalone script an appropriate shebang (for example, `#!/usr/bin/env python` for Python) and set its executable bit with `chmod +x`. Show the direct invocation, such as `./script.py`. If the script needs a virtual environment, include activation in the once-per-shell setup.

## Reproduction scripts

Start with the example the user points to, or the closest existing reproducer. Match how it starts the server and runs the client. For a teaching repro, write the smallest request that shows the issue through the normal API, print the observable result, and stop there. Add a fixture, helper, CLI option, or launcher only when a specific requested observation needs it.

Put the server command at the top of the script on one directly copyable line that works from the user's usual working directory. Check the literal command as written. Omit environment setup the user already has.

## Branch names

Use descriptive branch names with underscores and no category prefix such as `fix/` or `feature/`. Follow the user's recent branch names.

## Commit messages

Keep each commit-message paragraph on one physical line, including in `commit.txt` drafts. Let the editor wrap prose visually. Preserve blank lines between paragraphs and keep each Git trailer on its own line.

Always place Pablo’s `Signed-off-by` trailer above all AI attribution trailers in commit messages and drafts.

## Commit and PR drafts

Write commit messages and PR descriptions for an upstream reader with no access
to the conversation or this workspace. Keep them short and self-contained. Never
include workspace paths, links, scripts, or personal investigation notes; include
reproducible commands using upstream repository files instead. Follow previous
accepted contributions and fetch the latest upstream PR template when drafting.

In PR results, distinguish the scope of the change from the setup used to
verify it. When the model or hardware is incidental, introduce it in the first
person ("I tested with …") and report what you observed in a separate sentence.
Lead with a model or device only when it matters to the behavior being described.

## Mutation testing

Choose plausible regressions in the behavior the branch changes. If a mutation
survives and the lost behavior matters to a caller, add or strengthen a test
until it catches the regression. Discard equivalent or low-value mutations.
For example, an assertion that merely repeats a protobuf field number from
the schema is tautological.

Report only mutations caught by tests included in the change. Never list or
count a surviving mutation in `mutations.txt` or the PR description.

Run the relevant tests on the unmodified branch first. Apply each mutation
independently and verify that the intended test runs and fails for the expected
behavioral reason. Build errors, timeouts, and unrelated failures do not count.
Restore the original code between runs and verify the tests pass after restoration.

Write the experiment's `mutations.txt` in two sections:

- **Caught mutations** is an unordered list. Each bullet states the change and the
  observable failure that caught it. Include only mutations verified on the
  reported revision. Use bullets for the PR's mutation list as well.
- **Reproduction** gives the source revision, working directory, precise edits,
  test commands, and enough detail to repeat each run independently. Keep
  exploratory history and discarded mutations out of the report.

## Presenting commands to the user

Separate setup (working directory, environment activation, persistent exports) from repeatable work in separately labeled code blocks. Distinguish once-per-environment preparation from once-per-shell setup; omit setup already satisfied. Keep command-specific environment assignments with the work command.

Put descriptions, prerequisites, and explanations outside code blocks. Snippets should contain only commands, without comments, so the copy button copies exactly what the user should run. Repeating work with shell history should not repeat setup.

## Running utilities

If a required command is missing, use a workaround to complete the task. Afterwards, report the missing tool so it can be added to devcontainer setup.

## vLLM build

For vLLM, install the Rust toolchain during setup; document `./tools/build_rust.sh --debug` as the manual build command.

## User questions

When the user asks a question, answer it. Make changes only if they also asks for them. Apply this rule to questions about previous work, including questions that challenge a decision or point out a problem.