"""trader-desk learning loop tests (shadow only). Offline.
Every trade, bar and forecast here is SYNTHETIC, built in this file, not market data."""

import datetime
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

from _load import load, ROOT

sys.path.insert(0, os.path.join(ROOT, "trader-desk"))
load("trader-desk", "desk_core")
import desk_core as core  # noqa: E402
import desk_learn as learn  # noqa: E402
import desk as cli  # noqa: E402

DAY = datetime.date(2026, 12, 4)


def read(path):
    with open(path) as fh:
        return fh.read()


def bars5(day, path, wick=0.05):
    """SYNTHETIC 5-minute session: path[i] is the close of bar i."""
    t0 = core.ts_at(day, "09:30")
    out, last = [], path[0]
    for i, c in enumerate(path):
        out.append({"t": t0 + 300 * i, "o": last, "h": max(last, c) + wick, "l": min(last, c) - wick, "c": c, "v": 1000})
        last = c
    return out


def index_day(card, date, rets):
    return {"kind": "index_day", "card": card, "date": date, "mode": "shadow",
            "trades": [{"ret": r, "entry_time": "10:00"} for r in rets]}


def tm_doc(day, side="buy", entry=100.0, stop=99.0, target=102.0, k=5):
    return {"plan": {"symbol": "TEST", "side": side, "date": day.isoformat(), "entry": entry, "stop": stop,
                     "target": target, "entry_bar": k, "entry_time": "10:00 AM"},
            "mc": {"p_target": 0.4, "p_stop": 0.35, "p_neither": 0.25, "until": "16:00"}}


class Maths(unittest.TestCase):
    def test_z_scores(self):
        self.assertAlmostEqual(learn.z_mean([0.0] * 25, 0.1, 0.5), -1.0)
        self.assertIsNone(learn.z_mean([0.1], 0.1, 0.5))
        self.assertAlmostEqual(learn.z_win(25, 100, 0.5), -5.0)

    def test_brier(self):
        self.assertAlmostEqual(learn.brier({"target": 1, "stop": 0, "neither": 0}, "target"), 0.0)
        self.assertAlmostEqual(learn.brier({"target": 0.5, "stop": 0.5, "neither": 0}, "stop"), 0.5)


class Cards(unittest.TestCase):
    base = {"avg": 0.001, "sd": 0.01, "win_rate": 0.5, "unit": "ret"}

    def rows(self, xs):
        return [{"date": "2026-12-%02d" % (1 + i % 28), "card": "c", "x": x, "unit": "ret", "regime": "index",
                 "hour": "10:00"} for i, x in enumerate(xs)]

    def test_too_early(self):
        r = learn.card_record(self.rows([0.01] * 5), self.base)
        self.assertTrue(r["verdict"].startswith("too early"))
        self.assertIsNone(r["z_avg"])

    def test_drift_flagged(self):
        r = learn.card_record(self.rows([-0.01] * 30), self.base)
        self.assertTrue(r["verdict"].startswith("DRIFT"))
        self.assertLess(r["z_avg"], -2)

    def test_in_line(self):
        xs = [0.011, -0.009] * 15
        r = learn.card_record(self.rows(xs), self.base)
        self.assertEqual(r["verdict"], "in line with its backtest")

    def test_no_baseline_means_break_even(self):
        xs = [-0.5, -0.4, -0.6, -0.5] * 6
        rows = [dict(x, unit="R") for x in self.rows(xs)]
        r = learn.card_record(rows, None)
        self.assertIsNone(r["baseline"])
        self.assertIn("break-even", r["verdict"])

    def test_bad_conditions(self):
        rows = [{"date": "2026-11-%02d" % (1 + i % 28), "card": "s1", "x": -0.5, "unit": "R", "regime": "down",
                 "hour": "10:00"} for i in range(20)]
        rows += [{"date": "2026-11-02", "card": "s1", "x": 1.0, "unit": "R", "regime": "up", "hour": "11:00"}]
        bad = learn.bad_conditions(rows)
        conds = {(b["card"], b["condition"]) for b in bad}
        self.assertIn(("s1", "mood = down"), conds)
        self.assertIn(("s1", "hour = 10:00"), conds)
        self.assertNotIn(("s1", "mood = up"), conds)


