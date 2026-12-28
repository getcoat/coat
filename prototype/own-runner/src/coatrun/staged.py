from pathlib import Path

from coatrun.git import git, paths
from coatrun.selection import DIFF_CHANGES


def worktree_diff(root: Path) -> bytes:
    return git("diff", "--binary", "--no-ext-diff", "--no-textconv", "--ignore-submodules", cwd=root)


def changed_files(root: Path) -> list[str]:
    return paths(git(*DIFF_CHANGES, "--diff-filter=a", cwd=root))
