import signal
import sys
import tempfile
import time
from pathlib import Path

from scenario import Repo

STUBBORN = """\
import pathlib, signal, sys, time
for number in (signal.SIGINT, signal.SIGTERM):
    signal.signal(number, signal.SIG_IGN)
path = pathlib.Path(sys.argv[-1])
content = path.read_text()
pathlib.Path("{log}/started").touch()
time.sleep(1)
path.write_text(content.replace("line 1\\n", "GOOD\\n"))
"""
LINES = "".join(f"line {number}\n" for number in range(1, 21))


def partial(repo: Repo) -> dict:
    repo.write("a.txt", LINES)
    repo.git("add", "a.txt")
    edited = LINES + "unstaged\n"
    repo.write("a.txt", edited)
    done, _ = repo.commit()
    return {"committed": done, "saw staged": repo.seen("a.txt") == LINES, "edit kept": repo.read("a.txt") == edited}


def deleted_on_disk(repo: Repo) -> dict:
    repo.write("a.txt", LINES)
    repo.git("add", "a.txt")
    (repo.path / "a.txt").unlink()
    done, _ = repo.commit()
    return {"committed": done, "saw staged": repo.seen("a.txt") == LINES, "still deleted": repo.read("a.txt") is None}


def staged_deletion(repo: Repo) -> dict:
    repo.write("a.txt", LINES)
    repo.git("add", "a.txt")
    repo.commit()
    repo.git("rm", "-q", "a.txt")
    (repo.log / "tree").unlink()
    done, _ = repo.commit()
    ran = (repo.log / "tree").exists()
    return {"committed": done, "file check ran": ran, "deleted": "a.txt" not in repo.git("ls-files")}


def rename(repo: Repo) -> dict:
    repo.write("a.txt", LINES)
    repo.git("add", "a.txt")
    repo.commit()
    repo.git("mv", "a.txt", "b.txt")
    repo.write("b.txt", LINES + "unstaged\n")
    done, _ = repo.commit()
    kept = repo.read("b.txt") == LINES + "unstaged\n"
    return {"committed": done, "saw staged": repo.seen("b.txt") == LINES, "edit kept": kept}


def spaces(repo: Repo) -> dict:
    name = 'folder one/it\'s a "file" é.txt'
    repo.write(name, LINES)
    repo.git("add", ".")
    repo.write(name, LINES + "unstaged\n")
    done, _ = repo.commit()
    kept = repo.read(name) == LINES + "unstaged\n"
    return {"committed": done, "saw staged": repo.seen(name) == LINES, "edit kept": kept}


def untracked(repo: Repo) -> dict:
    repo.write("a.txt", LINES)
    repo.git("add", "a.txt")
    repo.write("new.txt", "untracked\n")
    done, _ = repo.commit()
    return {
        "committed": done,
        "on disk during checks": "new.txt" in repo.tree_seen(),
        "kept": repo.read("new.txt") == "untracked\n",
    }


def intent_to_add(repo: Repo) -> dict:
    repo.write("a.txt", LINES)
    repo.git("add", "a.txt")
    repo.write("new.txt", "intent\n")
    repo.git("add", "-N", "new.txt")
    done, _ = repo.commit()
    return {
        "committed": done,
        "passed to checks": repo.seen("new.txt") is not None,
        "kept": repo.read("new.txt") == "intent\n",
        "still marked": repo.git("status", "--porcelain", "new.txt").startswith(" A"),
    }


def fix_case(repo: Repo, staged_line: int, edited_line: int) -> dict:
    lines = LINES.splitlines(keepends=True)
    lines[staged_line] = "BAD\n"
    repo.write("a.txt", "".join(lines))
    repo.write("other.txt", "BAD\n")
    repo.git("add", ".")
    lines[edited_line] = lines[edited_line].strip() + " unstaged\n"
    edited = "".join(lines)
    repo.write("a.txt", edited)
    done, _ = repo.commit()
    after = repo.read("a.txt") or ""
    return {
        "committed": done,
        "edit kept": "unstaged" in after,
        "fix kept": "GOOD" in after,
        "fix kept in the other file": repo.read("other.txt") == "GOOD\n",
        "fix unstaged": "GOOD" not in repo.git("diff", "--cached"),
    }


