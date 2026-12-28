# AGENTS.md

Coat: a CLI that gives projects opt-in layers of code quality. Read [docs/project.md](docs/project.md) before starting any task. Where an ADR in `docs/adr/`, a term in `GLOSSARY.md`, or the spec and ticket you are working from disagrees with it, they win.

## Skills

Skills in `.agents/skills/` are vendored with the skills CLI and pinned in `skills-lock.json`; `.claude/skills` is a symlink to that folder. Treat them as read-only; repo-specific guidance belongs in this file or in `docs/agents/`. To pin a skill at a commit, run `npx skills add https://github.com/mattpocock/skills/tree/<full-sha>/skills/<group>/<skill> --copy`.

`code-review` and `implement-spec` are local copies, left out of `skills-lock.json`: they carry the unmerged upstream PRs [#1533](https://github.com/mattpocock/skills/pull/1533) and [#1481](https://github.com/mattpocock/skills/pull/1481). `code-review` also reports a baseline smell as a violation where a repo doc names it as one; keep that change when you pin both again from upstream `main` once those PRs merge.

## Agent skills

### Issue tracker

GitHub issues on this repo (`getcoat/coat`), through the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default roles, each label named after its role. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

## Code

- A new dependency (Python or npm package, GitHub Action, commit hook or Docker image) is a question to the user, with its maintainers, how it's published, its last release and the hand-written alternative. Running unattended, list it as a proposal instead of adding it.
- When a check flags your code, change the code until it passes. Never silence the check with `noqa`, `type: ignore`, `ty: ignore` or a new exemption in its config.
- Before presenting work, review your full diff the way a strict senior reviewer would, and fix what they would flag.
- When something fails or is flaky, find the cause before changing anything; a retry that turns it green is not a fix.
