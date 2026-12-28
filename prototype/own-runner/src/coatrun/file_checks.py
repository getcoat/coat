import json
import os
import re
import sys
import tomllib
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path, PurePosixPath

PRIVATE_KEY = re.compile(
    rb"BEGIN (?:(?:RSA |DSA |EC |OPENSSH |ENCRYPTED |SSH2 ENCRYPTED )?PRIVATE KEY|PGP PRIVATE KEY BLOCK)"
    rb"|PuTTY-User-Key-File-\d|BEGIN OpenVPN Static key V1"
)
CONFLICT_MARKER = re.compile(rb"^(?:<<<<<<< |>>>>>>> )", re.MULTILINE)
TRAILING_SPACES = re.compile(rb"(?<![ \t\f\v])[ \t\f\v]++(?=\r?$)", re.MULTILINE)
LINE_ENDING = re.compile(rb"\r\n|\r|\n")
BYTE_ORDER_MARK = b"\xef\xbb\xbf"


def without_byte_order_mark(content: bytes) -> bytes:
    return content.removeprefix(BYTE_ORDER_MARK)


def without_trailing_spaces(content: bytes) -> bytes:
    return TRAILING_SPACES.sub(b"", content)


def with_one_final_newline(content: bytes) -> bytes:
    body = content.rstrip(b"\r\n")
    ending = LINE_ENDING.match(content, len(body))
    return body + (ending[0] if ending else b"\n") if body else b""


def with_one_line_ending(content: bytes) -> bytes:
    endings = LINE_ENDING.findall(content)
    if len(set(endings)) < 2:
        return content
    return LINE_ENDING.sub(max((b"\n", b"\r\n", b"\r"), key=endings.count), content)


def parse_json(content: bytes) -> None:
    json.loads(content, object_pairs_hook=without_duplicates, parse_constant=reject_constant)


def without_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) < len(pairs):
        raise ValueError("duplicate key")
    return result


def reject_constant(name: str) -> None:
    raise ValueError(f"{name} is not valid JSON")


def parse_toml(content: bytes) -> None:
    tomllib.loads(content.decode())


def fixer(problem: str, transform: Callable[[bytes], bytes]) -> "FileCheck":
    def run(folder: Path, files: list[str], fix: bool) -> list[str]:
        problems = []
        for file, content in text_files(folder, files):
            fixed = transform(content)
            if fixed != content:
                problems.append(f"{file}: {problem}")
                if fix:
                    (folder / file).write_bytes(fixed)
        return [] if fix else problems

    return run


def finder(problem: str, pattern: re.Pattern[bytes]) -> "FileCheck":
    def run(folder: Path, files: list[str], _: bool) -> list[str]:
        return [
            f"{file}:{content.count(b'\n', 0, match.start()) + 1}: {problem}"
            for file, content in text_files(folder, files)
            for match in pattern.finditer(content)
        ]

    return run


def parser(suffix: str, parse: Callable[[bytes], None]) -> "FileCheck":
    def run(folder: Path, files: list[str], _: bool) -> list[str]:
        problems = []
        for file in files:
            if file.endswith(suffix) and (folder / file).is_file():
                try:
                    parse((folder / file).read_bytes())
                except ValueError as error:
                    problems.append(f"{file}: {error}")
        return problems

    return run


def text_files(folder: Path, files: list[str]) -> list[tuple[str, bytes]]:
    contents = [(file, (folder / file).read_bytes()) for file in files if not (folder / file).is_symlink()]
    return [(file, content) for file, content in contents if b"\0" not in content[:8192]]


def case_conflicts(_: Path, files: list[str], __: bool) -> list[str]:
    spellings = defaultdict(set)
    for file in files:
        for path in (PurePosixPath(file), *PurePosixPath(file).parents):
            spellings[str(path).lower()].add(str(path))
    return [f"differ only by case: {', '.join(sorted(names))}" for names in spellings.values() if len(names) > 1]


def scripts_not_executable(folder: Path, files: list[str], _: bool) -> list[str]:
    return [
        f"{file}: has a shebang but is not executable"
        for file, content in text_files(folder, files)
        if content.startswith(b"#!") and not os.access(folder / file, os.X_OK)
    ]


def broken_links(folder: Path, files: list[str], _: bool) -> list[str]:
    return [f"{file}: broken link" for file in files if (folder / file).is_symlink() and not (folder / file).exists()]


type FileCheck = Callable[[Path, list[str], bool], list[str]]

FIXERS: dict[str, FileCheck] = {
    "byte-order-mark": fixer("starts with a byte order mark", without_byte_order_mark),
    "trailing-spaces": fixer("has trailing spaces", without_trailing_spaces),
    "final-newline": fixer("needs exactly one newline at the end", with_one_final_newline),
    "line-endings": fixer("mixes line endings", with_one_line_ending),
}
FILE_CHECKS: dict[str, FileCheck] = {
    "merge-conflict": finder("merge conflict marker", CONFLICT_MARKER),
    **FIXERS,
    "case-conflict": case_conflicts,
    "executable-scripts": scripts_not_executable,
    "json": parser(".json", parse_json),
    "toml": parser(".toml", parse_toml),
    "broken-links": broken_links,
    "private-key": finder("private key", PRIVATE_KEY),
}
WHOLE_REPO = {"case-conflict"}


def main() -> int:
    problems = FILE_CHECKS[sys.argv[1]](Path.cwd(), sys.argv[2:], False)
    print("\n".join(problems))
    return int(bool(problems))


if __name__ == "__main__":
    raise SystemExit(main())
