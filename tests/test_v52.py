"""v0.52: the call is sized on completed sessions only, and the job runs when the data is there.

On Dec 8, 2026 the price mirror was rebuilt sixteen minutes after New York opened; its newest row was part of that
session labelled as its close, and the daily run wrote no call. These tests hold the four things that changed:
rows for a session still trading are dropped; the newest row left must have been written after its session closed;
the workflow's gate runs the job when there is a call to make; and a command that fails leaves its reason in the
repository, without credentials. No network, no keys.
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from buildout import book as bk, freshness, sessions, status, track

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "site" / "src"
UTC = timezone.utc


def _t(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _world(last: str, part: float | None = None) -> dict:
    """The synthetic book ending on `last`; with `part`, one more row the next session on that share of volume."""
    prices, _, _ = bk.synthetic(days=400)
    n = len(next(iter(prices.values())))
    end = pd.Timestamp(last)
    days = [end.date()]
    while len(days) < n:
        days.append(sessions.prev_session(days[-1]))
    days = [str(d) for d in reversed(days)]
    out = {}
    for k, df in prices.items():
        d = df.copy()
        d["date"] = days[-len(d):]
        if part is not None:
            row = d.iloc[-1].copy()
            row["date"] = str(sessions.next_session(end.date()))
            row["close"] = float(row["close"]) * 0.97            # a few hours into a bad day, not the close
            row["volume"] = float(row["volume"]) * part
            d = pd.concat([d, row.to_frame().T], ignore_index=True)
        out[k] = d
    return out


# ---------------------------------------------------------------- 1. a session still trading is not data
def test_rows_after_the_last_completed_session_are_dropped():
    out = bk.Prices(_world("2026-12-07", part=0.05))                   # the mirror as it stood on Dec 8: a Dec 8 row, 16 minutes old
    now = pd.Timestamp("2026-12-08T22:26:00Z")                          # the run GitHub started that evening
    assert bk.expected_asof(now) == pd.Timestamp("2026-12-07")
    dropped = bk.completed_only(out, bk.expected_asof(now))
    assert dropped == {"after": "2026-12-07", "files": len(out), "dates": ["2026-12-08"]}
    assert all(str(df["date"].iloc[-1]) == "2026-12-07" for df in out.values())
    v = bk.validate_pull(out, now=now, written=pd.Timestamp("2026-12-08T14:46:00Z"), dropped=dropped)
    assert v["ok"] and v["asof"] == "2026-12-07" and v["published"]["verdict"] == "whole" and v["dropped"]["dates"] == ["2026-12-08"]
    assert any("dropped the rows dated 2026-12-08" in n for n in v["notes"]) and "completed" in v["rules"]
    assert bk.completed_only(out, bk.expected_asof(now))["files"] == 0                    # nothing left to drop


def test_download_drops_them_before_anything_reads_them(tmp_path, monkeypatch):
    import buildout.data.http as http
    files = _world("2026-12-07", part=0.05)
    asked = []

    def get(url, timeout=45, **kw):
        asked.append(url)
        if "api.github.com" in url:
            return json.dumps([{"commit": {"committer": {"date": "2026-12-08T14:46:00Z"}}}]).encode()
        return files[url.rsplit("/", 1)[1][:-4]].to_csv(index=False).encode()

    monkeypatch.setattr(http, "get", get)
    p = bk.download(tmp_path, now=pd.Timestamp("2026-12-08T22:26:00Z"), second_source=lambda t, n, order: (pd.Series(dtype=float), "none", {}))
    assert p.validation["ok"] and p.validation["asof"] == "2026-12-07" and p.validation["published"]["by"] == "the mirror's write time"
    assert all(str(df["date"].iloc[-1]) == "2026-12-07" for df in p.values())
    assert sum("api.github.com" in u for u in asked) == 1                                # asked once, when the files are fetched
    again = bk.download(tmp_path, now=pd.Timestamp("2026-12-08T22:40:00Z"))             # the day's cache: the write time is remembered with it
    assert again.validation["published"]["written_utc"] == "2026-12-08T14:46Z" and sum("api.github.com" in u for u in asked) == 1
    raw = bk.download(tmp_path, now=pd.Timestamp("2026-12-08T22:26:00Z"), validate=False)
    assert all(str(df["date"].iloc[-1]) == "2026-12-07" for df in raw.values())           # dropped whether or not the pull is validated


# ---------------------------------------------------------------- 2. the newest row must be a whole session
def test_a_newest_row_written_before_its_close_is_part_of_a_session():
    out = bk.Prices(_world("2026-12-08", part=0.36))                   # ends Dec 9, written 17:10 UTC that day
    now = pd.Timestamp("2026-12-10T11:17:00Z")                          # the next morning, before the mirror's rebuild
    dropped = bk.completed_only(out, bk.expected_asof(now))
    assert dropped["files"] == 0
    v = bk.validate_pull(out, now=now, written=pd.Timestamp("2026-12-09T17:10:00Z"), dropped=dropped)
    assert not v["ok"] and v["failed"] == ["mirror"] and v["published"]["verdict"] == "partial"
    assert "before the 2026-12-09 session closed" in v["problems"]["mirror"][0]
    late = bk.validate_pull(out, now=now, written=pd.Timestamp("2026-12-09T21:29:00Z"), dropped=dropped)
    assert not late["ok"]                                              # inside the half hour after the bell: not settled
    whole = bk.validate_pull(out, now=now, written=pd.Timestamp("2026-12-09T21:31:00Z"), dropped=dropped)
    assert whole["ok"] and whole["published"]["verdict"] == "whole"    # the write time decides; thin volume does not overrule it


def test_without_the_write_time_volume_decides():
    now = pd.Timestamp("2026-12-10T11:17:00Z")
    thin = bk.Prices(_world("2026-12-08", part=0.36))
    v = bk.validate_pull(thin, now=now, written=None)
    assert not v["ok"] and v["published"]["by"] == "volume" and "36% of their usual volume" in v["problems"]["mirror"][0]
    full = bk.Prices(_world("2026-12-08", part=0.80))
    v = bk.validate_pull(full, now=now, written=None)
    assert v["published"]["verdict"] == "unverified" and "mirror" not in v["failed"] and any("write time could not be read" in n for n in v["notes"])
    assert 0.44 < bk.PARTIAL_VOLUME < 0.50 and bk.PARTIAL_VOLUME_EARLY < 0.32      # under every whole session and every early close in the mirror's ten years


def test_an_early_close_is_not_mistaken_for_part_of_a_session():
    out = bk.Prices(_world("2026-11-25", part=0.40))                   # Nov 27, 2026: the day after Thanksgiving, closed at 1 pm
    now = pd.Timestamp("2026-11-28T12:00:00Z")
    assert sessions.early_close("2026-11-27") and bk.expected_asof(now) == pd.Timestamp("2026-11-27")
    v = bk.validate_pull(out, now=now, written=None)
    assert v["published"]["verdict"] == "unverified" and "mirror" not in v["failed"]
    assert bk.publication(out, pd.Timestamp("2026-11-27"), pd.Timestamp("2026-11-27T18:31:00Z"))["verdict"] == "whole"      # 1 pm close, written 1:31 pm
    assert bk.publication(out, pd.Timestamp("2026-11-27"), pd.Timestamp("2026-11-27T17:00:00Z"))["verdict"] == "partial"


def test_the_book_step_waits_for_a_partial_row_as_it_does_for_a_short_pull():
    from buildout import cli
    calls, slept = [], []

    class Fake:
        LAST_VALIDATION = {}

        @staticmethod
        def download(cache):
            calls.append(1)
            if len(calls) < 3:
                Fake.LAST_VALIDATION.clear()
                Fake.LAST_VALIDATION.update({"asof": "2026-12-09", "expected_asof": "2026-12-09", "published": {"verdict": "partial"}})
                raise ValueError("price validation failed: mirror: partial")
            return {"ok": True}

    t = [0.0]
    out = cli._download_when_fresh(Fake, None, 110, sleep=lambda s: (slept.append(s), t.__setitem__(0, t[0] + s)), clock=lambda: t[0])
    assert out == {"ok": True} and len(calls) == 3 and len(slept) == 2
    calls.clear()
    with pytest.raises(ValueError):                                     # no wait asked for: the partial pull stops the step
        cli._download_when_fresh(Fake, None, 0, sleep=lambda s: None, clock=lambda: 0.0)


# ---------------------------------------------------------------- 3. when the mirror wrote, and the gate
def test_the_write_time_is_read_from_the_mirrors_commits_and_never_raises(monkeypatch):
    seen = {}

    def get(url, timeout=20, retries=2, headers=None):
        seen.update(url=url, headers=headers)
        return json.dumps([{"commit": {"committer": {"date": "2026-12-09T17:10:44Z"}}}]).encode()

    monkeypatch.setenv("MIRROR_API_TOKEN", "tok-123456")
    w = freshness.written(get=get)
    assert w == datetime(2026, 12, 9, 17, 10, 44, tzinfo=UTC) and "data/prices/qqq.csv" in seen["url"] and seen["headers"]["Authorization"] == "Bearer tok-123456"
    for k in freshness.TOKEN_ENV:
        monkeypatch.delenv(k, raising=False)
    freshness.written(get=get)
    assert "Authorization" not in seen["headers"]
    assert freshness.written(get=lambda *a, **k: b"<html>rate limited</html>") is None
    assert freshness.written(get=lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down"))) is None
    assert freshness.written(get=lambda *a, **k: b"[]") is None
    assert freshness.published("2026-12-09", _t("2026-12-09T21:30:00Z")) is True and freshness.published("2026-12-09", _t("2026-12-09T21:29:59Z")) is False
    assert freshness.published("2026-12-09", None) is None


GATE = [  # now, the ledger's newest data date, needed, a word of the reason (v0.54: the newest closed session by the clock decides)
    ("2026-12-08T22:26:00Z", "2026-12-04", True, "no call is logged on the 2026-12-08 close"),      # after the bell: today's session is the one to call
    ("2026-12-08T21:29:00Z", "2026-12-04", True, "no call is logged on the 2026-12-07 close"),      # a minute before the close has settled
    ("2026-12-10T01:50:00Z", "2026-12-04", True, "no call is logged on the 2026-12-09 close"),
    ("2026-12-11T15:00:00Z", "2026-12-09", True, "no call is logged on the 2026-12-10 close"),      # the start v0.52's gate skipped: the mirror had not published
    ("2026-12-10T23:17:00Z", "2026-12-10", False, "already logged"),
    ("2026-12-11T15:00:00Z", "2026-12-10", False, "already logged"),
    ("2026-12-12T15:17:00Z", "2026-12-11", False, "already logged"),                                 # Saturday, Friday's call made
    ("2026-12-13T15:17:00Z", "2026-12-10", True, "no call is logged on the 2026-12-11 close"),      # Sunday: Friday's call still to make
    ("2026-11-27T18:31:00Z", "2026-11-25", True, "no call is logged on the 2026-11-27 close"),      # the 1 pm close after Thanksgiving
    ("2026-11-26T20:00:00Z", "2026-11-25", False, "already logged"),                                 # Thanksgiving: nothing closed today
]


@pytest.mark.parametrize("now,ledger,needed,word", GATE)
def test_the_gate_runs_the_job_when_there_is_a_call_to_make(now, ledger, needed, word):
    d = freshness.decide(_t(now), ledger)
    assert d["needed"] is needed and word in d["reason"], d
    # what the mirror has or has not published no longer changes the answer (v0.52 skipped the run when it had not)
    for wrote in (None, "2026-12-01T12:00:00Z", now):
        assert freshness.decide(_t(now), ledger, _t(wrote) if wrote else None)["needed"] is needed


def test_the_gate_by_hand_and_when_it_breaks(tmp_path):
    assert freshness.decide(_t("2026-12-10T23:17:00Z"), "2026-12-09", _t("2026-12-10T18:30:00Z"), event="workflow_dispatch")["needed"] is True
    assert freshness.decide(_t("2026-12-10T19:17:00Z"), None)["needed"] is True                                    # no ledger yet
    assert freshness.last_call(ROOT / "ledger" / "calls.jsonl") >= "2026-12-09" and freshness.last_call(tmp_path / "none.jsonl") is None
    # entry 22 was sized on part of Dec 9: until a run has written what the whole session gives, the gate does not count it
    from buildout import ledger
    led = tmp_path / "calls.jsonl"
    led.write_text("\n".join((ROOT / "ledger" / "calls.jsonl").read_text().splitlines()[:22]) + "\n")
    live = tmp_path / "live.json"
    assert freshness.flags_pending(live, ledger.PARTIAL_SESSION) == {22}
    assert freshness.last_call(led, skip={22}) == "2026-12-04" and freshness.last_call(led) == "2026-12-09"
    d = freshness.decide(_t("2026-12-10T19:17:00Z"), freshness.last_call(led, skip={22}))
    assert d["needed"] is True and d["target"] == "2026-12-09" and freshness.decide(_t("2026-12-10T19:17:00Z"), freshness.last_call(led))["needed"] is False
    live.write_text(json.dumps({"flagged": [{"seq": 22, "whole": {"size": 0.45}}]}))
    assert freshness.flags_pending(live, ledger.PARTIAL_SESSION) == set()
    assert "import pandas" not in (ROOT / "buildout" / "ledger.py").read_text()          # the gate imports it before anything is installed
    src = (ROOT / "scripts" / "gate.py").read_text()
    assert "import pandas" not in src and "import numpy" not in src                       # runs before anything is installed
    for mod in ("freshness.py", "sessions.py"):
        body = (ROOT / "buildout" / mod).read_text()
        assert "import pandas" not in body and "import numpy" not in body, mod
    out = tmp_path / "out.txt"
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "gate.py")], capture_output=True, text=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin", "EVENT": "workflow_dispatch", "GITHUB_STEP_SUMMARY": str(out)})
    assert r.returncode == 0 and r.stdout.splitlines()[0] == "needed=true" and r.stdout.splitlines()[1].startswith("reason=started by hand")
    assert "Daily run needed" in out.read_text()


def test_the_workflow_asks_the_gate_first_and_fails_open():
    wf = yaml.safe_load((ROOT / ".github" / "workflows" / "daily.yml").read_text())
    assert wf[True]["schedule"] == [{"cron": "17 11,15,19,23 * * *"}] and "workflow_dispatch" in wf[True]
    gate, run = wf["jobs"]["gate"], wf["jobs"]["run"]
    assert gate["outputs"] == {"needed": "${{ steps.decide.outputs.needed }}"} and gate["permissions"] == {"contents": "read"}
    step = [s for s in gate["steps"] if s.get("id") == "decide"][0]
    assert step["run"] == 'python3 scripts/gate.py >> "$GITHUB_OUTPUT"' and step["env"]["EVENT"] == "${{ github.event_name }}"
    assert not any("pip install" in str(s.get("run", "")) for s in gate["steps"])
    assert run["needs"] == "gate" and run["if"] == "always() && needs.gate.outputs.needed != 'false'"       # a gate that breaks does not stop the call
    led = [s for s in run["steps"] if s.get("id") == "ledger"][0]
    rec = [s for s in run["steps"] if s.get("id") == "record"][0]
    for s, name in ((led, "ledger"), (rec, "record")):
        assert s["env"]["MIRROR_API_TOKEN"] == "${{ github.token }}"
        cmds = [ln.strip() for ln in s["run"].splitlines() if ln.strip().startswith("python")]
        assert cmds and all(c.startswith(("python scripts/step.py --reset", f"python scripts/step.py {name} -- python ")) for c in cmds), cmds
    assert led["run"].index("step.py --reset") < led["run"].index("buildout book")
    install = [s for s in run["steps"] if s.get("name") == "Install"][0]
    assert "MIRROR_API_TOKEN" not in json.dumps(install) and "MIRROR_API_TOKEN" not in json.dumps(run.get("env", {}))     # no token while packages install


# ---------------------------------------------------------------- 4. a failed command says why, without credentials
def test_a_failed_command_leaves_its_last_line_and_no_credential(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "scripts"))
    import step
    env = {"FRED_API_KEY": "abcdef123456", "DATABENTO_API_KEY": "db-SECRETSECRETSECRET", "GITHUB_RUN_ID": "77", "HOME": "/root", "MIRROR_API_TOKEN": "ghs_tokentokentoken"}
    err = ("Traceback (most recent call last):\n  File \"x.py\", line 4, in <module>\n    raise ValueError(...)\n          ^^^^^^^^^\n"
           "ValueError: GET failed: https://api.stlouisfed.org/fred/series/observations?series_id=DGS2&api_key=abcdef123456&file_type=json "
           "with db-SECRETSECRETSECRET and Authorization: Bearer ghs_tokentokentoken\n")
    log = tmp_path / "run_log.json"
    row = step.record("ledger", ["python", "-m", "buildout", "book", "--key", "db-SECRETSECRETSECRET"], 1, err, path=log, env=env)
    text = log.read_text()
    for secret in ("abcdef123456", "db-SECRETSECRETSECRET", "ghs_tokentokentoken"):
        assert secret not in text, secret
    assert row["error"].startswith("ValueError: GET failed") and "api_key=[removed]" in row["error"] and len(row["error"]) <= 300
    assert step.redact("https://x/y?token=zzzzzzzz&a=1 Bearer abcdefgh12345", {}) == "https://x/y?token=[removed]&a=1 Bearer [removed]"
    step.record("record", ["python", "-m", "buildout", "track"], 2, "RuntimeError: second\n", path=log, env=env)
    assert [e["step"] for e in json.loads(log.read_text())["errors"]] == ["ledger", "record"]                # one run: both kept
    step.record("ledger", ["x"], 1, "KeyError: 'a'\n", path=log, env={**env, "GITHUB_RUN_ID": "78"})
    assert [e["error"] for e in json.loads(log.read_text())["errors"]] == ["KeyError: 'a'"]                  # another run: last run's errors are not its own
    assert step.last_line("a\n\n   indented\n  ^^^^\n") == "a" and step.last_line("") == ""


def test_the_wrapper_passes_output_and_exit_code_through(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "scripts"))
    import step
    monkeypatch.setattr(step, "LOG", tmp_path / "run_log.json")
    monkeypatch.setenv("GITHUB_RUN_ID", "91")
    assert step.main(["ledger", "--", sys.executable, "-c", "print('fine')"]) == 0 and not (tmp_path / "run_log.json").exists()
    assert step.main(["ledger", "--", sys.executable, "-c", "import sys; sys.stderr.write('ValueError: price validation failed: mirror: partial\\n'); sys.exit(3)"]) == 3
    log = json.loads((tmp_path / "run_log.json").read_text())
    assert log["run_id"] == "91" and log["errors"][0]["exit"] == 3 and log["errors"][0]["error"] == "ValueError: price validation failed: mirror: partial"
    assert step.main(["--reset"]) == 0 and json.loads((tmp_path / "run_log.json").read_text())["errors"] == []
    assert step.main(["ledger"]) == 2


def test_status_repeats_the_failed_command(tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_RUN_ID", "91")
    (tmp_path / "run_log.json").write_text(json.dumps({"schema": 1, "run_id": "91", "errors": [{"step": "ledger", "exit": 1, "error": "ValueError: price validation failed: mirror: partial"}]}))
    s = status.build_status(tmp_path)
    c = [c for c in s["checks"] if c["name"] == "Every command of the call's steps ran"][0]
    assert not c["ok"] and c["level"] == "fail" and c["detail"] == "ledger: ValueError: price validation failed: mirror: partial" and s["step_errors"]
    monkeypatch.setenv("GITHUB_RUN_ID", "92")                             # another run's log is not this run's failure
    s = status.build_status(tmp_path)
    assert s["step_errors"] == [] and not [c for c in s["checks"] if c["name"] == "Every command of the call's steps ran" and not c["ok"]]


# ---------------------------------------------------------------- 5. the closes with no call are counted
def test_coverage_counts_the_closes_with_no_call():
    from buildout import ledger
    rows = ledger.read()
    c = track.coverage(rows, "2026-12-04")
    assert c["from"] == "2026-11-03" and c["sessions"] == 23 and c["called"] == 20 and c["missed"] == ["2026-11-30", "2026-12-01", "2026-12-02"]
    assert "2026-11-26" not in c["missed"]                                # Thanksgiving is not a session
    later = track.coverage(rows[:21], "2026-12-09")
    assert later["sessions"] == 26 and later["missed"][-3:] == ["2026-12-07", "2026-12-08", "2026-12-09"] and later["share"] == pytest.approx(20 / 26)
    assert track.coverage([], "2026-12-04") == {"sessions": 0, "called": 0, "missed": []}
    prices, ust, _ = bk.synthetic(days=300)
    last = pd.to_datetime(prices["qqq"]["date"]).iloc[-1]
    row = {"ts_utc": (last - pd.Timedelta(days=9)).strftime("%Y-%m-%dT16:00:00Z"), "data_asof": str((last - pd.Timedelta(days=10)).date()),
           "effective_from": str((last - pd.Timedelta(days=8)).date()), "call": {"size": 0.5, "menu_high": {"gross": 1.0, "short": 0.5}}}
    L = track.live_record([row], prices, ust)
    assert L["coverage"]["sessions"] >= 5 and L["coverage"]["called"] <= 1 and L["coverage"]["through"] == L["last_mark"]


def test_the_memo_and_the_page_state_the_coverage():
    sys.path.insert(0, str(ROOT / "scripts"))
    import memo
    B, T, call = memo.load(ROOT)
    T = json.loads(json.dumps(T))
    T.setdefault("live", {})["coverage"] = {"from": "2026-11-03", "through": "2026-12-04", "sessions": 23, "called": 20, "missed": ["2026-11-30", "2026-12-01", "2026-12-02"], "share": 20 / 23}
    text = memo.render(B, T, call)
    assert "**Reliability.** A call was logged on 20 of the 23 closes since Nov 3, 2026; none on Nov 30, Dec 1, Dec 2." in text
    js = (SRC / "trackdesk.js").read_text()
    assert "function coverageTxt(L, long)" in js and "a call on ${c.called} of ${c.sessions} closes" in js and "coverageTxt(L, true)" in js


# ---------------------------------------------------------------- 6. the entry that was sized on part of a session
def test_entry_22_is_flagged_and_stays_as_written():
    from buildout import ledger
    rows = ledger.read()
    assert ledger.verify()["ok"]                                          # nothing in the chain was touched
    fl = ledger.flagged(rows)
    assert [f["seq"] for f in fl] == [22] and fl[0]["size"] == 0.4477 and fl[0]["bond_hedge"] == "on" and fl[0]["governs_from"] == "2026-12-11"
    e = rows[21]
    assert e["data_asof"] == "2026-12-09" and e["ts_utc"] == "2026-12-10T01:48:53Z" and e["engine"] == "0.51.0"
    # the evidence: the mirror's last write before the entry was inside the session the entry is dated
    f = ledger.PARTIAL_SESSION[22]
    assert freshness.published("2026-12-09", _t(f["mirror_written_utc"])) is False and f["mirror_written_utc"] < f["session_close_utc"] < f["ts_utc"]
    assert ledger.flagged(rows[:21]) == []
    moved = [dict(r) for r in rows]
    moved[21]["ts_utc"] = "2026-12-10T22:00:00Z"                          # another chain's entry 22 is not this one
    assert ledger.flagged(moved) == []


def test_the_whole_session_is_computed_once_and_never_blocks(tmp_path):
    from buildout import cli, ledger
    fl = ledger.flagged()
    files = _world("2026-12-10")
    built = []

    def build(cut):
        built.append({k: str(df["date"].iloc[-1]) for k, df in cut.items()})
        return {"size": 0.45123, "binding": "drawdown_cap", "asof": "2026-12-09", "correlation": {"state": "neutral"}, "hedges": {"now": {"bond_ratio": 0.35}}}

    class P(dict):
        validation = {"asof": "2026-12-10", "published": {"verdict": "whole"}}

    live = tmp_path / "live.json"
    out = cli._whole_session(fl, P(files), live, bk, ledger, build=build)
    assert set(built[0].values()) == {"2026-12-09"}                       # the same engine, on the rows through that session
    assert out[0]["whole"]["size"] == 0.4512 and out[0]["whole"]["bond_hedge"] == "off" and out[0]["size"] == 0.4477
    live.write_text(json.dumps({"flagged": out}))
    again = cli._whole_session(fl, P(files), live, bk, ledger, build=lambda cut: (_ for _ in ()).throw(AssertionError("computed twice")))
    assert again[0]["whole"] == out[0]["whole"]

    class Early(dict):
        validation = {"asof": "2026-12-09", "published": {"verdict": "unverified"}}

    waits = cli._whole_session(fl, Early(_world("2026-12-09")), tmp_path / "none.json", bk, ledger, build=build)
    assert "whole" not in waits[0] and len(built) == 1                    # not until the row is known to be a whole session
    broke = cli._whole_session(fl, P(files), tmp_path / "none.json", bk, ledger, build=lambda cut: (_ for _ in ()).throw(ValueError("no yields")))
    assert broke[0]["whole_error"] == "ValueError: no yields" and "whole" not in broke[0]


def test_the_memo_states_the_flag_the_bond_position_and_its_own_test():
    sys.path.insert(0, str(ROOT / "scripts"))
    import memo
    from buildout import ledger
    B, T, _ = memo.load(ROOT)
    B, T = json.loads(json.dumps(B)), json.loads(json.dumps(T))
    row = ledger.read()[21]
    B["asof"] = "2026-12-09"
    T["live"] = {**(T.get("live") or {}), "flagged": ledger.flagged()}
    text = memo.render(B, T, row)
    assert "**This entry is flagged.** It was sized on the Dec 9 row the price mirror wrote at 17:10 UTC" in text and "computed by the next daily run" in text
    # v0.56: the bond leg left the call's words; the memo names it in "Hedges, in order" and says when it would return
    assert "Bond hedge on:" not in text and "The index short is the call's only hedge." in text and "**Treasuries return**" in text
    T["live"]["flagged"][0]["whole"] = {"size": 0.4512, "bond_hedge": "off"}
    assert "On the whole session the same engine gives 45.1% of full size (logged: 44.8%), and reads the bond hedge off where the entry logged on." in memo.render(B, T, row)
    T["live"]["flagged"][0]["whole"] = {"size": 0.4512, "bond_hedge": "on"}
    assert "gives 45.1% of full size (logged: 44.8%). From v0.52" in memo.render(B, T, row)      # the same reading is not worth a clause
    off = json.loads(json.dumps(row))
    off["seq"], off["call"]["bond_hedge"] = 23, "off"
    plain = memo.render(B, T, off)
    assert "This entry is flagged" not in plain and "Today's reading: off." in plain
    # the memo's line for rework, applied to what the record gives
    K = {"days": 2226, "years": 8.8, "held": False, "held_count": 2, "budget_used": {"vol": 1.07, "month": 0.69, "drawdown": 0.93},
         "vol": {"limit": 0.20, "realized": 0.16, "worst_year": 0.214, "median_year": 0.16, "share_above": 0.112, "windows": 1975, "held": False,
                 "episodes": [{"from": "2020-05-14", "to": "2021-02-26", "windows": 200, "peak": 0.214, "peak_date": "2020-11-02"}]},
         "month": {"limit": 0.12, "realized": 0.083, "worst": 0.199, "share_above": 0.005, "windows": 2206, "held": True},
         "drawdown": {"limit": 0.25, "worst_year": 0.232, "p95_year": 0.216, "median_year": 0.15, "share_above": 0.0, "windows": 95, "whole_record": 0.232, "held": True}}
    if T.get("evaluation"):
        T["evaluation"]["calibration"] = K
        T.pop("cadence", None)          # v0.55: this is the line for a record with no daily-cadence test; test_v53 holds the other
        text = memo.render(B, T, off)
        assert "**By that test the volatility limit is due for rework.** Realized volatility was over 20% in 11% of one-year windows, at worst 21.4%." in text
        assert "overshot by up to 7%, not as a ceiling" in text and "Volatility was over its limit in the one-year windows ending May 2020 to Feb 2021 (peak 21.4%)." in text
        assert "| Measure | Limit | Realized, typical |" in text
        K["vol"].update(share_above=0.03, episodes=[])
        assert "due for rework" not in memo.render(B, T, off)


def test_the_evaluation_says_when_a_limit_was_exceeded():
    from buildout import evaluate as ev
    idx = pd.bdate_range("2018-01-02", periods=2000)
    rng = np.random.default_rng(3)
    vol = np.where((np.arange(2000) > 600) & (np.arange(2000) < 700), 0.035, 0.009)
    K = ev.calibration(pd.Series(rng.normal(0.0004, vol), index=idx), {"vol": 0.20, "es": 0.12, "dd": 0.25})
    eps = K["vol"]["episodes"]
    assert len(eps) == 1 and eps[0]["from"] < eps[0]["peak_date"] <= eps[0]["to"] and eps[0]["peak"] == pytest.approx(K["vol"]["worst_year"])
    assert eps[0]["windows"] == round(K["vol"]["share_above"] * K["vol"]["windows"])
    calm = ev.calibration(pd.Series(rng.normal(0.0004, 0.006, 2000), index=idx), {"vol": 0.20, "es": 0.12, "dd": 0.25})
    assert calm["vol"]["episodes"] == [] and calm["vol"]["held"]
    js = (SRC / "trackdesk.js").read_text()
    assert "function calEpisodes(v)" in js and "function flaggedTxt(L)" in js and "not as a ceiling" in js
    assert "Bond hedge on:" not in (SRC / "book.js").read_text()      # v0.56: the call's words carry the index short and nothing else


# ---------------------------------------------------------------- 7. the notes
def test_the_release_is_written_down():
    import buildout
    assert buildout.__version__ >= "0.52.0"
    assert '["v0.52", "Dec 10, 2026"' in (SRC / "reference.js").read_text() and "Version 0.52:" in (ROOT / "CHANGELOG.md").read_text()
    assert "- v0.52:" in (ROOT / "docs" / "REFERENCE.md").read_text()
    fails = (SRC / "memos.js").read_text()
    assert '{ d: "2026-12-10", v: "v0.52"' in fails and "sixteen minutes after New York opened" in fails and "ledger entry 22" in fails
    assert "No call for the closes of Nov 30, Dec 1 and Dec 2" in fails                   # the earlier entry's count, corrected against the ledger
    for p in (SRC / "body.html", SRC / "reference.js", ROOT / "docs" / "REFERENCE.md", ROOT / "docs" / "TRADING.md", ROOT / "paper" / "README.md"):
        t = p.read_text()
        assert "Scheduled for 11:17 UTC" not in t and "Started four times a day" in t, p
    page = (ROOT / "site" / "core.html").read_text()
    assert "DATABENTO_API_KEY=" not in page
