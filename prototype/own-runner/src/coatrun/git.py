import os
import subprocess
from pathlib import Path


class GitError(Exception):
    pass


def git(*args: str, cwd: Path, stdin: bytes = b"") -> bytes:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            input=stdin,
            capture_output=True,
            check=False,
            process_group=0,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        )
    except OSError as error:
        raise GitError(f"could not run git: {error.strerror}") from error
    if result.returncode:
        raise GitError(f"git {args[0]} failed: {os.fsdecode(result.stderr).strip()}")
    return result.stdout


def git_path(*args: str, cwd: Path) -> Path:
    return cwd / os.fsdecode(git(*args, cwd=cwd)).removesuffix("\n")


def paths(output: bytes) -> list[str]:
    return [os.fsdecode(path) for path in output.split(b"\0") if path]


def repo_root(folder: Path) -> Path:
    return git_path("rev-parse", "--show-toplevel", cwd=folder)


def git_dir(root: Path) -> Path:
    return git_path("rev-parse", "--absolute-git-dir", cwd=root)
