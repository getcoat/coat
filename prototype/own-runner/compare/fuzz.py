import os
import random
import shutil
import subprocess
import sys
from pathlib import Path

TOOL, COUNT, BASE = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3])
COATRUN = shutil.which("coatrun")
PREK = subprocess.run(["uvx", "--from", "prek==0.6.2", "which", "prek"], capture_output=True, text=True).stdout.strip()
ENV = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PREK_"))}
ENV |= {"GIT_CONFIG_GLOBAL": "/dev/null", "PREK_HOME": str(BASE / "home"), "NO_COLOR": "1"}
NAMES = ["a.txt", "b c.txt", "d/e.txt", "d/f.txt", "g.sh", "ü.txt", "h/i/j.txt"]


def git(repo, *args, check=True):
    r = subprocess.run(["git", *args], cwd=repo, env=ENV, capture_output=True)
    if check and r.returncode:
        raise RuntimeError(f"{args}: {r.stderr.decode()}")
    return r


def snapshot(repo):
    out = {}
    for p in sorted(repo.rglob("*")):
        rel = p.relative_to(repo)
        if rel.parts[0] == ".git":
            continue
        if p.is_symlink():
            out[str(rel)] = ("link", os.readlink(p))
        elif p.is_file():
            out[str(rel)] = (os.access(p, os.X_OK), p.read_bytes())
    return out


def content(rng):
    end = rng.choice([b"\n", b"\n", b"\r\n"])
    body = end.join(rng.choice([b"x", b"yy", b"z z", b"", b"\xc3\xbc"]) for _ in range(rng.randint(0, 12)))
    return body + rng.choice([end, b""])


def change(rng, repo):
    p = repo / rng.choice(NAMES)
    action = rng.choice(["write", "write", "edit", "edit", "delete", "mode", "link", "binary"])
    if p.is_symlink() and action not in {"delete", "write"}:
        return
    if action == "delete":
        p.unlink(missing_ok=True)
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    if action == "mode":
        if p.exists():
            p.chmod(rng.choice([0o644, 0o755]))
        return
    if action == "link":
        p.unlink(missing_ok=True)
        p.symlink_to("a.txt" if p.name != "a.txt" else "nowhere")
        return
    if action == "binary":
        p.write_bytes(bytes(rng.randrange(256) for _ in range(40)))
        return
    if p.is_symlink():
        p.unlink()
    if action == "edit" and p.exists():
        lines = p.read_bytes().split(b"\n")
        lines[rng.randrange(len(lines))] = b"edited %d" % rng.randrange(99)
        p.write_bytes(b"\n".join(lines))
    else:
        p.write_bytes(content(rng))


def case(seed):
    rng = random.Random(seed)
    repo = BASE / f"r{seed}"
    repo.mkdir(parents=True)
    git(repo, "init", "-q")
    for k, v in (("user.name", "t"), ("user.email", "t@e.c"), ("commit.gpgsign", "false")):
        git(repo, "config", k, v)
    if TOOL == "own":
        (repo / "checks.toml").write_text('[[check]]\nname = "ok"\nrun = "true"\n')
    else:
        (repo / "prek.toml").write_text(
            '[[repos]]\nrepo = "local"\n[[repos.hooks]]\nid = "ok"\nname = "ok"\nlanguage = "system"\nentry = "true"\n'
            "always_run = true\npass_filenames = false\n"
        )
    for n in NAMES:
        if rng.random() < 0.7:
            (repo / n).parent.mkdir(parents=True, exist_ok=True)
            (repo / n).write_bytes(content(rng))
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "base")
    subprocess.run([COATRUN, "install"] if TOOL == "own" else [PREK, "install"], cwd=repo, env=ENV, capture_output=True, check=True)
    for _ in range(rng.randint(1, 5)):
        change(rng, repo)
    git(repo, "add", "-A")
    for _ in range(rng.randint(1, 5)):
        change(rng, repo)
    if rng.random() < 0.3:
        git(repo, "add", "-N", ".")
    if git(repo, "diff", "--cached", "--quiet", check=False).returncode == 0:
        shutil.rmtree(repo)
        return "empty", ""
    before = snapshot(repo)
    result = git(repo, "commit", "-m", "x", check=False)
    after = snapshot(repo)
    output = (result.stdout + result.stderr).decode(errors="replace")
    if before != after:
        diff = {k: (before.get(k), after.get(k)) for k in before.keys() | after.keys() if before.get(k) != after.get(k)}
        return "CHANGED FILES", f"seed {seed} exit {result.returncode}: {diff}\n{output}"
    shutil.rmtree(repo)
    if result.returncode:
        return "refused", f"seed {seed}: {output.strip()[-200:]}"
    return "ok", ""


totals, details = {}, {}
for seed in range(COUNT):
    kind, detail = case(seed)
    totals[kind] = totals.get(kind, 0) + 1
    if detail:
        details.setdefault(kind, []).append(detail)
print(TOOL, totals)
for kind, items in details.items():
    print("---", kind)
    for item in items[:4]:
        print(item[:900])
