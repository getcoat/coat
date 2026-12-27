import argparse
import shlex
import subprocess
import sys
import tomllib
from importlib.metadata import version
from pathlib import Path

CONFIG = "coat.toml"


class ConfigError(Exception):
    pass


def load_checks(path: Path) -> dict[str, list[str]]:
    try:
        config = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ConfigError(f"no {CONFIG} in {path.parent.resolve()}") from None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise ConfigError(f"{CONFIG} is not valid TOML: {error}") from error
    checks = config.get("checks")
    if not isinstance(checks, dict) or not checks:
        raise ConfigError(f"{CONFIG} needs a [checks] table with at least one check")
    return {name: parse_command(name, command) for name, command in checks.items()}


def parse_command(name: str, command: object) -> list[str]:
    if not isinstance(command, str):
        raise ConfigError(f"check {name!r} must be a command in quotes")
    try:
        parts = shlex.split(command)
    except ValueError as error:
        raise ConfigError(f"check {name!r} can't be parsed: {error}") from error
    if not parts:
        raise ConfigError(f"check {name!r} is empty")
    return parts


def run_check(command: list[str], root: Path) -> tuple[bool, str]:
    try:
        result = subprocess.run(  # noqa: S603
            command, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", check=False
        )
    except OSError as error:
        return False, f"could not run {command[0]}: {error.strerror}"
    return result.returncode == 0, result.stdout.rstrip()


def check(root: Path) -> int:
    failed = False
    for name, command in load_checks(root / CONFIG).items():
        passed, output = run_check(command, root)
        print(f"{'pass' if passed else 'FAIL'}  {name}", flush=True)
        if not passed:
            failed = True
            if output:
                print(output, flush=True)
    return int(failed)


def main() -> int:
    parser = argparse.ArgumentParser(prog="coat", description="Opt-in layers of code quality. Early development.")
    parser.add_argument("--version", action="version", version=f"coat {version('getcoat')}")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help=f"run every check listed in {CONFIG}")
    parser.parse_args()
    try:
        return check(Path.cwd())
    except ConfigError as error:
        print(f"coat: {error}", file=sys.stderr)
        return 2
