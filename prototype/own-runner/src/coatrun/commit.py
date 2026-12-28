import contextlib
import fcntl
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Generator
from pathlib import Path

from coatrun.git import git, git_dir, paths
from coatrun.selection import DIFF_CHANGES

type Content = tuple[str, object] | None


class CommitError(Exception):
    pass


class AnotherRunError(CommitError):
    pass


class HiddenEdits:
    def __init__(self, root: Path, backup: Path) -> None:
        self.root = root
        self.backup = backup
        self.edited = backup / "edited"
        self.staged = backup / "staged"
        self.dropped = backup / "dropped"
        self.list = backup / "paths"

    def hide(self, files: list[str]) -> None:
        self.refuse_folder_swaps(files)
        for file in files:
            if os.path.lexists(self.root / file):
                copy(self.root / file, self.edited / file)
        listed = b"\0".join(os.fsencode(file) for file in files)
        git("checkout-index", "-z", "--stdin", f"--prefix={self.staged}/", cwd=self.root, stdin=listed)
        self.list.write_bytes(listed)
        for file in files:
            copy(self.staged / file, self.root / file)

    def refuse_folder_swaps(self, files: list[str]) -> None:
        for file in files:
            path = self.root / file
            folders = [self.root / parent for parent in Path(file).parents]
            blocked = any(folder.is_symlink() or (folder.exists() and not folder.is_dir()) for folder in folders[:-1])
            if blocked or (path.is_dir() and not path.is_symlink()):
                raise CommitError(f"{file} is staged as a file, but on disk a folder and a file swapped places there")

    def restore(self) -> None:
        dropped = [file for file in self.files() if not self.restore_file(file)]
        if dropped:
            tell(
                f"These files changed during the commit where you have unstaged edits: {', '.join(dropped)}. "
                f"Your edits were kept, the other version is in {self.keep() / self.dropped.name}"
            )
        else:
            shutil.rmtree(self.backup)

    def restore_file(self, file: str) -> bool:
        current, staged, edited = self.root / file, self.staged / file, self.edited / file
        if read(current) == read(edited):
            return True
        merged = None
        fixed = read(current) != read(staged)
        if fixed:
            merged = merge(edited, staged, current)
            if merged is None and os.path.lexists(current):
                copy(current, self.dropped / file)
        if os.path.lexists(edited):
            copy(edited, current)
        else:
            current.unlink(missing_ok=True)
            with contextlib.suppress(OSError):
                current.parent.rmdir()
        if merged is not None:
            current.write_bytes(merged)
        return not fixed or merged is not None

    def recover(self) -> None:
        untouched = True
        for file in self.files():
            content = read(self.root / file)
            if content == read(self.staged / file):
                self.restore_file(file)
            elif content != read(self.edited / file):
                untouched = False
        if untouched:
            shutil.rmtree(self.backup)
            tell("Restored unstaged edits which an interrupted commit had hidden")
        else:
            tell(
                "An interrupted commit had hidden your unstaged edits, and the files changed since. "
                f"Nothing was overwritten, the edits are in {self.keep() / self.edited.name}"
            )

    def keep(self) -> Path:
        return self.backup.rename(self.backup.with_name(f"kept-{self.backup.name}"))

    def files(self) -> list[str]:
        return paths(self.list.read_bytes()) if self.list.exists() else []


def tell(message: str) -> None:
    print(message, file=sys.stderr)


def copy(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.unlink(missing_ok=True)
    shutil.copy2(source, target, follow_symlinks=False)


def read(path: Path) -> Content:
    if path.is_symlink():
        return "link", path.readlink()
    if not path.is_file():
        return None
    return "script" if os.access(path, os.X_OK) else "file", path.read_bytes()


def merge(edited: Path, staged: Path, fixed: Path) -> bytes | None:
    if any(path.is_symlink() or not path.is_file() for path in (edited, staged, fixed)):
        return None
    result = subprocess.run(
        ["git", "merge-file", "--stdout", edited, staged, fixed],
        capture_output=True,
        check=False,
        process_group=0,
    )
    return None if result.returncode else result.stdout


@contextlib.contextmanager
def only_run(root: Path) -> Generator[Path]:
    folder = git_dir(root) / "coat"
    folder.mkdir(mode=0o700, exist_ok=True)
    with (folder / "lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise AnotherRunError("another commit is running its checks in this checkout") from None
        for backup in folder.glob("hidden-*"):
            HiddenEdits(root, backup).recover()
        yield folder


@contextlib.contextmanager
def staged_content(folder: Path, root: Path) -> Generator[None]:
    if git("ls-files", "--unmerged", cwd=root):
        raise CommitError("there are unresolved merge conflicts")
    files = paths(git(*DIFF_CHANGES, "--diff-filter=a", cwd=root))
    hidden = HiddenEdits(root, Path(tempfile.mkdtemp(prefix="hidden-", dir=folder)))
    try:
        hidden.hide(files)
        yield
    finally:
        hidden.restore()
