import os
import signal
import subprocess
import sys
import time
from pathlib import Path

RUNNER = Path(sys.executable).with_name("coatrun")

FIX = """\
import pathlib, sys
check = "--check" in sys.argv
bad = [p for p in map(pathlib.Path, sys.argv[1:]) if p.is_file() and b"BAD" in p.read_bytes()]
for path in bad:
    print("fixing", path)
    if not check:
        path.write_bytes(path.read_bytes().replace(b"BAD", b"GOOD"))
sys.exit(check and bool(bad))
"""
SEE = """\
import pathlib, sys
log = pathlib.Path(sys.argv[1])
for name in sys.argv[2:]:
    target = log / "seen" / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(pathlib.Path(name).read_bytes())
tree = sorted(str(p) for p in pathlib.Path(".").rglob("*") if ".git" not in p.parts and p.is_file())
(log / "tree").write_text("\\n".join(tree))
"""
WAIT = """\
import pathlib, sys, time
if (pathlib.Path(sys.argv[1]) / "wait").exists():
    (pathlib.Path(sys.argv[1]) / "started").touch()
    time.sleep(60)
"""
CHECKS = """\
[[check]]
name = "fixer"
run = "{python} {tools}/fix.py --check"
fix = "{python} {tools}/fix.py"
pass_files = true

[[check]]
name = "see"
run = "{python} {tools}/see.py {log}"
pass_files = true

[[check]]
name = "wait"
run = "{python} {tools}/wait.py {log}"
"""
PREK = """\
[[repos]]
repo = "local"
[[repos.hooks]]
id = "fixer"
name = "fixer"
language = "system"
entry = "{python} {tools}/fix.py"
priority = 0
[[repos.hooks]]
id = "see"
name = "see"
language = "system"
entry = "{python} {tools}/see.py {log}"
priority = 1
require_serial = true
[[repos.hooks]]
id = "wait"
name = "wait"
language = "system"
entry = "{python} {tools}/wait.py {log}"
priority = 1
always_run = true
pass_filenames = false
"""


class Repo:
    def __init__(self, folder: Path, tool: str = "own") -> None:
        self.tool = tool
        self.path = folder / "repo"
        self.log = folder / "log"
        self.tools = folder / "tools"
        self.prek_home = folder / "prek-home"
        for path in (self.path, self.log, self.tools):
            path.mkdir(parents=True)
        for name, text in (("fix.py", FIX), ("see.py", SEE), ("wait.py", WAIT)):
            (self.tools / name).write_text(text)
        self.environment = {name: value for name, value in os.environ.items() if not name.startswith(("GIT_", "PREK_"))}
        self.environment |= {"GIT_CONFIG_GLOBAL": "/dev/null", "PREK_HOME": str(self.prek_home), "NO_COLOR": "1"}
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "test")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "commit.gpgsign", "false")

    def set_up(self, *, commit: bool = True) -> None:
        values = {"python": sys.executable, "tools": self.tools, "log": self.log}
        if self.tool != "prek":
            self.write("checks.toml", CHECKS.format(**values))
        if self.tool == "prek":
            self.write("prek.toml", PREK.format(**values))
        if self.tool == "own":
            self.run([str(RUNNER), "install"])
        elif self.tool == "hybrid":
            self.run([str(RUNNER), "install-prek"])
        else:
            command = "uvx --from prek==0.6.2 prek"
            self.run([*command.split(), "install", "--hook-command", command])
        if commit:
            self.git("add", ".")
            self.git("commit", "-q", "--no-verify", "-m", "set up")

    def run(self, command: list[str], *, check: bool = True, cwd: Path | None = None) -> subprocess.CompletedProcess:
        result = subprocess.run(
            command, cwd=cwd or self.path, env=self.environment, capture_output=True, text=True, check=False
        )
        if check and result.returncode:
            raise AssertionError(f"{command}\n{result.stdout}\n{result.stderr}")
        return result

    def git(self, *arguments: str, check: bool = True) -> str:
        return self.run(["git", *arguments], check=check).stdout

    def coatrun(self, *arguments: str) -> subprocess.CompletedProcess:
        return self.run([str(RUNNER), *arguments], check=False)

    def commit(self, *arguments: str) -> tuple[bool, str]:
        result = self.run(["git", "commit", "-m", "change", *arguments], check=False)
        return result.returncode == 0, result.stdout + result.stderr

    def write(self, name: str, content: str | bytes) -> None:
        path = self.path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode() if isinstance(content, str) else content)

    def read(self, name: str) -> str | None:
        path = self.path / name
        return path.read_bytes().decode() if path.exists() else None

    def seen(self, name: str) -> str | None:
        path = self.log / "seen" / name
        return path.read_bytes().decode() if path.exists() else None

    def tree_seen(self) -> list[str]:
        return (self.log / "tree").read_text().splitlines()

    def interrupt_commit(self, number: signal.Signals, *, only_runner: bool = False) -> str:
        (self.log / "wait").touch()
        process = subprocess.Popen(
            ["git", "commit", "-m", "change"],
            cwd=self.path,
            env=self.environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            process_group=0,
        )
        wait_until((self.log / "started").exists)
        if only_runner:
            for pid in runner_processes(process.pid):
                os.kill(pid, number)
        else:
            os.killpg(process.pid, number)
        output, _ = process.communicate()
        (self.log / "wait").unlink()
        (self.log / "started").unlink()
        return output


def runner_processes(parent: int) -> list[int]:
    listing = subprocess.run(["ps", "-axo", "pid=,ppid=,command="], capture_output=True, text=True, check=True).stdout
    rows = [line.split(None, 2) for line in listing.splitlines()]
    found, queue = [], [parent]
    while queue:
        current = queue.pop()
        for pid, ppid, command in rows:
            if int(ppid) == current:
                queue.append(int(pid))
                if "wait.py" not in command:
                    found.append(int(pid))
    return found


def wait_until(condition: object, seconds: float = 20) -> None:
    deadline = time.monotonic() + seconds
    while not condition():
        if time.monotonic() > deadline:
            raise AssertionError("timed out")
        time.sleep(0.02)
