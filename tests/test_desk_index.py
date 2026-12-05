"""trader-desk index book tests (Cards 2 and 46 on QQQ, shadow only). Offline.
Every bar here is SYNTHETIC, built in this file, not market data."""

import datetime
import io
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
import desk_data as data  # noqa: E402
import desk_index as dix  # noqa: E402
import desk_strategies as strat  # noqa: E402
import desk as cli  # noqa: E402

DAY = datetime.date(2026, 10, 20)
CARDS = {c["id"]: c for c in dix.load_cards()}


def minutes(day, path, vol=1000, wick=0.02):
    """SYNTHETIC 1-minute session: path[i] is the close of minute i; each bar opens at the last close."""
    t0 = core.ts_at(day, "09:30")
    out, last = [], path[0]
    for i, c in enumerate(path):
        o = last
        out.append({"t": t0 + 60 * i, "o": o, "h": max(o, c) + wick, "l": min(o, c) - wick, "c": c, "v": vol})
        last = c
    return out


def flat_history(n=14, move=0.001):
    return [{m: move for m in range(1, 391)} for _ in range(n)]


def trend(start, end, n=390):
    return [round(start + (end - start) * i / (n - 1), 4) for i in range(n)]


class TestIndexCards(unittest.TestCase):
    def test_three_shadow_cards_qqq_only(self):
        self.assertEqual(sorted(CARDS), ["i2-noise-band-qqq", "i2c-noise-band-qqq-control",
                                         "i46-narrow-range-orb-qqq", "i46c-narrow-range-orb-qqq-reentry",
                                         "m-qqq-mix-a", "v-qqq-mauricio-v1", "v-qqq-o1"])
        for c in CARDS.values():
            self.assertEqual(c["status"], "draft")          # nothing approved: shadow only
            self.assertEqual(c["symbol"], "QQQ")
            self.assertEqual(c["book"], "index")
        self.assertEqual(CARDS["i2c-noise-band-qqq-control"]["role"], "control")
        # the stock desk is untouched by the index book
        self.assertEqual(len(strat.load_cards()), 29)

    def test_validation(self):
        bad = dict(CARDS["i2-noise-band-qqq"], status="approved")
        self.assertTrue(any("approved_by" in p for p in dix.validate(bad)))
        self.assertTrue(dix.validate(dict(CARDS["i2-noise-band-qqq"], family="x")))
        self.assertTrue(dix.validate(dict(CARDS["i2-noise-band-qqq"], book="stock")))

    def test_early_closes(self):
        for d in (datetime.date(2025, 11, 28), datetime.date(2024, 12, 24), datetime.date(2026, 11, 27),
                  datetime.date(2019, 7, 3)):
            self.assertTrue(dix.is_early_close(d), d)
        for d in (DAY, datetime.date(2021, 12, 24), datetime.date(2026, 7, 2)):
            self.assertFalse(dix.is_early_close(d), d)


