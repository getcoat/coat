import shutil
from pathlib import Path

FOLDER = ".coat"
MAIN = "from coatrun.cli import main\n\nraise SystemExit(main())\n"


def write_vendored(root: Path) -> Path:
    folder = root / FOLDER
    package = Path(__file__).parent
    shutil.rmtree(folder, ignore_errors=True)
    shutil.copytree(package, folder / package.name, ignore=shutil.ignore_patterns("__pycache__"))
    (folder / "__main__.py").write_text(MAIN, encoding="utf-8")
    return folder
