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

**Tool**:
A program a **check** runs, e.g. ruff. A layer sets its minimum version, and the **project** has the real one.
_Avoid_: Linter, dependency

**Owned**:
Written by Coat and changed only through it: a whole file, a **key** or a **block**. Everything else in a file belongs to the **project**.
_Avoid_: Managed, generated

**Key**:
A named setting in a file the **project** also edits, with everything under it, e.g. all of `tool.ruff`.
_Avoid_: Table, section

**Block**:
The lines between Coat's two marker comments in a text file the **project** also edits.
_Avoid_: Section, region
