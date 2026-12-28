# Tool versions are in the project's lock file

A layer lists its tools with only a minimum version, and the project's lock file has the real one, so Renovate updates it there and a new ruff doesn't need a layer release. In python Coat owns groups like `coat-lint`, and the project's own `lint` includes them, so partial installs like `uv sync --no-dev --group lint` still work.

## Considered options

- **Exact versions in the layer**: every project gets the same results, but each ruff release needs a layer release and then a bump in every project
- **Coat owns `lint` itself**: one group less, but a project can't add its own packages to it
- **`uvx` for each tool**: no clashes with the project's dependencies, but deptry can't see the installed packages and reports false errors
- **Coat downloads programs which have no usable PyPI package**: more code and a hash for each platform, and prek already installs them
- **Layers write the full commands for uv or pnpm**: Coat would know nothing about languages, but then `coat sync` runs commands from a layer

## Consequences

- Projects can have different versions of a tool until their updates are merged
- Coat runs a tool through `uv run --locked` with only its group, as plain `uv run` installs the whole `dev` group
- prek only installs gitleaks and actionlint, Coat still runs the checks. Their versions are pinned in a file Coat writes, so they change with a layer release
- Coat has to know three things about each language: where tools are listed, how to update the lock file and how to run a tool. Python needs uv
