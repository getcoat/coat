<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/getcoat/coat/HEAD/assets/logo/animated/coat-check-dark.svg">
    <img src="https://raw.githubusercontent.com/getcoat/coat/HEAD/assets/logo/animated/coat-check.svg" alt="Coat" width="360">
  </picture>
</h1>

Opt-in layers of code quality for your projects.

This is an early release: layers are not there yet, and the config format will change. Currently `coat check` just runs the checks listed in `coat.toml` and shows which ones failed.

```toml
# coat.toml
[checks]
lint = "ruff check"
types = "ty check"
tests = "pytest"
```

```console
$ uvx getcoat check
pass  lint
pass  types
FAIL  tests
```

It always runs all the checks. If some of them fail, it shows their output and exits with code 1.

The package is called `getcoat`, and the command is `coat`.