def fix_far(repo: Repo) -> dict:
    return fix_case(repo, 2, 15)


def fix_near(repo: Repo) -> dict:
    return fix_case(repo, 5, 7)


def fix_same_line(repo: Repo) -> dict:
    return fix_case(repo, 5, 5)


def interrupted(repo: Repo, number: signal.Signals, *, only_runner: bool = False) -> dict:
    repo.write("a.txt", LINES)
    repo.git("add", "a.txt")
    edited = LINES + "unstaged\n"
    repo.write("a.txt", edited)
    repo.interrupt_commit(number, only_runner=only_runner)
    at_once = repo.read("a.txt") == edited
    time.sleep(3)
    left = repo.run(["pgrep", "-f", f"wait.py {repo.log}"], check=False).stdout.split()
    result = {
        "edit back at once": at_once,
        "edit back after 3 s": repo.read("a.txt") == edited,
        "children left": len(left),
    }
    result["committed"] = "change" in repo.git("log", "--format=%s")
    if not result["edit back after 3 s"]:
        done, output = repo.commit()
        result["next commit restores"] = repo.read("a.txt") == edited
        result["saved copy"] = [str(p.relative_to(repo.prek_home)) for p in repo.prek_home.glob("patches/*")]
        result["next commit"] = done, output.splitlines()[:2]
    return result


def stubborn_fixer(repo: Repo) -> dict:
    (repo.tools / "fix.py").write_text(STUBBORN.format(log=repo.log))
    repo.write("a.txt", LINES)
    repo.git("add", "a.txt")
    edited = LINES + "unstaged\n"
    repo.write("a.txt", edited)
    repo.interrupt_commit(signal.SIGINT)
    time.sleep(3)
    after = repo.read("a.txt") or ""
    return {"edit kept": "unstaged" in after, "fix kept": "GOOD" in after}


def ctrl_c(repo: Repo) -> dict:
    return interrupted(repo, signal.SIGINT)


def kill_9(repo: Repo) -> dict:
    return interrupted(repo, signal.SIGKILL, only_runner=True)


def merge(repo: Repo) -> dict:
    repo.write("a.txt", LINES)
    repo.git("add", ".")
    repo.commit()
    repo.git("checkout", "-q", "-b", "side")
    repo.write("a.txt", LINES.replace("line 5\n", "side\n"))
    repo.write("clean.txt", "from side\n")
    repo.git("add", ".")
    repo.commit()
    repo.git("checkout", "-q", "main")
    repo.write("a.txt", LINES.replace("line 5\n", "main\n"))
    repo.git("add", ".")
    repo.commit()
    repo.git("merge", "side", check=False)
    resolved = LINES.replace("line 5\n", "both\n")
    repo.write("a.txt", resolved)
    repo.git("add", ".")
    repo.write("a.txt", resolved + "unstaged\n")
    (repo.log / "seen" / "clean.txt").unlink()
    done, _ = repo.commit()
    return {
        "committed": done,
        "two parents": len(repo.git("log", "-1", "--format=%P").split()) == 2,
        "saw staged": repo.seen("a.txt") == resolved,
        "checked the cleanly merged file": repo.seen("clean.txt") is not None,
        "edit kept": repo.read("a.txt") == resolved + "unstaged\n",
    }


def linked_worktree(repo: Repo) -> dict:
    main = repo.path
    repo.git("worktree", "add", "-q", "../linked")
    repo.path = main.with_name("linked")
    return partial(repo)


def first_commit(repo: Repo) -> dict:
    return partial(repo)


def saved_during_commit(repo: Repo) -> dict:
    repo.write("a.txt", LINES)
    repo.git("add", "a.txt")
    repo.write("a.txt", LINES + "unstaged\n")
    newer = LINES + "unstaged and newer\n"
    (repo.tools / "see.py").write_text(f"open({str(repo.path / 'a.txt')!r}, 'w').write({newer!r})")
    repo.commit()
    others = [path for path in repo.path.rglob("a.txt") if path.parent != repo.path]
    copies = [*others, *repo.prek_home.glob("patches/*")]
    return {
        "newer save on disk": repo.read("a.txt") == newer,
        "a copy of it": any("newer" in path.read_text() for path in copies),
    }


