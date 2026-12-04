"""trader-desk paper lines: Card 2's market-on-close exit (approved by Jose 4 Dec 2026). Offline.
Every trade and price here is SYNTHETIC, built in this file, not market data."""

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
import desk_index as dix  # noqa: E402
import desk_paper as paper  # noqa: E402
import desk as cli  # noqa: E402

C2 = "i2-noise-band-qqq"
MON = "2026-12-07"


def trade(card=C2, side="short", price=654.82, day=MON, shares=74):
    return {"date": day, "card": card, "side": side, "shares": shares,
            "sim_entry": {"time": "15:31", "price": price, "how": "SYNTHETIC"}}


def at(text):
    return core.parse_now(text)


class TestMocTicket(unittest.TestCase):
    def setUp(self):
        self.pc = paper.paper_cfg({})

    def test_only_card_2_and_it_has_no_stop_or_target_orders(self):
        self.assertEqual(self.pc["moc_exit_cards"], [C2])
        cfg = json.load(open(os.path.join(ROOT, "trader-desk", "desk.example.json")))
        self.assertEqual(paper.paper_cfg(cfg)["moc_exit_cards"], [C2])
        cards = {c["id"]: c for c in dix.load_cards()}
        for cid in self.pc["moc_exit_cards"]:
            self.assertNotIn("exit", cards[cid].get("params", {}), "an MOC plus a working stop could both fill")

    def test_ticket_is_a_market_on_close_order_on_the_other_side(self):
        self.assertEqual(paper.ticket(trade(side="short"), "QQQ"),
                         {"symbol": "QQQ", "side": "buy", "qty": "74", "type": "market", "time_in_force": "cls"})
        self.assertEqual(paper.ticket(trade(side="long"), "QQQ")["side"], "sell")

    def test_window_from_15_31_until_15_50(self):
        doc = {"trades": [trade()]}
        before = paper.moc_lines(doc, at(MON + " 15:20"), self.pc, False)
        self.assertIn("comes at the 15:31 check", before[0])
        inside = paper.moc_lines(doc, at(MON + " 15:31"), self.pc, False)
        self.assertIn("MOC EXIT TICKET", inside[0])
        self.assertIn("BUY 74 QQQ", inside[0])
        self.assertIn('"time_in_force": "cls"', inside[1])
        late = paper.moc_lines(doc, at(MON + " 15:50"), self.pc, False)
        self.assertIn("too late for MOC", late[0])

    def test_early_close_window_is_12_31_to_12_50(self):
        day = "2026-11-27"
        self.assertTrue(dix.is_early_close(datetime.date(2026, 11, 27)))
        doc = {"trades": [trade(day=day)]}
        self.assertIn("MOC EXIT TICKET", paper.moc_lines(doc, at(day + " 12:40"), self.pc, True)[0])
        self.assertIn("too late", paper.moc_lines(doc, at(day + " 12:50"), self.pc, True)[0])

    def test_no_ticket_for_other_lines_or_closed_trades(self):
        closed = trade()
        closed["exit"] = {"price": 650.0}
        doc = {"trades": [trade(card="v-qqq-mauricio-v1"), trade(card="v-qqq-o1"), closed]}
        self.assertEqual(paper.moc_lines(doc, at(MON + " 15:35"), self.pc, False), [])


