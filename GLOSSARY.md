# Coat

A CLI that gives projects opt-in layers of code quality.

## Language

**Project**:
A folder with its own list of layers. Most **repos** have one, at the root.
_Avoid_: Package, workspace, target

**Repo**:
A git repository with one `coat.toml`, holding one or more **projects**.
_Avoid_: Project, monorepo

**Repo-wide**:
Existing once per **repo**, whichever **projects** pick the **layer** it comes from, e.g. the git hook. A file or a **check** can be repo-wide.
_Avoid_: Global, shared, root

**Layer**:
A named set of files, **tools** and **checks** which a **project** can pick. It can have a part for each language and one for any language.
_Avoid_: Preset, profile, template

**Source**:
Where **layers** come from, e.g. a git repo. The **project** gives it a name.
_Avoid_: Registry, package

**Fact**:
Something true about the **project** which any **layer** can read, e.g. where its tests are. Coat decides which facts exist and what they mean.
_Avoid_: Setting, metadata

**Variable**:
A value which a **source** asks the **project** for. Only **layers** from that source can read it.
_Avoid_: Option, parameter

**Check**:
Something Coat runs that passes or fails, and never changes files. Some checks also have a fix, which does.
_Avoid_: Hook, task

**Tool**:
A program a **check** runs, e.g. ruff. A layer sets its minimum version, and the **project** has the real one.
_Avoid_: Linter, dependency

**Managed**:
Written by Coat and changed only through it: a whole file, a **key** or a **block**. Everything else in a file belongs to the **project**.
_Avoid_: Owned, generated, synced

**Key**:
A named setting in a file the **project** also edits, with everything under it, e.g. all of `tool.ruff`.
_Avoid_: Table, section

**Block**:
The lines between Coat's two marker comments in a text file the **project** also edits.
_Avoid_: Section, region
