"""Chart game (trader-desk/chart_game.py): labels, no future, hidden answers, marking, no network."""
import json
import os
import random
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "trader-desk"))
import chart_game as g  # noqa: E402


def walk(points):
    """30 candles through these closes, each one point high to low at least."""
    xs = [points[0] + 0.0]
    step = 30 / (len(points) - 1)
    for i in range(1, 31):
        j = min(int(i / step), len(points) - 2)
        a = i / step - j
        xs.append(points[j] * (1 - a) + points[j + 1] * a)
    return [[a, max(a, b) + .3, min(a, b) - .3, b, 100] for a, b in zip(xs, xs[1:])]


UP = walk([100, 112, 104, 118, 110, 124])
BOX = walk([103, 110, 97, 110, 97, 103])


@pytest.fixture(autouse=True)
def quiet(monkeypatch, tmp_path):
    monkeypatch.setattr(g, "DIR", str(tmp_path))
    monkeypatch.setattr(g, "draw", lambda *a, **k: None)


def test_labels():
    flip = [[300 - o, 300 - lo, 300 - h, 300 - c, v] for o, h, lo, c, v in UP]
    assert g.label(UP)[0] == "up"
    assert g.label(flip)[0] == "down"
    assert g.label(BOX)[0] == "box"
    assert g.label(walk([106, 100, 106]))[0] != "box"     # a V is not a box
    assert g.label(walk([100, 115]))[0] is None           # no pullback, no structure: skipped


def test_exam_and_used_days_never_come_up():
    assert not any(g.allowed(d) for d in g.SEEN | {"2018-09-12"})
    days = ["2017-03-%02d" % d for d in range(1, 31)]
    assert sum(g.for_exam(d) for d in days) == 6
    assert not any(g.allowed(d) for d in days if g.for_exam(d))


def open_chart(monkeypatch, kind="up", bars=UP):
    day = next(d for d in ("2017-03-%02d" % i for i in range(1, 9)) if g.allowed(d))
    full = bars + [[1, 999, 0, 1, 1]] * 48
    monkeypatch.setattr(g, "month", lambda y, m: {day: full})
    monkeypatch.setattr(g, "find", lambda k, rng, used: (day, 30, full[:30]))
    g.new("x.png", rng=random.Random(1))
    return day


def test_answer_marks_name_and_eye(monkeypatch, capsys):
    day = open_chart(monkeypatch)
    said = capsys.readouterr().out
    assert day not in said and "UP:" not in said          # nothing given away
    with pytest.raises(SystemExit):
        g.new("y.png")                                    # one chart at a time
    with pytest.raises(SystemExit):
        g.answer("up", "higher highs")                    # prices must be read too
    g.answer("box", "looks flat", 1, 1, 1)
    out = capsys.readouterr().out
    assert "WRONG" in out and "LOOK AGAIN" in out and day in out
    row = g.rows()[0]
    assert row["kind"] == "up" and row["right"] is False and day in g.used_days()


def test_reading_right_prices(monkeypatch):
    open_chart(monkeypatch)
    import base64
    import zlib
    k = json.loads(zlib.decompress(base64.b64decode(open(g.path("sealed.bin")).read())))["k"]
    f = g.label(UP)[1]
    g.answer("up", "x", f["top"] * k, f["bottom"] * k, f["last"] * k)
    assert g.rows()[0]["right"] and g.rows()[0]["miss"] == 0


def test_missed_kind_comes_back_more():
    log = [dict(kind="box", right=False)] * 3 + [dict(kind="up", right=True)] * 3
    assert g.weights(log) == [1, 1, 4, 1]


def test_shuffle_keeps_the_candles_and_the_ends():
    s = g.shuffled(UP, random.Random(3))
    assert s[0][0] == pytest.approx(100, abs=1) and s[-1][3] == pytest.approx(UP[-1][3])
    size = lambda x: sorted(round(b[1] - b[2], 6) for b in x)  # noqa: E731
    assert size(s) == size(UP) and [b[3] for b in s] != [b[3] for b in UP]


def test_swing_and_border_cases():
    assert g.label(walk([106, 90, 106]))[0] == "swing"
    assert g.sure(UP) == "up" and g.sure(BOX) == "box"
    assert g.sure(walk([100, 115])) == "unclear"


def test_way_and_what_the_small_chart_means():
    assert g.way(UP)[0] == "up" and g.way(BOX)[0] == "sideways"
    assert [g.means(*x) for x in (("up", "up"), ("down", "up"), ("sideways", "down"), ("up", "sideways"))] == [
        "together", "pullback", "pause", "nothing"]


def test_joining_minutes_keeps_the_ends():
    five = g.join([[i, i + 2, i - 1, i + 1, 10] for i in range(10)], 5)
    assert five == [[0, 6, -1, 5, 50], [5, 11, 4, 10, 50]]


def test_three_charts_are_marked_and_kept_hidden(monkeypatch, capsys):
    one = [[100 + i * .1, 100 + i * .1 + .2, 100 + i * .1 - .1, 100.1 + i * .1, 5] for i in range(150)]
    monkeypatch.setattr(g, "draw_frames", lambda *a, **k: None)
    monkeypatch.setattr(g, "find_frames", lambda *a: ("2017-03-03", one, ["up"] * 3))
    g.new("x.png", rng=random.Random(1), frames=True)
    assert "2017-03-03" not in capsys.readouterr().out
    with pytest.raises(SystemExit):
        g.answer("up,up", "x", meaning="together")
    g.answer("up,down,up", "x", meaning="together")
    row = g.rows()[0]
    assert row["right"] and row["hit"] == [True, False, True]
    g.score()
    assert "meaning 1 right" in capsys.readouterr().out