class TestVariants(unittest.TestCase):
    V1 = "v-qqq-mauricio-v1"
    O1 = "v-qqq-o1"

    def test_variants_live_in_their_own_folder(self):
        originals = {c["id"] for c in dix.load_cards(dix.CARD_DIR)}
        variants = dix.load_cards(dix.VARIANT_DIR)
        self.assertNotIn(self.V1, originals)
        self.assertEqual([c["id"] for c in variants], [self.V1, self.O1])
        self.assertNotIn(self.O1, originals)
        for v in variants:
            self.assertEqual((v["role"], v["variant_of"], v["status"]), ("variant", "i2-noise-band-qqq", "draft"))
            self.assertIn("YES", v["approved_for"])                          # paper only with Jose's YES
        self.assertNotIn("exit", CARDS["i2-noise-band-qqq"]["params"])     # Card 2 keeps its own exits

    def test_mauricio_v1_takes_the_2_percent_target_then_re_enters(self):
        bars = minutes(DAY, trend(100, 103))
        trades, open_pos, _ = dix.noise_band_day(CARDS[self.V1], bars, flat_history(), 100.0)
        t = trades[0]
        self.assertEqual((t["side"], t["entry"]), (1, bars[30]["o"]))       # same entry as Card 2
        self.assertEqual(t["why_exit"], "target")
        self.assertAlmostEqual(t["exit"], t["entry"] * 1.02, 9)
        self.assertEqual(t["stop"], round(t["entry"] * 0.99, 4))
        self.assertEqual(len(trades), 2)                                     # a later check enters again
        self.assertGreater(trades[1]["entry_t"], t["exit_t"])
        self.assertEqual(trades[1]["why_exit"], "close")
        self.assertIsNone(open_pos)

    def test_mauricio_v1_ignores_the_half_hour_exit_and_waits_for_its_stop(self):
        path = trend(100, 101, 31) + trend(101, 98, 360)[1:]
        bars = minutes(DAY, path, wick=0.0)
        card2 = dix.noise_band_day(CARDS["i2-noise-band-qqq"], bars, flat_history(), 100.0)[0]
        v1 = dix.noise_band_day(CARDS[self.V1], bars, flat_history(), 100.0)[0]
        self.assertEqual(card2[0]["entry"], v1[0]["entry"])
        self.assertEqual(card2[0]["why_exit"], "signal")                     # Card 2 leaves at a check
        self.assertEqual(v1[0]["why_exit"], "stop")                          # v1 holds to its 1% stop
        self.assertAlmostEqual(v1[0]["exit"], v1[0]["entry"] * 0.99, 9)
        self.assertGreater(v1[0]["exit_t"], card2[0]["exit_t"])

    def test_mauricio_v1_open_position_carries_its_levels(self):
        bars = minutes(DAY, trend(100, 101))[:200]
        trades, open_pos, _ = dix.noise_band_day(CARDS[self.V1], bars, flat_history(), 100.0, final=False)
        self.assertEqual(trades, [])
        self.assertEqual(open_pos["side"], 1)
        self.assertEqual(open_pos["target"], round(open_pos["entry"] * 1.02, 4))


    def test_o1_stop_sits_past_the_band_line_capped_at_0_3_percent(self):
        sig = 0.001
        bars = minutes(DAY, trend(100, 103))
        trades, open_pos, checks = dix.noise_band_day(CARDS[self.O1], bars, flat_history(move=sig), 100.0)
        t = trades[0]
        self.assertEqual((t["side"], t["entry"]), (1, bars[30]["o"]))       # 10:00 check, next minute's open
        line = 100.0 * (1 + sig)
        self.assertEqual(t["stop"], round(line * (1 - 0.24 * sig), 4))     # 0.24 sigma below the band line
        self.assertEqual(t["target"], round(t["entry"] * (1 + 1.5 * sig), 4))
        self.assertEqual(t["why_exit"], "target")
        self.assertGreater(len(trades), 1)                                   # later checks enter again
        far = minutes(DAY, trend(100, 101, 31) + [101.0] * 359, wick=0.0)
        t = dix.noise_band_day(CARDS[self.O1], far, flat_history(move=0.002), 100.0)[0][0]
        self.assertAlmostEqual(t["stop"], round(t["entry"] * 0.997, 4), 4)  # capped at 0.3% of the entry

    def test_o1_has_no_vwap_rule(self):
        path = [100.0] + [104.0] * 20 + [100.5] * 369      # above the band at 10:00 but far below VWAP
        bars = minutes(DAY, path, wick=0.0)
        card2 = dix.noise_band_day(CARDS["i2-noise-band-qqq"], bars, flat_history(), 100.0)[0]
        o1 = dix.noise_band_day(CARDS[self.O1], bars, flat_history(), 100.0)[0]
        self.assertEqual(card2[:1], [t for t in card2[:1] if t["entry_t"] != bars[30]["t"]])  # Card 2: no 10:00 entry
        self.assertEqual((o1[0]["side"], o1[0]["entry_t"]), (1, bars[30]["t"]))             # O1 enters at 10:00

    def test_o1_no_new_entry_after_four_losers(self):
        path = []
        for k in range(13):                              # each half hour: climb above the band, then drop
            start = 100.0 if k == 0 else 99.9
            path += [round(start + (100.5 - start) * j / 29, 4) for j in range(30)]
        bars = minutes(DAY, path, wick=0.0)
        trades = dix.noise_band_day(CARDS[self.O1], bars, flat_history(), 100.0)[0]
        self.assertEqual(len(trades), 4)
        self.assertTrue(all(t["why_exit"] == "stop" and t["exit"] < t["entry"] for t in trades))
        self.assertEqual(trades[0]["stop"], round(trades[0]["entry"] * 0.997, 4))  # cap binds here

    def test_o1_live_position_carries_its_levels_and_card2_is_unchanged(self):
        bars = minutes(DAY, trend(100, 100.3))[:200]
        trades, open_pos, _ = dix.noise_band_day(CARDS[self.O1], bars, flat_history(move=0.001), 100.0, final=False)
        if open_pos:
            self.assertIn("stop", open_pos)
            self.assertIn("target", open_pos)
        self.assertNotIn("exit", CARDS["i2-noise-band-qqq"]["params"])


