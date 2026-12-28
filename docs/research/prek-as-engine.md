# prek as the engine

Research for [#3](https://github.com/getcoat/coat/issues/3). It feeds [Decide what runs the checks, Coat itself or prek](https://github.com/getcoat/coat/issues/7). It does not make that decision.

Checked on 2026-12-28 against prek 0.6.2, the latest release.

- **[ran]** means I ran it with `uvx --from prek==0.6.2 prek` on made-up repos, on macOS with Git 2.98 and uv 0.14.
- **[read]** means I only read it in the docs, source, changelog or issues.

## What this changes for the decision

**A. Coat writes a prek config and calls prek. B. Coat runs the commands, and hooks call Coat.**

1. **prek 0.6.2 can't give Coat its results as data.** It prints text only. A JSON report was merged two days after 0.6.2 and is in no release yet. Until it ships, A means showing prek's text as it is, parsing it, or calling prek once per check and losing its parallel runs.
2. **The exit code can't fill that gap.** `1` covers a failed check, a changed file and a group that matched nothing. `2` covers a broken config and a missing tool.
3. **A gives one list, but not one result.** A commit and `--all-files` see different files and can run different checks. Some of this comes with any commit hook, so B has to answer it too.
4. **Tests, history scans and `uv audit` do run under prek.** They are not a reason to choose B. The catch is that `--group` ignores stages, so Coat would have to select them by group.
5. **prek can leave tool versions to the project.** With `language = "system"` and `uv run`, versions come from `uv.lock`. Then `prek.toml` holds no versions, and missing Renovate support for it stops mattering.
6. **The parts Coat would use were stable.** One config gave the same text and exit codes from 0.4.4 to 0.6.2, apart from one exit code. But groups are only six months old, and the workspace part is due for a redesign before 1.0.

### Both options on the same terms

| | A. Coat calls prek | B. Coat runs commands, hooks call Coat |
| -- | -- | -- |
| Results as data | Not in 0.6.2. Merged for a later release | Coat has each command's exit code and output directly |
| Exit codes | 0, 1, 2 and 130, with mixed meanings | Coat defines them |
| Several projects | Built in, deepest folder first. Files in a nested project are checked twice unless it is an `orphan` | Coat has to build it, but `coat.toml` already lists the projects |
| Order and parallel runs | Built in, per config file | Coat has to build it |
| Commit safety (hide unstaged edits, pick staged files) | Built in | Coat has to build it, or keep prek as a thin hook launcher |
| Tool versions | `uv.lock` or prek's own environments | `uv.lock` or whatever the layer's command uses |
| Tests, history scan, `uv audit` | Work as hooks with no file arguments | Work as plain commands |
| A project's own checks | Must be merged into the generated file, as prek reads one config per folder and has no includes | Must be in the list Coat reads |
| Needs a Git repo | Yes | Only for the commit hook |
| Outside risk | A 0.x tool with one main maintainer, for every run | None for running checks. More of our own code to keep correct |

### B has two shapes

- **A prek config with one hook that calls Coat.** prek hid the unstaged edits, and the command saw the staged content. **[ran]** This uses very little of prek: no groups, priorities or workspaces.
- **A plain Git hook that calls Coat.** The command saw the unstaged edits, not what was being committed. **[ran]** Coat would have to handle that. In prek this part is [324 lines of Rust](https://github.com/j178/prek/blob/v0.6.2/crates/prek/src/cli/run/stash.rs), which gives an idea of the size.

### What could change the answer

- A release with `--export-json` removes the biggest problem with A.
- A workspace redesign that changes how nested configs work makes A more expensive.
- If Coat only needs to show prek's text and return "ok" or "not ok", points 1 and 2 matter much less.

## Results: text or data

- `prek run` in 0.6.2 has no machine-readable output. `--export-json` and `--output-format` are both rejected as unknown arguments. **[ran]**
- The online docs can mislead here, as the main branch [already describes `--export-json`](https://github.com/j178/prek/blob/1dc0691093c22b232ca3199428c0fe4ac42ce7ac/docs/running-hooks.md#export-a-json-report). It came in [#3213](https://github.com/j178/prek/pull/3213), merged on 2026-12-23. 0.6.2 is from [2026-12-21](https://github.com/j178/prek/releases/tag/v0.6.2). **[read]**
- The merged report has `schema_version: 1`. For each hook it gives the project, id, groups, status, exit code, duration and output. The status separates `passed`, `failed`, `fixed`, `skipped` and `not-run` ([source](https://github.com/j178/prek/blob/1dc0691093c22b232ca3199428c0fe4ac42ce7ac/crates/prek/src/cli/run/output/json.rs)). **[read]** I didn't run it, as that needs a build from source.
- `prek list --output-format=json` works in 0.6.2. It lists id, project, language and stages, but not groups. **[ran]**
- Output of a passing hook is hidden unless the hook sets `verbose`. **[ran]**
- When stdout is not a terminal, a hook's output appears only after it ends. **[ran]** In a terminal there is a [small live preview](https://github.com/j178/prek/blob/v0.6.2/CHANGELOG.md#044). **[read]**
- If hooks run in parallel and one changes files, prek blames the whole group. Both hooks were shown as `Passed` under a failed group. **[ran]** [The docs say the same](https://github.com/j178/prek/blob/v0.6.2/docs/reference/configuration.md#priority) and suggest separate priorities.

## Exit codes

All **[ran]** with `prek run`:

| Code | When |
| -- | -- |
| 0 | Everything passed or was skipped |
| 1 | A hook failed, whatever its own exit code was (3 became 1) |
| 1 | A hook changed files, even if it exited 0 |
| 1 | A hook was killed by a signal |
| 1 | No hook matched the group or the name |
| 2 | Unknown argument, broken config, no config, not a Git repo |
| 2 | prek is older than `minimum_prek_version` |
| 2 | A `system` hook's program doesn't exist |
| 130 | Interrupted with Ctrl-C |

- The hook's own exit code is only in the text, as `- exit code: 3`.
- A missing program stops the whole run. Later hooks don't start and are not mentioned. Started through `uv run`, a missing program is a normal failed hook, and the rest still run. **[ran]**
- In the source, `1` is described as an error in user input and `2` as an unexpected error ([source](https://github.com/j178/prek/blob/v0.6.2/crates/prek/src/cli/mod.rs#L62-L86)). I found no docs page which promises what each code means. **[read]**
- An unknown key in `prek.toml` is only a warning, and the run goes on. **[ran]**

## Several projects in one repo

Tested with a root app and a package nested in `packages/lib`, each with its own `prek.toml`.

- prek finds nested configs by itself. Each project's hooks run in its own folder, with paths relative to it. **[ran]**
- The nested project runs first, then the root. If the nested one fails, the root still runs. **[ran]** Projects at the same depth [can run in parallel](https://github.com/j178/prek/blob/v0.6.2/docs/reference/workspace.md#execution-order). **[read]**
- **By default a nested file is checked twice**, by the package's hooks and by the root's hooks. `orphan = true` in the nested config stops that. **[ran]**
- `orphan` only changes which files are passed. A root hook without file arguments, like `ruff check .`, still walks into the package. [It is not a sandbox](https://github.com/j178/prek/blob/v0.6.2/docs/reference/workspace.md#files-and-working-directories). **[read]**
- If a nested config has no hook in the chosen group, nothing says so. The root ran and the exit code was 0. **[ran]**
- Priorities are per file. One project's order [can't refer to another's](https://github.com/j178/prek/blob/v0.6.2/docs/reference/configuration.md#priority). **[read]**
- Found projects are cached. A new nested config was ignored until I passed `--refresh`. **[ran]** After `coat sync` adds one, Coat would have to pass it.
- Running from inside the package runs only the package. **[ran]** `prek run packages/lib/` from the root does the same. **[ran]**
- The maintainer wants to [finish a workspace redesign before 1.0](https://github.com/j178/prek/issues/3170). It says nothing about what will change. **[read]**

## Where tools come from, and who sets the versions

| Source | Version set by |
| -- | -- |
| `language = "system"` with `uv run --locked ruff` | The project's `uv.lock` |
| `language = "system"` with `ruff` | Whatever is on `PATH` |
| `language = "python"` with `additional_dependencies` | The list in `prek.toml` |
| A remote hook repo | `rev` in `prek.toml` |
| `repo = "builtin"` | The prek version |

- The first and third rows ran side by side in one repo with ruff 0.14.4 and 0.14.5. **[ran]** So mixing them can give two versions of one tool.
- prek's own environments don't lock indirect dependencies. A lock file is [proposed](https://github.com/j178/prek/issues/2997), and so is [using the project's `uv.lock`](https://github.com/j178/prek/issues/1675). Both are open. **[read]**
- Those environments also [can't see the project's dependencies](https://github.com/j178/prek/issues/2349), which type checkers need. **[read]** So `uv run` is the fit for type checks and tests.
- For Python hooks, prek uses `uv` from `PATH`, or [downloads it](https://github.com/j178/prek/blob/v0.6.2/docs/reference/language-support.md#dependency-management-with-uv). **[read]**
- `uvx prek install` writes a path inside the uv cache into the Git hook. If that file is gone, it falls back to `prek` on `PATH`. `--hook-command "uvx --from prek==0.6.2 prek"` writes a pinned command instead. **[ran]**

## Checks that aren't per file

- `always_run = true` with `pass_filenames = false` runs any command once. Tests, `uv audit --locked` and a scan with `git log -p --all` all worked, and their failures were reported. **[ran]**
- The history scan found a fake secret which was added and later removed. In a shallow clone it saw one commit and missed it. **[ran]** That is up to the CI checkout, and is the same in both options.
- `uv audit` itself warns that it is experimental and may change. **[ran]** This is also the same in both options.
- With `stages = ["manual"]` a hook stays out of commits and out of plain `prek run --all-files`. **[ran]**
- **`--group` ignores stages.** `prek run --all-files --group check` also ran the hooks marked only `manual` or only `pre-push`. **[ran]** This is [documented](https://github.com/j178/prek/blob/v0.6.2/docs/reference/configuration.md#groups). So slow checks need their own group, not just a stage.
- `--stage manual` is not "only the slow ones". It also runs every hook with no `stages`. **[ran]**

## Can a commit and `prek run --all-files` differ

Yes. All **[ran]**:

| | `git commit` | `prek run --all-files` |
| -- | -- | -- |
| Files passed to hooks | Staged only | All tracked |
| Content on disk | Staged, unstaged edits are hidden | The working tree, unstaged edits included |
| New untracked files | Not passed, but tools that walk folders see them | The same |
| Python hooks on a commit which only changes docs | Skipped | Run |
| Python hooks on a commit which only deletes a Python file | Skipped | Run |
| Fixes with `stage_fixed = true` | Staged, commit goes through | Left in the tree, exit 1 |
| `prek.toml` with unstaged edits | Refuses to run | Runs |

- The deletion case matters for type checks and tests, as deleting a module can break others. `always_run = true` or [`include_deleted = true`](https://github.com/j178/prek/blob/v0.6.2/docs/reference/configuration.md#include_deleted) fixes it. **[ran]**
- **A commit doesn't know about groups.** It runs every hook allowed at that stage, so both `check` and `fix` hooks. **[ran]** `prek install` has no group option. To keep fixers out of commits they need `stages = ["manual"]`.
- A merge without conflicts ran no hooks, as only `pre-commit` and `pre-push` were installed. **[ran]**
- `SKIP` or `PREK_SKIP` in the environment turns hooks off in both cases, and the exit code stays 0. **[ran]** A CI job which has it set would pass quietly.

## Renovate

Read at Renovate commit [`f9ee0f0`](https://github.com/renovatebot/renovate/tree/f9ee0f07010bbb1d12c10a3119d24c4d916ff114). I didn't run Renovate.

- **Renovate doesn't update `prek.toml`.** There is no prek manager, and the pre-commit one [matches only `.pre-commit-config.yaml` and `.yml`](https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/modules/manager/pre-commit/index.ts).
- A [prek manager PR](https://github.com/renovatebot/renovate/pull/42254) is open since 2026-03-30. A reviewer asked for changes on 2026-11-01, and it's not merged.
- The YAML manager is [off by default](https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/modules/manager/pre-commit/readme.md). It updates `rev`, and Python `additional_dependencies` if the hook sets `language`.
- prek reads the YAML file too, with [groups and priorities](https://github.com/j178/prek/blob/v0.6.2/docs/compatibility.md#prek-only-configuration-extensions). So Coat could write YAML if it needs this manager.
- A [custom manager](https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/docs/usage/configuration-options.md#custommanagers) can read TOML, so it could cover `rev`. I didn't test one.
- In Coat's design a generated file changed by anything else fails `coat check`. So a Renovate edit to a generated `prek.toml` would fail too, unless `coat sync` runs after it and keeps it. Versions have to be in the layer or in `uv.lock`, which Renovate [does update](https://github.com/renovatebot/renovate/blob/main/lib/modules/manager/pep621/readme.md).

## How often the format or CLI broke

`prek.toml` exists since [0.3.2, 2026-02-06](https://github.com/j178/prek/blob/v0.6.2/CHANGELOG.md#032). Since then three releases have a "Breaking changes" section, one each quarter or so. **[read]**

| Release | Config format | CLI and behaviour |
| -- | -- | -- |
| [0.4.0](https://github.com/j178/prek/blob/v0.6.2/CHANGELOG.md#040), 2026-05-14 | `language_version` no longer takes a path | `prek install` no longer saves `-q`, `-v` and `--no-progress` in hooks |
| [0.5.0](https://github.com/j178/prek/blob/v0.6.2/CHANGELOG.md#050), 2026-08-27 | Group names can't start with `@` | `prek auto-update`, `prek init-template-dir` and `PREK_MAX_CONCURRENCY` removed |
| [0.6.0](https://github.com/j178/prek/blob/v0.6.2/CHANGELOG.md#060), 2026-12-01 | None | Exit 1 if named hooks don't match the stage. An unknown `--repo` fails `prek update`. Custom CA variables replace the built-in ones |

- **One break is missing from that list.** The config key `auto_update` was added in 0.3.12 and still accepted in 0.4.8. In 0.5.0 it's ignored with a warning, as it is now `update`. **[ran]** The changelog mentions the command, not the key. So a setting can stop working and the run still passes.
- `prek auto-update` was renamed in 0.4.8 on 2026-07-04 and removed in 0.5.0, less than 8 weeks later. The pre-commit spelling `autoupdate` works in all versions I tried. **[ran]**
- Comparing the published config schemas of 0.3.2, 0.4.4, 0.5.0 and 0.6.2, `auto_update` is the only key name that disappeared. The rest were additions. **[ran]**
- I ran one config with groups, priorities and a manual stage on ten releases from 0.4.4 to 0.6.2. Text and exit codes were the same, except for the 0.6.0 exit code from the table. **[ran]** It's a small config, without a terminal.
- `groups` came in [0.4.4, 2026-06-04](https://github.com/j178/prek/blob/v0.6.2/CHANGELOG.md#044). On 0.4.3 `--group` is an unknown argument, exit 2. **[ran]** `minimum_prek_version` makes an old prek stop with a clear error. **[ran]**
- 0.6.1 changed how hooks are installed. On Git 2.54 or later they go to the [Git config instead of `.git/hooks`](https://github.com/j178/prek/blob/v0.6.2/CHANGELOG.md#061). It isn't listed as breaking. **[read]**, and I saw the new way when I **[ran]** it.

## Maintainers, releases and publishing

- One main maintainer, [`j178`](https://github.com/j178/prek), on a personal account. They have 1627 of about 1890 commits not made by bots, so 86%. The next person has 44. **[read]**
- They say they are [committed for the long haul](https://github.com/j178/prek/issues/3170), and that their time varies. They also say AI agents write most of their code and they review it line by line. **[read]**
- 46 releases in 2026, 11 of them in the last three months. The last three were on 1, 7 and 21 December. **[read]**
- Still 0.x, with no date for 1.0. Before it they want the workspace redesign, and later includes, a lock file and closer `uv` integration. Some of it [may break compatibility with pre-commit](https://github.com/j178/prek/issues/3170). **[read]**
- MIT license, about 9000 stars, public since October 2024. **[read]**
- On PyPI it's [published from GitHub Actions](https://github.com/j178/prek/blob/v0.6.2/.github/workflows/release.yml) with trusted publishing, and the 0.6.2 files have attestations. [npm](https://www.npmjs.com/package/@j178/prek) has provenance too. Each has one owner account. **[read]**
- There are PyPI wheels of about 6 MB for macOS, Linux and Windows, so `getcoat` could depend on an exact prek version. The Python package has [no public API](https://github.com/j178/prek/tree/v0.6.2/python/prek), so Coat would call the program. **[read]**

## Not established

- When the release with `--export-json` comes, and if its format will stay stable.
- What the workspace redesign changes.
- If the exit codes are a promise. I found no statement either way.
- Behaviour on Windows and Linux. Everything was run on macOS.
- Speed compared to Coat running the same commands.
