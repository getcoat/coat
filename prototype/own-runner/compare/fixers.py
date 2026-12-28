import random
import shutil
import subprocess
import tempfile
from pathlib import Path

from coatrun.file_checks import FILE_CHECKS

PAIRS = {
    "byte-order-mark": "fix-byte-order-marker",
    "trailing-spaces": "trailing-whitespace",
    "final-newline": "end-of-file-fixer",
    "line-endings": "mixed-line-ending",
}
PIECES = [b"a", b"b", b" ", b"\t", b"\r\n", b"\n", b"\r", b"\xef\xbb\xbf", b"\0", "\u00e9".encode()]
WEIGHTS = [20, 20, 10, 5, 10, 20, 2, 1, 0.2, 5]


def main() -> None:
    generator = random.Random(1)
    contents = [b"".join(generator.choices(PIECES, WEIGHTS, k=generator.randint(0, 12))) for _ in range(3000)]
    prek = ["uvx", "--from", "prek==0.6.2", "prek"]
    for ours, theirs in PAIRS.items():
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            names = [f"{number}.txt" for number in range(len(contents))]
            for name, content in zip(names, contents, strict=True):
                (root / name).write_bytes(content)
            shutil.copytree(root, root / "ours", ignore=shutil.ignore_patterns(".git"))
            FILE_CHECKS[ours](root / "ours", names, True)
            (root / "prek.toml").write_text(f'[[repos]]\nrepo = "builtin"\nhooks = [{{ id = "{theirs}" }}]\n')
            subprocess.run([*prek, "run", "--files", *names], cwd=root, capture_output=True, check=False)
            different = [name for name in names if (root / name).read_bytes() != (root / "ours" / name).read_bytes()]
            changed = sum((root / name).read_bytes() != content for name, content in zip(names, contents, strict=True))
            print(ours, "changed by prek:", changed, "different:", len(different))
            for name in different[:4]:
                before = contents[int(name.removesuffix(".txt"))]
                print("  ", before, "prek:", (root / name).read_bytes(), "ours:", (root / "ours" / name).read_bytes())


if __name__ == "__main__":
    main()
