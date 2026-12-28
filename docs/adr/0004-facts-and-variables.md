# Layers read facts about the project and variables of their source

Layers need values like folder names, and layers from two sources can use the same name for different things. So what's true about the project is a fact, for now `tests` and `src`: Coat decides what it means, the project sets it once and any layer can read it. Everything else is a variable: a source declares it once for all its layers, and the project sets it under the name of that source. Files get both through placeholders, `{coat.tests}` or `{coat.vars.issue-url}`, without conditions or loops.

## Considered options

- **One namespace for all layers**: two sources clash on a name, as happens with `global` in Helm
- **Only variables per source**: Coat doesn't need to know what tests are, but with two sources the same folders are written twice and go out of sync
- **Variables which refer to a shared value**: works for any value, but needs an extra line for each source, even in a small project
- **`coat.facts.tests`**: also safe, but only Coat can add names after `coat.`, so the extra word gives nothing
- **Jinja**: could build CI jobs which differ by project, but it's a dependency, the files in a layer are no longer valid TOML or YAML, and its braces clash with Github Actions and just

## Consequences

- A new fact needs a Coat release
- `coat sync` fails if a layer uses a fact or a variable without a default and the project hasn't set it
- Placeholders can break a config silently, e.g. an unquoted one in YAML becomes a map, so Coat has to find such cases and fail
- CI jobs which differ by project need another way
