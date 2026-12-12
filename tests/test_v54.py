"""v0.54: the call no longer waits on two clocks it does not control.

v0.52 made the call wait for the price mirror to publish a whole session, and assumed GitHub would start the job
again a few hours later if it had not. GitHub started it once in a day and a half, before the mirror's rebuild, and
the gate skipped it; no call was logged. These tests hold what replaced that: the session a call is sized on is the
newest closed one by the clock; rows the mirror wrote before their session closed are dropped; closed sessions the
mirror lacks are appended from a direct pull that must match the mirror on its last sessions; a pull one session
short is sized on with a warning; and the gate runs the job whenever the newest closed session has no call.
No network, no keys.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from buildout import book as bk, cli, freshness, sessions, status

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "site" / "src"
FILES = sorted({bk.FILE.get(k, k.lower()) for k in bk.BOOK} | set(bk.FACTOR_ETF.values()))


def _t(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _days(last: str, n: int = 80) -> list[str]:
    d, out = pd.Timestamp(last).date(), []
    while len(out) < n:
        out.append(str(d))
        d = sessions.prev_session(d)
    return out[::-1]


def _frames(last: str, part: float | None = None) -> dict:
    """Every file ending on `last`; with `part`, one more row the next session on that share of volume, 3% lower:
    what the mirror holds when it is rebuilt inside a session."""
    days = _days(last)
    out = {}
    for i, f in enumerate(FILES):
        close = np.linspace(50 + i, 60 + i, len(days))
        df = pd.DataFrame({"date": days, "open": close, "high": close * 1.01, "low": close * 0.99, "close": close, "volume": 1e6, "div": np.nan, "split": np.nan})
        if part is not None:
            nxt = str(sessions.next_session(pd.Timestamp(last).date()))
            df = pd.concat([df, pd.DataFrame({"date": [nxt], "open": close[-1], "high": close[-1], "low": close[-1] * 0.97, "close": [close[-1] * 0.97], "volume": [1e6 * part]})], ignore_index=True)
        out[f] = df
    return out


def _direct(frames: dict, extra: dict | None = None, source: str = "yahoo", absent=(), shift: dict | None = None):
    """A direct source that has the mirror's whole sessions and, in `extra`, closes for later ones ({date: factor on
    the last whole close}). `calls` counts what was asked."""
    calls = []

    def fetch(ticker, n, order):
        calls.append(ticker)
        f = ticker.lower()
        if f in absent:
            return pd.Series(dtype=float), "none", {"yahoo": "HTTP 429"}
        df = frames[f]
        s = pd.Series(df["close"].to_numpy(dtype=float), index=pd.to_datetime(df["date"]))
        s = s[s.index <= pd.Timestamp(_whole_of(frames))]
        for d, k in (extra or {}).items():
            s.loc[pd.Timestamp(d)] = float(s.iloc[-1]) * k
        for d, k in (shift or {}).get(f, {}).items():
            s.loc[pd.Timestamp(d)] *= k
        return s.sort_index().tail(n), source, {}

    fetch.calls = calls
    return fetch


def _whole_of(frames: dict) -> str:
    return min(str(df.loc[df["volume"] >= 9e5, "date"].iloc[-1]) for df in frames.values())


def _mirror(monkeypatch, frames: dict, written: str | None):
    import buildout.data.http as http
    asked = []

    def get(url, timeout=45, **kw):
        asked.append(url)
        if "api.github.com" in url:
            if written is None:
                raise RuntimeError("rate limited")
            return json.dumps([{"commit": {"committer": {"date": written}}}]).encode()
        if "finance_data" not in url:
            raise RuntimeError("no route in a test: " + url)
        return frames[url.rsplit("/", 1)[1][:-4]].to_csv(index=False).encode()

    monkeypatch.setattr(http, "get", get)
    return asked


# ---------------------------------------------------------------- 1. the session a call is sized on
@pytest.mark.parametrize("now,day", [
    ("2026-12-08T21:29:59Z", "2026-12-07"),      # the bell has rung; the closing prints have not settled
    ("2026-12-08T21:30:00Z", "2026-12-08"),      # half an hour after it: today's session
    ("2026-12-09T13:00:00Z", "2026-12-08"),      # the next morning: still that one
    ("2026-12-12T15:00:00Z", "2026-12-11"),      # Saturday
    ("2026-12-14T14:00:00Z", "2026-12-11"),      # Monday before the close
    ("2026-11-26T20:00:00Z", "2026-11-25"),      # Thanksgiving
    ("2026-11-27T18:31:00Z", "2026-11-27"),      # the 1 pm close the day after
    ("2026-11-27T18:29:00Z", "2026-11-25"),
])
def test_the_newest_closed_session_is_read_off_the_clock(now, day):
    assert str(freshness.last_closed(_t(now))) == day and bk.last_closed(now) == pd.Timestamp(day)


def test_what_the_mirror_can_hold_whole_follows_from_when_it_wrote():
    assert str(freshness.newest_whole(_t("2026-12-09T17:10:05Z"))) == "2026-12-08"       # rebuilt inside Dec 9: Dec 8 is the last whole row
    assert str(freshness.newest_whole(_t("2026-12-10T18:43:00Z"))) == "2026-12-09"
    assert str(freshness.newest_whole(_t("2026-12-09T21:31:00Z"))) == "2026-12-09"       # rebuilt after the bell: today is whole
    assert freshness.newest_whole(None) is None


# ---------------------------------------------------------------- 2. rows that are not whole sessions
def test_rows_the_mirror_wrote_before_their_close_are_dropped_by_its_write_time():
    out = bk.Prices(_frames("2026-12-08", part=0.36))                      # ends with a Dec 9 row, written 17:10 UTC that day
    clock = bk.last_closed("2026-12-10T01:48:53Z")                         # the run that wrote entry 22: Dec 9 had closed
    assert clock == pd.Timestamp("2026-12-09")
    rec = bk.whole_sessions(out, clock, pd.Timestamp("2026-12-09T17:10:05Z"))
    assert rec["mirror_whole"] == "2026-12-08" and rec["by"] == "the mirror's write time" and rec["open"]["files"] == 0
    assert rec["partial"] == {"after": "2026-12-08", "files": len(FILES), "dates": ["2026-12-09"]}
    assert all(str(df["date"].iloc[-1]) == "2026-12-08" for df in out.values())
    late = bk.Prices(_frames("2026-12-08", part=0.9))                      # the same files, rebuilt after the bell: the row is whole
    rec = bk.whole_sessions(late, clock, pd.Timestamp("2026-12-09T21:45:00Z"))
    assert rec["mirror_whole"] == "2026-12-09" and rec["partial"]["files"] == 0


def test_without_the_write_time_only_a_thin_newest_row_is_dropped():
    clock = bk.last_closed("2026-12-10T01:48:53Z")
    thin = bk.Prices(_frames("2026-12-08", part=0.36))
    rec = bk.whole_sessions(thin, clock, None)
    assert rec["by"] == "volume" and rec["mirror_whole"] == "2026-12-08" and rec["volume_share"] == pytest.approx(0.36) and rec["partial"]["dates"] == ["2026-12-09"]
    full = bk.Prices(_frames("2026-12-08", part=0.8))
    rec = bk.whole_sessions(full, clock, None)
    assert rec["by"] is None and rec["mirror_whole"] == "2026-12-09" and rec["partial"]["files"] == 0
    early = bk.Prices(_frames("2026-11-25", part=0.40))                    # the 1 pm close after Thanksgiving is thin and whole
    assert bk.whole_sessions(early, bk.last_closed("2026-11-28T12:00:00Z"), None)["mirror_whole"] == "2026-11-27"


def test_a_session_still_trading_is_dropped_whatever_else_is_known():
    out = bk.Prices(_frames("2026-12-08", part=0.9))
    rec = bk.whole_sessions(out, bk.last_closed("2026-12-09T19:00:00Z"), pd.Timestamp("2026-12-09T18:00:00Z"))      # mid-session
    assert rec["open"] == {"after": "2026-12-08", "files": len(FILES), "dates": ["2026-12-09"]} and rec["mirror_whole"] == "2026-12-08"


# ---------------------------------------------------------------- 3. the sessions the mirror lacks, asked for directly
def test_a_closed_session_the_mirror_lacks_is_appended_from_a_direct_pull():
    frames = _frames("2026-12-08")
    out = bk.Prices({k: v.copy() for k, v in frames.items()})
    fetch = _direct(frames, {"2026-12-09": 1.01})
    fill = bk.direct_fill(out, pd.Timestamp("2026-12-09"), fetch=fetch)
    assert fill["ok"] and fill["sessions"] == ["2026-12-09"] and fill["sources"] == ["yahoo"] and set(fill["rows"]) == set(FILES)
    for f in FILES:
        row, before = out[f].iloc[-1], frames[f].iloc[-1]
        assert row["date"] == "2026-12-09" and float(row["close"]) == pytest.approx(float(before["close"]) * 1.01)
        assert pd.isna(row["volume"]) and pd.isna(row["div"]) and len(out[f]) == len(frames[f]) + 1          # the close, and nothing claimed beyond it
    assert sorted(fetch.calls) == sorted(f.upper() for f in FILES)
    two = bk.Prices({k: v.copy() for k, v in frames.items()})                 # two sessions short: both, or neither
    fill = bk.direct_fill(two, pd.Timestamp("2026-12-10"), fetch=_direct(frames, {"2026-12-09": 1.01, "2026-12-10": 1.02}))
    assert fill["ok"] and fill["sessions"] == ["2026-12-09", "2026-12-10"] and all(str(df["date"].iloc[-1]) == "2026-12-10" for df in two.values())
    none = bk.Prices({k: v.copy() for k, v in frames.items()})
    assert bk.direct_fill(none, pd.Timestamp("2026-12-08"), fetch=fetch)["sessions"] == []                  # nothing short: nothing asked


@pytest.mark.parametrize("kw,why", [
    ({"absent": (FILES[-1],)}, "no direct source answered"),                                   # one file unanswered: no file is touched
    ({"extra": {}}, "has no close for"),                                                       # the source does not have the session yet
    ({"extra": {"2026-12-09": 1.01}, "shift": {FILES[3]: {"2026-12-08": 1.02}}}, "disagree on 2026-12-08"),      # off the mirror on a day both have: not the same series
])
def test_the_direct_pull_appends_to_every_file_or_to_none(kw, why):
    frames = _frames("2026-12-08")
    out = bk.Prices({k: v.copy() for k, v in frames.items()})
    kw = {"extra": {"2026-12-09": 1.01}, **kw}
    fill = bk.direct_fill(out, pd.Timestamp("2026-12-09"), fetch=_direct(frames, **kw))
    assert not fill["ok"] and why in fill["detail"] and fill["rows"] == {}
    assert all(out[f].equals(frames[f]) for f in FILES)


def test_rows_from_an_earlier_pull_of_the_run_are_reused_and_nothing_is_asked():
    frames = _frames("2026-12-08")
    first = bk.Prices({k: v.copy() for k, v in frames.items()})
    rows = bk.direct_fill(first, pd.Timestamp("2026-12-09"), fetch=_direct(frames, {"2026-12-09": 1.01}))["rows"]
    again = bk.Prices({k: v.copy() for k, v in frames.items()})
    boom = lambda t, n, order: (_ for _ in ()).throw(AssertionError("asked the network"))      # noqa: E731
    fill = bk.direct_fill(again, pd.Timestamp("2026-12-09"), fetch=boom, known=rows)
    assert fill["ok"] and all(float(again[f]["close"].iloc[-1]) == float(first[f]["close"].iloc[-1]) for f in FILES)
    short = {k: v for k, v in rows.items() if k != FILES[0]}                                    # a file the earlier pull did not cover is asked for
    part = bk.Prices({k: v.copy() for k, v in frames.items()})
    fetch = _direct(frames, {"2026-12-09": 1.01})
    assert bk.direct_fill(part, pd.Timestamp("2026-12-09"), fetch=fetch, known=short)["ok"] and fetch.calls == [FILES[0].upper()]


# ---------------------------------------------------------------- 4. the whole pull
def test_the_run_that_wrote_entry_22_now_sizes_on_the_whole_session(tmp_path, monkeypatch):
    frames = _frames("2026-12-08", part=0.36)                              # the mirror as it stood: a Dec 9 row written at 17:10 UTC
    asked = _mirror(monkeypatch, frames, "2026-12-09T17:10:05Z")
    none = lambda t, n, order: (pd.Series(dtype=float), "none", {})       # noqa: E731 - the second source that did not answer that night
    p = bk.download(tmp_path, now="2026-12-10T01:48:53Z", second_source=none, direct=_direct(frames, {"2026-12-09": 1.004}))
    v = p.validation
    assert v["ok"] and v["asof"] == v["expected_asof"] == "2026-12-09" and v["behind"] == 0 and v["mirror_whole"] == "2026-12-08"
    assert v["filled"]["sessions"] == ["2026-12-09"] and v["published"]["by"] == "a direct pull made after the close" and v["dropped_partial"]["dates"] == ["2026-12-09"]
    for f in FILES:                                                        # the close asked for after the bell, not the mirror's midday print
        whole = float(frames[f]["close"].iloc[-2])
        assert float(p[f]["close"].iloc[-1]) == pytest.approx(whole * 1.004) and float(frames[f]["close"].iloc[-1]) == pytest.approx(whole * 0.97)
    assert any("appended from a direct pull: 2026-12-09 (yahoo)" in n for n in v["notes"]) and any("the mirror wrote them before those sessions closed" in n for n in v["notes"])
    kept = json.loads((tmp_path / "pull.json").read_text())
    assert kept["fill"]["base"] == "2026-12-08" and set(kept["fill"]["rows"]) == set(FILES) and kept["written"].startswith("2026-12-09T17:10:05")
    # a later step of the same run reads the day's cache: the same rows, and the network is not asked again
    n = len(asked)
    q = bk.download(tmp_path, now="2026-12-10T01:55:00Z")
    assert len(asked) == n and q.validation["asof"] == "2026-12-09" and q.validation["filled"]["sessions"] == ["2026-12-09"]
    assert all(float(q[f]["close"].iloc[-1]) == float(p[f]["close"].iloc[-1]) for f in FILES)


def test_with_no_direct_source_the_call_is_on_the_last_whole_session_and_says_so(tmp_path, monkeypatch):
    frames = _frames("2026-12-08", part=0.36)
    _mirror(monkeypatch, frames, "2026-12-09T17:10:05Z")
    p = bk.download(tmp_path, now="2026-12-10T01:48:53Z", direct=_direct(frames, {"2026-12-09": 1.004}, absent=tuple(FILES)))
    v = p.validation
    assert v["ok"] and v["asof"] == "2026-12-08" and v["expected_asof"] == "2026-12-09" and v["behind"] == 1 and v["filled"] is None
    assert v["fill_tried"]["ok"] is False and "no direct source answered" in v["fill_tried"]["detail"]
    assert any(n.startswith("one session behind: the newest whole session in hand is 2026-12-08") for n in v["notes"])
    assert all(str(df["date"].iloc[-1]) == "2026-12-08" for df in p.values())      # never the midday row
    # two sessions short stops the step: the pull is not what a call should be sized on
    with pytest.raises(ValueError, match=r"mirror: stale: the newest whole session in hand is 2026-12-08; 2 sessions have closed since"):
        bk.download(tmp_path, now="2026-12-11T15:00:00Z", direct=_direct(frames, absent=tuple(FILES)), mirror_time=pd.Timestamp("2026-12-09T17:10:05Z"))
    assert bk.LAST_VALIDATION["behind"] == 2 and bk.MAX_BEHIND == 1


def test_a_run_after_the_bell_uses_todays_session_when_the_mirror_has_it(tmp_path, monkeypatch):
    frames = _frames("2026-12-09")
    _mirror(monkeypatch, frames, "2026-12-09T21:45:00Z")                   # rebuilt after the close
    boom = lambda t, n, order: (_ for _ in ()).throw(AssertionError("nothing is short; nothing should be asked"))      # noqa: E731
    v = bk.download(tmp_path, now="2026-12-09T22:26:00Z", direct=boom, second_source=lambda t, n, o: (pd.Series(dtype=float), "none", {})).validation
    assert v["ok"] and v["asof"] == "2026-12-09" and v["behind"] == 0 and v["filled"] is None and v["published"]["verdict"] == "whole"


SWEEP = [(now, wrote, up) for now in ("2026-12-09T15:00:00Z", "2026-12-09T22:00:00Z", "2026-12-10T01:48:53Z", "2026-12-10T12:00:00Z")
         for wrote in ("2026-12-09T03:00:00Z", "2026-12-09T14:46:00Z", "2026-12-09T17:10:05Z", "2026-12-09T20:59:00Z", None) for up in (True, False)]


@pytest.mark.parametrize("now,wrote,up", SWEEP)
def test_no_combination_of_clocks_sizes_a_call_on_part_of_a_session(tmp_path, monkeypatch, now, wrote, up):
    """The mirror holds a Dec 9 row written before that session closed (a midday print, 3% under the last close, on a
    third of a day's volume). Whenever the run starts, whatever is known of when the mirror wrote, and whether or not
    the direct source answers: the newest close in hand is either Dec 8's or the Dec 9 close asked for after the bell."""
    frames = _frames("2026-12-08", part=0.36)
    _mirror(monkeypatch, frames, wrote)
    extra = {"2026-12-09": 1.004} if pd.Timestamp(now) >= pd.Timestamp("2026-12-09T21:30:00Z") else {}
    p = bk.download(tmp_path, now=now, direct=_direct(frames, extra, absent=() if up else tuple(FILES)), second_source=lambda t, n, o: (pd.Series(dtype=float), "none", {}))
    for f in FILES:
        last, whole, midday = p[f].iloc[-1], float(frames[f]["close"].iloc[-2]), float(frames[f]["close"].iloc[-1])
        assert float(last["close"]) != pytest.approx(midday), (f, now, wrote, up)
        assert (last["date"], float(last["close"])) in (("2026-12-08", pytest.approx(whole)), ("2026-12-09", pytest.approx(whole * 1.004)))
    assert p.validation["asof"] == ("2026-12-09" if (up and extra) else "2026-12-08")


# ---------------------------------------------------------------- 5. the book step and the gate
def test_the_book_step_tries_again_for_the_newest_session_then_sizes_on_what_it_has(tmp_path):
    calls, slept, t = [], [], [0.0]
    (tmp_path / "pull.json").write_text("{}")
    (tmp_path / "x.csv").write_text("date,close\\n")

    class Short(dict):
        validation = {"asof": "2026-12-08", "expected_asof": "2026-12-09", "behind": 1}

    class Whole(dict):
        validation = {"asof": "2026-12-09", "expected_asof": "2026-12-09", "behind": 0}

    class Fake:
        LAST_VALIDATION = {}

        @staticmethod
        def download(cache):
            calls.append(1)
            return Whole() if len(calls) >= 3 else Short()

    tick = lambda s: (slept.append(s), t.__setitem__(0, t[0] + s))        # noqa: E731
    out = cli._download_when_fresh(Fake, tmp_path, 110, sleep=tick, clock=lambda: t[0])
    assert out.validation["behind"] == 0 and len(calls) == 3 and len(slept) == 2
    assert not (tmp_path / "pull.json").exists() and not (tmp_path / "x.csv").exists()          # the next try is a fresh pull
    calls.clear(); slept.clear(); t[0] = 0.0
    Fake.download = staticmethod(lambda cache: (calls.append(1), Short())[1])                   # the source never answers
    out = cli._download_when_fresh(Fake, None, 110, sleep=tick, clock=lambda: t[0])
    assert out.validation["behind"] == 1 and t[0] <= cli.SOFT_WAIT_MINUTES * 60 + 1 and len(calls) >= 2      # half an hour of trying, not two
    calls.clear()
    assert cli._download_when_fresh(Fake, None, 0, sleep=tick, clock=lambda: 0.0).validation["behind"] == 1 and len(calls) == 1


def test_the_gate_does_not_wait_for_the_mirror():
    # the one start GitHub made after v0.52: Dec 11, before the mirror's rebuild. v0.52 skipped it.
    d = freshness.decide(_t("2026-12-11T15:00:00Z"), "2026-12-04", _t("2026-12-10T18:43:00Z"))
    assert d["needed"] is True and d["target"] == "2026-12-10" and d["published"] is False
    src = (ROOT / "scripts" / "gate.py").read_text()
    assert "freshness.written()" not in src and "import pandas" not in src                      # nothing to look up, nothing to install
    assert "OVERDUE" not in (ROOT / "buildout" / "freshness.py").read_text().split("def decide")[1]


def test_status_says_where_the_newest_closes_came_from(tmp_path):
    book = json.loads((ROOT / "site" / "data" / "book.json").read_text())
    book["validation"].update(behind=0, asof="2026-12-09", expected_asof="2026-12-09", mirror_whole="2026-12-08",
                              filled={"sessions": ["2026-12-09"], "sources": ["yahoo"], "detail": "1 session appended"}, fill_tried={"ok": True, "detail": "1 session appended"})
    (tmp_path / "book.json").write_text(json.dumps(book))
    by = {c["name"]: c for c in status.build_status(tmp_path)["checks"]}
    assert by["The call is sized on the newest closed session"]["ok"] and by["The newest closes came from the mirror"]["ok"] is False
    assert by["The newest closes came from the mirror"]["level"] == "warn" and "2026-12-09 appended from a direct pull (yahoo)" in by["The newest closes came from the mirror"]["detail"]
    book["validation"].update(behind=1, asof="2026-12-08", filled=None, fill_tried={"ok": False, "detail": "no direct source answered for amzn"})
    (tmp_path / "book.json").write_text(json.dumps(book))
    by = {c["name"]: c for c in status.build_status(tmp_path)["checks"]}
    c = by["The call is sized on the newest closed session"]
    assert c["ok"] is False and c["level"] == "warn" and "1 behind 2026-12-09" in c["detail"] and "no direct source answered" in c["detail"]


# ---------------------------------------------------------------- 6. the Pages workflow
def test_pages_builds_and_deploys_in_two_jobs_and_tries_the_deploy_twice():
    wf = yaml.safe_load((ROOT / ".github" / "workflows" / "pages.yml").read_text())
    build, deploy = wf["jobs"]["build"], wf["jobs"]["deploy"]
    assert build["if"] == "vars.PUBLISH_PAGES == 'true'" and deploy["needs"] == "build"
    assert [s.get("uses", "").split("@")[0] for s in build["steps"] if "uses" in s][-1] == "actions/upload-pages-artifact"
    assert not any("deploy-pages" in s.get("uses", "") for s in build["steps"])                  # the upload and the deploy are no longer seconds apart
    first, pause, again = deploy["steps"]
    assert first["id"] == "deployment" and first["continue-on-error"] is True and "deploy-pages" in first["uses"]
    assert pause["if"] == again["if"] == "steps.deployment.outcome == 'failure'" and "sleep" in pause["run"] and "deploy-pages" in again["uses"]
    assert "continue-on-error" not in again                                                      # a second failure is a failure
    assert deploy["environment"]["url"] == "${{ steps.deployment.outputs.page_url || steps.again.outputs.page_url }}"
    assert wf["permissions"] == {"contents": "read", "pages": "write", "id-token": "write"}


# ---------------------------------------------------------------- 7. the notes
def test_the_release_is_written_down():
    import buildout
    assert buildout.__version__ >= "0.54.0"
    assert '["v0.54", "Dec 11, 2026"' in (SRC / "reference.js").read_text() and "Version 0.54:" in (ROOT / "CHANGELOG.md").read_text()
    assert "- v0.54:" in (ROOT / "docs" / "REFERENCE.md").read_text()
    fails = (SRC / "memos.js").read_text()
    assert '{ d: "2026-12-11", v: "v0.54"' in fails and "started it once in a day and a half" in fails
    assert '<span class="ver">v0.54</span>' in (ROOT / "site" / "core.html").read_text()