class TestNoiseBand(unittest.TestCase):
    def test_long_at_ten_next_minute_open_flat_at_close(self):
        bars = minutes(DAY, trend(100, 103))
        trades, open_pos, checks = dix.noise_band_day(CARDS["i2-noise-band-qqq"], bars, flat_history(), 100.0)
        self.assertEqual(len(trades), 1)
        t = trades[0]
        self.assertEqual(t["side"], 1)
        self.assertEqual(core.hm(t["entry_t"]), "10:00")        # decided at the 10:00 close, filled next open
        self.assertEqual(t["entry"], bars[30]["o"])
        self.assertEqual(t["exit"], bars[-1]["c"])
        self.assertEqual(t["why_exit"], "close")
        self.assertIsNone(open_pos)
        self.assertEqual(len(checks), 13)       # 10:00 ... 16:00 (the 16:00 check cannot trade: flat at the close)

    def test_short_side_and_long_only(self):
        bars = minutes(DAY, trend(100, 97))
        trades, _, _ = dix.noise_band_day(CARDS["i2-noise-band-qqq"], bars, flat_history(), 100.0)
        self.assertEqual([t["side"] for t in trades], [-1])
        lo = dict(CARDS["i2-noise-band-qqq"], long_only=True)
        self.assertEqual(dix.noise_band_day(lo, bars, flat_history(), 100.0)[0], [])

    def test_control_checks_fifteen_minutes_later(self):
        bars = minutes(DAY, trend(100, 103))
        trades, _, checks = dix.noise_band_day(CARDS["i2c-noise-band-qqq-control"], bars, flat_history(), 100.0)
        self.assertEqual(core.hm(trades[0]["entry_t"]), "10:15")
        self.assertEqual(core.hm(checks[0]["t"]), "10:15")

    def test_needs_fourteen_days_and_a_band_break(self):
        bars = minutes(DAY, trend(100, 103))
        self.assertEqual(dix.noise_band_day(CARDS["i2-noise-band-qqq"], bars, flat_history(13), 100.0)[0], [])
        quiet = minutes(DAY, [100.0] * 390, wick=0.0)
        self.assertEqual(dix.noise_band_day(CARDS["i2-noise-band-qqq"], quiet, flat_history(), 100.0)[0], [])

    def test_dividend_lowers_the_anchor(self):
        # open 100.5, prev close 101 but a $1 dividend: the anchor is max(100.5, 100) = 100.5
        bars = minutes(DAY, [100.5] + trend(100.5, 101.0, 389))
        _, _, checks = dix.noise_band_day(CARDS["i2-noise-band-qqq"], bars, flat_history(), 101.0, dividend=1.0)
        self.assertAlmostEqual(checks[0]["upper"], round(100.5 * 1.001, 4))

    def test_live_keeps_the_position_open(self):
        bars = minutes(DAY, trend(100, 103))[:200]
        trades, open_pos, _ = dix.noise_band_day(CARDS["i2-noise-band-qqq"], bars, flat_history(), 100.0, final=False)
        self.assertEqual(trades, [])
        self.assertEqual(open_pos["side"], 1)

    def test_vwap_must_agree(self):
        # far above the band but below VWAP (a spike at the open on huge volume, then a fade)
        path = [100.0] * 5 + [110.0] * 5 + trend(110, 101, 380)
        bars = minutes(DAY, path)
        for i in range(5, 10):
            bars[i].update(o=110.0, h=110.0, l=110.0, c=110.0, v=10 ** 7)
        trades, _, checks = dix.noise_band_day(CARDS["i2-noise-band-qqq"], bars, flat_history(), 100.0)
        self.assertEqual(checks[0]["position"], 0)
        self.assertTrue(checks[0]["close"] > checks[0]["upper"] and checks[0]["close"] < checks[0]["vwap"])


