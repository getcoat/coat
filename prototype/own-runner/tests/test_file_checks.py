from pathlib import Path

import pytest

from coatrun.file_checks import FILE_CHECKS


@pytest.mark.parametrize(
    ("check", "before", "after"),
    [
        ("byte-order-mark", b"\xef\xbb\xbfa\n", b"a\n"),
        ("trailing-spaces", b"a \t\r\nb\n  \nc  ", b"a\r\nb\n\nc"),
        ("final-newline", b"a", b"a\n"),
        ("final-newline", b"a\r\n\r\n", b"a\r\n"),
        ("final-newline", b"\n\n", b""),
        ("line-endings", b"a\r\nb\r\nc\n", b"a\r\nb\r\nc\r\n"),
        ("line-endings", b"a\r\nb\n", b"a\nb\n"),
        ("trailing-spaces", b"\0 \n", b"\0 \n"),
    ],
)
def test_fixer(tmp_path: Path, check: str, before: bytes, after: bytes) -> None:
    (tmp_path / "a").write_bytes(before)
    problems = FILE_CHECKS[check](tmp_path, ["a"], False)
    assert bool(problems) == (before != after)
    assert (tmp_path / "a").read_bytes() == before
    assert FILE_CHECKS[check](tmp_path, ["a"], True) == []
    assert (tmp_path / "a").read_bytes() == after


@pytest.mark.parametrize(
    ("check", "name", "good", "bad"),
    [
        ("merge-conflict", "a", b"=======\n", b"x\n<<<<<<< HEAD\n"),
        ("executable-scripts", "a", b"x", b"#!/bin/sh\n"),
        ("json", "a.json", b'{"a": 1}', b'{"a": 1, "a": 2}'),
        ("json", "a.json", b"[]", b"[NaN]"),
        ("toml", "a.toml", b"a = 1", b"a = "),
        ("private-key", "a", b"PUBLIC KEY", b"-----BEGIN RSA PRIVATE KEY-----"),
    ],
)
def test_finder(tmp_path: Path, check: str, name: str, good: bytes, bad: bytes) -> None:
    (tmp_path / name).write_bytes(good)
    assert FILE_CHECKS[check](tmp_path, [name], False) == []
    (tmp_path / name).write_bytes(bad)
    assert len(FILE_CHECKS[check](tmp_path, [name], False)) == 1


def test_names(tmp_path: Path) -> None:
    (tmp_path / "link").symlink_to("nowhere")
    assert FILE_CHECKS["broken-links"](tmp_path, ["link"], False) == ["link: broken link"]
    assert FILE_CHECKS["case-conflict"](tmp_path, ["src/a", "Src/b"], False) == ["differ only by case: Src, src"]
