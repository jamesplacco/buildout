#!/usr/bin/env python3
"""Run one command of the daily job and, if it fails, record why where the repository keeps it (v0.52).

    python scripts/step.py ledger -- python -m buildout book --out site/data

Before this, a step that failed left its reason only in GitHub's log, which is not in the repository and needs a
login to read. The Dec 8, 2026 run wrote no call and status.json could say only that book.json was "kept from an
earlier run". Now the failing command's last line (the exception and its message) goes to site/data/run_log.json,
status.json repeats it as a failed check, and the alert issue carries it.

What is written is one line, cut to 300 characters, with anything that looks like a credential removed: the values
of environment variables whose names say key, token, secret or password, and the value of any key=, token= or
api_key= in a URL. The command's output and exit code pass through unchanged.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "site" / "data" / "run_log.json"
SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL", re.I)
SECRET_PARAM = re.compile(r"(?i)\b(api_?key|apikey|key|token|access_token|secret|password|signature)=([^&\s\"']+)")
BEARER = re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}")


def redact(text: str, env: dict | None = None) -> str:
    env = os.environ if env is None else env
    for k, v in env.items():
        v = str(v).strip()
        if len(v) >= 6 and SECRET_NAME.search(k):
            text = text.replace(v, "[removed]")
    text = SECRET_PARAM.sub(lambda m: f"{m.group(1)}=[removed]", text)
    return BEARER.sub(lambda m: f"{m.group(1)} [removed]", text)


def last_line(err: str) -> str:
    """The line that says what went wrong: the last line that is not blank, a caret row or indented traceback text."""
    rows = [r.rstrip() for r in err.splitlines() if r.strip() and not r.startswith((" ", "\t")) and set(r.strip()) - set("^~ ")]
    return rows[-1] if rows else ""


def record(step: str, argv: list[str], code: int, err: str, path: Path | None = None, env: dict | None = None, now: datetime | None = None) -> dict:
    path = LOG if path is None else path
    env = os.environ if env is None else env
    run = str(env.get("GITHUB_RUN_ID") or "local")
    try:
        old = json.loads(path.read_text())
        rows = old.get("errors", []) if str(old.get("run_id")) == run else []
    except (OSError, ValueError, AttributeError):
        rows = []
    row = {"step": step, "command": redact(" ".join(" ".join(argv).split()), env)[:160], "exit": int(code), "error": redact(last_line(err), env)[:300],
           "utc": (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema": 1, "run_id": run, "errors": rows + [row]}, indent=1) + "\n")
    return row


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--reset"]:                         # the first thing the call's steps do: last run's errors are not this run's
        LOG.parent.mkdir(parents=True, exist_ok=True)
        LOG.write_text(json.dumps({"schema": 1, "run_id": str(os.environ.get("GITHUB_RUN_ID") or "local"), "errors": []}, indent=1) + "\n")
        return 0
    if len(argv) < 3 or argv[1] != "--":
        print("usage: step.py STEP -- COMMAND [ARGS...]", file=sys.stderr)
        return 2
    step, cmd = argv[0], argv[2:]
    p = subprocess.Popen(cmd, stderr=subprocess.PIPE, text=True, errors="replace")
    kept: list[str] = []

    def pump() -> None:
        for line in p.stderr:                       # passed through as it arrives, and the tail kept
            sys.stderr.write(line)
            sys.stderr.flush()
            kept.append(line)
            del kept[:-200]

    t = threading.Thread(target=pump, daemon=True)
    t.start()
    code = p.wait()
    t.join(timeout=10)
    if code != 0:
        row = record(step, cmd, code, "".join(kept))
        print(f"::error title=Step failed ({step})::{row['error'] or 'exit ' + str(code)}", file=sys.stderr)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
