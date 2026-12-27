# getcoat

Opt-in layers of code quality for your projects.

This is an early release: layers are not there yet, and the config format will change. Currently `coat check` just runs the checks listed in `coat.toml` and shows which ones failed.

```toml
# coat.toml
[checks]
lint = "oxlint ."
types = "tsc --noEmit"
tests = "vitest run"
```

```console
$ npx getcoat check
pass  lint
pass  types
FAIL  tests
```

This package just runs the same version of [getcoat from PyPI](https://pypi.org/project/getcoat/), so you need [uv](https://docs.astral.sh/uv/) installed.

The package is called `getcoat`, and the command is `coat`.
