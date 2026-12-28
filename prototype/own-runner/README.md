# Prototype: Coat's own runner

Throwaway code for [Decide what runs the checks](https://github.com/getcoat/coat/issues/7), it's never merged. Tested only on macOS

```bash
uv venv && uv pip install -e . pytest
.venv/bin/pytest tests
cd tests && ../.venv/bin/python commit_cases.py  # the same commits with Coat, prek and both
```

`compare/fuzz.py` makes random commits and checks that no file on disk has changed:

```bash
PATH="$PWD/.venv/bin:$PATH" python3 compare/fuzz.py own 500 "$(mktemp -d)"
PATH="$PWD/.venv/bin:$PATH" python3 compare/fuzz.py prek 500 "$(mktemp -d)"
```
