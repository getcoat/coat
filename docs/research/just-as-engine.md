# just as the engine

Research for [#22](https://github.com/getcoat/coat/issues/22). It feeds [Decide what runs the checks](https://github.com/getcoat/coat/issues/7). It does not make that decision.

Checked on 2026-12-28 against just 1.60.0, the latest release. It uses the same terms as [prek as the engine](prek-as-engine.md), and calls its options A (Coat calls prek) and B (Coat runs the commands).

- **[ran]** means I ran it with `uvx --from rust-just==1.60.0 just` on made-up projects, on macOS with Git 2.98 and uv 0.14.
- **[read]** means I only read it in the docs, source, changelog or issues.

## What this changes for the decision

**C. Coat writes a justfile with a recipe per check and calls just.**

1. **If three checks fail, just names one.** With `[parallel]` every check still runs, but only the failure listed first gets an error line and sets the exit code. The other tools' own output is there, but nothing says that they failed.
2. **just can't give results as data, and I found no plan for it.** prek has a JSON report merged and waiting for a release. just has only an open request.
3. **Output of parallel checks is mixed line by line.** just doesn't hold output back, and a request to do so was refused. `--jobs 1` keeps it apart, but then nothing runs in parallel.
4. **just does nothing for commits.** It has no staged files, no hiding of unstaged edits, no file patterns and no hook install. So C still needs a prek hook, or the same code as B.
5. **It lives beside a project's own commands better than prek.** Coat can own one whole file, and the project adds one line to its justfile. prek has no includes.
6. **Its format is safer than prek's, but its PyPI package is weaker.** just is at 1.x with a written promise not to break justfiles, and Coat needs nothing unstable. But `rust-just` on PyPI is made by another person, and 7 of its last 18 releases also have a few newer commits from just's main branch.

So just covers the list of checks, their order and running them. It doesn't cover results or commits.

### The options on the same terms

A and B are described in [the prek table](prek-as-engine.md#both-options-on-the-same-terms). The last column says only how C differs.

| | C. Coat writes a justfile and calls just | Compared with A and B |
| -- | -- | -- |
| Results as data | None, only an open request | Behind A once its JSON report is released. B has them directly |
| Exit codes | The first listed failure's own code. just's errors are also 1 or 2 | A turns every failure into 1. Both mix meanings. B defines its own |
| Several projects | Built in as modules, each in its own folder. The root must list them | A finds nested projects by itself. In C and B they come from `coat.toml` |
| Order and parallel runs | Built in. A failure stops a sequence, but not a parallel group | Close to A. B has to build it |
| Commit safety (hide unstaged edits, pick staged files) | Nothing | Built in for A. Same gap as B |
| Tool versions | Whatever the recipe calls, so `uv.lock` with `uv run` | Same as A with `system` hooks, and as B |
| Tests, history scan, `uv audit` | Plain recipes. Arguments can be passed to tests | A runs them as hooks with no file arguments. Same as B |
| A project's own checks | Stay in the project's justfile, through `mod` or `import` | A must merge them into the generated file. B must list them for Coat |
| Needs a Git repo | No | A does. B only for the commit hook |
| Outside risk | A 1.x tool with one main maintainer, and a PyPI package made by someone else | Less risk in the format than A, more in the package. B has none for running checks |

### C has three shapes

- **C1. One call, `just check`.** Coat shows just's text as it is. It knows "ok" or "not ok", and the name of one failed check.
- **C2. One call for each check.** Coat reads the list from `just --dump --dump-format json`, then calls each recipe. A script of about ten lines had each exit code and separate output, and ran them in parallel. **[ran]** But then Coat does the parallel runs and the report, so it's B with the list kept in a justfile. A setup recipe shared by two checks would run once per call.
- **C3. One call, and a small wrapper records each command.** `just --shell <wrapper> --clear-shell-args check` sent every command through my script, and it wrote down all exit codes, also in parallel. **[ran]** The justfile itself doesn't change. The limits:
  - It replaces the project's own `set shell` too. A project recipe written for Python failed. **[ran]**
  - Recipes with `[script]` or `#!` don't go through it. **[ran]**
  - It gets one record per line, not per recipe, and the recipe's name only with `set positional-arguments`. **[ran]**
  - A `set shell` inside Coat's module avoids the first limit. **[ran]** But then the justfile needs the wrapper, and stops working without Coat.

### What could change the answer

- [`--events-fd`](https://github.com/casey/just/issues/3370), a request for results as JSON lines, was called "definitely an interesting feature" by the maintainer. It's open since June 2026, with no plan. **[read]**
- If Coat only needs "ok" or "not ok" and shows the tools' output, points 1 to 3 matter less. Point 1 still means a person has to look for the other failures.
- If prek stays as the commit hook anyway, C means two tools for each project instead of one.

## Several failures at once

Three checks, where the first exits 3, the second exits 5 and the third passes. All **[ran]**:

| | What ran | What just reports | Exit code |
| -- | -- | -- | -- |
| `[parallel]` | All three | The first one | 3 |
| `[parallel]` with `--jobs 1` or `--jobs 2` | All three | The first one | 3 |
| Plain dependencies | Only the first | The first one | 3 |
| `just lint types tests` | Only the first | The first one | 3 |

- "First" means first in the list, not first to fail. In my run the first one failed last and was still the one reported. With the order swapped, the exit code was 5. **[ran]** The [source](https://github.com/casey/just/blob/1.60.0/src/justfile.rs#L639-L662) starts all of them, waits in list order and returns the first error.
- So a failure never stops recipes that haven't started inside a `[parallel]` group. There is no option to stop early. **[ran]**
- The recipe which has the dependencies doesn't run its own lines after a failure, and neither do the ones after `&&`. **[ran]**
- If a shared setup recipe fails, it runs again for the next check that needs it. **[ran]**
- There is no "keep going" for a sequence. [One request](https://github.com/casey/just/issues/2739) is open since 2025. In [another](https://github.com/casey/just/issues/1756) the maintainer agreed to a `[defer]` attribute, but it doesn't exist yet. **[read]**

### Exit codes

All **[ran]**:

| Code | When |
| -- | -- |
| The check's own | The first listed failure, unchanged |
| 127 | The check's program doesn't exist |
| 137 | The check was killed with signal 9 |
| 130 | Interrupted with Ctrl-C |
| 1 | Broken justfile, unknown recipe, no justfile |
| 2 | Unknown option |

- So 1 can mean a failed check or a broken justfile, and 2 can mean a wrong option or a check that exited 2.
- `JUST_DRY_RUN=true` or `JUST_NO_DEPS=true` in the environment makes `just check` run nothing and exit 0. **[ran]** It's the same trap as [`SKIP` in prek](prek-as-engine.md#can-a-commit-and-prek-run---all-files-differ).

## Output

- Two parallel recipes which each print three lines came out mixed. With `--jobs 1` they were apart. **[ran]**
- `--jobs 1` doesn't promise the order. In 200 runs, 10 had a different one. **[ran]**
- A passing check shows whatever its tool prints. just adds the command line before it, unless the recipe is quiet, and says nothing about the result. **[ran]** prek shows one `Passed` line and hides the rest.
- `--time` prints `completed in` for failed recipes too, so it doesn't show results. **[ran]**
- `-q` hides everything, also errors. Only the exit code is left. **[ran]**
- Showing output only on failure was [requested and refused](https://github.com/casey/just/issues/3740) in October 2026, as holding back output is too much code for just. **[read]**

## Can a program read the results

- Not from just itself. `just --help` has no option for it. **[ran]**
- The JSON dump describes recipes, not runs. It has names, dependencies, groups and free text from `[metadata]`. **[ran]** So it can carry the list of checks.
- `--group` only filters lists. It can't run a group: `just --group check` ran the default recipe. **[ran]**
- The two ways around it are C2 and C3 above. One call of just took about 7 ms, so calling it once per check costs little. **[ran]**

## Coat's recipes beside the project's own

| | `import 'coat.just'` | `mod coat 'coat.just'` |
| -- | -- | -- |
| Called as | `just lint` | `just coat lint` or `just coat::lint` |
| Both define `lint` | Error, nothing runs | Both exist |
| Project replaces Coat's `lint` | With `set allow-duplicate-recipes`, silently | Not possible |
| Both define the same variable | Error | Fine |
| Settings | Shared by both files | Separate |
| Folder it runs in | The project's | The folder of Coat's file |
| Coat's file is missing | Error, or skipped with `import?` | Error, or skipped with `mod?` |

All of the table is **[ran]**. More details:

- `set allow-duplicate-recipes` works from either file. If both files have it, that's an error. **[ran]** So if Coat's file sets it, a project can't, and the other way round.
- With it, the project's recipe always wins over an imported one, and Coat's `check` then calls the project's `lint`. Nothing is printed. **[ran]** Whether a project may loosen a rule is still [an open question](../project.md#open-questions). If it needs a reason, Coat has to notice the replaced recipe by itself.
- If two imports define the same recipe, the first import wins. **[ran]** The maintainer [calls it a bug](https://github.com/casey/just/issues/2540), and it may stay because of the promise not to break justfiles. **[read]**
- `import?` skips a missing file. But if a project recipe depends on something from it, even unrelated recipes fail. With `mod?` only that recipe is off. **[ran]**
- With `mod`, a project adds its own checks with `check: coat::check mine` in its own justfile. Both ran in parallel. **[ran]**
- A recipe inside a module [can't depend on one outside](https://github.com/casey/just/issues/2252). **[ran]**
- An error anywhere in the project's justfile stops Coat's recipes too, with `import` and with `mod`. Calling `just -f coat.just check` directly still worked. **[ran]**
- In both cases the project's justfile needs a line that a person writes. Or Coat owns the justfile and the project's commands move to an imported file.

### Settings

- With `import`, settings are shared both ways. A project's `set shell` for Python broke Coat's `lint`. Coat's `set no-exit-message` hid the error line of the project's recipe. **[ran]**
- The same setting in both files is an error, even with the same value. **[ran]** [The source](https://github.com/casey/just/blob/1.60.0/src/analyzer.rs#L555-L579) has no exception for it. So one new setting in Coat's file can break a project that already has it.
- With `mod`, settings stay in their file. **[ran]** But variables exported by the root and its `.env` values do reach the module. **[ran]**
- Recipes with `[script("bash")]` or `#!` ignore `set shell`. They also go on after a failed line, unless they have `set -e`. **[ran]**

## Several projects in one repo

Tested with a root app and a package in `packages/lib`, each with its own justfile.

- `mod lib 'packages/lib'` in the root, then `check: lint lib::check`, ran both in one parallel group. Each recipe ran in its own project's folder. **[ran]**
- just doesn't find nested projects by itself. Each needs a `mod` line. A missing folder is an error for every recipe, unless it's `mod?`. **[ran]**
- From a subfolder, just goes up to the closest justfile. Inside the package that's the package's, so only its checks run, and the root's recipes don't exist there. **[ran]** `set fallback` in the package makes just look further up. **[ran]**
- `just packages/lib/check` from the root runs only the package. **[ran]**
- The error says `lint` failed, not which project's `lint`. **[ran]**
- If Coat's file is in a subfolder like `.coat/`, a module runs there. `set working-directory := ".."` fixes it. An import runs in the project's folder anyway. **[ran]**
- just passes no files, so nothing is checked twice by default. But like in prek, a root `ruff check .` still walks into the package.

## Commit hooks

just has nothing for them. The word "staged" isn't in the README or in `just --help`. A request to [run recipes only for changed files](https://github.com/casey/just/issues/1114) is closed, and the maintainer pointed to `[cache]` and to writing your own check. **[read]**

| | One prek hook calling just | Plain Git hook calling just | Coat does it |
| -- | -- | -- | -- |
| What the check sees | The staged content | Unstaged edits too. **A bad commit went through** because the file was already fixed on disk | Has to be built, [about the size of prek's](prek-as-engine.md#b-has-two-shapes) |
| Staged files as arguments | Yes, also with spaces in names | Recipe asks Git by itself | Has to be built |
| File patterns | Yes | No | Has to be built |
| Installing | `prek install` | Copy a file into `.git/hooks` on each clone | Has to be built |
| Passing checks | Hidden behind one `Passed` line | All output is shown | Coat decides |
| Extra tool | prek, with very little of it used | None | None |

The first column is **[ran]**. For the plain hook I ran only what the check sees and its output. To pass file names with spaces, the recipe needs `[positional-arguments]` and `"$@"`. **[ran]**

This is the same choice as in B. just doesn't make it easier or harder.

## Fixers, arguments and services

- **Fixers in order.** `fix: fix-lint fix-format` runs them in order. If the first exits 1, the second doesn't run. **[ran]** Linters often exit 1 when something is left to fix by hand. A `-` before the command goes on, but then the failure is lost and the exit code is 0. **[ran]**
- **Arguments for tests.** `just test -k 'a b' -x` works if the recipe has `[positional-arguments]`, takes `*args` and uses `"$@"`. With `{{args}}`, the space splits the argument. **[ran]** `--` is not needed, and is passed on to the tool if written. **[ran]**
- Arguments don't go through a group. `just ci -k x` is an error unless `ci` takes them too. **[ran]**
- **A service first.** Two parallel checks which depend on `up` ran it once, before both. **[ran]**
- **Stopping it after.** `tests && down` skips `down` if a test fails. **[ran]** A script recipe with `trap` works. **[ran]** An "always run this" dependency was [asked for](https://github.com/casey/just/issues/1902) and isn't there. **[read]**
- A service recipe in the project's file can't be a dependency inside Coat's module. The project can write `tests: up coat::tests`. **[ran]**

## Windows

All **[read]**, nothing was run:

- just needs `sh` on `PATH`, for example [from Git for Windows](https://github.com/casey/just/blob/1.60.0/README.md#windows). Or the justfile sets another shell for Windows only, with `[windows]` above `set shell`.
- `"$@"` [doesn't work the same way in PowerShell](https://github.com/casey/just/blob/1.60.0/README.md#positional-arguments).
- `#!` recipes with a `/` in the path need [`cygpath`](https://github.com/casey/just/blob/1.60.0/README.md#shebang-recipe-execution-on-windows).
- Only Ctrl-C is handled there, [no other signals](https://github.com/casey/just/blob/1.60.0/README.md#signal-handling).
- So recipes with one plain command, like `uv run ruff check`, are the safe kind.

## Where just comes from, and versions

- `uv add --dev rust-just==1.59.0` put it in `uv.lock`, and `uv run --locked just` used that version. **[ran]** So a project can pin it like any other tool.
- The package has only the program and no Python module. **[ran]** `getcoat` could depend on an exact version, but would call the program.
- There are wheels of 2 to 3 MB for macOS, Linux and Windows. **[read]** It's also on Homebrew, crates.io, npm and in many Linux distributions ([list](https://github.com/casey/just/blob/1.60.0/README.md#packages)). **[read]**
- `set minimum-version` makes an older just stop with a clear error. **[ran]** It exists since 1.55.0. An even older just stops too, with an error about the unknown setting. **[ran]**

### Renovate

Read at Renovate commit [`f9ee0f0`](https://github.com/renovatebot/renovate/tree/f9ee0f07010bbb1d12c10a3119d24c4d916ff114). I didn't run it.

- **It doesn't update versions inside a justfile.** There is [no just manager](https://github.com/renovatebot/renovate/tree/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/modules/manager), and I found no issue or PR for one.
- It does update just itself: `rust-just` in [`pyproject.toml` and `uv.lock`](https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/modules/manager/pep621/readme.md), and the version in the [`setup-just` action](https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/modules/manager/github-actions/known-actions/github-releases.ts).
- As with [`prek.toml`](prek-as-engine.md#renovate), this only matters if versions are in the generated file. With `uv run` they aren't.

## Compatibility

- just [promises](https://github.com/casey/just/blob/1.60.0/README.md#backwards-compatibility) that new releases won't break existing justfiles or commands, and that there will never be a 2.0. Bug fixes are an exception, and so are unstable features. **[read]**
- In the last year one release has a "Breaking" section: [1.59.0](https://github.com/casey/just/blob/1.60.0/CHANGELOG.md) needs file paths to be Unicode. **[read]** Before that, the last one for a stable feature was 0.11.0 in 2022. **[read]**
- I ran one setup with a module, an optional import, `[parallel]`, groups and arguments on 19 `rust-just` releases from 1.42.0 to 1.60.0. Exit codes were the same. The text differed in one letter: `Recipe` became `recipe`. **[ran]**
- **One real break happened inside that range.** In 1.47.0 parallel checks with a shared dependency didn't wait for it. [1.47.1](https://github.com/casey/just/pull/3139) fixed it two days later. **[ran]** So the version has to be pinned here too.
- The JSON dump is [stable since 1.15.0](https://github.com/casey/just/pull/1633). From 1.42.0 on, keys were only added. **[ran]** But in 1.57.0 a dependency on a module's recipe changed from `tests` to `coat::tests`, and the changelog has it [under "Misc"](https://github.com/casey/just/pull/3651). **[ran]**
- An unknown setting or attribute is an error, not a warning as in prek. **[ran]** So a typo can't pass quietly, but an old just can't read a newer file.

What Coat would need, and since when:

| Feature | Since |
| -- | -- |
| `mod` stable | 1.31.0, July 2024 |
| `[parallel]`, `[metadata]`, dependencies on a module's recipe | 1.42.0, July 2025 |
| `set minimum-version` | 1.55.0, June 2026 |
| `--jobs` | 1.56.0, July 2026 |

None of it is unstable. [The unstable features](https://github.com/casey/just/blob/1.60.0/src/unstable_feature.rs) are `[cache]`, glob imports, inline modules, lists and user-defined functions. **[read]** Coat could do without all of them, as it can write each name out.

## Maintainers, releases and publishing

- One main maintainer, [`casey`](https://github.com/casey/just), on a personal account. They have 1655 of about 2030 commits not made by bots, so 82%. The next person has 41. **[read]** That's about the same as prek.
- [Pull requests are turned off](https://github.com/casey/just/issues/3227) since April 2026. So if Coat needs a change, it can only ask. **[read]**
- 18 releases in 2026, two of them in the last three months. **[read]**
- The project is from 2016, has about 37000 stars and the CC0 license. **[read]**
- Binaries come from [GitHub Actions](https://github.com/casey/just/blob/1.60.0/.github/workflows/release.yaml) with a `SHA256SUMS` file. I found no attestations for them. **[read]**

**The PyPI package has a different owner.**

- [`rust-just`](https://pypi.org/project/rust-just/) is made by [`gnpaone`](https://github.com/gnpaone/rust-just), its only PyPI owner. just's README lists it as a way to install. **[read]**
- Their repo [copies just's code every day](https://github.com/gnpaone/rust-just/blob/master/.github/workflows/sync.yml) and [builds the wheels itself](https://github.com/gnpaone/rust-just/blob/master/.github/workflows/py-release.yml) in GitHub Actions. **[read]**
- **A version on PyPI can have newer code than just's release with that number.** Their copy is taken from the main branch, sometimes hours after the release. I compared just's tags of the last 18 releases with the tags in their repo and with the source packages on PyPI. 11 are the same, the four newest among them. The other 7 are the same as a later commit on just's main branch, 1 to 10 commits after the release: 1.46.0, 1.47.0, 1.49.0, 1.53.0, 1.54.0, 1.55.1 and 1.56.0. I found no changes of their own there. **[ran]** The copy also keeps files just has deleted, but they aren't compiled.
- It reaches the built package too. `rust-just` 1.54.0 accepts `set minimum-version`, which isn't in just's 1.54.0 source and came in 1.55.0. **[ran]**
- The workflow is set up for trusted publishing. But the macOS files of the four releases I looked at, 1.60.0 among them, have no attestations on PyPI. prek's do. **[read]**
- The last three releases came to PyPI 6 to 21 hours after GitHub. For 1.60.0 the automatic run was cancelled and a second one was started by hand. **[read]**
- So on PyPI just means trusting two people, and prek means trusting one.

## If Coat is deleted

| | just | prek |
| -- | -- | -- |
| Checks still run | Yes, `just check` | Yes, `prek run --all-files --group check` |
| What must stay installed | just, e.g. in `uv.lock` | prek, e.g. in `uv.lock` |
| Commit hook still works | Only if there was one, through prek or a plain hook | Yes |
| Editing it by hand | A list of plain commands | A TOML file of hooks |

- None of my test projects had Coat, and the justfile worked in all of them. **[ran]** The prek runs had no Coat either.
- It stops being true if recipes call Coat or a recorder from it, as in the last limit of C3. `--shell` on the command line avoids that.
- Coat would leave two files behind: its own, and one line in the project's justfile. Without Coat's file, a plain `import` or `mod` breaks every command in that justfile. `mod?` breaks only recipes which use it. **[ran]**

## Not established

- When `[defer]` or results as data come to just, or if they come at all.
- Why the PyPI files have no attestations.
- If the PyPI wheels are built from exactly what is in the `rust-just` tags. I compared only the repos and the source packages.
- If the exit codes are a promise. The README speaks only about justfiles and commands.
- Behaviour on Windows and Linux. Everything was run on macOS.
- Speed on a real project, compared with prek or Coat running the same commands.
