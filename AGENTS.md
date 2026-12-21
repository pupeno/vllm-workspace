# Agents

## Workspace layout

The outer folder is a plain directory containing sibling Git repositories.

- `vllm/` contains the upstream checkout. Run source Git commands, review diffs and make upstream changes there. Read the checkout’s applicable `AGENTS.md` and `CONTRIBUTING.md` files first.
- `workspace/` owns the dev container configuration, editor settings, setup scripts, notes and local experiments. Keep experiments here unless explicitly asked to move them upstream.

`workspace/setup.sh` manages links from the outer folder to files in `workspace/`. Keep the repositories side by side. Do not nest the source checkout inside `workspace/` or add it as a submodule.

## README.md

Read the README for setup, commands and checks. Keep a development README short and focused on how to work with the project. Use examples that work across agents and models. Prefer short lists over long tables. Keep session notes and implementation details out.

Apply these README rules to `workspace/README.md`. Keep issue-specific commands and investigation notes in the corresponding issue directory.

### Work overview

Place **Work overview** after the introduction and before setup or commands. List **Open pull requests**, **Actioned pull requests**, **Open issues** and **Closed issues** in that order. Omit empty subsections and omit the overview when empty. Keep linked entries brief, connect pull requests to issues, verify status before moving entries and preserve history.

### Common commands

Keep a copyable **Common commands** section in workflow order. Cover preparation and activation, builds and rebuilds, running, tests and checks, then benchmarks where relevant. Introduce each block with a short description, including prerequisites and timing when useful. Use headings only for groups of commands. Update the section when general workflows change, including commands moved out of container setup.

## Temporary files

- Use the system `/tmp` for disposable examples, logs, screenshots and scratch work. Clean up your own files. Prefer showing changes through the Git diff.
- The repository’s `tmp/` belongs to the user. Leave existing files and directories untouched unless asked. Only add requested artifacts or uncommitted inputs that must survive a reboot.

## Runnable scripts

Give each standalone script an appropriate shebang (for example, `#!/usr/bin/env python` for Python) and set its executable bit with `chmod +x`. Show the direct invocation, such as `./script.py`. If the script needs a virtual environment, include activation in the once-per-shell setup.

## Presenting commands to the user

Separate setup (working directory, environment activation, persistent exports) from repeatable work in separately labeled code blocks. Distinguish once-per-environment preparation from once-per-shell setup. Omit setup already satisfied. Keep command-specific environment assignments with the work command.

Put descriptions, prerequisites, and explanations outside code blocks. Snippets should contain only commands, without comments, so the copy button copies exactly what the user should run. Repeating work with shell history should not repeat setup.

## Missing tools

If a required command is missing, use a workaround to complete the task. Afterwards, tell the user which tool was missing and why it was needed so they can add it to `.devcontainer/`.

## Markdown formatting

Match the file’s paragraph wrapping. If it uses one physical line per paragraph, keep that style even when a paragraph exceeds the code line-length limit. For new files, follow the closest comparable Markdown file.

## User questions

When the user asks a question, answer it. Make changes only if the user also asks for them. This includes questions about earlier decisions and reports of potential problems.

## Work overview authorship

The overview tracks only issues and pull requests submitted by Pablo (`pupeno`). Verify authorship before adding an entry. Investigating, reproducing, or planning to work on someone else’s issue does not make it an overview entry. Link others’ issues as context within Pablo’s PR entries when relevant; keep investigation notes and reproductions in their issue directories.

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

## vLLM build

For vLLM, install the Rust toolchain during setup; document `./tools/build_rust.sh --debug` as the manual build command.

## Learning repository

If the outer folder contains a separate `learning/` checkout, follow `learning/CODEX_ENTRYPOINT.md` for teaching tasks.
