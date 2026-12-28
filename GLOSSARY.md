# Coat

A CLI that gives projects opt-in layers of code quality.

## Language

**Project**:
A folder with its own list of layers. Most **repos** have one, at the root.
_Avoid_: Package, workspace, target

**Repo**:
A git repository with one `coat.toml`, holding one or more **projects**.
_Avoid_: Project, monorepo

**Check**:
Something Coat runs that passes or fails, and never changes files. Some checks also have a fix, which does.
_Avoid_: Hook, task
