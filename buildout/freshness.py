"""Has the price mirror published the last completed session, and does the daily run have anything to do? (v0.52)

The call is sized on the mirror's daily files (book.MIRROR). The mirror is a third party's repository, rebuilt once a
day at a time that moves. On Dec 8, 2026 it was rebuilt at 14:46 UTC, sixteen minutes after the New York open, so its
newest row was a quarter of an hour of trading labelled as that day's close. The daily run GitHub started at 22:26 UTC
wrote no call on the Dec 7 close (status.json of that run: book.json kept from an earlier run). The pull's checks were
all that stood between that row and the size, and nothing before this file knew when the mirror's files were written
or dropped a row for a session that had not finished.

Two things here, both in the standard library so the workflow's gate can run them before anything is installed:

  written()   when the mirror last wrote a price file: the time of the last commit that touched it, from GitHub's
              API. A row for session D written before D's close is part of a session, whatever it is labelled.
  decide()    whether a run is worth starting: yes when the mirror has published a session the ledger has no call
              on; no when the call is already logged, or when the mirror has not published yet and is not overdue.

Nothing here feeds the size. It decides which rows may be used and when the job runs.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone

from . import sessions

MIRROR_COMMITS = "https://api.github.com/repos/yennanliu/finance_data/commits?path=data/prices/{}.csv&per_page=1"
SETTLE = timedelta(minutes=30)          # after the bell: the closing auction prints and the vendor's daily bar stops moving
OVERDUE = timedelta(hours=26)           # a close the mirror has not published this long after it is a failure, not a wait
TOKEN_ENV = ("MIRROR_API_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")       # any of these lifts GitHub's anonymous rate limit


def written(name: str = "qqq", get=None) -> datetime | None:
    """The UTC time of the last commit that touched the mirror's file for `name`; None when GitHub does not answer or
    answers something else. Never raises: without it the callers fall back to what the rows themselves show."""
    try:
        if get is None:
            from .data import http
            get = http.get
        token = next((os.environ[k].strip() for k in TOKEN_ENV if os.environ.get(k, "").strip()), "")
        head = {"Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {token}"} if token else {})}
        rows = json.loads(get(MIRROR_COMMITS.format(name), timeout=20, retries=2, headers=head))
        stamp = rows[0]["commit"]["committer"]["date"]
        t = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
    except Exception:  # noqa: BLE001 - no evidence is an answer; the caller says what it used instead
        return None


def last_closed(now: datetime | None = None):
    """The newest session whose close, plus SETTLE, has passed (v0.54). At 22:00 UTC on a trading day that is today's
    session; the morning after, still that one. This is the session a call made now should be sized on."""
    t = now or datetime.now(timezone.utc)
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    d = t.astimezone(sessions.NY).date()
    d = d if sessions.is_session(d) else sessions.prev_session(d)
    while sessions.close_utc(d) + SETTLE > t:
        d = sessions.prev_session(d)
    return d


def newest_whole(when: datetime | None):
    """The newest session the mirror can hold a whole row for, given when it last wrote its files: the last one that
    had closed and settled by then. None when the write time is not known."""
    return None if when is None else last_closed(when)


def published(session, when: datetime | None) -> bool | None:
    """Was the mirror written after `session` closed (and settled)? None when the write time is not known."""
    if when is None:
        return None
    return when >= sessions.close_utc(session) + SETTLE


def target(now: datetime | None = None):
    """The session a run started now should size on: the one before today in New York."""
    t = now or datetime.now(timezone.utc)
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return sessions.prev_session(t.astimezone(sessions.NY).date())


def last_call(path, skip=()) -> str | None:
    """The data date of the ledger's newest entry, read without the engine. Entries whose sequence number is in
    `skip` do not count: a call sized on part of a session (ledger.PARTIAL_SESSION) is not that session's call
    until a run has looked at the whole of it."""
    try:
        with open(path) as fh:
            rows = [json.loads(ln) for ln in fh.read().splitlines() if ln.strip()]
        rows = [r for r in rows if r.get("seq") not in set(skip)]
        return str(rows[-1]["data_asof"]) if rows else None
    except (OSError, ValueError, KeyError, AttributeError):
        return None


def flags_pending(live_path, flagged_seqs) -> set:
    """The flagged entries whose whole-session figure no run has written to live.json yet."""
    try:
        with open(live_path) as fh:
            done = {f.get("seq") for f in json.load(fh).get("flagged") or [] if isinstance(f.get("whole"), dict)}
    except (OSError, ValueError, AttributeError):
        done = set()
    return set(flagged_seqs) - done


def decide(now: datetime, ledger_asof: str | None, when: datetime | None = None, event: str = "schedule") -> dict:
    """Should the daily job run? Returns {"needed", "reason", "target", ...}.

    v0.54: yes whenever the newest closed session has no call. v0.52 also asked whether the mirror had published that
    session and skipped the run when it had not, on the assumption that GitHub would start the job again a few hours
    later. It does not: after v0.52 the job was started once in a day and a half, landed before the mirror's rebuild,
    and was skipped. The run no longer needs the mirror to have published (book.download takes the sessions the
    mirror lacks from a direct pull), so the gate no longer asks.

    by hand                 always
    the call is logged      no: the ledger's newest entry is on the newest closed session
    otherwise               yes"""
    tgt = last_closed(now)
    out = {"target": str(tgt), "ledger_asof": ledger_asof, "mirror_written_utc": when.strftime("%Y-%m-%dT%H:%MZ") if when else None,
           "published": published(tgt, when)}
    if event == "workflow_dispatch":
        return {**out, "needed": True, "reason": "started by hand"}
    if ledger_asof and ledger_asof >= str(tgt):
        return {**out, "needed": False, "reason": f"the call on the {tgt} close is already logged"}
    return {**out, "needed": True, "reason": f"no call is logged on the {tgt} close" + (f" (the ledger's newest is on {ledger_asof})" if ledger_asof else "")}
