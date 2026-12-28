import argparse
import contextlib
import shutil
import sys
from pathlib import Path

from coatrun import hook, justfile, prek_hook
from coatrun.commit import AnotherRunError, CommitError, only_run, staged_content
from coatrun.config import TEST, ConfigError, load
from coatrun.git import GitError, repo_root
from coatrun.hook import HookError
from coatrun.json_report import print_json
from coatrun.output import print_result, print_summary
from coatrun.running import Processes, Result, run_in_foreground, run_tasks
from coatrun.selection import all_files, select, staged_files
from coatrun.staged import changed_files, worktree_diff
from coatrun.vendored import write_vendored

RUN_COMMANDS = {
    "check": "run every fast check, without changing files",
    "fix": "run everything that can fix files, in order",
    "ci": "run every check, slow ones and tests included",
    "commit": "check the staged content, with unstaged edits hidden",
    "staged": "the same, when something else has already hidden them",
}
WRITE_COMMANDS = {
    "install": "install the commit hook",
    "install-prek": "install a commit hook through prek",
    "vendor": "copy this runner into the repo",
    "justfile": "write a justfile which calls this runner",
    "justfile-prek": "write a justfile which calls prek",
    "justfile-full": "write a justfile which has every check",
}
INTERRUPTED = 130


def main() -> int:
    try:
        root = repo_root(Path.cwd())
        if sys.argv[1:2] == [TEST]:
            return run_tests(root, sys.argv[2:])
        parser = argparse.ArgumentParser(prog="coatrun")
        commands = parser.add_subparsers(dest="command", required=True)
        commands.add_parser(TEST, help="run the tests, any arguments are passed on", add_help=False)
        for name, text in RUN_COMMANDS.items():
            commands.add_parser(name, help=text).add_argument("--json", action="store_true")
        for name, text in WRITE_COMMANDS.items():
            commands.add_parser(name, help=text)
        arguments = parser.parse_args()
        if arguments.command in WRITE_COMMANDS:
            return write(root, arguments.command)
        return run(root, arguments.command, Processes(), as_json=arguments.json)
    except (ConfigError, GitError, CommitError, HookError, OSError) as error:
        print(f"coatrun: {error}", file=sys.stderr)
        return 2


def run(root: Path, command: str, processes: Processes, *, as_json: bool) -> int:
    if command == "commit":
        with only_run(root) as folder, staged_content(folder, root):
            return run_checks(root, command, processes, as_json=as_json)
    if command != "staged":
        with contextlib.suppress(AnotherRunError), only_run(root):
            pass
    return run_checks(root, command, processes, as_json=as_json)


def run_checks(root: Path, command: str, processes: Processes, *, as_json: bool) -> int:
    staged = command in {"commit", "staged"}
    files = staged_files(root) if staged else all_files(root)
    tasks, skipped = select(load(root), files, root, fixing=staged or command == "fix", slow=command == "ci")
    if command == "fix":
        tasks = [task for task in tasks if task.fixing]
        skipped = [check for check in skipped if check.can_fix]
    results = [Result(check.name, "skipped") for check in skipped]
    report = (lambda _: None) if as_json else print_result
    for result in results:
        report(result)
    results += run_tasks(tasks, root, processes, report, (lambda: worktree_diff(root)) if staged else None)
    changed = changed_files(root) if staged else []
    exit_code = INTERRUPTED if processes.stopped else int(bool(changed) or not all(result.ok for result in results))
    if as_json:
        print_json(results, changed, exit_code)
    else:
        print_summary(results, changed)
    return exit_code


def run_tests(root: Path, arguments: list[str]) -> int:
    tests = [check for check in load(root).checks if check.is_test]
    exit_codes = [run_in_foreground([*test.run, *arguments], root / (test.project or "")) for test in tests]
    if not tests:
        raise ConfigError("there is no [test] table")
    return next((code for code in exit_codes if code), 0)


def write(root: Path, command: str) -> int:
    this = shutil.which("coatrun") or sys.argv[0]
    if command == "install":
        print(f"Installed {hook.install(root, [this, 'commit'])}")
    elif command == "install-prek":
        return prek_hook.install(root, [this, "staged"])
    elif command == "vendor":
        print(f"Wrote {write_vendored(root)}")
    elif command == "justfile":
        print(f"Wrote {justfile.write_thin(root, [this])}")
    elif command == "justfile-prek":
        print(f"Wrote {justfile.write_prek(root, load(root))}")
    else:
        print(f"Wrote {justfile.write_full(root, load(root))}")
    return 0
