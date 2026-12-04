"""trader-desk tests. Offline. Real data: TSLA's 60 days of 5-minute bars to
Oct 19 2026 (the Time Machine's fixture). Everything else is SYNTHETIC bars
built here, not market data."""

import datetime
import gzip
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
import io

from _load import load, FIX, ROOT

sys.path.insert(0, os.path.join(ROOT, "trader-desk"))
core = load("trader-desk", "desk_core")
import desk_core  # noqa: E402,F401  (the modules import each other by name)
import desk_data as data  # noqa: E402
import desk_strategies as strat  # noqa: E402
import desk_score as score  # noqa: E402
import desk_journal as journal  # noqa: E402
import desk_risk as drisk  # noqa: E402
import desk_backtest as bt  # noqa: E402
import desk as cli  # noqa: E402

TSLA60 = os.path.join(FIX, "trader-timemachine", "TSLA-60d5m.json.gz")
D19 = datetime.date(2026, 10, 19)


def tsla():
    bars = data.parse_yahoo(json.load(gzip.open(TSLA60)))
    return {d: desk_core.regular(bars, d) for d in desk_core.days_in(bars)}


def synth(day, closes, start="09:30", vol=1000, spread=0.05):
    """SYNTHETIC 5-minute bars: each bar opens at the last close."""
    t0 = desk_core.ts_at(day, start)
    out, prev = [], closes[0]
    for k, c in enumerate(closes):
        o = prev
        out.append({"t": t0 + 300 * k, "o": o, "h": max(o, c) + spread, "l": min(o, c) - spread, "c": c, "v": vol})
        prev = c
    return out


def card(cid, fam, status="draft", **params):
    return {"id": cid, "name": cid, "family": fam, "status": status, "params": params}


class Tmp(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.old = os.getcwd()
        os.chdir(self.dir)

    def tearDown(self):
        os.chdir(self.old)
        shutil.rmtree(self.dir)


# ---------------------------------------------------------------- engine on real data

class RealTSLA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.by = tsla()

    def ctx(self, day, now_hhmm="16:00"):
        prior = {d: b for d, b in self.by.items() if d < day}
        return strat.Ctx("TSLA", day, self.by[day], desk_core.ts_at(day, now_hhmm), prior, self.by[day])

    def test_orb_matches_the_original_entry_and_exit_skills(self):
        # the reel: range 354.47-362.18, 10:15 close 364.18, stop at the midpoint 358.32
        p = strat.fam_orb(self.ctx(D19), {"or_minutes": 15, "stop": "or_mid", "target": "1R"})
        self.assertEqual(p["time"], "10:15")
        self.assertEqual(p["entry"], 364.18)
        self.assertEqual(p["stop"], 358.32)
        self.assertEqual(p["target"], 370.04)

    def test_orb_fires_as_often_as_the_time_machine_says(self):
        # the Time Machine: 33 of the 59 sessions before Oct 19 fired; Oct 19 fired too
        fired = [d for d in self.by if strat.fam_orb(self.ctx(d), {"or_minutes": 15, "stop": "or_mid"})]
        self.assertEqual(len([d for d in fired if d < D19]), 33)
        self.assertIn(D19, fired)

    def test_no_peeking_live_steps_equal_the_end_of_day_pass(self):
        cards = [c for c in strat.load_cards(only_runnable=True) if c["family"] != "basket"]
        for day in sorted(self.by)[25:40]:
            eod = {(p["card"], p["symbol"], p["signal_ts"]) for p in
                   strat.run_cards(cards, [self.ctx(day)])}
            live = set()
            t = desk_core.ts_at(day, "09:35")
            while t <= desk_core.ts_at(day, "16:00"):
                prior = {d: b for d, b in self.by.items() if d < day}
                c = strat.Ctx("TSLA", day, self.by[day], t, prior, self.by[day])
                for p in strat.run_cards(cards, [c]):
                    live.add((p["card"], p["symbol"], p["signal_ts"]))
                t += 300
            self.assertEqual(live, eod, day)

    def test_signal_never_comes_from_an_unfinished_bar(self):
        c = self.ctx(D19, "10:12")       # the 10:10 bar is still forming
        self.assertIsNone(strat.fam_orb(c, {"or_minutes": 15}))
        self.assertTrue(all(b["t"] + 300 <= desk_core.ts_at(D19, "10:12") for b in c.bars))

    def test_backtest_runs_and_scores_every_pick(self):
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "bt.jsonl")
            cards = strat.load_cards(only_runnable=True)
            cfg = desk_core.load_config(os.path.join(tmp, "none.json"))
            picks, outs = bt.run(cards, ["TSLA"], "TSLA", lambda s, d: self.by.get(d, []),
                                 sorted(self.by), cfg, path)
            self.assertGreater(len(picks), 50)
            self.assertEqual(len(picks), len(outs))
            self.assertTrue(all(o["result"] in ("stop", "target", "time") for o in outs))
            st = journal.stats(path, split="2026-09-15")
            self.assertIn("f1-orb", st["by_card"])
            self.assertIn("f1-orb", st["out_of_sample"])
            self.assertTrue(all(r["source"] == "backtest" for r in journal.records(path, "pick")))
        finally:
            shutil.rmtree(tmp)


