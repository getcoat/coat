# Coat manages keys and blocks, not only whole files

Files like `pyproject.toml`, `.gitignore` and `AGENTS.md` have both shared text and the project's own. So Coat can manage a whole file, a key in a TOML file with everything under it (`tool.ruff` or only `tool.uv.exclude-newer`), or one marked block in a text file. A committed list has a hash for each of them, so Coat can find manual changes without network and knows what to remove.

## Considered options

- **Whole files only**: simpler, but it adds up to five files to the root, deptry can't read its settings from a separate file, and a `uv.toml` turns off the project's own uv settings
- **A marked block in `pyproject.toml`**: `uv add` writes its own tables inside the markers, so the next sync would delete them
- **Several blocks in one file**: only a Dockerfile needs it, and each one has to be placed by hand
- **tomlkit** to edit the TOML: on three real files our own small editor gave the same result, so it's not worth a dependency

## Consequences

- A bug in the editor can damage `pyproject.toml`, so Coat reads the result back and doesn't save it if anything else changed
- A file like `ruff.toml` silently wins over `tool.ruff`, so layers list such files, and Coat fails if one exists
- Versions pinned in Coat's files change only with a layer release, and Renovate has to skip those files in projects
- Keys in YAML and JSON, e.g. `pnpm-workspace.yaml`, can work the same way later
