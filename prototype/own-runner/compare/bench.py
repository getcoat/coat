import statistics
import subprocess
import sys
import time

RUNS = 10


def main() -> None:
    name, *command = sys.argv[1:]
    times = []
    codes = set()
    for _ in range(RUNS + 1):
        started = time.monotonic()
        codes.add(subprocess.run(command, capture_output=True, check=False).returncode)
        times.append(time.monotonic() - started)
    warm = times[1:]
    print(f"{name:<44} median {statistics.median(warm):.2f}s  min {min(warm):.2f}  max {max(warm):.2f}  exit {codes}")


if __name__ == "__main__":
    main()