def daily_rows(n=12, r=1.0):
    return [{"o": 100.0, "h": 100.0 + r, "l": 100.0 - r, "c": 100.0} for _ in range(n)]


class TestNarrowRange(unittest.TestCase):
    def test_armed(self):
        ok, why = dix.armed(daily_rows())
        self.assertTrue(ok)
        self.assertIn("NR4", why)
        wide = daily_rows()
        wide[-1] = {"o": 100, "h": 103, "l": 97, "c": 100}
        self.assertFalse(dix.armed(wide)[0])
        inside = [{"o": 100, "h": 100 + 3 - 0.1 * i, "l": 100 - 3 + 0.1 * i, "c": 100} for i in range(10)]
        inside += [{"o": 100, "h": 105, "l": 95, "c": 100}, {"o": 100, "h": 104, "l": 96, "c": 100}]
        ok, why = dix.armed(inside)
        self.assertEqual(why, ["inside day"])

    def test_breakout_trails_one_r_behind_the_best_price(self):
        # stretch 1.0: bands 101 / 99, 1R = 2. Up to 104 (1R made), then back down through 102.
        path = [100.0] * 10 + trend(100.0, 101.2, 2)[1:] + trend(101.2, 104.0, 10)[1:] + trend(104.0, 101.0, 30)[1:]
        path += [101.0] * (390 - len(path))
        bars = minutes(DAY, path, wick=0.0)
        trades, _, info = dix.narrow_range_day(CARDS["i46-narrow-range-orb-qqq"], bars, daily_rows(), DAY)
        self.assertTrue(info["armed"])
        self.assertEqual((info["upper"], info["lower"]), (101.0, 99.0))
        t = trades[0]
        self.assertEqual((t["side"], t["entry"], t["stop"]), (1, 101.0, 99.0))
        self.assertEqual((t["exit"], t["why_exit"]), (102.0, "stop"))

    def test_stop_at_the_other_band_and_window(self):
        path = [100.0] * 10 + [101.5] + trend(101.5, 98.0, 20)[1:]
        path += [98.0] * (390 - len(path))
        bars = minutes(DAY, path, wick=0.0)
        t = dix.narrow_range_day(CARDS["i46-narrow-range-orb-qqq"], bars, daily_rows(), DAY)[0][0]
        self.assertEqual((t["exit"], t["why_exit"]), (99.0, "stop"))
        late = [100.0] * 70 + [101.5] * 320                       # first touch at 10:40: too late
        self.assertEqual(dix.narrow_range_day(CARDS["i46-narrow-range-orb-qqq"],
                                              minutes(DAY, late, wick=0.0), daily_rows(), DAY)[0], [])

    def test_card_46c_re_enters_after_a_stop_before_10_30(self):
        # long at 101, stopped at 99 (the lower band), then the next minute is short at 99; down to 95.
        path = [100.0] * 10 + [101.5] + trend(101.5, 98.5, 5)[1:] + trend(98.5, 95.0, 30)[1:]
        path += [95.0] * (390 - len(path))
        bars = minutes(DAY, path, wick=0.0)
        one = dix.narrow_range_day(CARDS["i46-narrow-range-orb-qqq"], bars, daily_rows(), DAY)[0]
        two = dix.narrow_range_day(CARDS["i46c-narrow-range-orb-qqq-reentry"], bars, daily_rows(), DAY)[0]
        self.assertEqual(len(one), 1)                             # the original card stops after one trade
        self.assertEqual(one[0]["why_exit"], "stop")
        self.assertEqual(two[0], one[0])                          # same first trade
        self.assertEqual(len(two), 2)
        self.assertEqual((two[1]["side"], two[1]["stop"]), (-1, 101.0))
        self.assertGreater(two[1]["entry_t"], two[0]["exit_t"])
        late = [100.0] * 10 + [101.5] + trend(101.5, 100.0, 5)[1:] + [100.0] * 50 + [98.5] * 324
        lb = minutes(DAY, late, wick=0.0)                         # a second touch after 10:30 is ignored
        self.assertEqual(len(dix.narrow_range_day(CARDS["i46c-narrow-range-orb-qqq-reentry"], lb, daily_rows(), DAY)[0]), 1)

    def test_both_bands_in_one_minute_is_skipped(self):
        bars = minutes(DAY, [100.0] * 390, wick=0.0)
        bars[3]["h"], bars[3]["l"] = 101.5, 98.5
        trades, _, info = dix.narrow_range_day(CARDS["i46-narrow-range-orb-qqq"], bars, daily_rows(), DAY)
        self.assertEqual(trades, [])
        self.assertIn("both", info["skipped"])


