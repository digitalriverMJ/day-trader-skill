import sys
from pathlib import Path

import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "trader-desk"))
import chart_game as g  # noqa: E402
import trade_game as t  # noqa: E402


def c(o, h, lo, cl):
    return [o, h, lo, cl, 1]


@pytest.fixture
def day(tmp_path, monkeypatch):
    """Rising steps with dips: 78 candles, stopped at candle 40."""
    monkeypatch.setattr(g, "DIR", str(tmp_path))
    monkeypatch.setattr(t, "draw", lambda *a, **k: None)
    p, bars = 100.0, []
    for i in range(78):
        step = .5 if i % 10 < 7 else -.6
        bars.append(c(p, max(p, p + step) + .1, min(p, p + step) - .1, p + step))
        p += step
    d = dict(day="2017-01-03", now=40, kind="up", k=1, bars=bars, cost=.01, trade=None, notes=[], old=[99, 98, 98.5])
    t.keep(d)
    return d


def test_stop_goes_first_and_jumps_cost_more():
    b = [c(10, 12, 8, 11), c(7, 7, 6, 7)]
    assert t.leave(b, 0, "buy", 9, 11.5, .01) == (8.99, "stop")
    assert t.leave(b, 1, "buy", 9, 11.5, .01) == (6.99, "stop, jumped past")
    assert t.leave(b, 0, "short", 13, 8.5, .01) == (8.51, "target")
    assert t.leave(b, 0, "buy", 7, 13, .01) is None


def test_a_good_buy_is_marked_and_ends(day):
    last = day["bars"][39][3]
    low = min(b[2] for b in day["bars"][34:40])
    t.act("buy", "x", "up trend, dip held", stop=low - .8, target=last + 2 * (last - low + .9))
    while not g.rows("trade_log.jsonl"):
        t.act("hold", "x", "still up", candles=6)
    r = g.rows("trade_log.jsonl")[0]
    assert r["marks"] == dict(side=True, stop=True, room=True)
    assert r["r"] == r["alone"]
    t.score()


def test_rules_refuse(day):
    last = day["bars"][39][3]
    for bad in (dict(stop=last + 1, target=last + 2), dict(stop=last - 1, target=None)):
        with pytest.raises(SystemExit):
            t.act("buy", "x", "y", **bad)
    with pytest.raises(SystemExit):
        t.act("hold", "x", "not in a trade")
    t.act("short", "x", "against the trend", stop=last + 3, target=last - 30, candles=1)
    with pytest.raises(SystemExit):
        t.act("move", "x", "give it room", stop=last + 4)
    t.act("out", "x", "wrong side")
    assert g.rows("trade_log.jsonl")[0]["marks"]["side"] is False


def test_too_late_and_no_trade(day, capsys):
    last = day["bars"][39][3]
    t.act("buy", "x", "thin", stop=last - 3, target=last + .5)
    assert "CANCELLED" in capsys.readouterr().out and t.load()["trade"] is None
    t.act("pass", "x", "nothing here")
    assert g.rows("trade_log.jsonl")[0]["traded"] is False


def test_a_box_named_just_before_still_counts_at_its_edge(monkeypatch):
    """The move into the top third can fail the naming test by itself: a short there is right, unless a close went past."""
    f = dict(top=110, bottom=100, usual=1, swings=[])
    bars = [c(103, 104, 102, 103)] * 34 + [c(105, 108, 105, 107.5)]
    monkeypatch.setattr(g, "label", lambda b, *a: ("box" if b[-1][3] < 107 else None, f))
    assert t.judge(bars, "short", 107.4, 111, 101)[0]["side"]
    assert not t.judge(bars, "short", 106, 111, 101)[0]["side"]
    assert not t.judge(bars, "buy", 107.4, 105, 115)[0]["side"]
    assert not t.judge(bars[:-1] + [c(105, 112, 105, 111)], "short", 109, 113, 101)[0]["side"]
    monkeypatch.setattr(g, "label", lambda b, *a: ("box" if b[-1][3] < 107 else "up", f))
    assert not t.judge(bars, "short", 107.4, 111, 101)[0]["side"]
