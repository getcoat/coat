import contextlib
import os
import signal
import subprocess
import threading
import time
from collections.abc import Callable
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from coatrun.file_checks import FILE_CHECKS
from coatrun.selection import Task

ARGUMENT_CHARACTERS = 100_000
SECONDS_TO_STOP = 2
STOP_SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)
HOOK_VARIABLES = {"GIT_DIR", "GIT_WORK_TREE", "GIT_PREFIX"}

type Snapshot = Callable[[], bytes]


@dataclass(frozen=True)
class Result:
    name: str
    status: Literal["passed", "failed", "changed files", "stopped", "skipped"]
    output: str = ""
    exit_code: int | None = None
    seconds: float = 0

    @property
    def ok(self) -> bool:
        return self.status in {"passed", "skipped"}


class Processes:
    def __init__(self) -> None:
        self.stopped = False
        self._running: set[subprocess.Popen[str]] = set()
        self._lock = threading.Lock()
        for number in STOP_SIGNALS:
            signal.signal(number, self._stop)

    def run(self, command: list[str], folder: Path) -> tuple[int, str]:
        environment = {name: value for name, value in os.environ.items() if name not in HOOK_VARIABLES}
        with subprocess.Popen(
            command,
            cwd=folder,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            process_group=0,
        ) as process:
            with self._lock:
                self._running.add(process)
            if self.stopped:
                self._signal_all(signal.SIGTERM)
            output, _ = process.communicate()
            with self._lock:
                self._running.remove(process)
        return process.returncode, output

    def _stop(self, *_: object) -> None:
        if not self.stopped:
            self.stopped = True
            timer = threading.Timer(SECONDS_TO_STOP, self._signal_all, [signal.SIGKILL])
            timer.daemon = True
            timer.start()
        self._signal_all(signal.SIGTERM)

    def _signal_all(self, number: signal.Signals) -> None:
        with self._lock:
            for process in self._running:
                with contextlib.suppress(ProcessLookupError, PermissionError):
                    os.killpg(process.pid, number)


def run_tasks(
    tasks: list[Task],
    root: Path,
    processes: Processes,
    report: Callable[[Result], None],
    snapshot: Snapshot | None = None,
) -> list[Result]:
    waiting = dependencies(tasks)
    by_name = {task.check.name: task for task in tasks}
    running: dict[Future[Result], str] = {}
    results = []
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        while waiting or running:
            for name in [name for name, blockers in waiting.items() if not blockers]:
                del waiting[name]
                running[pool.submit(run_task, by_name[name], root, processes, snapshot)] = name
            finished, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in finished:
                name = running.pop(future)
                for blockers in waiting.values():
                    blockers.discard(name)
                results.append(future.result())
                report(results[-1])
    return results


def dependencies(tasks: list[Task]) -> dict[str, set[str]]:
    selected = {task.check.name for task in tasks}
    blockers = {}
    fixers: list[str] = []
    for task in tasks:
        blockers[task.check.name] = {*task.check.after} & selected | {*fixers}
        if task.fixing:
            fixers.append(task.check.name)
    for task in tasks:
        if not task.fixing:
            blockers[task.check.name] |= {*fixers}
    return blockers


def run_task(task: Task, root: Path, processes: Processes, snapshot: Snapshot | None) -> Result:
    name = task.check.name
    if processes.stopped:
        return Result(name, "stopped")
    before = snapshot() if snapshot and task.fixing else b""
    started = time.monotonic()
    exit_code, output = execute(task, root / (task.check.project or ""), processes)
    seconds = time.monotonic() - started
    if processes.stopped:
        return Result(name, "stopped", output, exit_code, seconds)
    if exit_code:
        return Result(name, "failed", output, exit_code, seconds)
    if snapshot and task.fixing and snapshot() != before:
        return Result(name, "changed files", output, exit_code, seconds)
    return Result(name, "passed", output, exit_code, seconds)


def execute(task: Task, folder: Path, processes: Processes) -> tuple[int, str]:
    if task.check.builtin:
        try:
            problems = FILE_CHECKS[task.check.builtin](folder, task.files, task.fixing)
        except OSError as error:
            return 1, str(error)
        return int(bool(problems)), "\n".join(problems)
    command = task.check.fix if task.fixing else task.check.run
    worst, outputs = 0, []
    for batch in batches(task.files) if task.check.pass_files else [[]]:
        try:
            exit_code, output = processes.run([*command, *batch], folder)
        except OSError as error:
            return 127, f"could not run {command[0]}: {error.strerror}"
        worst = worst or exit_code
        outputs.append(output)
    return worst, "".join(outputs)


def batches(files: list[str]) -> list[list[str]]:
    result: list[list[str]] = [[]]
    room = ARGUMENT_CHARACTERS
    for file in files:
        if len(file) > room:
            result.append([])
            room = ARGUMENT_CHARACTERS
        result[-1].append(file)
        room -= len(file) + 1
    return result


def run_in_foreground(command: list[str], folder: Path) -> int:
    for number in STOP_SIGNALS:
        signal.signal(number, lambda *_: None)
    try:
        return subprocess.run(command, cwd=folder, check=False).returncode
    except OSError as error:
        print(f"could not run {command[0]}: {error.strerror}")
        return 127
