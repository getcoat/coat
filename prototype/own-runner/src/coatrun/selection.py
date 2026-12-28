import os
from dataclasses import dataclass
from pathlib import Path

from coatrun.config import Check, Config
from coatrun.file_checks import WHOLE_REPO
from coatrun.git import git, paths
from coatrun.projects import files_of

DIFF_CHANGES = ("diff", "--name-only", "-z", "--no-renames", "--no-relative", "--no-ext-diff", "--ignore-submodules")


@dataclass(frozen=True)
class Files:
    present: list[str]
    deleted: list[str]


@dataclass(frozen=True)
class Task:
    check: Check
    files: list[str]
    fixing: bool


def all_files(root: Path) -> Files:
    listed = paths(git("ls-files", "-z", "--cached", "--others", "--exclude-standard", "--deduplicate", cwd=root))
    return Files([path for path in listed if is_file(root / path)], [])


def staged_files(root: Path) -> Files:
    present = paths(git(*DIFF_CHANGES, "--cached", "--diff-filter=d", cwd=root))
    deleted = paths(git(*DIFF_CHANGES, "--cached", "--diff-filter=D", cwd=root))
    return Files([path for path in present if is_file(root / path)], deleted)


def is_file(path: Path) -> bool:
    return os.path.lexists(path) and (path.is_symlink() or not path.is_dir())


def select(config: Config, files: Files, root: Path, *, fixing: bool, slow: bool) -> tuple[list[Task], list[Check]]:
    tasks, skipped = [], []
    for check in config.checks:
        if check.slow and not slow:
            continue
        candidates = all_files(root) if check.builtin in WHOLE_REPO else files
        matched = matching(check, candidates.present, config)
        triggered = matched or (not check.pass_files and matching(check, files.deleted, config))
        if triggered or (check.files is None and not check.pass_files):
            tasks.append(Task(check, matched, fixing and check.can_fix))
        else:
            skipped.append(check)
    return tasks, skipped


def matching(check: Check, files: list[str], config: Config) -> list[str]:
    allowed = [file for file in files if not (config.exclude and config.exclude.search(file))]
    own = files_of(check.project, allowed, config.projects)
    return [file for file in own if check.files is None or check.files.search(file)]