# ---------------------------------------------------------------- families on synthetic bars

class Families(unittest.TestCase):
    day = datetime.date(2026, 10, 20)

    def ctx(self, closes, hist=None, idx=None, sym="AAA"):
        bars = synth(self.day, closes)
        return strat.Ctx(sym, self.day, bars, desk_core.ts_at(self.day, "16:00"), hist or {}, idx)

    def test_vwap_reclaim(self):
        closes = [100, 99.5, 99, 98.8, 98.6, 98.7, 99.9, 100.5] + [100.6] * 70
        p = strat.fam_vwap_reclaim(self.ctx(closes), {"min_bars_below": 3, "entries_from": "09:30"})
        self.assertIsNotNone(p)
        self.assertEqual(p["entry"], 99.9)
        self.assertLess(p["stop"], 98.6)

    def test_stop_must_be_below_entry(self):
        c = self.ctx([100] * 78)
        self.assertIsNone(strat._risk_exit(c, {}, 5, 100.0, 100.5))
        self.assertIsNone(strat._risk_exit(c, {}, 5, 100.0, 99.99))     # tighter than 0.1%
        self.assertIsNone(strat._risk_exit(c, {}, 5, 100.0, 96.5))      # wider than 3%: not a day trade

    def test_window30_enters_at_1530_and_exits_at_the_close(self):
        prev = datetime.date(2026, 10, 19)
        hist = {prev: synth(prev, [100] * 78)}
        closes = [101] * 78
        p = strat.fam_window30(self.ctx(closes, hist), {"enter_at": "15:30", "min_first_pct": 0.5,
                                                         "entries_until": "15:30", "target": "none"})
        self.assertEqual(p["time"], "15:30")
        self.assertIsNone(p["target"])
        self.assertEqual(p["stop"], 99.99)          # 1% under 101, rounded down to the cent

    def test_basket_ranks_against_the_index(self):
        idx = synth(self.day, [400] * 78)
        a = self.ctx([100, 100.8, 101.5, 102, 102.3, 102.5] + [102.5] * 72, idx=idx, sym="AAA")
        b = self.ctx([100, 100.2, 100.4, 100.6, 100.8, 101] + [101] * 72, idx=idx, sym="BBB")
        flat = self.ctx([100] * 78, idx=idx, sym="CCC")
        picks = strat.card_picks(card("b", "basket", decide_at="10:00", min_rel_pct=0.5, or_minutes=15),
                                 [flat, b, a])
        self.assertEqual([p["symbol"] for p in picks], ["AAA", "BBB"])

    def test_three_picks_per_card_first_to_trigger(self):
        ctxs = []
        for k, sym in enumerate(["A", "B", "C", "D"]):
            closes = [100] * 3 + [100] * k + [101.5] + [101.5] * (74 - k)
            ctxs.append(self.ctx(closes, sym=sym))
        picks = strat.card_picks(card("o", "orb", or_minutes=15, entries_from="09:30"), ctxs)
        self.assertEqual([p["symbol"] for p in picks], ["A", "B", "C"])
        self.assertTrue(all(p["mode"] == "shadow" for p in picks))

    def test_regime_filter(self):
        idx_down = synth(self.day, [400 - k for k in range(78)])
        reg = strat.regime(idx_down, self.day, desk_core.ts_at(self.day, "11:00"))
        self.assertEqual(reg["label"], "trend_down")
        c = card("o", "orb", or_minutes=15, entries_from="09:30", regimes=["trend_up"])
        ctx = self.ctx([100] * 3 + [101.5] * 75)
        self.assertEqual(strat.card_picks(c, [ctx], regime_at=lambda ts: reg), [])

    def test_orb_stocks_in_play_ranks_by_relative_volume_and_buys_the_break(self):
        hist = {}
        for k in range(14):
            d = self.day - datetime.timedelta(days=k + 1)
            hist[d] = synth(d, [100 + (1 if j % 2 else -1) for j in range(78)], vol=1000000, spread=1.0)
        def mk(sym, first_vol, closes):
            bars = synth(self.day, closes, vol=1000000)
            bars[0]["v"] = first_vol
            bars[0]["o"] = 100.5                          # a green first bar
            return strat.Ctx(sym, self.day, bars, desk_core.ts_at(self.day, "16:00"), hist, None)
        hot = mk("HOT", 3000000, [101, 101, 101.5, 102] + [102] * 74)
        warm = mk("WRM", 1500000, [101, 101, 101.5, 102] + [102] * 74)
        cold = mk("CLD", 500000, [101, 101, 101.5, 102] + [102] * 74)
        picks = strat.card_picks(card("s", "orb_sip", top_n=1, min_stop_pct=0.05), [cold, warm, hot])
        self.assertEqual([p["symbol"] for p in picks], ["HOT"])
        p = picks[0]
        self.assertEqual(p["entry"], 101.06)              # first bar high 101.05 + a cent
        self.assertIsNone(p["target"])
        self.assertEqual(p["time"], "09:40")              # filled inside the bar that broke out
        self.assertGreater(p["entry"] - p["stop"], 0)

    def test_value_area(self):
        bars = synth(self.day, [100] * 60 + [110] * 2)
        poc, val, vah = strat.value_area(bars)
        self.assertAlmostEqual(poc, 100, delta=0.5)
        self.assertLess(vah, 110)


