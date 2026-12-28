# Coat runs the checks itself

Commit hooks, CI and the terminal must use one list of checks, and a commit must check exactly what is staged without losing unstaged edits. So Coat has its own runner, including the part which hides unstaged edits during a commit.

## Considered options

- **prek**, with a config written by Coat: less code, and the list works without Coat. But 0.6.2 lost edits in two cases, has no results as data, and can't pass arguments to the tests
- **Coat's runner, with prek only for commits**: loses the same edits
- **just**: has nothing for commits, and names only the first failed check
- **Exporting the list when a project stops using Coat**: one more thing to maintain, and most similar tools don't have it

## Consequences

- Without Coat, configs and tools still work, but the command which runs everything is gone
- Tools which prek would install need another source
- A bug in the commit code can lose someone's edits, so each way a commit can be interrupted needs a test
- The commit part is separate, so prek can replace it later
