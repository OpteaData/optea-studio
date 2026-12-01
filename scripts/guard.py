#!/usr/bin/env python3
"""Leak guard for a public repo that lives next to private material.

  python3 scripts/guard.py --staged   # pre-commit hook: files about to be committed
  python3 scripts/guard.py --all      # audit every tracked file (run before making the repo public)

Blocks a commit when a file:
  - lives under private/, is a .env, or is a data/media file that only projects produce
    (snapshot.json, transcripts.json, *.mp4, *.wav, *.mp3);
  - contains any value set in .env (keys, voice id, account ids, URLs) — the value itself is never printed;
  - contains a credential-shaped string (ElevenLabs/Meta tokens, database URLs with a password, private keys);
  - contains a term from private/guard-terms.txt (one per line, case-insensitive, whole words): names of clients,
    workspaces, people and outlets that must never appear in the public code;
  - contains this machine's home path or user name.
"""
import os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLOCKED_PATH = re.compile(r"(^|/)(private(/|$)|\.env$|\.env\.(?!example$))|(^|/)(snapshot|transcripts)\.json$|\.(mp4|wav|mp3|mov)$")
# Settings whose values are folder names or public constants, not secrets.
GENERIC_SETTINGS = {"STUDIO_PROJECTS_DIR", "STUDIO_PROJECT", "STUDIO_FACES_DIR", "STUDIO_BRAND_DIR", "STUDIO_READY_DIR",
                    "STUDIO_SCHEDULED_DIR", "STUDIO_PUBLISHED_DIR", "STUDIO_TZ", "STUDIO_WINDOW", "STUDIO_PER_DAY",
                    "STUDIO_LANGUAGE", "STUDIO_WHISPER_MODEL", "META_GRAPH_HOST", "META_GRAPH_VERSION",
                    "ELEVENLABS_MODEL_ID"}
SECRETS = [
    ("ElevenLabs key", re.compile(r"\bsk_[0-9a-f]{32,}\b")),
    ("Meta access token", re.compile(r"\b(EAA|IGAA|IGQ)[0-9A-Za-z_\-]{30,}")),
    ("database URL with password", re.compile(r"postgres(ql)?(\+\w+)?://[^\s:/'\"]+:[^\s@'\"]+@")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
]


def git(*args: str) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, check=True).stdout


def env_values() -> list[tuple[str, str]]:
    f = ROOT / ".env"
    out = []
    if f.is_file():
        for line in f.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                v = v.strip().strip('"').strip("'")
                if len(v) >= 6 and k.strip() not in GENERIC_SETTINGS:
                    out.append((k.strip(), v))
    return out


def terms() -> list[str]:
    f = ROOT / "private" / "guard-terms.txt"
    if not f.is_file():
        return []
    return [t.strip() for t in f.read_text().splitlines() if t.strip() and not t.strip().startswith("#")]


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "--staged"
    if mode == "--staged":
        names = [n for n in git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z").decode().split("\0") if n]
        read = lambda n: git("show", f":{n}")
    elif mode == "--all":
        names = [n for n in git("ls-files", "-z").decode().split("\0") if n]
        read = lambda n: (ROOT / n).read_bytes() if (ROOT / n).is_file() else b""
    else:
        print(__doc__); return 2

    term_list = terms()
    if not term_list:
        print("guard: private/guard-terms.txt not found — only paths, .env values and credential patterns are checked")
    home = str(Path.home())
    user = os.environ.get("USER") or Path.home().name
    checks = [(f"value of .env {k}", re.compile(re.escape(v)), False) for k, v in env_values()]
    checks += [(label, rx, False) for label, rx in SECRETS]
    checks += [(f"private term «{t}»", re.compile(r"(?<![\w])" + re.escape(t) + r"(?![\w])", re.IGNORECASE), True) for t in term_list]
    checks += [("home path", re.compile(re.escape(home)), False)]
    if len(user) >= 4:
        checks.append(("user name", re.compile(r"(?<![\w])" + re.escape(user) + r"(?![\w])"), False))

    problems = []
    for n in names:
        if BLOCKED_PATH.search(n):
            problems.append(f"{n}: path is private/generated material and must not be committed")
            continue
        data = read(n)
        if b"\0" in data[:8000]:
            continue   # binary (fonts): nothing to grep
        text = data.decode("utf-8", errors="replace")
        for i, line in enumerate(text.splitlines(), 1):
            for label, rx, _ in checks:
                if rx.search(line):
                    problems.append(f"{n}:{i}: {label}")
    if problems:
        print("guard: BLOCKED — private material in the commit:")
        for p in problems:
            print("  " + p)
        print("Move it to private/ (or .env) and reference it from there. Nothing was committed.")
        return 1
    print(f"guard: ok ({len(names)} file(s), {len(term_list)} private terms, {len(checks)} checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