# ---------------------------------------------------------------- scoring

class Scoring(unittest.TestCase):
    day = datetime.date(2026, 10, 20)

    def pick(self, entry=100.0, stop=99.0, target=102.0, at="10:00"):
        return {"entry": entry, "stop": stop, "target": target, "signal_ts": desk_core.ts_at(self.day, at),
                "time_exit": "15:55"}

    def bars(self, rows, start="10:00"):
        t0 = desk_core.ts_at(self.day, start)
        return [{"t": t0 + 300 * k, "o": o, "h": h, "l": l, "c": c, "v": 1} for k, (o, h, l, c) in enumerate(rows)]

    def test_target(self):
        r = score.simulate(self.pick(), self.bars([(100, 101, 99.5, 100.8), (100.8, 102.2, 100.5, 102)]),
                           {"slippage_cents": 0})
        self.assertEqual((r["result"], r["r"], r["exit_time"]), ("target", 2.0, "10:10"))

    def test_both_in_one_bar_counts_as_the_stop(self):
        r = score.simulate(self.pick(), self.bars([(100, 102.5, 98.5, 101)]), {"slippage_cents": 0})
        self.assertEqual((r["result"], r["r"]), ("stop", -1.0))

    def test_gap_through_the_stop_exits_at_the_open(self):
        r = score.simulate(self.pick(), self.bars([(100, 100.5, 99.5, 100), (98, 98.5, 97.5, 98)]),
                           {"slippage_cents": 0})
        self.assertEqual((r["result"], r["exit"], r["r"]), ("stop", 98, -2.0))

    def test_time_exit_and_costs(self):
        rows = [(100, 100.4, 99.6, 100.2)] * 71
        r = score.simulate(self.pick(), self.bars(rows), {"slippage_cents": 1})
        self.assertEqual(r["result"], "time")
        self.assertEqual(r["exit_time"], "15:55")
        self.assertEqual(r["r_gross"], 0.2)
        self.assertEqual(r["r"], 0.18)      # two cents of slippage on a $1 risk

    def test_no_target_holds_to_the_time_exit(self):
        r = score.simulate(self.pick(target=None), self.bars([(100, 105, 99.5, 104)] * 71), {"slippage_cents": 0})
        self.assertEqual((r["result"], r["r"]), ("time", 4.0))


# ---------------------------------------------------------------- journal, robot, stats

