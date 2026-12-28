import json
import sys
from pathlib import Path

from coatrun.config import Check, Config, load

BUILTINS = {
    "merge-conflict": ("check-merge-conflict", None),
    "byte-order-mark": ("fix-byte-order-marker", "--check"),
    "trailing-spaces": ("trailing-whitespace", "--check"),
    "final-newline": ("end-of-file-fixer", "--check"),
    "line-endings": ("mixed-line-ending", "--fix=no"),
    "case-conflict": ("check-case-conflict", None),
    "executable-scripts": ("check-shebang-scripts-are-executable", None),
    "json": ("check-json", None),
    "toml": ("check-toml", None),
    "broken-links": ("check-symlinks", None),
    "private-key": ("detect-private-key", None),
}
type Hook = dict[str, object]


def prek_config(config: Config) -> str:
    lines = [f"exclude = {json.dumps(config.exclude.pattern)}"] if config.exclude else []
    fixers = [check for check in config.checks if check.can_fix]
    last = len(fixers)
    levels: dict[str, int] = {}
    for check in config.checks:
        levels[check.name] = last + 1 + max((levels[name] - last for name in check.after if name in levels), default=0)
        group = "slow" if check.slow else "check"
        reading: Hook = {"groups": [group], "priority": levels[check.name]}
        if check.can_fix or check.slow:
            reading["stages"] = ["manual"]
        lines += table(check, reading, fixing=False)
        if check.can_fix:
            lines += table(check, {"groups": ["fix"], "priority": fixers.index(check)}, fixing=True)
    return "\n".join(lines) + "\n"


def table(check: Check, hook: Hook, *, fixing: bool) -> list[str]:
    hook["name"] = check.name
    if check.builtin:
        hook["id"], read_only = BUILTINS[check.builtin]
        if read_only and not fixing:
            hook["args"] = [read_only]
    else:
        hook["id"] = check.name
        hook["language"] = "system"
        hook["entry"] = " ".join(check.fix if fixing else check.run)
        hook["pass_filenames"] = check.pass_files
        hook["always_run"] = check.files is None and not check.pass_files
    if check.files:
        hook["files"] = check.files.pattern
    repo = "builtin" if check.builtin else "local"
    settings = [f"{name} = {json.dumps(value)}" for name, value in hook.items()]
    return [
        "",
        "[[repos]]",
        f'repo = "{repo}"',
        "[[repos.hooks]]",
        *(f"{k} = {json.dumps(v)}" for k, v in hook.items()),
    ]


if __name__ == "__main__":
    Path("prek.toml").write_text(prek_config(load(Path.cwd())), encoding="utf-8")
    sys.exit(0)