class TestMix(unittest.TestCase):
    MIX = "m-qqq-mix-a"

    def ctx(self, day, path, rows, spy=None, big5=None):
        return {"day": day, "bars": minutes(day, path), "history": [], "prev_close": None, "div": 0.0,
                "daily_prev": [], "daily_rows": rows, "rsi": [None] * len(rows), "early": False,
                "spy": spy, "big5": big5 or {}, "oc_hist": []}

    def test_frozen_members_and_weights(self):
        c = CARDS[self.MIX]
        self.assertEqual((c["family"], c["role"], c["status"]), ("mix", "shadow_mix", "draft"))
        self.assertEqual([m["id"] for m in c["params"]["members"]], list(dix.mixm.MEMBERS))
        self.assertAlmostEqual(sum(m["weight"] for m in c["params"]["members"]), 1.0, places=9)
        self.assertTrue(dix.validate(dict(c, params={"members": [{"id": "card42", "weight": 0.5}]})))
        self.assertTrue(dix.validate(dict(c, params={"members": [{"id": "made_up", "weight": 1.0}]})))

    def test_third_friday_short_and_long_after_a_two_percent_drop(self):
        fri = datetime.date(2026, 10, 16)                       # the third Friday of October 2026
        rows = [{"date": "x", "o": 100, "h": 101, "l": 99, "c": c, "div": 0.0} for c in (100, 100, 100, 100, 97.9)]
        rows.append({"date": fri.isoformat(), "o": 98, "h": 99, "l": 97, "c": 98, "div": 0.0})
        ctx = self.ctx(fri, trend(98, 99), rows)
        self.assertEqual(dix.mixm.m_card42(ctx, dix)[0]["size"], -1.0)
        self.assertEqual(dix.mixm.m_m2l(ctx, dix)[0]["size"], 1.0)                  # -2.1% yesterday
        self.assertEqual(dix.mixm.m_card42(self.ctx(DAY, trend(98, 99), rows), dix), [])   # a Tuesday
        rows[-2]["c"] = 98.5                                                          # only -1.5%
        self.assertEqual(dix.mixm.m_m2l(ctx, dix), [])

    def test_bull_bear_mirror_fades_yesterday_at_the_official_prices(self):
        rows = [{"date": "y", "o": 100, "h": 102, "l": 99.5, "c": 101.8},       # a bull day
                {"date": DAY.isoformat(), "o": 101, "h": 102, "l": 100, "c": 100.5}]
        t = dix.mixm.m_bd_mirror(self.ctx(DAY, trend(101, 100.5), rows), dix)[0]
        self.assertEqual((t["size"], t["entry"], t["exit"]), (-1.0, 101, 100.5))
        rows[-1]["date"] = None                                                       # today's bar not in
        self.assertEqual(dix.mixm.m_bd_mirror(self.ctx(DAY, trend(101, 100.5), rows), dix), [])

    def test_costs_like_the_research_engine_and_scored_after_the_close(self):
        costs = dix.DEFAULT_BOOK["costs"]
        r = dix.mixm.member_return(100.0, 101.0, -0.2, costs, 100000.0)          # short 200 shares, lost $1 each
        self.assertAlmostEqual(r, (-200.0 - 2 * 0.70 - 2 * 0.01 * 200) / 100000.0)
        res = dix.mixm.mix_day(CARDS[self.MIX], self.ctx(DAY, trend(100, 101), []), dix, dix.DEFAULT_BOOK, 1e5,
                               final=False)
        self.assertEqual((res["trades"], res["ret"], res["mode"]), ([], 0.0, "shadow"))