def P(day, card_id, sym, hhmm, entry=100.0, stop=99.0, target=102.0, score_=1.0):
    d = datetime.date(*map(int, day.split("-")))
    return {"card": card_id, "card_name": card_id, "family": "orb", "card_status": "draft", "mode": "shadow",
            "symbol": sym, "signal_ts": desk_core.ts_at(d, hhmm), "time": hhmm, "entry": entry,
            "stop": stop, "target": target, "time_exit": "15:55", "score": score_, "why": "test"}


class Journal(Tmp):
    day = datetime.date(2026, 10, 20)

    def test_log_is_append_only_and_skips_repeats(self):
        picks = [P("2026-10-20", "c1", "AAA", "10:00")]
        self.assertEqual(len(journal.log_picks(picks, self.day)), 1)
        self.assertEqual(len(journal.log_picks(picks, self.day)), 0)
        self.assertEqual(len(journal.records(kind="pick")), 1)

    def test_choose_records_rank_and_who_recommended(self):
        new = journal.log_picks([P("2026-10-20", "c1", "AAA", "10:00"), P("2026-10-20", "c1", "BBB", "10:05"),
                                 P("2026-10-20", "c1", "CCC", "10:10")], self.day)
        journal.recommend(new[2]["id"], "instinct", "cleanest chart")
        c = journal.choose(new[2]["id"])
        self.assertEqual((c["rank_in_card"], c["chosen_by"], c["recommended_by"]), (3, "jose", "instinct"))
        c2 = journal.choose(new[0]["id"], recommended_by="jose")
        self.assertEqual((c2["rank_in_card"], c2["recommended_by"]), (1, "jose"))

    def test_flag_after_three_losses_in_a_row_and_a_win_resets(self):
        mk = lambda i, w: {"id": "x%d" % i, "card": "c1", "win": w, "exit_time": "10:%02d" % i}  # noqa: E731
        st, fl = journal.update_streaks(self.day, [mk(1, False), mk(2, False), mk(3, True), mk(4, False)])
        self.assertEqual(fl, [])
        self.assertEqual(st["c1"]["losses_in_a_row"], 1)
        st, fl = journal.update_streaks(self.day, [mk(5, False), mk(6, False)])
        self.assertEqual(fl, ["c1"])
        self.assertTrue(st["c1"]["flagged"])
        journal.clear_flag("c1")
        self.assertFalse(core.read_json(journal.STREAKS)["c1"]["flagged"])

    def test_end_of_day_scores_agreement_and_report(self):
        bars = [{"t": desk_core.ts_at(self.day, "10:00") + 300 * k, "o": 100, "h": 102.5 if k == 3 else 100.5,
                 "l": 99.5, "c": 100.2, "v": 1} for k in range(70)]
        journal.log_picks([P("2026-10-20", "c1", "AAA", "10:00"), P("2026-10-20", "c2", "AAA", "10:20"),
                           P("2026-10-20", "c3", "AAA", "11:30"), P("2026-10-20", "c1", "BBB", "10:00")], self.day)
        outs = journal.score_day(self.day, {"AAA": bars, "BBB": bars}, {"slippage_cents": 0})
        self.assertEqual(len(outs), 4)
        self.assertEqual(len(journal.score_day(self.day, {"AAA": bars}, {})), 0)    # never twice
        ag = journal.agreement(journal._joined())
        sizes = sorted(c["size"] for c in ag["clusters"])
        self.assertEqual(sizes, [1, 1, 2])          # c1+c2 within 30 minutes; c3 too late; BBB alone
        self.assertEqual(ag["pairs"][0]["cards"], ["c1", "c2"])
        path, text = journal.day_report(self.day)
        self.assertTrue(os.path.exists(path))
        self.assertIn("c1, c2", text)
        self.assertNotIn("\u2014", text)

    def test_summary_numbers(self):
        s = journal.summary([2.0, -1.0, -1.0, 2.0])
        self.assertEqual((s["win_rate"], s["avg_r"], s["profit_factor"], s["max_drawdown_r"]), (0.5, 0.5, 2.0, -2.0))
        self.assertEqual(journal.edge_estimate({"trades": 20, "avg_r": 0.5}), 0.25)


# ---------------------------------------------------------------- desk risk and the hand-off

