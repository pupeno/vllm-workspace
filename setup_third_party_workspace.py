#!/usr/bin/env python3
"""Link the workspace and configure the source checkout."""

import os
import subprocess
from pathlib import Path

SOURCE_FOLDER = "vllm"
ORIGIN_URL = "https://github.com/pupeno/vllm.git"
UPSTREAM_URL = "https://github.com/vllm-project/vllm.git"
SYMLINKS = (
    ".devcontainer",
    "AGENTS.md",
    "README.md",
    ".vscode",
    ".zed",
    ".agents",
    ".claude",
)


def main():
    workspace = Path(__file__).resolve().parent
    project = workspace.parent

    validate_workspace(workspace, project)
    link_workspace_files(workspace, project)
    create_tmp_directory(project)

    source = ensure_source_checkout(project)
    configure_remotes(source)
    configure_branch_tracking(source)
    initialize_submodules(source)
    progress(f"Workspace ready at {project}")


def validate_workspace(workspace, project):
    if workspace.name != "workspace" or not ORIGIN_URL or not SOURCE_FOLDER:
        raise SystemExit(
            "Configure the origin URL and source folder in workspace/setup_third_party_workspace.py first."
        )
    if Path(SOURCE_FOLDER).name != SOURCE_FOLDER or SOURCE_FOLDER in {"..", "workspace", "tmp"}:
        raise SystemExit("Choose a sibling folder name for the source checkout.")
    if checkout_root(project):
        raise SystemExit(f"Expected a plain directory outside a Git checkout at {project}")


def link_workspace_files(workspace, project):
    progress(f"Checking workspace links in {project}")
    for name in SYMLINKS:
        if not (workspace / name).exists():
            continue
        link = project / name
        target = Path(workspace.name) / name
        if link.is_symlink() and link.readlink() == target:
            continue
        link.symlink_to(target)
        progress(f"Linked {name} -> {target}")


def create_tmp_directory(project):
    tmp = project / "tmp"
    if not tmp.is_dir():
        tmp.mkdir(exist_ok=True)
        progress(f"Created {tmp}")


def ensure_source_checkout(project):
    source = project / SOURCE_FOLDER
    if not source.exists() and not source.is_symlink():
        progress(f"Cloning {SOURCE_FOLDER} from origin")
        subprocess.run(["git", "clone", "--origin", "origin", "--", ORIGIN_URL, source], check=True)
    elif not source.is_dir() or checkout_root(source) != source:
        raise SystemExit(f"Expected a source checkout at {source}")
    else:
        progress(f"Using existing checkout at {source}")
    return source


def configure_remotes(source):
    remotes = git(source, "remote").splitlines()
    for name, url in (("origin", ORIGIN_URL), ("upstream", UPSTREAM_URL)):
        if not url:
            continue
        if name not in remotes:
            git(source, "remote", "add", name, url)
            progress(f"Added remote {name}")
        elif git(source, "remote", "get-url", name) != url:
            git(source, "remote", "set-url", name, url)
            progress(f"Updated remote {name}")
        elif git(source, "for-each-ref", "--count=1", f"refs/remotes/{name}"):
            continue
        progress(f"Fetching from {name}")
        git(source, "fetch", "--no-tags", "--no-recurse-submodules", name)


def configure_branch_tracking(source):
    official = "upstream" if UPSTREAM_URL else "origin"
    refs = git(
        source, "for-each-ref", "--format=%(refname)", "refs/heads", f"refs/remotes/{official}"
    ).splitlines()
    for branch in ("main", "master"):
        if f"refs/heads/{branch}" in refs and f"refs/remotes/{official}/{branch}" in refs:
            git(source, "branch", f"--set-upstream-to={official}/{branch}", branch)
            progress(f"{branch} tracks {official}/{branch}")


def initialize_submodules(repo):
    if not (repo / ".gitmodules").is_file():
        return

    # Updating a populated submodule can move it off a local branch. Only
    # pass missing checkouts to Git, and inspect populated ones for gaps.
    missing = []
    entries = subprocess.check_output(["git", "ls-files", "--stage", "-z"], cwd=repo)
    for entry in entries.split(b"\0"):
        if not entry.startswith(b"160000 "):  # Gitlink
            continue
        metadata, path = entry.split(b"\t", 1)
        _, commit, stage = metadata.split()
        if stage != b"0":  # Skip unresolved conflicts.
            continue
        name = os.fsdecode(path)
        child = repo / name
        if child.is_symlink():
            continue
        if (child / ".git").exists():
            finish_interrupted_clone(child, commit.decode("ascii"))
            initialize_submodules(child)
        else:
            missing.append(name)

    if missing:
        progress(f"Initializing missing submodules in {repo}")
        command = ["git", "--literal-pathspecs", "submodule", "update", "--init", "--recursive"]
        subprocess.run([*command, "--jobs", "8", "--", *missing], cwd=repo, check=True)


def finish_interrupted_clone(child, commit):
    # A failed parallel clone can leave just .git, before Git creates the index.
    if any(item.name != ".git" for item in child.iterdir()):
        return
    index = subprocess.check_output(["git", "rev-parse", "--git-path", "index"], cwd=child, text=True)
    if not (child / index.rstrip("\n")).exists():
        progress(f"Finishing submodule checkout at {child}")
        subprocess.run(["git", "checkout", "--detach", commit], cwd=child, check=True)


def checkout_root(folder):
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"], cwd=folder, capture_output=True, text=True
    )
    return Path(result.stdout.strip()) if result.returncode == 0 else None


def git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


def progress(message):
    print(f"==> {message}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error))
