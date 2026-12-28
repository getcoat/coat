# What each Python tool reads outside `pyproject.toml`

Research for [#2](https://github.com/getcoat/coat/issues/2). It feeds [#8](https://github.com/getcoat/coat/issues/8): should Coat write separate files, own some tables in `pyproject.toml`, or choose per tool?

Checked on 2026-12-28. Claims marked **ran** were confirmed on small made-up projects. Claims marked **read** come only from docs or source.

Versions run: ruff 0.17.6 and 0.17.8, ty 1.3.0 and 1.5.0, pytest 9.2.0, uv 0.14.0, deptry 0.25.1, import-linter 2.17 and 2.18, ast-grep 0.51.3 and 0.51.4. The main checks ran on both versions where two are listed, with the same results unless noted. Some follow-up checks ran on only one of them.

## What this changes for the decision

1. **No single answer covers all seven tools.** deptry has no file of its own, and some uv settings are allowed only in `pyproject.toml`. ast-grep is the opposite: it never reads `pyproject.toml`.
2. **A separate file replaces the table next to it, it doesn't add to it.** This holds for ruff, ty, pytest and uv. Settings the project keeps in its table stop working, even ones Coat's file doesn't mention. The command doesn't fail because of it. ruff says nothing, and pytest's warning disappears with `-q`.
3. **import-linter's order is different.** `pyproject.toml` beats `importlinter.toml`, but loses to `.importlinter`. Both happen silently.
4. **uv is the risky one.** Any `uv.toml`, even an empty one, turns off `exclude-newer` in `pyproject.toml`. uv warns, exits 0 and locks the newest versions.
5. **Only ruff can extend another file.** import-linter can check several files in one run, and ast-grep can read several rule folders. For ty, pytest and uv, a project's own change has to be in the same file as Coat's settings, or be passed on the command line or in a variable.
6. **A second package needs its own full config, and usually its own run.** Only ruff picks the config per checked file. The others pick one config per run, and uv uses one per workspace.

### The three options against these facts

| Option | Works for | Doesn't work for | What Coat would have to handle |
| --- | --- | --- | --- |
| Separate files | ruff, ty, pytest, ast-grep, import-linter, part of uv | deptry, uv's project settings | Finding a leftover table in `pyproject.toml`, as the tools don't fail on it |
| Tables in `pyproject.toml` | ruff, ty, pytest, uv, deptry, import-linter | ast-grep | Editing a file people and `uv add` also edit. For uv, owning single keys, as `[tool.uv]` also holds the project's own settings |
| Per tool | All seven | None | Two ways of writing and of finding manual changes |

The last column is my conclusion from the facts below, not something the tools document.

If uv's settings stay in `pyproject.toml`, owning a whole table is not enough. TOML doesn't allow the same table twice ([spec](https://toml.io/en/v1.0.0#table), **ran** with Python's parser), so Coat can't add a second `[tool.uv]` block. It would have to edit keys inside the existing one.

## Comparison

| Tool | Own file | Both exist in one folder | Is the loser reported? | Can extend a file | Second package in a subfolder | Only in `pyproject.toml` |
| --- | --- | --- | --- | --- | --- | --- |
| ruff | `.ruff.toml`, `ruff.toml` | Own file wins, no merge | No | Yes, one file, can be chained | Closest config for each checked file, no merge | Nothing |
| ty | `ty.toml` | Own file wins, no merge | Warning, no effect on exit code | No | One config per run, from the folder it runs in | Nothing |
| pytest | `pytest.toml`, `.pytest.toml`, `pytest.ini`, `.pytest.ini` | Own file wins, no merge | In the header, hidden by `-q` | No | One config per run, from the paths passed | Nothing |
| uv | `uv.toml` | Own file wins, no merge, except project settings | Warning, exit code 0, a few keys missing from it | No | One config per workspace, member settings ignored | `workspace`, `sources` and others, listed below |
| deptry | None | Not possible | Not possible | No | Only the folder it runs in | Everything, except command line options |
| import-linter | `.importlinter`, `importlinter.toml` (2.18) | `setup.cfg`, `.importlinter`, `pyproject.toml`, `importlinter.toml`, first one wins | No | No, but takes several files | Only the folder it runs in | Nothing |
| ast-grep | `sgconfig.yml`, `sgconfig.yaml` | `pyproject.toml` is never read | Not possible | No, but takes several rule folders | One config per run, from the folder it runs in | Nothing |

"Nothing" means tool settings. ruff and ty also read `requires-python` from `[project]`, which stays in `pyproject.toml`.

## The two cases

### uv: `exclude-newer` beside `workspace` and `sources`

**`exclude-newer` can move to `uv.toml`. `workspace` and `sources` can't.** The split works: `uv.toml` holds the cutoff, `pyproject.toml` keeps the other two, and there is no warning.

But both files can't hold ordinary settings. Once `uv.toml` exists, every ordinary setting has to be in it.

All of these were **ran** with `uv lock`, with one dependency whose version shows which cutoff applied:

| `pyproject.toml` | `uv.toml` | Result |
| --- | --- | --- |
| cutoff 2024, workspace, sources | none | 2024 cutoff |
| workspace, sources | cutoff 2024 | 2024 cutoff, workspace and sources work, no warning |
| cutoff 2024, workspace, sources | cutoff 2025 | 2025 cutoff, with a warning |
| cutoff 2024, workspace, sources | only `link-mode` | **No cutoff**, newest version locked, with a warning |
| cutoff 2024, workspace, sources | empty file | **No cutoff**, newest version locked, with a warning |
| anything | `[workspace]` or `[sources]` | Error, exit code 2 |

So Coat can't write a `uv.toml` for some other setting and leave `exclude-newer` where it is.

### pytest: root and subpackage with different `addopts` and `pythonpath`

**One run uses one config. The two are never combined.** Which one depends on the paths passed, not on where each test lives. It's the same with `pytest.toml` and with `[tool.pytest]`.

All **ran**, with a root and a `pkg` folder, each with its own `addopts` and `pythonpath`:

| Command | Config used | Subpackage tests |
| --- | --- | --- |
| `pytest` in the root | root | Fail to import, as `pkg`'s `pythonpath` is ignored |
| `pytest tests pkg/tests` in the root | root | Fail the same way |
| `pytest pkg` in the root | `pkg` | Pass |
| `pytest pkg/tests/test_pkg.py::test_pkg` in the root | `pkg` | Pass |
| `pytest` in `pkg` | `pkg` | Pass, without the root's `addopts` |

To use both configs, pytest has to run once per package. Each package also needs a full config, as nothing comes from the root.

The closest folder wins before file names are compared. `[tool.pytest]` in `pkg/pyproject.toml` beats `pytest.toml` in the root (**ran**). If `pkg/pyproject.toml` has no pytest table, the root config is used, even when running inside `pkg` (**ran**).

## Details per tool

### ruff

- In one folder the order is `.ruff.toml`, `ruff.toml`, `pyproject.toml`. Only the first is used ([docs](https://docs.astral.sh/ruff/configuration/#config-file-discovery), [source](https://github.com/astral-sh/ruff/blob/0.17.8/crates/ruff_workspace/src/pyproject.rs#L84), **ran**). Nothing is printed about the ignored one (**ran**).
- `extend` takes one path ([docs](https://docs.astral.sh/ruff/settings/#extend)). A list is an error, but the extended file can extend another one (**ran**).
- It works in both directions: `[tool.ruff]` can extend a separate file, and `ruff.toml` can extend the `pyproject.toml` next to it (**ran**). So the project can keep its own table and point it at Coat's file.
- With `extend`, most values are replaced, not added. A child `lint.select` or `lint.per-file-ignores` drops the parent's. `lint.extend-select` and `lint.extend-per-file-ignores` add to it (**ran**, [source](https://github.com/astral-sh/ruff/blob/0.17.8/crates/ruff_workspace/src/configuration.rs#L634)).
- Paths in an extended file are relative to that file's own folder ([source](https://github.com/astral-sh/ruff/blob/0.17.8/crates/ruff_workspace/src/resolver.rs#L362)). A pattern like `gen/*` stopped matching when the base file was in a subfolder, and matched when it was in the root (**ran**).
- Each checked file uses the closest config, so one run from the root handles packages with different settings. A `pyproject.toml` without `[tool.ruff]` is skipped (**ran**).
- `--config` with a file applies it to everything and turns this off (**ran**).
- Without `target-version`, ruff takes it from `requires-python` in the `pyproject.toml` next to the config. This also works when the config is `ruff.toml` ([docs](https://docs.astral.sh/ruff/configuration/#inferring-the-python-version), **ran**). A subpackage without a ruff config gets the root's version, not its own (**ran**).

### ty

- `ty.toml` wins over `[tool.ty]` in the same folder, and the table is ignored ([docs](https://docs.astral.sh/ty/configuration/), [source](https://github.com/astral-sh/ruff/blob/650cd513d4cb3f50c2694b68a895e2a5e86854f1/crates/ty_project/src/metadata.rs#L261), **ran**). ty prints a warning (**ran**).
- There is no `extend`. The key is an error (**ran**). The [request for it](https://github.com/astral-sh/ty/issues/2137) is open.
- `--config-file` can be passed only once (**ran**).
- The only merge is with the user's own `~/.config/ty/ty.toml` ([docs](https://docs.astral.sh/ty/configuration/), **ran**). It's outside the repo, so it doesn't help Coat.
- ty finds one config, starting from the current folder or `--project`. Running from the root ignores the subpackage's config, even with `ty check pkg` (**ran**). `cd pkg` or `--project pkg` uses it (**ran**). One run per package is one of the two ways the docs suggest, the other is a single project with several source roots ([docs](https://docs.astral.sh/ty/reference/typing-faq/#does-ty-support-monorepos)). [Monorepo support](https://github.com/astral-sh/ty/issues/819) is open.
- In a subpackage without ty settings, ty goes up to the root config and checks the whole root project (**ran**).
- `requires-python` is read from the `pyproject.toml` next to `ty.toml` (**ran**). If the root has a `ty.toml` and the subpackage has no ty settings, the subpackage's own `requires-python` is ignored (**ran**).

### pytest

- The order is `pytest.toml`, `.pytest.toml`, `pytest.ini`, `.pytest.ini`, `pyproject.toml`, `tox.ini`, `setup.cfg`. The first match wins, and files are never merged ([docs](https://docs.pytest.org/en/stable/reference/customize.html), [source](https://github.com/pytest-dev/pytest/blob/9.2.0/src/_pytest/config/findpaths.py#L245)). `pytest.toml` over `pytest.ini` over `pyproject.toml` was **ran**, the rest **read**.
- `pytest.toml` needs pytest 9.0 ([docs](https://docs.pytest.org/en/stable/reference/customize.html#pytest-toml)).
- An empty `pytest.toml` still wins (**ran**).
- Ignored files are named in the header ([source](https://github.com/pytest-dev/pytest/blob/9.2.0/src/_pytest/terminal.py#L914)). With `-q`, also when it's in `addopts`, there is no header, so no warning (**ran**).
- Settings in `pytest.toml` go under `[pytest]`. With `[tool.pytest]` in it by mistake, they are ignored without an error (**ran**).
- There is no way to extend. An `extends` key only gives an unknown option warning, and `-c` inside `addopts` doesn't load the other file (**ran**).
- The `PYTEST_ADDOPTS` variable adds to `addopts` instead of replacing it (**ran**). It's the only additive way I found, and it doesn't cover `pythonpath`.
- `[tool.pytest]` and `[tool.pytest.ini_options]` in one `pyproject.toml` is an error (**ran**).
- `pythonpath` is relative to the folder of the config in use ([docs](https://docs.pytest.org/en/stable/reference/reference.html#confval-pythonpath), **ran**).

### uv

- `uv.toml` wins over `[tool.uv]` in the same folder ([docs](https://docs.astral.sh/uv/concepts/configuration-files/), [source](https://github.com/astral-sh/uv/blob/0.14.0/crates/uv-settings/src/lib.rs#L300), **ran**).
- These are errors in `uv.toml`: `workspace`, `sources`, `conflicts`, `dev-dependencies`, `default-groups`, `dependency-groups`, `managed`, `package`, `build-backend`, `environments`, `required-environments`, `minimum-libc-version` ([source](https://github.com/astral-sh/uv/blob/0.14.0/crates/uv-settings/src/lib.rs#L483)). `workspace` and `sources` were **ran**, the rest **read**. In `pyproject.toml` they keep working beside a `uv.toml` (**ran** for `workspace` and `sources`).
- Four more are accepted in `uv.toml` but do nothing for `uv lock`, `uv sync` and `uv run`: `constraint-dependencies`, `override-dependencies`, `exclude-dependencies`, `build-constraint-dependencies` ([source](https://github.com/astral-sh/uv/blob/0.14.0/crates/uv-workspace/src/pyproject.rs#L643)). The first two were **ran** with `uv lock`: ignored without a warning. The other two are **read**.
- The warning is wrong about at least one of them. It said `constraint-dependencies` in `pyproject.toml` is ignored, but `uv lock` still applied it (**ran**).
- The warning also leaves out `audit`, `no-sources-package` and `require-build-hashes` ([source](https://github.com/astral-sh/uv/blob/0.14.0/crates/uv-settings/src/lib.rs#L591)). With the last two in `pyproject.toml`, uv printed no warning (**ran**).
- There is no `extend`. uv warns about an unknown setting and continues (**ran**). Only user and system config are merged in ([docs](https://docs.astral.sh/uv/concepts/configuration-files/), **read**).
- In a workspace, uv starts from the workspace root. A member's `[tool.uv]` cutoff and a member's `uv.toml` were both ignored without a warning, also when running inside the member (**ran**; inside the member only the `[tool.uv]` one).
- A second package that isn't a workspace member uses the closest config. Without its own, it gets the root's. With its own `uv.toml`, nothing comes from the root, so the root's cutoff is lost (**ran**).
- `uv tool run` and `uvx` ignore the project's `uv.toml` ([docs](https://docs.astral.sh/uv/concepts/configuration-files/), **ran**). So the project's cutoff doesn't apply to tools started with `uvx`.

### deptry

- Settings come from `[tool.deptry]` in `pyproject.toml` or from the command line ([docs](https://deptry.com/usage/#configuration), [source](https://github.com/osprey-oss/deptry/blob/0.25.1/python/deptry/config.py#L22)). A `deptry.toml` next to it is ignored (**ran**).
- `--config other.toml` works, but deptry then reads the project's dependencies from that file too ([source](https://github.com/osprey-oss/deptry/blob/0.25.1/python/deptry/dependency_getter/builder.py#L42)). A file with only `[tool.deptry]` fails, unless there is a `requirements.txt` (**ran**).
- Every setting is also a command line option, as unknown keys are checked against those options ([source](https://github.com/osprey-oss/deptry/blob/0.25.1/python/deptry/config.py#L15)). So Coat could pass them itself, but then plain `deptry .` wouldn't see them.
- A command line value replaces the one in the table. `--ignore DEP001` dropped the `DEP002` from `pyproject.toml` (**ran**).
- There is no `extend`. Unknown keys are an error (**ran**).
- It reads `pyproject.toml` only from the current folder and doesn't look in parent folders (**ran**). `deptry pkg` from the root uses the root's settings and dependencies. `cd pkg`, or `--config pkg/pyproject.toml`, uses the package's own (**ran**).

### import-linter

- The order is `setup.cfg`, `.importlinter`, `pyproject.toml`, `importlinter.toml`. The first one with import-linter settings is used ([docs](https://import-linter.readthedocs.io/en/stable/get_started/configure/#configuration-file-location), **ran**). Nothing is printed about the others (**ran**).
- `importlinter.toml` is new in 2.18 ([release notes](https://import-linter.readthedocs.io/en/stable/release_notes/)). 2.17 doesn't read it (**ran**).
- So `.importlinter` from Coat would turn off contracts in the project's `pyproject.toml`, and `importlinter.toml` from Coat would be turned off by them.
- Since 2.17, `lint-imports` takes several files and checks the contracts from all of them ([docs](https://import-linter.readthedocs.io/en/stable/get_started/run/#using-multiple-configuration-files), **ran**). Each file needs its own `root_package`. Plain `lint-imports` still reads only one file.
- There is no `extend` ([source](https://github.com/import-linter/import-linter/blob/v2.18/src/importlinter/adapters/user_options.py), **read**).
- It looks only in the current folder (**ran**). For a second package, either run it there or pass both files from the root. Passing both worked when both packages could be imported (**ran**).

### ast-grep

- It reads `sgconfig.yml`, then `sgconfig.yaml`, in the current folder or the closest parent ([docs](https://ast-grep.github.io/guide/project/project-config.html#project-discovery), [source](https://github.com/ast-grep/ast-grep/blob/0.51.4/crates/cli/src/config.rs#L328), **ran**). With only a `pyproject.toml`, `ast-grep scan` fails (**ran**).
- There is no `extend`. An `extends` key is ignored without a warning (**ran**).
- `ruleDirs` takes several folders ([docs](https://ast-grep.github.io/reference/sgconfig.html#ruledirs), **ran**). So Coat's rules and the project's can be in separate folders, but both have to be listed in one `sgconfig.yml`.
- The same rule id twice is an error, so a project can't replace one of Coat's rules by reusing its id. Listing a folder and its subfolder fails the same way (**ran**).
- Running from the root ignores a subpackage's `sgconfig.yml`, even with `ast-grep scan pkg`. `cd pkg` uses it (**ran**). `--config pkg/sgconfig.yml` from the root uses those rules but checks the whole root (**ran**).

## Not established

- How uv older than 0.14.0 behaves. Only 0.14.0 was run.
- Whether editors show the ty and uv warnings. Only the command line was checked.
- Whether ty plans to add `extend`, or when. The issue is open, and I found no date.
