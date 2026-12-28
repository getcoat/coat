import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
from scenario import RUNNER, Repo, wait_until

JUST = ["uvx", "--from", "rust-just==1.60.0", "just"]


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    return Repo(tmp_path)


def script(repo: Repo, name: str, code: str) -> str:
    (repo.tools / name).write_text(code)
    return f"{sys.executable} {repo.tools / name}"


def checks(repo: Repo, *tables: str) -> None:
    repo.write("checks.toml", "\n".join(f"[[check]]\n{table}\n" for table in tables))


def test_every_failure_is_named_and_a_missing_program_stops_nothing(repo: Repo) -> None:
    fail = script(repo, "fail.py", "import sys; print('from', sys.argv[1]); sys.exit(3)")
    checks(
        repo,
        f'name = "one"\nrun = "{fail} one"',
        'name = "gone"\nrun = "no-such-program"',
        f'name = "two"\nrun = "{fail} two"',
        'name = "fine"\nrun = "true"',
    )
    result = repo.coatrun("check")
    assert result.returncode == 1
    assert "from one" in result.stdout
    assert "from two" in result.stdout
    assert "could not run no-such-program: No such file or directory" in result.stdout
    failed = result.stdout.splitlines()[-1]
    assert failed.startswith("3 of 4 checks did not pass")
    assert all(name in failed for name in ("one", "two", "gone"))


def test_parallel_output_is_not_mixed(repo: Repo) -> None:
    code = "import sys, time\nfor n in range(5): print(sys.argv[1], n, flush=True); time.sleep(0.05)\nsys.exit(1)"
    talk = script(repo, "talk.py", code)
    checks(repo, *(f'name = "{name}"\nrun = "{talk} {name}"' for name in "abcd"))
    started = time.monotonic()
    lines = [line for line in repo.coatrun("check").stdout.splitlines() if line[-1:].isdigit() and len(line) == 3]
    assert time.monotonic() - started < 0.9
    assert len(lines) == 20
    assert all(len({line[0] for line in lines[start : start + 5]}) == 1 for start in range(0, 20, 5))


def test_after_waits_even_for_a_failed_check(repo: Repo) -> None:
    first = script(repo, "first.py", f"import time; time.sleep(.3); open('{repo.log}/x', 'w'); raise SystemExit(1)")
    second = script(repo, "second.py", f"open('{repo.log}/x')")
    checks(repo, f'name = "first"\nrun = "{first}"', f'name = "second"\nrun = "{second}"\nafter = ["first"]')
    result = repo.coatrun("check", "--json")
    report = json.loads(result.stdout)
    assert {check["name"]: check["status"] for check in report["checks"]} == {"first": "failed", "second": "passed"}
    assert report["exit_code"] == result.returncode == 1


def test_check_changes_nothing_and_fix_runs_in_order(repo: Repo) -> None:
    log = script(repo, "log.py", f"import sys; open('{repo.log}/order', 'a').write(sys.argv[1])")
    repo.write("a.txt", "spaces  \n\n\n")
    checks(
        repo,
        'name = "spaces"\nbuiltin = "trailing-spaces"',
        f'name = "one"\nrun = "false"\nfix = "{log} 1"',
        f'name = "two"\nrun = "false"\nfix = "{log} 2"',
        'name = "newline"\nbuiltin = "final-newline"',
    )
    assert repo.coatrun("check").returncode == 1
    assert repo.read("a.txt") == "spaces  \n\n\n"
    assert repo.coatrun("fix").returncode == 0
    assert repo.read("a.txt") == "spaces\n"
    assert (repo.log / "order").read_text() == "12"


def test_files_patterns_and_untracked_files(repo: Repo) -> None:
    show = script(repo, "show.py", "import sys; print(sorted(sys.argv[1:])); sys.exit(1)")
    repo.write("a.py", "")
    repo.write("b.txt", "")
    repo.write("skip/c.py", "")
    repo.write(".gitignore", "ignored.py\n")
    repo.write("ignored.py", "")
    checks(
        repo,
        f'name = "with"\nrun = "{show}"\nfiles = "\\\\.py$"\npass_files = true',
        f'name = "without"\nrun = "{show}"\nfiles = "\\\\.py$"',
        f'name = "nothing"\nrun = "{show}"\nfiles = "\\\\.rs$"',
    )
    repo.write("checks.toml", 'exclude = "^skip/"\n' + (repo.read("checks.toml") or ""))
    output = repo.coatrun("check").stdout
    assert "['a.py']" in output
    assert "[]" in output
    assert "skipped        nothing" in output


def test_a_deleted_file_starts_checks_of_the_whole_repo(repo: Repo) -> None:
    repo.write("a.py", "")
    checks(repo, 'name = "types"\nrun = "false"\nfiles = "[.]py$"', 'name = "other"\nrun = "false"\nfiles = "md$"')
    repo.git("add", ".")
    repo.git("commit", "-q", "-m", "first")
    repo.git("rm", "-q", "a.py")
    assert repo.coatrun("commit").stdout.endswith("1 of 1 checks did not pass: types\n")


def test_many_files_are_split_into_batches(repo: Repo) -> None:
    count = script(repo, "count.py", "import sys; print(len(sys.argv) - 1); sys.exit(1)")
    for number in range(1200):
        repo.write(f"{'long' * 50}/{number}.py", "")
    checks(repo, f'name = "count"\nrun = "{count}"\nfiles = "py$"\npass_files = true')
    counts = [int(line) for line in repo.coatrun("check").stdout.splitlines() if line.isdigit()]
    assert len(counts) > 1
    assert sum(counts) == 1200


