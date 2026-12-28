from pathlib import PurePosixPath


def owner(path: str, projects: tuple[str, ...]) -> str | None:
    parents = {str(parent) for parent in PurePosixPath(path).parents}
    return max((project for project in projects if project in parents), key=len, default=None)


def files_of(project: str | None, files: list[str], projects: tuple[str, ...]) -> list[str]:
    if project is None:
        return files
    return [file.removeprefix(f"{project}/") for file in files if owner(file, projects) == project]