class DeskRisk(Tmp):
    day = datetime.date(2026, 10, 20)
    cfg = {"desk_risk": {"max_open_positions": 2, "max_open_risk_usd": 100, "max_realized_loss_day_usd": 150,
                         "max_realized_loss_week_usd": 300, "one_position_per_symbol": True}}

    def order(self, sym, side="buy", qty=10, entry=100, stop=96):
        return {"symbol": sym, "side": side, "qty": str(qty), "stop_loss_stop_price": str(stop),
                "plan": {"entry": entry, "max_loss": qty * (entry - stop)}}

    def test_open_positions_symbol_and_open_risk(self):
        pf = {"positions": [{"ticker": "AAA", "shares": 5}]}
        res = drisk.check([self.order("AAA"), self.order("BBB"), self.order("CCC", qty=20)], self.cfg,
                          self.day, pf)
        self.assertEqual([v for _, v, _ in res], ["BLOCK", "PASS", "BLOCK"])
        self.assertIn("one per symbol", res[0][2][0])

    def test_real_losses_stop_new_entries_but_never_exits(self):
        st = {"orders": [
            {"status": "filled", "date": "2026-10-20", "at": "2026-10-20T10:00", "symbol": "AAA", "side": "buy",
             "qty": "10", "price": 100},
            {"status": "filled", "date": "2026-10-20", "at": "2026-10-20T11:00", "symbol": "AAA", "side": "sell",
             "qty": "10", "price": 84}]}
        self.assertEqual(drisk.realized(st, [self.day]), -160.0)
        res = drisk.check([self.order("BBB"), self.order("AAA", side="sell")], self.cfg, self.day, None, st)
        self.assertEqual(res[0][1], "BLOCK")
        self.assertIn("daily stop", " ".join(res[0][2]))
        self.assertEqual(res[1][1], "PASS")

    def test_flagged_card_is_blocked(self):
        o = self.order("BBB")
        o["desk_card"] = "c1"
        res = drisk.check([o], self.cfg, self.day, streaks={"c1": {"flagged": True}})
        self.assertEqual(res[0][1], "BLOCK")

    def test_kill_switch_is_tickets_only(self):
        doc = drisk.kill_tickets({"positions": [{"ticker": "AAA", "shares": 8}]})
        self.assertEqual([t["tool"] for t in doc["tickets"]], ["cancel_all_orders", "close_all_positions"])
        self.assertIn("8 AAA", doc["tickets"][1]["plain"])
        self.assertIn("YES", doc["note"])

    def test_draft_card_picks_never_reach_the_order_path(self):
        new = journal.log_picks([P("2026-10-20", "f1-orb", "AAA", "10:00")], self.day)
        with redirect_stderr(io.StringIO()) as err:
            rc = cli.main(["hand", new[0]["id"]])
        self.assertEqual(rc, 2)
        self.assertIn("only an APPROVED card", err.getvalue())
        self.assertFalse(os.path.exists(os.path.join("trader", "plan.json")))

    def test_approved_pick_feeds_the_unchanged_budget_skill(self):
        cards = os.path.join(self.dir, "cards")
        os.makedirs(cards)
        with open(os.path.join(cards, "a.json"), "w") as fh:
            json.dump({"id": "a1", "name": "A", "family": "orb", "status": "approved", "approved_by": "Jose",
                       "approved_on": "2026-12-03", "params": {}}, fh)
        new = journal.log_picks([P("2026-10-20", "a1", "AAA", "10:00", 100.0, 98.0, 104.0)], self.day)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["--cards", cards, "hand", new[0]["id"]]), 0)
        size = load("trader-budget", "size")
        with open(os.path.join("trader", "config.json"), "w") as fh:
            json.dump({"budget": 5000, "max_loss_per_trade_usd": 50}, fh)
        with redirect_stdout(io.StringIO()):
            rc = size.main(["--write", "--now", "2026-10-20 10:01"])
        self.assertEqual(rc or 0, 0)
        orders = core.read_json(os.path.join("trader", "orders.json"))["orders"]
        self.assertEqual((orders[0]["symbol"], orders[0]["qty"]), ("AAA", "25"))   # $50 / $2 risk


# ---------------------------------------------------------------- cards and data