def test_projects_run_in_their_own_folder(repo: Repo) -> None:
    show = script(repo, "show.py", "import os, sys; print(os.path.basename(os.getcwd()), sys.argv[1:]); sys.exit(1)")
    repo.write("app/a.py", "")
    repo.write("app/lib/b.py", "")
    check = f'name = "show"\nrun = "{show}"\nfiles = "py$"\npass_files = true'
    projects = (f'[[project]]\npath = "{path}"\n[[project.check]]\n{check}\n' for path in ("app", "app/lib"))
    repo.write("checks.toml", "\n".join(projects))
    result = repo.coatrun("check")
    assert "app ['a.py']" in result.stdout
    assert "lib ['b.py']" in result.stdout
    assert "app/lib: show" in result.stdout


def test_arguments_reach_the_tests(repo: Repo) -> None:
    show = script(repo, "show.py", "import sys; print(sys.argv[1:]); sys.exit(5)")
    repo.write("checks.toml", f'[test]\nrun = "{show}"\n')
    result = repo.coatrun("test", "-k", "foo bar", "--json")
    assert "['-k', 'foo bar', '--json']" in result.stdout
    assert result.returncode == 5


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ('[[check]]\nname = "a"', "needs either run or builtin"),
        ('[[check]]\nname = "a"\nrun = "x"\nfile = "y"', "unknown keys: file"),
        ('[[check]]\nname = "a"\nrun = "x"\nafter = ["b"]', "must be listed before it"),
        ('[[check]]\nname = "a"\nrun = "x"\nfiles = "("', "broken pattern"),
        ('[[check]]\nname = "a"\nbuiltin = "x"', "unknown builtin"),
        ("check =", "not valid TOML"),
    ],
)
def test_broken_list(repo: Repo, text: str, message: str) -> None:
    repo.write("checks.toml", text)
    result = repo.coatrun("check")
    assert result.returncode == 2
    assert message in result.stderr


def test_ctrl_c_kills_children_that_ignore_it(repo: Repo) -> None:
    code = (
        "import signal, subprocess, sys, time\n"
        "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
        "if len(sys.argv) < 3: subprocess.Popen([sys.executable, *sys.argv, 'child'])\n"
        f"open('{repo.log}/started', 'w')\ntime.sleep(60)"
    )
    stubborn = script(repo, "stubborn.py", code)
    checks(
        repo, f'name = "stubborn"\nrun = "{stubborn} x"', 'name = "never"\nrun = "touch never"\nafter = ["stubborn"]'
    )
    process = subprocess.Popen(
        [RUNNER, "check"], cwd=repo.path, env=repo.environment, process_group=0, stdout=subprocess.DEVNULL
    )
    wait_until((repo.log / "started").exists)
    time.sleep(0.2)
    os.killpg(process.pid, signal.SIGINT)
    assert process.wait(10) == 130
    assert not subprocess.run(["pgrep", "-f", repo.tools / "stubborn.py"], capture_output=True, check=False).stdout
    assert repo.read("never") is None


def test_hook_respects_other_hooks(repo: Repo) -> None:
    repo.write(".git/hooks/pre-commit", "#!/bin/sh\n")
    assert "wasn't installed by coat" in repo.coatrun("install").stderr
    repo.git("config", "core.hooksPath", "own-hooks")
    assert repo.coatrun("install").returncode == 0
    assert repo.coatrun("install").returncode == 0
    checks(repo, 'name = "no"\nrun = "false"')
    repo.git("add", ".")
    assert repo.commit()[0] is False
    (repo.path.parent / "global").write_text("[core]\nhooksPath = /somewhere\n")
    repo.environment["GIT_CONFIG_GLOBAL"] = str(repo.path.parent / "global")
    repo.git("config", "--unset", "core.hooksPath")
    assert "global git config" in repo.coatrun("install").stderr


def test_vendored_copy_works_without_the_package(repo: Repo) -> None:
    repo.write("a.txt", "spaces  \n")
    checks(repo, 'name = "spaces"\nbuiltin = "trailing-spaces"', 'name = "other"\nrun = "false"')
    repo.coatrun("vendor")
    python = shutil.which("python3", path="/opt/homebrew/bin:/usr/local/bin:/usr/bin") or ""
    result = repo.run([python, "-S", ".coat", "check"], check=False)
    assert result.returncode == 1
    assert "2 of 2 checks did not pass" in result.stdout


def test_justfiles(repo: Repo) -> None:
    show = script(repo, "show.py", "import sys; print('got', sys.argv[1:]); sys.exit(1)")
    repo.write("a.py", "spaces  \n")
    checks(
        repo,
        f'name = "show it"\nrun = "{show}"\nfiles = "\\\\.py$"\npass_files = true',
        'name = "spaces"\nbuiltin = "trailing-spaces"',
    )
    repo.write("checks.toml", f'exclude = "^[.]coat/"\n{repo.read("checks.toml")}\n[test]\nrun = "{show}"\n')
    repo.write("justfile", "mod coat 'coat.just'\n")
    repo.coatrun("vendor")
    for kind in ("justfile", "justfile-full"):
        repo.coatrun(kind)
        result = repo.run([*JUST, "coat", "check"], check=False)
        assert result.returncode
        assert "got ['a.py']" in result.stdout
        assert "a.py: has trailing spaces" in result.stdout
        assert "got ['-k', 'a b']" in repo.run([*JUST, "coat", "test", "-k", "a b"], check=False).stdout
