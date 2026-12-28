import json
from dataclasses import asdict

from coatrun.running import Result


def print_json(results: list[Result], changed: list[str], exit_code: int) -> None:
    checks = [asdict(result) for result in results]
    print(json.dumps({"version": 1, "exit_code": exit_code, "changed_files": changed, "checks": checks}))