class TestApproveAndFill(unittest.TestCase):
    def setUp(self):
        self.pc = paper.paper_cfg({})

    def test_approval_needs_a_yes_inside_the_window_on_card_2(self):
        doc = {"trades": [trade()]}
        for words in ("", "no", "wait"):
            with self.assertRaises(core.DeskError):
                paper.approve(doc, C2, at(MON + " 15:35"), words, self.pc, False)
        with self.assertRaises(core.DeskError):
            paper.approve(doc, C2, at(MON + " 15:51"), "YES", self.pc, False)
        with self.assertRaises(core.DeskError):
            paper.approve(doc, C2, at(MON + " 15:29"), "YES", self.pc, False)
        with self.assertRaises(core.DeskError):
            paper.approve(doc, "v-qqq-mauricio-v1", at(MON + " 15:35"), "YES", self.pc, False)
        self.assertNotIn("exit_order", doc["trades"][0])
        t = paper.approve(doc, C2, at(MON + " 15:35"), "yes send it", self.pc, False)
        self.assertEqual(t["exit_order"]["yes_at"], "15:35")
        self.assertEqual(t["exit_order"]["order"]["time_in_force"], "cls")
        with self.assertRaises(core.DeskError):
            paper.approve(doc, C2, at(MON + " 15:40"), "YES", self.pc, False)

    def test_no_open_trade_or_two_open_trades_means_nothing_recorded(self):
        with self.assertRaises(core.DeskError):
            paper.approve({"trades": []}, C2, at(MON + " 15:35"), "YES", self.pc, False)
        doc = {"trades": [trade(side="short"), trade(side="long")]}
        with self.assertRaises(core.DeskError):
            paper.approve(doc, C2, at(MON + " 15:35"), "YES", self.pc, False)
        self.assertFalse(any("exit_order" in t for t in doc["trades"]))

    def test_fill_at_the_official_close_with_no_slippage(self):
        doc = {"trades": [trade(side="short", price=654.82), trade(card="v-qqq-mauricio-v1", side="long", price=640.0)]}
        paper.approve(doc, C2, at(MON + " 15:35"), "YES", self.pc, False)
        done = paper.fill(doc, datetime.date(2026, 12, 7), 650.00)
        self.assertEqual(len(done), 1)       # only the approved one
        x = done[0]["exit"]
        self.assertEqual((x["time"], x["price"], x["pnl_usd"]), ("16:00", 650.0, round((654.82 - 650.0) * 74, 2)))
        self.assertEqual(x["source"], "simulated, not a broker fill")
        self.assertNotIn("exit", doc["trades"][1])
        self.assertEqual(paper.fill(doc, datetime.date(2026, 12, 7), 651.0), [])   # never filled twice


class TestCli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "paper_sim.json")
        core.write_json(self.path, {"note": "SYNTHETIC", "trades": [trade(side="long", price=640.00)]})
        self.off = os.path.join(self.tmp, "off")
        os.makedirs(self.off)
        core.write_json(os.path.join(self.off, "QQQ-index.json"), {"minute": [], "daily": {MON: {"c": 642.5}}})

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_cli(self, *args):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(["paper"] + list(args) + ["--paper", self.path])
        return rc, buf.getvalue()

    def test_ticket_yes_and_fill(self):
        rc, txt = self.run_cli("moc", "--now", MON + " 15:31")
        self.assertEqual(rc, 0)
        self.assertIn("SELL 74 QQQ", txt)
        rc, txt = self.run_cli("moc-yes", C2, "--yes", "YES", "--now", MON + " 15:33")
        self.assertEqual(rc, 0)
        self.assertIn("Recorded Jose's YES at 15:33", txt)
        rc, txt = self.run_cli("moc", "--now", MON + " 15:40")
        self.assertIn("already approved at 15:33", txt)
        rc, txt = self.run_cli("moc-fill", "--now", MON + " 15:58", "--offline", self.off)
        self.assertIn("has not happened yet", txt)
        self.assertNotIn("exit", core.read_json(self.path)["trades"][0])
        rc, txt = self.run_cli("moc-fill", "--now", MON + " 16:20", "--offline", self.off)
        self.assertIn("MOC filled at the official close 642.50, +185.00 USD", txt)
        rc, txt = self.run_cli("status", "--now", MON + " 16:30")
        self.assertIn("close (MOC)", txt)

    def test_late_yes_is_refused_and_nothing_written(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(["paper", "moc-yes", C2, "--yes", "YES", "--now", MON + " 15:52", "--paper", self.path])
        self.assertEqual(rc, 2)
        self.assertNotIn("exit_order", core.read_json(self.path)["trades"][0])

    def test_no_session_no_ticket(self):
        rc, txt = self.run_cli("moc", "--now", "2026-12-05 15:35")    # a Saturday
        self.assertIn("No session today", txt)


if __name__ == "__main__":
    unittest.main()
