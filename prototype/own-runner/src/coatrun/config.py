import re
import shlex
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from coatrun.file_checks import FILE_CHECKS, FIXERS

CONFIG = "checks.toml"
TEST = "test"

type Table = dict[str, Any]


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Check:
    name: str
    project: str | None = None
    run: tuple[str, ...] = ()
    fix: tuple[str, ...] = ()
    builtin: str | None = None
    files: re.Pattern[str] | None = None
    pass_files: bool = False
    slow: bool = False
    after: tuple[str, ...] = ()
    is_test: bool = False

    @property
    def can_fix(self) -> bool:
        return bool(self.fix) or self.builtin in FIXERS


@dataclass(frozen=True)
class Config:
    checks: tuple[Check, ...]
    projects: tuple[str, ...]
    exclude: re.Pattern[str] | None


def load(root: Path) -> Config:
    try:
        raw = tomllib.loads((root / CONFIG).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ConfigError(f"no {CONFIG} in {root}") from None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise ConfigError(f"{CONFIG} is not valid TOML: {error}") from error
    reject_unknown(raw, {"exclude", "check", "test", "project"}, CONFIG)
    checks = parse_checks(raw, None)
    projects = []
    for table in raw.get("project", []):
        reject_unknown(table, {"path", "check", "test"}, "a project")
        path = expect(table.get("path"), str, "path of a project")
        if not (root / path).is_dir():
            raise ConfigError(f"project {path!r} is not a folder")
        projects.append(path)
        checks += parse_checks(table, path)
    validate_order(checks)
    return Config(tuple(checks), tuple(projects), pattern(raw.get("exclude"), "exclude"))


def parse_checks(table: Table, project: str | None) -> list[Check]:
    checks = [parse_check(entry, project) for entry in table.get("check", [])]
    if TEST in table:
        reject_unknown(table[TEST], {"run"}, TEST)
        test = parse_check({"name": TEST, "slow": True, **table[TEST]}, project)
        checks.append(replace(test, is_test=True))
    return checks


def parse_check(table: Table, project: str | None) -> Check:
    name = expect(table.get("name"), str, "name of a check")
    where = f"check {name!r}"
    reject_unknown(table, {"name", "run", "fix", "builtin", "files", "pass_files", "slow", "after"}, where)
    builtin = table.get("builtin")
    if builtin is not None and builtin not in FILE_CHECKS:
        raise ConfigError(f"{where} has an unknown builtin {builtin!r}, known: {', '.join(FILE_CHECKS)}")
    if (builtin is None) == ("run" not in table):
        raise ConfigError(f"{where} needs either run or builtin")
    prefix = f"{project}: " if project else ""
    return Check(
        name=prefix + name,
        project=project,
        run=parse_command(table.get("run", ""), where),
        fix=parse_command(table.get("fix", ""), where),
        builtin=builtin,
        files=pattern(table.get("files"), where),
        pass_files=expect(table.get("pass_files", builtin is not None), bool, f"pass_files of {where}"),
        slow=expect(table.get("slow", False), bool, f"slow of {where}"),
        after=tuple(prefix + other for other in expect(table.get("after", []), list, f"after of {where}")),
    )


def parse_command(command: object, where: str) -> tuple[str, ...]:
    try:
        return tuple(shlex.split(expect(command, str, f"command of {where}")))
    except ValueError as error:
        raise ConfigError(f"{where} can't be parsed: {error}") from error


def pattern(value: object, where: str) -> re.Pattern[str] | None:
    if value is None:
        return None
    try:
        return re.compile(expect(value, str, f"pattern of {where}"))
    except re.error as error:
        raise ConfigError(f"{where} has a broken pattern: {error}") from error


def expect[T](value: object, kind: type[T], what: str) -> T:
    if not isinstance(value, kind):
        raise ConfigError(f"{what} must be a {kind.__name__}")
    return value


def reject_unknown(table: Table, known: Iterable[str], where: str) -> None:
    if unknown := table.keys() - set(known):
        raise ConfigError(f"{where} has unknown keys: {', '.join(sorted(unknown))}")


def validate_order(checks: list[Check]) -> None:
    earlier: dict[str, Check] = {}
    for check in checks:
        if check.name in earlier:
            raise ConfigError(f"two checks are named {check.name!r}")
        for name in check.after:
            if name not in earlier:
                raise ConfigError(f"check {check.name!r} runs after {name!r}, which must be listed before it")
            if check.can_fix and not earlier[name].can_fix:
                raise ConfigError(f"check {check.name!r} can fix files, so it can't wait for {name!r}, which can't")
        earlier[check.name] = check