def commit_all(repo: Repo) -> dict:
    repo.write("a.txt", LINES)
    repo.git("add", "a.txt")
    repo.write("a.txt", LINES + "more\n")
    done, _ = repo.commit("-a")
    return {"committed": done, "saw all": repo.seen("a.txt") == LINES + "more\n"}


def commit_one_path(repo: Repo) -> dict:
    repo.write("a.txt", LINES)
    repo.write("b.txt", LINES)
    repo.git("add", ".")
    repo.commit()
    repo.write("a.txt", LINES + "a\n")
    repo.write("b.txt", LINES + "staged\n")
    repo.git("add", "b.txt")
    repo.write("b.txt", LINES + "staged\nunstaged\n")
    done, _ = repo.commit("a.txt")
    return {
        "committed": done,
        "saw a": repo.seen("a.txt") == LINES + "a\n",
        "edit kept": repo.read("b.txt") == LINES + "staged\nunstaged\n",
        "b still staged": repo.git("show", ":b.txt") == LINES + "staged\n",
    }


def crlf(repo: Repo) -> dict:
    repo.write(".gitattributes", "*.txt text eol=crlf\n")
    windows = LINES.replace("\n", "\r\n")
    repo.write("a.txt", windows)
    repo.git("add", ".")
    edited = windows + "unstaged\r\nmixed\n"
    repo.write("a.txt", edited)
    done, _ = repo.commit()
    return {
        "committed": done,
        "saw staged": repo.seen("a.txt") == windows,
        "edit kept exactly": repo.read("a.txt") == edited,
    }


def mode_and_binary(repo: Repo) -> dict:
    repo.write("a.bin", b"\0\1\2")
    repo.write("s.sh", "#!/bin/sh\n")
    repo.git("add", ".")
    repo.write("a.bin", b"\0\3\4\5")
    (repo.path / "s.sh").chmod(0o755)
    done, _ = repo.commit()
    kept = (repo.path / "a.bin").read_bytes() == b"\0\3\4\5" and (repo.path / "s.sh").stat().st_mode & 0o111 != 0
    return {"committed": done, "saw staged": repo.seen("a.bin") == "\0\1\2", "edits kept": kept}


def file_became_folder(repo: Repo) -> dict:
    repo.write("a", LINES)
    repo.git("add", ".")
    (repo.path / "a").unlink()
    repo.write("a/precious.txt", "untracked\n")
    done, output = repo.commit()
    return {
        "committed": done,
        "untracked file kept": repo.read("a/precious.txt") == "untracked\n",
        "says": output.strip().splitlines()[-1][:110],
    }


def edited_list(repo: Repo) -> dict:
    name = "prek.toml" if repo.tool == "prek" else "checks.toml"
    repo.write("a.txt", LINES)
    repo.git("add", "a.txt")
    repo.write(name, (repo.read(name) or "") + "\n# unstaged\n")
    done, output = repo.commit()
    return {"committed": done, "says": output.strip().splitlines()[-1][:110] if not done else ""}


CASES = [
    partial,
    deleted_on_disk,
    staged_deletion,
    rename,
    spaces,
    untracked,
    intent_to_add,
    fix_far,
    fix_near,
    fix_same_line,
    ctrl_c,
    stubborn_fixer,
    kill_9,
    merge,
    linked_worktree,
    first_commit,
    saved_during_commit,
    commit_all,
    commit_one_path,
    crlf,
    mode_and_binary,
    file_became_folder,
    edited_list,
]


def main() -> None:
    wanted = sys.argv[1:]
    for case in CASES:
        if wanted and case.__name__ not in wanted:
            continue
        print(case.__name__)
        for tool in ("own", "hybrid", "prek"):
            with tempfile.TemporaryDirectory() as folder:
                repo = Repo(Path(folder).resolve(), tool)
                repo.set_up(commit=case is not first_commit)
                print(f"  {tool:<7}", case(repo))


if __name__ == "__main__":
    main()
