# What the first repos need from layers

Research for [issue 4](https://github.com/getcoat/coat/issues/4). It feeds three decisions: [what runs the checks](https://github.com/getcoat/coat/issues/7), [which files belong to Coat](https://github.com/getcoat/coat/issues/8) and [what a layer is made of](https://github.com/getcoat/coat/issues/10).

Two python repos were read in December 2026:

- **Bot**: a small bot, one package, no CI and no commit hooks
- **Backend**: a payment backend, an app at the root and a second package nested in the same repo

The backend is private, so its checks are described by what they do. Its files can't be linked. Nothing in either repo was run, only read.

Each item has one of three kinds:

- **Same**: the text works unchanged in any project which uses the same tool or framework
- **Values**: the same after some values change. The kind of value is named
- **Own**: only for that project

There are 193 items: 89 Same, 71 Values and 33 Own. Some rows group a few small things, so the counts show proportions, not exact numbers of settings.

## What Coat must be able to do

Letters and numbers point to the inventory below.

| # | Coat must be able to | Meaning | Needed by |
| -- | -- | -- | -- |
| 1 | Merge settings by key | Several layers and the project set different keys of one TOML, JSON or YAML file. | P1, P2, P5, P7, P10, P15-P18, P21, P23-P25, P29, C2, R2, R4-R8, A3 |
| 2 | Add items to a list | A layer, another layer and the project each put items into the same list. | P4, P8, P10-P14, P19, P20, P22, P26-P28, P30, P32, P33, P36, H1-H12, H28, R1, R3, R9, R10, R12-R20, F1 |
| 3 | Keep and control order | A list where the position of an item changes the result. | P10-P13, P34, P35, H2-H5, H13, H14, R1, R9-R18, F1, F2 |
| 4 | Fill in variables | Folder lists, package names, the Python version, the code host. One value lands in globs, regexes, commands and messages. | P6, P14, P16, P18, P19, P24, P32, P33, P36, H20, H21, H24, S1-S3, S6, S9-S17, S19, S20, S22-S29, S31, S32, T1, T2, T4-T9, C5, C7, W2-W4, W10, W11, R5, R10, R12, J8, J9, J12, J13, J18, J20, X1, X2, X4, A3, A9-A11, F1, F2 |
| 5 | Write a whole file | The file belongs to the layer from the first line to the last. | C1, C4-C7, W1, W5, W6, W9-W12, A2 |
| 6 | Own some files in a shared folder | Coat's files sit beside the project's files, and Coat touches only its own. | S1-S32, A5, A6, A8-A12 |
| 7 | Copy a folder or a link | Skill folders, their lock file and the link to them. | A4-A7 |
| 8 | Run a command as a check | With a file pattern, a folder to run in, an order, and whether it can fix. Extra arguments pass through. | H1-H27, H29, C5, J7-J10, J12, J15-J20 |
| 9 | Say when a check runs and what it needs | Commit, CI, by hand or on a schedule. Some need a database, the network or a secret. | H26, H29, T5, T6, W4, W8, J4, J7, J10, J13, J15, J19, J20 |
| 10 | Work per project and once per repo | The same check runs once for each project, or once for all of them. | P16, H20, H21, H24, T1, J12 |
| 11 | Bring the program a check needs | A released tool at a known version, or a script of the layer with its own dependencies. | P4, P5, H13-H16, H18-H27, H29, T1, T2, T4-T9, W9, X1-X4 |
| 12 | Run and keep what is the project's own | The project's own checks run in the same command, and its own settings live in the same files. | P3, P9, P31, P34, P35, S5, S7, S30, T3, T10, C3, W7, W8, R11, J1-J6, J11, J14, J15, X5, A1, A12-A14, F3-F8 |
| 13 | Accept an exception with a reason | A setting that makes a rule weaker, from a project or from a layer. | P24, P26-P28, P31, H28, C4, R3 |
| 14 | Write comments | Reasons beside a setting, and comments that other tools read. | P26, P30, P31, C4, R19, R20 |
| 15 | Let the update bot move pins | Versions and hashes inside files Coat wrote change without a new layer release. | P4, P7, H25-H27, C7, W3-W6, W9-W12, F3, F4 |
| 16 | Put CI together from parts | Jobs, their order, services and test commands differ by project. | W2-W4 |
| 17 | Test the rules of a layer | Each structural rule has examples and saved results. | H17, S1-S4, S6, S8-S29, S31, S32 |

The bot has 31 of the items, and 25 of them aren't its own: P1, P4, P6, P10-P12, P14, P16-P18, P20-P25, H13, H14, J1, J7, J10, J16, J17, F1, F2. For those Coat needs capabilities 1, 2, 3, 4, 8, 9, 10, 11, 12, 13, 15. No structural rules, scripts, skills or CI are among them.

## What this shows for each decision

### What runs the checks

- No single command runs every check of the backend today. J16 runs the hooks, J20 runs most of the rest, the image build (W5) runs only in CI, and tests against real services (J10) run weekly or by hand
- The commit hooks are already the main list. CI runs the same hooks file, and so does J16
- Section H has 28 checks and one skip setting (H28). One check isn't a hook at all (H29), and another is a hook which runs only when asked (H26)
- These don't run on commit: H26, H29, all tests with section T, J12, J15, J18 and W5
- Tests, T5, T6 and J15 need a running database. In CI the workflow starts it, locally a recipe does (J13). So something has to say what a check needs, and who starts it
- Ten checks look at the whole repo even if one file changed (H15-H24). For them the file pattern only decides if the check starts
- CI passes extra arguments to the test command, e.g. where to write the report. So a command must accept them
- `lint-check` changes files in one repo and not in the other (J17). `check` and `fix` as two separate commands would solve that, but the hooks fix files in place, so each check needs to know both ways
- J9 prints one line per check and keeps the full output in files. It's an example of how `coat check` could print

### Which files belong to Coat

- These files mix shared and own parts, so Coat can't own them as a whole: `pyproject.toml`, the hooks file, the Renovate config, the secret scan config, the CI job list, `.gitignore` and the justfile
- These folders mix shared and own files: structural rules with their tests, workflows, scripts, skills and agent guides
- These files or parts already have another writer: the dependency lock file, the lock file of the skills, and every pinned version Renovate updates
- A folder of skills can also have files git ignores, which exist only on one machine. Coat must not remove or report them
- `pyproject.toml` has tables which are always the project's own, e.g. P3 and P9. So the file stays the project's, even if Coat writes some tables
- The nested package has its own `pyproject.toml` with only test and dependency check settings. For linting it relies on the root one

### What a layer is made of

- Parts of settings: sections P, C and R, and the hooks list in H
- Whole files: sections C, W and A
- Single rule files with their tests: section S
- Commands: section H
- Programs: section X, and the shared code behind T1 and T2
- Skills and guides: section A
- 71 items need a value from the project. The most common is a list of folders: source, tests, migrations, scripts
- Checks written as tests (T) don't fit any of these forms well. A layer could ship a package with the check, but the project still has to call it with its own app or models

## Awkward cases

### Order matters

| Where | Why |
| -- | -- |
| Text fixers H2-H5 | One pass is enough only in this order, e.g. removing spaces can leave an empty last line |
| Linter before formatter, H13 and H14 | Fixes by the linter can need formatting |
| Renovate rules R9-R18 | A later rule wins over an earlier one for the same update |
| Renovate presets R1 | A later preset can change what an earlier one set |
| Warning filters P12, P13 | The last filter that matches wins |
| Default test arguments P10, P11 | An option and its value are two items in a row. A later filter replaces an earlier one, which is how J10 works |
| Module order P34, P35 | The order of the list is the rule itself |
| `.gitignore` and the image allow list F1, F2 | A later line can undo an earlier one |

The rule families in P20 have no order. So Coat has to know for each list if order matters.

### Comments carry meaning

- Reasons stand beside one item of a list (P26, P31) or above a hook (H2, H13). Merging only the data would lose them
- Some comments are read by tools. A version comment stands next to each pinned hash, and Renovate finds some versions only by the comment above (R19, R20). Losing it stops the updates
- JSON has no comments, so Renovate rules carry the reason in a description field. Some of these name the project's own files

### The same value in many places

- The Python version is in six places in the backend: both `pyproject.toml` files, the local version file, the CI step and both stages of the Dockerfile. It has four forms: a plain version, a range and two kinds of image tag
- "Skip the vendored skills" is set in four configs: linter, type checker, hooks and Renovate (P27, P28, H28, R3). Each has its own syntax. In the hooks it's one regex and not a list, so two layers can't just add to it
- The folder list of H20 is written twice, as arguments and as a regex in the file pattern
- Test folders are globs in the rules, paths in the scripts and a regex in the hooks
- The local database image and the one in CI must be the same. Only Renovate grouping keeps them together

### Pins inside written files

Workflows, hooks and the Python setup step hold pinned versions, and Renovate changes them. If Coat owns those files, `coat check` would report each such change as made by hand. If only the layer can change them, every version bump needs a layer release.

### Checks that need a program

- Released tools: linter, type checker, import check and so on. In the backend most come from the dev dependencies, and the hooks call them from there. H1-H12 are built into the hooks tool. H25-H27 are installed by it, each with its own pin
- The bot uses a linter installed on the machine, so its version isn't set anywhere
- Scripts of its own: X1-X3 can work in any project. X1 and X2 keep their settings as constants at the top of the file, so they would need options first
- X1 needs a dependency group (P5), and that group needs a setting in another tool (P30). So one check brings a script, a dependency, a hook and two settings
- X4 and X5 import the app, so they stay in the project
- C5 runs the linter and formatter from the migration tool, outside of the hooks

### Rules that belong together

- S8 allows only the comments S4 and S24 ask for, and S17 covers the places where S24 doesn't apply. Taking one without the others gives wrong results
- S10 and S25 split files between them in the same way
- Some rule messages name a helper, a class or a document of the project (S1, S11, S12, S15). The rule is shared, the message isn't
- S32 has examples with the project's names. If a rule gets variables, its tests need them too

### Settings that weaken a rule

"Layers only add" isn't enough to keep rules strict. Adding to a list of rules makes it stricter, but adding to a list of exceptions makes it weaker. Coat can't see the difference without being told per setting.

| Setting | Who would need it |
| -- | -- |
| Rules off because of a framework (P26) | A layer for that framework, so a layer weakens another one |
| A rule family off in tests (P24) | The smallest layer itself, both repos have it |
| Vendored folder skipped (P27, P28, H28, R3) | The layer which brings the skills |
| Packages loaded by name (P31) | The project |
| Ignored messages about newer syntax (C4) | The layer with the workflows, until the tool supports it |
| Allowed places inside a structural rule (S1, S3, S12, S16) | The project, through a variable |

No code in either repo turns a check off with a comment in place. All exceptions are in the configs.

### Skills

- The skills are used unchanged, the project adds nothing to them. So copying whole folders is enough today
- The lock file belongs to the tool which installs skills. If Coat copies skills too, there are two owners
- Two skills have local changes and aren't in the lock file, so the lock file isn't a full list
- One vendored skill brings its own CI workflow, scripts and agent guide. Tools which search the whole repo find them, so they need the skip settings above

### Own rules in the same place

33 items are only for one project, and they sit in the same files and folders as the shared ones. The backend has its own structural rules (S5, S7, S30), import rules (P34, P35), tests (T3, T10) and a check in CI (J15). They have to keep running from the same command.

## Inventory

"For each" says if the item exists once per project or once per repo. "Runs" for a setting is the tool that reads it.

### P. Settings in `pyproject.toml`

The nested package of the backend repeats P10, P12, P15 and P16 in its own file. Everything else about linting, formatting and types is set once at the root and covers both packages.

| # | What it does | Repo | Kind | Runs | For each | Coat must |
| -- | -- | -- | -- | -- | -- | -- |
| P1 | The project isn't installed as a package | Bot | Same | install | project | merge keys (1) |
| P2 | Delay before a new release of a dependency is taken | Backend | Same | locking | repo | merge keys (1) |
| P3 | Workspace members, and which dependencies come from the workspace | Backend | Own | locking | repo | leave own (12) |
| P4 | Dev dependencies: test runner, linters, type checker. The bot lists only the test runner | Both | Values: tool versions | install | repo | add to list (2), bring program (11), move pins (15) |
| P5 | A dependency group for one check script | Backend | Same | install | repo | merge keys (1), bring program (11) |
| P6 | Supported Python version | Both | Values: Python version | install | project | fill in (4) |
| P7 | Build backend with an upper bound | Backend | Same | build | project | merge keys (1), move pins (15) |
| P8 | Marker that stops a private package from being uploaded | Backend | Same | publish | project | add to list (2) |
| P9 | Name, description, dependencies, entry points | Both | Own | install | project | leave own (12) |
| P10 | Default test arguments: import mode and strict markers | Both | Same | tests | project | merge keys (1), add to list (2), keep order (3) |
| P11 | Tests against real services are left out unless asked for | Both | Same | tests | project | add to list (2), keep order (3) |
| P12 | Deprecation warnings fail the tests | Both | Same | tests | project | add to list (2), keep order (3) |
| P13 | One library warning fails the tests, as it means circular tables | Backend | Same | tests | project | add to list (2), keep order (3) |
| P14 | The marker for tests against real services, with a description | Both | Values: description text | tests | project | add to list (2), fill in (4) |
| P15 | A test expected to fail must fail | Backend | Same | tests | project | merge keys (1) |
| P16 | Test folder and import path | Both | Values: test folders | tests | project | merge keys (1), fill in (4), per project (10) |
| P17 | Line length | Both | Same | lint | repo | merge keys (1) |
| P18 | Oldest Python version the linter targets | Bot | Values: Python version | lint | project | merge keys (1), fill in (4) |
| P19 | Source folders, for sorting imports | Backend | Values: source folders | lint | repo | add to list (2), fill in (4) |
| P20 | Lint rule families: 20, the same list in both | Both | Same | lint | repo | add to list (2) |
| P21 | Preview lint rules are on | Both | Same | lint | repo | merge keys (1) |
| P22 | Unused imports are reported but not removed | Both | Same | lint | repo | add to list (2) |
| P23 | Complexity limit | Both | Same | lint | repo | merge keys (1) |
| P24 | One rule family is off in tests | Both | Values: test folders | lint | repo | merge keys (1), fill in (4), allow exception (13) |
| P25 | Ban on mocking libraries, with a message. The bot bans one name, the backend three | Both | Same | lint | repo | merge keys (1) |
| P26 | Two lint rules are off because frameworks trip them, each with a reason in a comment | Backend | Same | lint | repo | add to list (2), allow exception (13), keep comments (14) |
| P27 | The linter and formatter skip vendored skills | Backend | Same | lint | repo | add to list (2), allow exception (13) |
| P28 | The type checker skips vendored skills | Backend | Same | types | repo | add to list (2), allow exception (13) |
| P29 | Two type checker rules raised to errors | Backend | Same | types | repo | merge keys (1) |
| P30 | The dependency check counts the group from P5 as the app's own, with a reason in a comment | Backend | Same | dependency check | project | add to list (2), keep comments (14) |
| P31 | The dependency check ignores packages loaded by name, each with a reason in a comment | Backend | Own | dependency check | project | leave own (12), allow exception (13), keep comments (14) |
| P32 | Import check: which packages it covers | Backend | Values: package names | import check | repo | add to list (2), fill in (4) |
| P33 | Import check: the shared package never imports the app | Backend | Values: package names | import check | repo | add to list (2), fill in (4) |
| P34 | Import check: the order of the app's modules | Backend | Own | import check | repo | keep order (3), leave own (12) |
| P35 | Import check: generic code never imports its plugins | Backend | Own | import check | repo | keep order (3), leave own (12) |
| P36 | Import check: test factories are imported only by other factories | Backend | Values: package names | import check | repo | add to list (2), fill in (4) |

### H. Checks in the commit hooks

The backend keeps them in one YAML file for the repo. CI runs the same list on every file. The bot has no hooks, it runs H13 and H14 by hand.

| # | What it does | Repo | Kind | Runs | For each | Coat must |
| -- | -- | -- | -- | -- | -- | -- |
| H1 | No merge conflict markers | Backend | Same | commit, CI | repo | add to list (2), run command (8) |
| H2 | Remove the byte order mark | Backend | Same | commit, CI | repo | add to list (2), keep order (3), run command (8) |
| H3 | Remove trailing spaces | Backend | Same | commit, CI | repo | add to list (2), keep order (3), run command (8) |
| H4 | One newline at the end of a file | Backend | Same | commit, CI | repo | add to list (2), keep order (3), run command (8) |
| H5 | One kind of line ending | Backend | Same | commit, CI | repo | add to list (2), keep order (3), run command (8) |
| H6 | No file names which differ only by case | Backend | Same | commit, CI | repo | add to list (2), run command (8) |
| H7 | Scripts with a shebang are executable | Backend | Same | commit, CI | repo | add to list (2), run command (8) |
| H8 | JSON files parse | Backend | Same | commit, CI | repo | add to list (2), run command (8) |
| H9 | TOML files parse | Backend | Same | commit, CI | repo | add to list (2), run command (8) |
| H10 | YAML files parse | Backend | Same | commit, CI | repo | add to list (2), run command (8) |
| H11 | No broken links to files | Backend | Same | commit, CI | repo | add to list (2), run command (8) |
| H12 | No private keys | Backend | Same | commit, CI | repo | add to list (2), run command (8) |
| H13 | Lint python and fix, before the formatter | Both | Same | commit, CI; bot by hand | repo | keep order (3), run command (8), bring program (11) |
| H14 | Format python | Both | Same | commit, CI; bot by hand | repo | keep order (3), run command (8), bring program (11) |
| H15 | The lock file matches the project files | Backend | Same | commit, CI | repo | run command (8), bring program (11) |
| H16 | Structural code rules (section S) | Backend | Same | commit, CI | repo | run command (8), bring program (11) |
| H17 | Tests of the structural rules | Backend | Same | commit, CI | repo | run command (8), test rules (17) |
| H18 | Type check | Backend | Same | commit, CI | repo | run command (8), bring program (11) |
| H19 | Import check | Backend | Same | commit, CI | repo | run command (8), bring program (11) |
| H20 | Missing and unused dependencies of the app | Backend | Values: source folders | commit, CI | project | fill in (4), run command (8), per project (10), bring program (11) |
| H21 | The same for the nested package, with its own config | Backend | Values: project folder | commit, CI | project | fill in (4), run command (8), per project (10), bring program (11) |
| H22 | Security check of CI workflows | Backend | Same | commit, CI | repo | run command (8), bring program (11) |
| H23 | Layout and conventions of CI workflows (script X1) | Backend | Same | commit, CI | repo | run command (8), bring program (11) |
| H24 | A test helper is defined only once (script X2) | Backend | Values: test folders | commit, CI | project | fill in (4), run command (8), per project (10), bring program (11) |
| H25 | Secret scan of the change | Backend | Same | commit, CI | repo | run command (8), bring program (11), move pins (15) |
| H26 | Secret scan of the full git history | Backend | Same | CI, by hand | repo | run command (8), pick when (9), bring program (11), move pins (15) |
| H27 | Syntax check of CI workflows | Backend | Same | commit, CI | repo | run command (8), bring program (11), move pins (15) |
| H28 | Hooks skip vendored skills | Backend | Same | commit, CI | repo | add to list (2), allow exception (13) |
| H29 | Dependencies have no known vulnerabilities. Not a hook, a plain command | Backend | Same | CI, by hand | repo | run command (8), pick when (9), bring program (11) |

### S. Structural code rules

One file per rule, plus a test and saved results per rule. All in the backend, all run at commit and in CI, once for the repo.

| # | What it does | Repo | Kind | Runs | For each | Coat must |
| -- | -- | -- | -- | -- | -- | -- |
| S1 | Commit and roll back a transaction only in one place | Backend | Values: allowed folder | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S2 | Tests replace app dependencies only in the root test setup | Backend | Values: test setup file | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S3 | Only the shared HTTP client imports the HTTP library | Backend | Values: client module, test folders | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S4 | An import inside a function needs a written reason | Backend | Same | commit, CI | repo | part of folder (6), test rules (17) |
| S5 | A rule about its own domain | Backend | Own | commit, CI | repo | part of folder (6), leave own (12) |
| S6 | Migrations change only the schema | Backend | Values: migrations folder | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S7 | A rule about its own domain | Backend | Own | commit, CI | repo | part of folder (6), leave own (12) |
| S8 | No comments, except the reasons S4 and S24 ask for | Backend | Same | commit, CI | repo | part of folder (6), test rules (17) |
| S9 | No assertion on a constant | Backend | Values: test folders | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S10 | No docstrings, except where users read them | Backend | Values: source folders, schema file name | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S11 | Tests don't build their own HTTP client | Backend | Values: test folders, helper names | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S12 | Raise the project's error class, not the framework's | Backend | Values: error class and its module | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S13 | Tests don't build database models by hand | Backend | Values: models module, test folders | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S14 | Tests don't patch code | Backend | Values: test folders | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S15 | A list of one item is read with a helper, not unpacked | Backend | Values: helper name | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S16 | Tests don't write raw rows | Backend | Values: test folders, factory file name | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S17 | The reason from S24 isn't left where S24 doesn't ask for it | Backend | Values: source folders | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S18 | Don't merge stale database objects | Backend | Same | commit, CI | repo | part of folder (6), test rules (17) |
| S19 | Endpoints and services hold no database queries | Backend | Values: file names | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S20 | No tests of dev scripts | Backend | Values: test and script folders | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S21 | Don't hide circular foreign keys | Backend | Same | commit, CI | repo | part of folder (6), test rules (17) |
| S22 | One list of cases per test | Backend | Values: test folders | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S23 | Every test case has a name | Backend | Values: test folders | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S24 | Raw SQL needs a written reason | Backend | Values: source folders | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S25 | In schema files only classes have docstrings | Backend | Values: schema file name | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S26 | API field descriptions are short | Backend | Values: source folders | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S27 | Docstrings are short | Backend | Values: source folders | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S28 | Test names are short | Backend | Values: test folders | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S29 | A skipped test links an issue | Backend | Values: test folders, issue address | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S30 | A rule about its own domain | Backend | Own | commit, CI | repo | part of folder (6), leave own (12) |
| S31 | Every test asserts something | Backend | Values: test folders | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |
| S32 | The tests and saved results of these rules, one pair per rule | Backend | Values: same as the rule | commit, CI | repo | fill in (4), part of folder (6), test rules (17) |

### T. Checks written as tests

They import the app and look at its models, routes or migrations, so a linter can't do them. They run with the tests, in CI and by hand.

| # | What it does | Repo | Kind | Runs | For each | Coat must |
| -- | -- | -- | -- | -- | -- | -- |
| T1 | Exceptions are defined only in error modules. Runs for both packages | Backend | Values: package names | tests | project | fill in (4), per project (10), bring program (11) |
| T2 | Every API operation has typed responses, documented errors and a stable id | Backend | Values: app object | tests | project | fill in (4), bring program (11) |
| T3 | Two rules about its own API | Backend | Own | tests | project | leave own (12) |
| T4 | Requests use only a listed set of custom headers | Backend | Values: header names | tests | project | fill in (4), bring program (11) |
| T5 | Migrations give the same schema as the models. Needs a database | Backend | Values: models, app settings | tests | project | fill in (4), pick when (9), bring program (11) |
| T6 | Migrations go down to nothing and up again. Needs a database | Backend | Values: models, app settings | tests | project | fill in (4), pick when (9), bring program (11) |
| T7 | There is one latest migration | Backend | Values: migrations config | tests | project | fill in (4), bring program (11) |
| T8 | Every foreign key says what happens on delete | Backend | Values: models | tests | project | fill in (4), bring program (11) |
| T9 | Relations never load by accident, and each foreign key has one | Backend | Values: models | tests | project | fill in (4), bring program (11) |
| T10 | A rule about its own domain | Backend | Own | tests | project | leave own (12) |

### C. Config files of single tools

| # | What it does | Repo | Kind | Runs | For each | Coat must |
| -- | -- | -- | -- | -- | -- | -- |
| C1 | Where the structural rules and their tests are | Backend | Same | commit, CI | repo | whole file (5) |
| C2 | The secret scan starts from the tool's default rules | Backend | Same | commit, CI | repo | merge keys (1) |
| C3 | The project's own entries for the secret scan | Backend | Own | commit, CI | repo | leave own (12) |
| C4 | The workflow syntax check ignores two messages about newer syntax, with a link in a comment | Backend | Same | commit, CI | repo | whole file (5), allow exception (13), keep comments (14) |
| C5 | Migration tool config. It also formats and lints each new migration | Backend | Values: migrations folder | by hand | project | fill in (4), whole file (5), run command (8) |
| C6 | Template for new migrations | Backend | Same | by hand | project | whole file (5) |
| C7 | Python version for local work | Backend | Values: Python version | install | repo | fill in (4), whole file (5), move pins (15) |

### W. CI workflows

The bot has none.

| # | What it does | Repo | Kind | Runs | For each | Coat must |
| -- | -- | -- | -- | -- | -- | -- |
| W1 | Runs on a pull request, with one last job that passes only if every job did | Backend | Same | CI | repo | whole file (5) |
| W2 | The list of jobs: lint first, then tests, API document and image build | Backend | Values: test commands, jobs | CI | repo | fill in (4), CI parts (16) |
| W3 | Lint job: extra commands, then all hooks, and it shows the diff | Backend | Values: extra commands | CI | repo | fill in (4), move pins (15), CI parts (16) |
| W4 | Test job with a database and a second service beside it | Backend | Values: services, test commands | CI | repo | fill in (4), pick when (9), move pins (15), CI parts (16) |
| W5 | Builds the image without pushing it | Backend | Same | CI | repo | whole file (5), move pins (15) |
| W6 | Builds and pushes the image with build records | Backend | Same | CI | repo | whole file (5), move pins (15) |
| W7 | Deploys after the checks pass | Backend | Own | CI | repo | leave own (12) |
| W8 | Weekly tests against real services. Needs secrets | Backend | Own | schedule | repo | pick when (9), leave own (12) |
| W9 | Comments on a pull request with the versions its lock file changes (script X3) | Backend | Same | CI | repo | whole file (5), bring program (11), move pins (15) |
| W10 | Runs Renovate from the repo, for hosts where that's needed | Backend | Values: code host | schedule | repo | fill in (4), whole file (5), move pins (15) |
| W11 | Shared step: set up Python | Backend | Values: Python version | CI | repo | fill in (4), whole file (5), move pins (15) |
| W12 | Shared step: upload test results | Backend | Same | CI | repo | whole file (5), move pins (15) |

### R. Renovate

One JSON file for the repo, in the backend only. It runs weekly.

| # | What it does | Repo | Kind | Runs | For each | Coat must |
| -- | -- | -- | -- | -- | -- | -- |
| R1 | Nine shared presets | Backend | Same | Renovate | repo | add to list (2), keep order (3) |
| R2 | Time zone, and no updates outside the schedule | Backend | Same | Renovate | repo | merge keys (1) |
| R3 | Skipped folders, vendored skills among them | Backend | Same | Renovate | repo | add to list (2), allow exception (13) |
| R4 | How long a release waits before it's offered | Backend | Same | Renovate | repo | merge keys (1) |
| R5 | Labels on pull requests | Backend | Values: label names | Renovate | repo | merge keys (1), fill in (4) |
| R6 | Alerts for known vulnerabilities | Backend | Same | Renovate | repo | merge keys (1) |
| R7 | Hook versions are updated too | Backend | Same | Renovate | repo | merge keys (1) |
| R8 | Style of commits and notifications | Backend | Same | Renovate | repo | merge keys (1) |
| R9 | Rule: image digests move together with the other small updates | Backend | Same | Renovate | repo | add to list (2), keep order (3) |
| R10 | Rule: how to read the version in one base image's tag | Backend | Values: image name and tag | Renovate | repo | add to list (2), keep order (3), fill in (4) |
| R11 | Rule: how to read the version of the deploy action | Backend | Own | Renovate | repo | keep order (3), leave own (12) |
| R12 | Rule: a new Python version moves everywhere at once, after approval | Backend | Values: image name | Renovate | repo | add to list (2), keep order (3), fill in (4) |
| R13 | Rule: updates inside a range change only the lock file | Backend | Same | Renovate | repo | add to list (2), keep order (3) |
| R14 | Rule: updates past an upper bound wait for approval | Backend | Same | Renovate | repo | add to list (2), keep order (3) |
| R15 | Rule: a full refresh of the lock file waits for approval | Backend | Same | Renovate | repo | add to list (2), keep order (3) |
| R16 | Four rules: the waiting time by kind of update | Backend | Same | Renovate | repo | add to list (2), keep order (3) |
| R17 | Rule: major versions wait for approval | Backend | Same | Renovate | repo | add to list (2), keep order (3) |
| R18 | Rule: one family of packages moves together | Backend | Same | Renovate | repo | add to list (2), keep order (3) |
| R19 | Finds tool versions in workflows by the comment above them | Backend | Same | Renovate | repo | add to list (2), keep comments (14) |
| R20 | Finds image versions in workflows by the comment above them | Backend | Same | Renovate | repo | add to list (2), keep comments (14) |

### J. Recipes in the justfile

Each repo has one justfile. Recipes with the same job in both repos share a row.

| # | What it does | Repo | Kind | Runs | For each | Coat must |
| -- | -- | -- | -- | -- | -- | -- |
| J1 | List the recipes | Both | Same | by hand | repo | leave own (12) |
| J2 | Start the app | Both | Own | by hand | project | leave own (12) |
| J3 | Start the background worker | Backend | Own | by hand | project | leave own (12) |
| J4 | Set up a checkout: dependencies, commit hooks, local settings | Backend | Own | by hand | repo | pick when (9), leave own (12) |
| J5 | Two private helpers for local setup | Backend | Own | by hand | repo | leave own (12) |
| J6 | A helper for local API calls | Backend | Own | by hand | project | leave own (12) |
| J7 | Run the tests, with any extra arguments. In parallel in the backend | Both | Same | CI, by hand | project | run command (8), pick when (9) |
| J8 | Run only the test files changed since a branch, or all if shared test code changed | Backend | Values: test folders, shared test files, branch | by hand | project | fill in (4), run command (8) |
| J9 | Run lint, tests and J15, print one line per check and keep the full output in files | Backend | Values: list of checks | by hand | repo | fill in (4), run command (8) |
| J10 | Run the tests against real services | Both | Same | schedule, by hand | project | run command (8), pick when (9) |
| J11 | A helper for one of those tests | Backend | Own | by hand | project | leave own (12) |
| J12 | Run the nested package's tests with only the dependencies it declares | Backend | Values: package name, folder | CI, by hand | project | fill in (4), run command (8), per project (10) |
| J13 | Start the local services | Backend | Values: services file | by hand | repo | fill in (4), pick when (9) |
| J14 | Seven database helpers: apply, create and undo migrations, seed, reset, clean up, query plans | Backend | Own | by hand | project | leave own (12) |
| J15 | Check that the models need no new migration. Needs a database and the app | Backend | Own | CI, by hand | project | run command (8), pick when (9), leave own (12) |
| J16 | Lint every file, new ones included, and fix. All hooks in the backend, linter and formatter in the bot | Both | Same | by hand | repo | run command (8) |
| J17 | `lint-check`: changes nothing in the bot, but in the backend it's another name for J16, which fixes | Both | Same | by hand | repo | run command (8) |
| J18 | Write the API document (script X4) | Backend | Values: app object | CI, by hand | project | fill in (4), run command (8) |
| J19 | Run the slow checks the hooks skip: H26 and H29 | Backend | Same | CI, by hand | repo | run command (8), pick when (9) |
| J20 | Run what CI runs besides the hooks: J19, both test runs, J15 and J18 | Backend | Values: list of checks | by hand | repo | fill in (4), run command (8), pick when (9) |

### X. Scripts

All in the backend, in one folder.

| # | What it does | Repo | Kind | Runs | For each | Coat must |
| -- | -- | -- | -- | -- | -- | -- |
| X1 | Orders the keys of workflow files, fixes what it can and reports the rest: pinned versions, names, write permissions with a reason. Needs a YAML library | Backend | Values: allowed names and reasons | commit, CI | repo | fill in (4), bring program (11) |
| X2 | Finds test helpers defined twice. Needs only python | Backend | Values: test folders | commit, CI | project | fill in (4), bring program (11) |
| X3 | Compares two lock files and writes a table. Needs a library and the network | Backend | Same | CI | repo | bring program (11) |
| X4 | Writes the API document. Needs the app | Backend | Values: app object | CI, by hand | project | fill in (4), bring program (11) |
| X5 | Local databases, ports and the check behind J15. Needs the app | Backend | Own | CI, by hand | project | leave own (12) |

### A. Agent files and skills

All in the backend. No tool runs them, agents read them.

| # | What it does | Repo | Kind | Runs | For each | Coat must |
| -- | -- | -- | -- | -- | -- | -- |
| A1 | Main guide for agents. General rules and the project's own in one file | Backend | Own | read | repo | leave own (12) |
| A2 | One-line file that points another agent tool to the guide | Backend | Same | read | repo | whole file (5) |
| A3 | Agent tool settings: code host, and no attribution lines | Backend | Values: code host | read | repo | merge keys (1), fill in (4) |
| A4 | Link from one agent tool's folder to the skills | Backend | Same | read | repo | copy folder (7) |
| A5 | 26 skills from two public collections, pinned to a commit | Backend | Same | read | repo | part of folder (6), copy folder (7) |
| A6 | Two more skills with local changes, left out of the lock file | Backend | Same | read | repo | part of folder (6), copy folder (7) |
| A7 | Lock file of the skills with a hash for each. Another tool writes it | Backend | Same | read | repo | copy folder (7) |
| A8 | Guide: how to use the glossary and ADRs | Backend | Same | read | repo | part of folder (6) |
| A9 | Guide: labels for triage | Backend | Values: label names | read | repo | fill in (4), part of folder (6) |
| A10 | Guide: how to use the issue tracker | Backend | Values: code host, repo name | read | repo | fill in (4), part of folder (6) |
| A11 | Guide: how a spec is built and reviewed | Backend | Values: command names, folders | read | repo | fill in (4), part of folder (6) |
| A12 | Guide: notes on the deployed app | Backend | Own | read | repo | part of folder (6), leave own (12) |
| A13 | Coding standards. General rules and the project's own in one file | Backend | Own | read | repo | leave own (12) |
| A14 | Glossary, ADRs and project docs | Backend | Own | read | repo | leave own (12) |

### F. Other files

| # | What it does | Repo | Kind | Runs | For each | Coat must |
| -- | -- | -- | -- | -- | -- | -- |
| F1 | Files git ignores. The backend's list is much longer | Both | Values: own generated files | always | repo | add to list (2), keep order (3), fill in (4) |
| F2 | Files the image build can see: nothing, then a list of what's allowed | Both | Values: source folders | image build | project | keep order (3), fill in (4) |
| F3 | Dockerfile: a build stage, then a small image without root. Same idea in both, different lines | Both | Own | image build | project | leave own (12), move pins (15) |
| F4 | Services for local work | Backend | Own | by hand | repo | leave own (12), move pins (15) |
| F5 | Deployment config | Backend | Own | deploy | project | leave own (12) |
| F6 | Example of local settings. Seen, not opened | Both | Own | by hand | project | leave own (12) |
| F7 | Lock file of the dependencies. The package manager writes it | Both | Own | install | repo | leave own (12) |
| F8 | Readme | Both | Own | read | repo | leave own (12) |

## Counts

| Section | Same | Values | Own | All |
| -- | -- | -- | -- | -- |
| P. Settings in pyproject.toml | 21 | 10 | 5 | 36 |
| H. Checks in the commit hooks | 26 | 3 | 0 | 29 |
| S. Structural code rules | 4 | 25 | 3 | 32 |
| T. Checks written as tests | 0 | 8 | 2 | 10 |
| C. Config files of single tools | 4 | 2 | 1 | 7 |
| W. CI workflows | 5 | 5 | 2 | 12 |
| R. Renovate | 16 | 3 | 1 | 20 |
| J. Recipes in the justfile | 6 | 6 | 8 | 20 |
| X. Scripts | 1 | 3 | 1 | 5 |
| A. Agent files and skills | 6 | 4 | 4 | 14 |
| F. Other files | 0 | 2 | 6 | 8 |
| All | 89 | 71 | 33 | 193 |