class Forecasts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.tm = os.path.join(self.tmp, "tm.json")
        self.fc = os.path.join(self.tmp, "fc.jsonl")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_on_time_and_late(self):
        core.write_json(self.tm, tm_doc(DAY))
        r = learn.log_forecast(self.tm, self.fc, datetime.datetime(2026, 12, 4, 9, 45))
        self.assertTrue(r["on_time"])
        self.assertIsNone(learn.log_forecast(self.tm, self.fc, datetime.datetime(2026, 12, 4, 9, 50)))
        core.write_json(self.tm, tm_doc(DAY, entry=101.0))
        r2 = learn.log_forecast(self.tm, self.fc, datetime.datetime(2026, 12, 4, 10, 5))
        self.assertFalse(r2["on_time"])

    def test_outcomes(self):
        # entry at the close of bar 5 (10:00); then up to the target
        up = bars5(DAY, [100.0] * 6 + [100.5, 101.0, 101.6, 102.3, 102.5] + [102.5] * 67)
        down = bars5(DAY, [100.0] * 6 + [99.6, 99.2, 98.8] + [98.8] * 69)
        flat = bars5(DAY, [100.0] * 78, wick=0.02)
        fc = dict(tm_doc(DAY)["plan"], until="16:00")
        self.assertEqual(learn.outcome_of(fc, up), "target")
        self.assertEqual(learn.outcome_of(fc, down), "stop")
        self.assertEqual(learn.outcome_of(fc, flat), "neither")
        short = dict(fc, side="sell", stop=101.0, target=98.0)
        self.assertEqual(learn.outcome_of(short, down), "neither")
        self.assertEqual(learn.outcome_of(short, up), "stop")
        self.assertIsNone(learn.outcome_of(fc, []))

    def test_late_forecast_not_counted(self):
        core.write_json(self.tm, tm_doc(DAY))
        learn.log_forecast(self.tm, self.fc, datetime.datetime(2026, 12, 4, 11, 0))
        up = bars5(DAY, [100.0] * 6 + [100.5, 101.0, 101.6, 102.3, 102.5] + [102.5] * 67)
        s = learn.score_forecasts(DAY, {"TEST": up}, self.fc)
        self.assertEqual(len(s), 1)
        self.assertFalse(s[0]["on_time"])
        rec = learn.forecast_record(self.fc)
        self.assertEqual(rec["scored"], 0)
        self.assertEqual(rec["late_not_counted"], 1)

    def test_scored_once_with_calibration(self):
        core.write_json(self.tm, tm_doc(DAY))
        learn.log_forecast(self.tm, self.fc, datetime.datetime(2026, 12, 4, 9, 40))
        up = bars5(DAY, [100.0] * 6 + [100.5, 101.0, 101.6, 102.3, 102.5] + [102.5] * 67)
        learn.score_forecasts(DAY, {"TEST": up}, self.fc)
        self.assertEqual(learn.score_forecasts(DAY, {"TEST": up}, self.fc), [])
        rec = learn.forecast_record(self.fc)
        self.assertEqual(rec["scored"], 1)
        self.assertAlmostEqual(rec["brier"], 0.6 ** 2 + 0.35 ** 2 + 0.25 ** 2, places=4)
        self.assertEqual(rec["calibration"][0]["said"], "40-60%")
        self.assertEqual(rec["calibration"][0]["happened"], 1.0)


class Cli(unittest.TestCase):
    def setUp(self):
        self.old = os.getcwd()
        self.tmp = tempfile.mkdtemp()
        os.chdir(self.tmp)
        os.makedirs(os.path.join("trader", "desk", "index"))
        with open(os.path.join("trader", "desk", "index", "journal.jsonl"), "w") as fh:
            for i in range(25):
                fh.write(json.dumps(index_day("i46-narrow-range-orb-qqq", "2026-11-%02d" % (1 + i), [-0.02])) + "\n")
        self.card_files = sorted(os.listdir(os.path.join(ROOT, "trader-desk", "index_cards")))
        self.card_text = [read(os.path.join(ROOT, "trader-desk", "index_cards", f)) for f in self.card_files]

    def tearDown(self):
        os.chdir(self.old)
        shutil.rmtree(self.tmp)

    def test_eod_flags_drift_and_changes_no_card(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(["learn", "eod", "--date", "2026-11-28", "--offline", self.tmp])
        self.assertEqual(rc, 0)
        text = buf.getvalue()
        self.assertIn("DRIFT", text)
        self.assertIn("i46-narrow-range-orb-qqq", text)
        self.assertTrue(os.path.exists(os.path.join("trader", "desk", "reports", "learn-2026-11-28.md")))
        rec = core.read_json(os.path.join("trader", "desk", "learn", "record.json"))
        self.assertEqual(rec["cards"]["i46-narrow-range-orb-qqq"]["trades"], 25)
        self.assertEqual(rec["cards"]["i2-noise-band-qqq"]["trades"], 0)
        after = [read(os.path.join(ROOT, "trader-desk", "index_cards", f)) for f in self.card_files]
        self.assertEqual(after, self.card_text)

    def test_forecast_then_status(self):
        core.write_json(os.path.join("trader", "timemachine.json"), tm_doc(DAY))
        buf = io.StringIO()
        with redirect_stdout(buf):
            cli.main(["learn", "forecast", "--now", "2026-12-04 09:40"])
            cli.main(["learn", "forecast", "--now", "2026-12-04 09:41"])
            cli.main(["learn", "status"])
        text = buf.getvalue()
        self.assertIn("logged TEST 2026-12-04", text)
        self.assertIn("already logged", text)
        self.assertIn("no record yet", text)


class Baselines(unittest.TestCase):
    def test_baselines_cover_the_index_cards(self):
        base = learn.load_baselines()
        for cid in ("i2-noise-band-qqq", "i2c-noise-band-qqq-control", "i46-narrow-range-orb-qqq"):
            self.assertIn(cid, base)
            self.assertGreater(base[cid]["trades"], 500)
            self.assertGreater(base[cid]["sd"], 0)


if __name__ == "__main__":
    unittest.main()