class CardsAndData(Tmp):
    def test_shipped_cards(self):
        cards = strat.load_cards()
        self.assertEqual(len(cards), 29)
        runnable = [c for c in cards if c["status"] in strat.RUNNABLE]
        self.assertEqual(len(runnable), 10)
        self.assertTrue(all(c["status"] == "draft" for c in runnable))     # nothing approved for Jose
        self.assertEqual(len([c for c in cards if c["status"] == "needs_card_text"]), 18)
        self.assertEqual([c["id"] for c in cards if c["status"] == "not_buildable"], ["f6-footprint"])

    def test_approval_needs_a_name_and_long_only(self):
        self.assertTrue(strat.validate_card({"id": "a", "name": "a", "family": "orb", "status": "approved"}))
        self.assertTrue(strat.validate_card({"id": "a", "name": "a", "family": "orb", "status": "draft",
                                             "side": "short"}))

    def test_alpaca_needs_keys_from_the_environment(self):
        old = {k: os.environ.pop(k, None) for k in ("APCA_API_KEY_ID", "APCA_API_SECRET_KEY",
                                                     "ALPACA_API_KEY", "ALPACA_SECRET_KEY")}
        try:
            with self.assertRaises(desk_core.DeskError):
                data.alpaca_keys()
        finally:
            for k, v in old.items():
                if v is not None:
                    os.environ[k] = v

    def test_alpaca_paging_and_cache(self):
        pages = [{"bars": {"AAA": [{"t": "2024-03-04T14:30:00Z", "o": 1, "h": 2, "l": 0.5, "c": 1.5, "v": 9}]},
                  "next_page_token": "x"},
                 {"bars": {"AAA": [{"t": "2024-03-04T14:35:00Z", "o": 1.5, "h": 2, "l": 1, "c": 1.8, "v": 7}]},
                  "next_page_token": None}]
        seen = []
        orig, origk, origs = data._get, data.alpaca_keys, data.time.sleep
        data._get = lambda url, h: (seen.append(url), pages[len(seen) - 1])[1]
        data.alpaca_keys = lambda: ("k", "s")
        data.time.sleep = lambda s: None
        try:
            got = data.alpaca_bars(["AAA"], datetime.date(2024, 3, 4), datetime.date(2024, 3, 4))
            self.assertEqual(len(got["AAA"]), 2)
            self.assertIn("feed=sip", seen[0])
            self.assertNotIn("k", [p.split("=")[1] for p in seen[0].split("?")[1].split("&")])
            cache = data.Cache("c")
            data.ensure_history(cache, ["AAA"], datetime.date(2024, 3, 4), datetime.date(2024, 3, 5),
                                fetch=lambda s, a, b, sec: {"AAA": got["AAA"]})
            self.assertEqual(len(cache.day("AAA", datetime.date(2024, 3, 4))), 2)
            self.assertIn("2024-03-05", cache.have("AAA"))       # an empty day is remembered too
        finally:
            data._get, data.alpaca_keys, data.time.sleep = orig, origk, origs

    def test_alpaca_daily_sends_exact_times(self):
        """A bare end date on the same day reads as "now" and the free plan answers 403."""
        seen = []
        orig, origk, origs = data._get, data.alpaca_keys, data.time.sleep
        data._get = lambda url, h: (seen.append(url), {"bars": {"QQQ": [
            {"t": "2026-12-03T05:00:00Z", "o": 1, "h": 2, "l": 0.5, "c": 1.5}]}, "next_page_token": None})[1]
        data.alpaca_keys = lambda: ("k", "s")
        data.time.sleep = lambda s: None
        try:
            got = data.alpaca_daily("QQQ", datetime.date(2026, 11, 3), datetime.date(2026, 12, 3))
            self.assertIn("2026-12-03", got)
            for url in seen:
                self.assertIn("end=2026-12-03T21%3A00%3A00Z", url)      # 16:00 New York in December
                self.assertIn("start=2026-11-03T05%3A00%3A00Z", url)
        finally:
            data._get, data.alpaca_keys, data.time.sleep = orig, origk, origs

    def test_desk_code_is_python_3_8_and_has_no_em_dashes(self):
        folder = os.path.join(ROOT, "trader-desk")
        for base, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for f in files:
                with open(os.path.join(base, f), encoding="utf-8") as fh:
                    src = fh.read()
                self.assertNotIn("\u2014", src, f)
                if f.endswith(".py"):
                    for bad in ("import zoneinfo", ".removeprefix(", "list[", "dict[", "tuple[", ":= "):
                        self.assertNotIn(bad, src, "%s %s" % (f, bad))


if __name__ == "__main__":
    unittest.main()