class TestMixLive(unittest.TestCase):
    MIX = "m-qqq-mix-a"

    def test_only_closed_minutes_count(self):
        bars = minutes(DAY, [100.0, 100.1, 100.2])
        self.assertEqual(len(dix.mixm.closed(bars, bars[2]["t"])), 2)        # the minute starting now is open
        self.assertEqual(len(dix.mixm.closed(bars, bars[2]["t"] + 60)), 3)

    def test_open_to_close_tickets_from_yesterday(self):
        fri = datetime.date(2026, 10, 16)
        rows = [{"date": "2026-10-14", "o": 100, "h": 101, "l": 99, "c": 100.0, "div": 0.0},
                {"date": "2026-10-15", "o": 100, "h": 100.2, "l": 97.5, "c": 97.6, "div": 0.0},   # bear day, -2.4%
                {"date": None}]
        ctx = {"day": fri, "daily_rows": rows}
        got = {e["member"]: e for e in dix.mixm.open_tickets(CARDS[self.MIX], ctx, dix)}
        self.assertEqual(got["bd_mirror"]["side"], 1)        # the mirror buys after a bear day
        self.assertEqual(got["card42"]["side"], -1)          # third Friday short
        self.assertEqual(got["m2l"]["side"], 1)              # long after a -2% day
        w = {m["id"]: m["weight"] for m in CARDS[self.MIX]["params"]["members"]}
        self.assertEqual(got["card42"]["shares"], int(w["card42"] * 100000 / 97.6))


class TestBook(unittest.TestCase):
    def test_trade_return_with_costs(self):
        tr = {"side": 1, "entry": 100.0, "exit": 101.0}
        r = dix.trade_return(tr, "1x", dix.DEFAULT_BOOK["costs"], 100000.0)
        shares = 100000.0 / 100.01
        self.assertAlmostEqual(r, (0.98 * shares - 2 * 0.0035 * shares) / 100000.0, 9)
        short = dix.trade_return({"side": -1, "entry": 100.0, "exit": 99.0}, "1x", dix.DEFAULT_BOOK["costs"], 1e5)
        self.assertGreater(short, 0)
        risk = dix.trade_return({"side": 1, "entry": 100.0, "exit": 98.0, "stop": 98.0}, "risk_1pct_4x",
                                {"slippage_cents": 0, "commission_per_share": 0, "min_commission": 0}, 1e5)
        self.assertAlmostEqual(risk, -0.01, 9)                   # risk 1% at the stop

    def test_flag_at_five_stop_at_ten_and_graduation(self):
        book = dix.book_cfg({})
        st = {}

        def res(d, r, n=1):
            return {"card": "x", "date": d, "trades": [{}] * n, "ret": r}
        self.assertIsNone(dix.apply(st, res("2026-12-01", 0.01), book))
        self.assertIsNone(dix.apply(st, res("2026-12-01", 0.5), book))   # the same day twice: ignored
        self.assertEqual(st["x"]["days"], 1)
        self.assertIn("FLAGGED", dix.apply(st, res("2026-12-02", -0.06), book))
        self.assertIn("too early", dix.graduation(st["x"], book))
        self.assertIn("STOPPED", dix.apply(st, res("2026-12-03", -0.05), book))
        self.assertEqual(st["x"]["status"], "stopped")
        self.assertIn("failed", dix.graduation(st["x"], book))
        ok = {"status": "running", "days": 60, "trades": 120, "equity": 101000.0}
        self.assertIn("Jose decides", dix.graduation(ok, book))
        self.assertIn("not positive", dix.graduation(dict(ok, equity=99000.0), book))

    def test_stock_card_graduation_bar(self):
        import desk_journal as journal
        self.assertIn("too early", journal.graduation({"trading_days": 59, "trades": 300, "total_r": 9}))
        self.assertIn("not positive", journal.graduation({"trading_days": 60, "trades": 100, "total_r": 0}))
        self.assertIn("Jose decides", journal.graduation({"trading_days": 60, "trades": 100, "total_r": 0.5}))

    def test_dividends_from_adjusted_closes(self):
        rows = {"2026-09-21": {"o": 1, "h": 1, "l": 1, "c": 100.0, "adj_c": 99.0},
                "2026-09-22": {"o": 1, "h": 1, "l": 1, "c": 100.0, "adj_c": 100.0}}
        out = data.with_dividends(rows)
        self.assertEqual(out["2026-09-21"]["div"], 0.0)
        self.assertEqual(out["2026-09-22"]["div"], 1.0)
        self.assertNotIn("adj_c", out["2026-09-22"])