def test_a_missed_chart_comes_back_upside_down_until_fixed(monkeypatch, capsys):
    day = "2017-03-03"
    monkeypatch.setattr(g, "month", lambda y, m: {day: UP + [UP[-1]] * 48})
    monkeypatch.setattr(g, "draw", lambda *a, **k: None)
    miss = dict(mode="name", day=day, kind="up", said="box", right=False, miss=0)
    g.add("log.jsonl", miss)
    assert g.due(g.rows(), "name") == []                 # too soon
    for i in range(8):
        g.add("log.jsonl", dict(mode="name", day="2018-01-%02d" % (i + 2), kind="box", said="box", right=True, miss=0))
    rng = random.Random(1)
    monkeypatch.setattr(rng, "random", lambda: 0)
    g.new("x.png", rng=rng)
    assert "MISSED" not in capsys.readouterr().out       # not told before answering
    g.answer("down", "falls", 1, 1, 1)
    assert "fixed" in capsys.readouterr().out
    assert g.due(g.rows() * 1 + [{"mode": ""}] * 8, "name") == []
    g.score()
    assert "named 9 charts" in capsys.readouterr().out   # the one that came back is not counted
    g.progress()
    assert "came back: 1, 1 fixed; still to fix: 0" in capsys.readouterr().out


def c(o, h, l, close):
    return [o, h, l, close, 5]


def test_what_happened_to_the_line():
    (top, _), (low, _) = g.lines_of("box", BOX)
    mid = c((top + low) / 2, (top + low) / 2 + .5, (top + low) / 2 - .5, (top + low) / 2)
    near, wick = c(top - 1, top - .5, top - 2, top - 1), c(top - 1, top + 1, top - 2, top - 1)
    out = c(top - 1, top + 2, top - 1, top + 1.5)
    assert g.after_it("box", BOX, [mid, near])[0] == "holds"
    assert g.after_it("box", BOX, [near, wick, mid])[0] == "wick"
    assert g.after_it("box", BOX, [near, out, out]) == ("broke", top, 1)
    assert g.after_it("box", BOX, [out, mid]) == ("failed", top, 0)


def test_the_trend_line_is_the_last_confirmed_swing():
    (line, side), = g.lines_of("up", UP)
    lows = [p for _, p, s in g.label(UP)[1]["swings"] if s == "L"]
    assert side == -1 and line in lows


def test_today_against_yesterday():
    old = [c(100, 110, 99.5, 109.8), c(109.8, 109.9, 99.6, 105)]
    pre = [c(108, 112, 107.8, 111.9)]
    now = [c(112, 113, 111, 112), c(112, 114.5, 113.5, 114.5)]
    f = g.against(old, pre, now, 7)
    assert (f["gap"], f["old"], f["pre"], round(f["used"])) == ("up", "above", "above", 50)


def test_change_answer_checks_line_and_time(monkeypatch, capsys):
    bars = BOX[-30:] + [c(1, 1, 1, 1)] * g.AFTER
    line = g.lines_of("box", BOX)[0][0]
    d = dict(mode="change", day="2017-03-03", kind="box", what="broke", line=line, at=32, bars=bars)
    monkeypatch.setattr(g, "find_change", lambda *a: dict(d))
    monkeypatch.setattr(g, "draw", lambda *a, **k: None)
    monkeypatch.setattr(random, "uniform", lambda a, b: bars[0][0])
    for at, right in (("12:10", True), ("12:20", False)):
        g.new("x.png", rng=random, more="change")
        g.answer("box,broke", "x", line=line, at=at)
        assert g.rows()[-1]["right"] is right
    g.score()
    g.progress()
    assert "did it hold, 2 charts: 1 all right" in capsys.readouterr().out


def test_no_sideways_chart_that_a_hair_decides():
    f = dict(usual=1, top=8, bottom=0, net=0, width=8, cross=3, swings=[(1, 7.5, "H"), (5, .5, "L")])
    assert not g.close_call(f)
    assert g.close_call(dict(f, cross=7)) and g.close_call(dict(f, net=2.9))
    assert g.close_call(dict(f, swings=[(1, 6.1, "H")]))


def test_a_small_dip_between_two_tops_does_not_hide_a_swing():
    """Both edges touched twice but only one trip up and one down: no box, yet a tall one is still a swing."""
    kind, f = g.label(walk([101, 110, 105.5, 110, 100, 102]))
    assert f["top_touches"] >= 2 and f["bottom_touches"] >= 2 and f["width"] >= 7
    assert kind == "swing"


def test_a_one_cent_reading_error_never_decides_a_hard_chart(monkeypatch):
    """The same chart with the usual candle read 6% off must keep its kind, or it is a border case."""
    f = dict(usual=1, top=8, bottom=0, net=0, width=8, cross=3, swings=[(1, 7.5, "H"), (5, .5, "L")])
    monkeypatch.setattr(g, "label", lambda b, t=g.TURN, stretch=1.0: ("swing", f))
    assert g.sure(BOX) == "swing"
    monkeypatch.setattr(g, "label", lambda b, t=g.TURN, stretch=1.0: ("swing" if stretch <= 1 else None, f))
    assert g.sure(BOX) is None
