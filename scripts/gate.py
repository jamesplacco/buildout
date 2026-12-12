#!/usr/bin/env python3
"""The daily workflow's gate: is there a call to make? Standard library only; runs before anything installs.

The workflow is scheduled several times a day because GitHub does not start scheduled jobs when asked: an 11:17 UTC
schedule has begun anywhere from 13:47 to 01:48 the next day, and after v0.52 asked for four starts a day it got one
in a day and a half. Each start asks this script first. It answers in a few seconds, and the full run (about half an
hour) happens when the newest closed session has no call in the ledger, or when the run was started by hand.

v0.54: the gate no longer asks whether the price mirror has published that session. v0.52's gate did, and skipped
the one start it was given because the mirror's rebuild was still hours away; nothing started the job again. The
run now takes the sessions the mirror lacks from a direct pull (book.direct_fill), so there is nothing to wait for.

Prints `needed=true|false` and `reason=...` for $GITHUB_OUTPUT, and a line for the job summary. Any error here says
"needed": a gate that breaks must not be what stops the call.
"""
from __future__ import annotations

import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def main() -> int:
    try:
        from buildout import freshness, ledger
        event = os.environ.get("EVENT", "schedule")
        # an entry sized on part of a session is not that session's call until a run has seen all of it
        pending = freshness.flags_pending(ROOT / "site" / "data" / "live.json", ledger.PARTIAL_SESSION)
        d = freshness.decide(datetime.now(timezone.utc), freshness.last_call(ROOT / "ledger" / "calls.jsonl", skip=pending), None, event)
        if pending and d["needed"]:
            d["reason"] += f"; entry {', '.join(str(x) for x in sorted(pending))} was sized on part of a session and the whole of it has not been looked at"
    except Exception as exc:  # noqa: BLE001
        d = {"needed": True, "reason": f"the gate could not decide ({type(exc).__name__}); running"}
    reason = " ".join(str(d["reason"]).split())
    print(f"needed={'true' if d['needed'] else 'false'}")
    print(f"reason={reason}")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as fh:
            fh.write(f"**Daily run {'needed' if d['needed'] else 'not needed'}:** {reason}\n")
    print(("run: " if d["needed"] else "skip: ") + reason, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