class TestCli(unittest.TestCase):
    def setUp(self):
        self.old = os.getcwd()
        self.tmp = tempfile.mkdtemp()
        os.chdir(self.tmp)
        days, d = [], DAY - datetime.timedelta(days=30)
        while d <= DAY:
            if d.weekday() < 5:
                days.append(d)
            d += datetime.timedelta(days=1)
        minute, daily = [], {}
        for i, d in enumerate(days):
            path = trend(100, 103) if d == DAY else [100.0 + 0.01 * (k % 3) for k in range(390)]
            minute += minutes(d, path)
            daily[d.isoformat()] = {"o": 100.0, "h": 100.5, "l": 99.5, "c": 100.0, "div": 0.0}
        os.makedirs("fx")
        core.write_json(os.path.join("fx", "QQQ-index.json"), {"minute": minute, "daily": daily})

    def tearDown(self):
        os.chdir(self.old)
        shutil.rmtree(self.tmp)

    def run_cli(self, *args):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(["index"] + list(args))
        return rc, buf.getvalue()

    def test_eod_scores_logs_once_and_reports(self):
        rc, text = self.run_cli("eod", "--date", DAY.isoformat(), "--offline", "fx")
        self.assertEqual(rc, 0)
        self.assertIn("SHADOW", text)
        self.assertIn("LONG 10:00", text)
        rows = core.read_jsonl(dix.JOURNAL)
        self.assertEqual(len(rows), 6)                          # 4 cards + 2 variants; the mix starts 7 Dec 2026
        self.assertTrue(all(r["mode"] == "shadow" for r in rows))
        rc, text = self.run_cli("eod", "--date", DAY.isoformat(), "--offline", "fx")
        self.assertIn("already scored", text)
        self.assertEqual(len(core.read_jsonl(dix.JOURNAL)), 6)   # append-only, never twice
        rc, text = self.run_cli("status")
        self.assertIn("too early", text)
        self.assertTrue(os.path.exists(os.path.join("trader", "desk", "reports", "index-2026-10-20.md")))

    def test_mix_scored_from_its_start_date_and_names_missing_data(self):
        self.assertEqual(CARDS["m-qqq-mix-a"]["forward_from"], "2026-12-07")
        os.makedirs("mix")
        core.write_json(os.path.join("mix", "m.json"), dict(CARDS["m-qqq-mix-a"], forward_from="2026-10-01"))
        rc, text = self.run_cli("eod", "--date", DAY.isoformat(), "--offline", "fx", "--index-cards", "mix")
        rows = core.read_jsonl(dix.JOURNAL)
        self.assertEqual([r["card"] for r in rows], ["m-qqq-mix-a"])
        self.assertTrue(any("SPY" in x for x in rows[0]["info"]["skipped"]))   # missing data is said, not guessed

    def test_mix_now_offline(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(["mix", "now", "--date", DAY.isoformat(), "--now", "%s 11:00" % DAY, "--offline", "fx"])
        self.assertEqual(rc, 0)
        self.assertIn("Paper tickets need Jose's YES", buf.getvalue())
        self.assertFalse(os.path.exists(os.path.join("trader", "desk", "mix_alerts.json")))   # now marks nothing

    def test_clear_rules(self):
        core.write_json(dix.STATE, {"i2-noise-band-qqq": {"status": "stopped", "equity": 89000.0, "days": 9,
                                                          "trades": 9, "dates": [], "peak": 1e5, "max_dd_pct": 11}})
        rc, text = self.run_cli("clear", "i2-noise-band-qqq")
        self.assertIn("never just cleared", text)
        rc, text = self.run_cli("clear", "i2-noise-band-qqq", "--restart")
        self.assertIn("restarted", text)
        self.assertEqual(core.read_json(dix.STATE), {})
        self.assertEqual(core.read_jsonl(dix.JOURNAL)[0]["kind"], "index_restart")

    def test_backtest_offline(self):
        rc, text = self.run_cli("backtest", "--start", "2026-09-21", "--end", DAY.isoformat(), "--offline", "fx")
        self.assertEqual(rc, 0)
        self.assertIn("i2-noise-band-qqq", text)
        self.assertIn("luck", text)


if __name__ == "__main__":
    unittest.main()
