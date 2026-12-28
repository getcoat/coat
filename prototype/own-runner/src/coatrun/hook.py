import shlex
from pathlib import Path

from coatrun.git import GitError, git, git_path

MARKER = "# Installed by coat"


class HookError(Exception):
    pass


def install(root: Path, command: list[str]) -> Path:
    refuse_shared_hooks(root)
    path = git_path("rev-parse", "--git-path", "hooks", cwd=root) / "pre-commit"
    if path.exists() and MARKER not in path.read_text(encoding="utf-8", errors="replace"):
        raise HookError(f"{path} already exists and wasn't installed by coat")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!/bin/sh\n{MARKER}\nexec {shlex.join(command)}\n", encoding="utf-8")
    path.chmod(0o755)
    return path


def refuse_shared_hooks(root: Path) -> None:
    try:
        scope = git("config", "--show-scope", "--get", "core.hooksPath", cwd=root).split(b"\t")[0]
    except GitError:
        return
    if scope not in {b"local", b"worktree"}:
        raise HookError(
            f"core.hooksPath is set in the {scope.decode()} git config, so a hook there would run everywhere"
        )
