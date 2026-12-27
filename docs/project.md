# Coat

This is a starting point, things here will change, and each feature is grilled before it's built. Decisions go to `docs/adr/`, terms to `GLOSSARY.md`, and each piece of work gets its own spec and tickets. If any of those disagree with this file, they win.

## Why

I have many projects, mostly python, and I want all of them to follow the same standards: linting, types, tests, CI and so on. Currently I improve the standards in whichever repo is ahead, usually the newest one, as there is more freedom to experiment there. Then I port it to the others by hand, and every new project starts as a copy of the best one. But no single repo has all the improvements.

The porting works while I'm working on both repos, and then it stops, even for security fixes. Small projects get it worse: the ruff config gets copied, but not the hooks, CI or type checker, as those need their own files.

Writing the rules down doesn't help much either, I have conventions which only one repo follows. What does work is something repos depend on, like shared workflows or packages, as they get updated with a version bump.

Shared configs alone don't solve it. ruff can extend only one local file, ty can't extend anything yet, and pytest never merges configs. So something has to write the files into each repo.

## The idea

A project lists its layers in `coat.toml`, then Coat writes the config files and runs the checks. A small bot may use one layer, a payment backend maybe five. The rules for writing code are the same in both, the backend just has more checks around it.

```toml
# coat.toml
layers = ["bitcart/base", "bitcart/shipped"]

[sources]
bitcart = { git = "https://github.com/bitcart/standards", tag = "v1.0.0" }
```

If a repo has several languages, each folder gets its own layers:

```toml
[[project]]
path = "backend"
language = "python"
layers = ["bitcart/service", "bitcart/strict"]

[[project]]
path = "frontend"
language = "typescript"
layers = ["bitcart/app", "bitcart/strict"]
```

Coat itself knows only file formats, how to merge layers and how to run checks. Everything about ruff, ty, oxlint and the actual rules is in the layers, and they live in other repos.

The commands should be the same everywhere:

| Command                  | Does                                                                                 |
| ------------------------ | ------------------------------------------------------------------------------------ |
| `coat sync`              | writes the config files, and removes ones a layer no longer has                      |
| `coat check`             | fails if generated files were changed by hand or are outdated, then runs every check |
| `coat fix`               | runs everything that can fix itself                                                  |
| `coat test`              | runs the tests                                                                       |
| `coat ci`                | `check`, then `test`                                                                 |
| `coat explain <setting>` | shows which layer set it                                                             |

0.0.1 has none of this. Its `coat check` just runs a list of commands from `coat.toml`, and that format will be replaced.

## How it should work

- Generated files are normal files and are committed. Editors, agents and plain `ruff check` see the same rules as `coat check`, and if you delete Coat, the repo still works
- Layers only add, one layer can't make another one weaker
- You pick only the layers you need, e.g. a library never needs the service one
- A layer can have a part for each language, so `strict` means the same thing in python and typescript but uses different tools
- Layers are data: config files and templates with a few variables. If a check needs code, it's a separate program which the layer runs
- For any setting you can find out which layer it came from
- If a tool can share configs by itself (oxlint and typescript can), Coat writes a small file that uses it. When ruff or ty can do the same, we can remove code from Coat

## Updating the layers

1. Some project tries a new thing by overriding its layers locally. It can also point the source to a local folder or a branch
2. When it works well and a second project needs it, it's moved to a layer and we release a new version of the layers
3. Other projects bump the version and run `coat sync`, and the diff shows what changed

## Releases

Coat runs on dev machines and in CI of every project which uses it, so releases must be well protected. Before anything important depends on it, PyPI and npm releases should be published from Github Actions with trusted publishing, without stored tokens.

Downloading layers must never run any code. Running their checks does, so sources are always pinned.

## Names

The command is `coat`, the package is `getcoat` both on PyPI and npm, and the site is getcoat.dev. `coat` on PyPI and npm are unrelated projects, so in docs we always write `uvx getcoat` and `npx getcoat`.

The npm package just runs the same version from PyPI. So the versions must match, and PyPI is published first.

## Plans

Bitcart, its libraries and plugins, and my small tools go first. Python first, then typescript.

Maybe later a company could add its own layers on top of someone else's. I won't build anything for it now, but the config format should allow it.

Not in the first version: installing tools, caching, plugin system, dashboards, staged rollouts, rewriting it in Rust or Go.

If updating the first projects to a second release of their layers isn't clearly easier than porting by hand, Coat isn't worth it, and shared workflows and packages would be enough.

## Open questions

Later ones depend on the earlier ones.

1. What runs the checks, Coat itself or prek? Coat could write a prek config and call it, as prek has hook groups which fit `check` and `fix`. Then hooks, CI and terminal use the same list, but we depend on where prek goes and on its output
2. How do layers merge? Maybe tables by key, lists add up, and if two layers set one value differently it's an error, unless one of them says it overrides the other
3. Can a project loosen a rule from a layer, and does it need to give a reason?
4. What is the minimum for every project? Do we need types and tests even for a one-off script?
5. Are commit hooks in the smallest layer or in a later one?
6. How does an old repo join? Either accept existing problems in a baseline and block only new ones, or fix everything first
7. How do we download and pin layers? Is a git tag enough, or should the commit be saved in a lock file?
8. How do updates arrive? E.g. a renovate PR with `coat sync` run on it
