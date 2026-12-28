import os
import sys

from coatrun.running import Result

COLORS = {"passed": "32", "failed": "31", "changed files": "31", "stopped": "33", "skipped": "2"}


def print_result(result: Result) -> None:
    time = f"  {result.seconds:.1f}s" if result.status != "skipped" else ""
    print(f"{colored(result.status)}  {result.name}{time}", flush=True)
    if result.status in {"failed", "changed files"} and result.output:
        print(result.output.rstrip(), flush=True)


def colored(status: str) -> str:
    text = f"{status:<13}"
    if sys.stdout.isatty() and "NO_COLOR" not in os.environ:
        return f"\033[{COLORS[status]}m{text}\033[0m"
    return text


def print_summary(results: list[Result], changed: list[str]) -> None:
    if changed:
        print(f"\nFiles were changed, review and stage them: {', '.join(changed)}")
    failed = [result.name for result in results if not result.ok]
    ran = sum(result.status != "skipped" for result in results)
    if failed:
        print(f"\n{len(failed)} of {ran} checks did not pass: {', '.join(failed)}")
    else:
        print(f"\nAll {ran} checks passed")
