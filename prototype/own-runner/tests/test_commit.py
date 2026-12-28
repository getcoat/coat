from collections.abc import Callable
from pathlib import Path

import pytest
from commit_cases import CASES, LINES, first_commit
from scenario import Repo

NOT_ALL_TRUE = {
    "staged_deletion": {"file check ran": False},
    "intent_to_add": {"passed to checks": False},
    "fix_far": {"committed": False},
    "fix_near": {"committed": False},
    "fix_same_line": {"committed": False, "fix kept": False},
    "ctrl_c": {"children left": 0, "committed": False},
    "kill_9": {"edit back at once": False, "edit back after 3 s": False, "children left": 1, "committed": False},
    "saved_during_commit": {"newer save on disk": False},
    "file_became_folder": {"committed": False},
}


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.__name__)
def test_case(case: Callable[[Repo], dict], tmp_path: Path) -> None:
    repo = Repo(tmp_path)
    repo.set_up(commit=case is not first_commit)
    facts = {name: value for name, value in case(repo).items() if isinstance(value, bool | int)}
    assert facts == dict.fromkeys(facts, True) | NOT_ALL_TRUE.get(case.__name__, {})


def test_edits_made_after_a_kill_are_not_overwritten(tmp_path: Path) -> None:
    repo = Repo(tmp_path)
    repo.set_up()
    repo.write("a.txt", LINES)
    repo.git("add", "a.txt")
    repo.write("a.txt", LINES + "unstaged\n")
    repo.interrupt_commit(9, only_runner=True)
    repo.write("a.txt", LINES + "newer\n")
    _, output = repo.commit()
    assert repo.read("a.txt") == LINES + "newer\n"
    kept = next((repo.path / ".git/coat").glob("kept-*/edited/a.txt"))
    assert kept.read_text() == LINES + "unstaged\n"
    assert str(kept.parent) in output


def test_unresolved_merge_is_refused(tmp_path: Path) -> None:
    repo = Repo(tmp_path)
    repo.set_up()
    for branch in ("main", "side"):
        repo.git("checkout", "-q", "-B", branch, "main")
    repo.write("a.txt", "side\n")
    repo.git("add", ".")
    repo.commit()
    repo.git("checkout", "-q", "main")
    repo.write("a.txt", "main\n")
    repo.git("add", ".")
    repo.commit()
    repo.git("merge", "side", check=False)
    result = repo.coatrun("commit")
    assert result.returncode == 2
    assert "unresolved merge" in result.stderr
