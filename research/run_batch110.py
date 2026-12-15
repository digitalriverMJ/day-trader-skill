"""Batch 110: REPLAY OF MON 14 DEC 2026 with the evening's changes. Information only (one day proves nothing).
Jose, 14 Dec 2026 evening: "backtest today's trading with the adjustment that we done with the 400 and with the
watcher checking the momentum, if it's a up or down".
Research only: no orders, no broker calls, nothing here changes trader-desk/, the keeper, a card or a trigger.
THESE SETTINGS WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.

DATA: QQQ and TQQQ 1-minute bars of 14 Dec from Alpaca IEX (the live feed), full session, downloaded after the close
to scratchpad/b110/ (qqq_iex_1m_1214.json, tqqq_iex_1m_1214.json); missing QQQ minutes filled flat (batch 107's
fill_minutes); TQQQ aligned to QQQ minutes (run_batch89.align). History: research data to 10 Dec plus the 11 Dec
file (batch 107's PREV_FILE), exactly as batch 108's replay. Lag-1: no signal today (its shadow said so).
ENGINE: batch 108's sim_desk (unchanged), the JB signals and the 3-a-day cap of batch 109 (unchanged), $750 daily
loss limit, $100 risk at each card's stop, at +$200 lock +$100 then trail 0.5%, flat 15:54.
RUNS (all printed with every trade):
  A  "as the desk was set today": exit S200 (shared +$200 take), gate LIVE (Rule One), lines: batch 108's desk +
     JB-1, JB-1x, JB-2.
  B  "tomorrow's desk": exit P400 (+$400 per line), gate LIVE, lines: batch 108's desk + JB-1 (JB-1x, JB-2 stopped).
  C  as B, gate V2I: the Watcher's V2 INTERMEDIATE read decides the side (batch 107's gate; no read yet = allowed).
  D  as B, gate V2D: the Watcher's V2 DAY read decides the side.
  E  as B, gate V2D+LIVE: both the V2 DAY read and Rule One must allow the side.
  C, D and E are "what if the Watcher steered the entries"; live, the Watcher is information only and Rule One
  (gate LIVE) decides. Batches 106 and 107 found no V2 gate better than LIVE over 2016-2026.
NOT MODELLED: Jose's manual actions today (the 11:09 cancel-all, the 11:46 "take them out", the Watcher line, the
13:35 trend-flip close), the live "opposite side" check of the JB scripts, and live fill slippage (entries at the
next minute's open, 1 cent a share a side).
Usage: python3 -I research/run_batch110.py > trader/research/batch110_out.txt

AMENDMENTS: none.
"""
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch108 as b108  # noqa: E402
import run_batch109 as b109  # noqa: E402

b107, b105, b106, b95, b88 = b108.b107, b108.b105, b108.b106, b108.b95, b108.b88
import run_batch89 as b89  # noqa: E402
dix, hm, NY = b108.dix, b108.hm, b108.NY
DIR = os.path.join(b107.SCRATCH, "b110")
RUNS = [("A", "S200", "LIVE", ("v-qqq-jb1-bb", "v-qqq-jb1x-bb", "v-qqq-jb2-bb"), "as the desk was set today"),
        ("B", "P400", "LIVE", ("v-qqq-jb1-bb",), "tomorrow's desk: +$400 per line, Rule One, JB-1 only"),
        ("C", "P400", "V2I", ("v-qqq-jb1-bb",), "as B, the Watcher's V2 intermediate read steers the side"),
        ("D", "P400", "V2D", ("v-qqq-jb1-bb",), "as B, the Watcher's V2 day read steers the side"),
        ("E", "P400", "V2D+LIVE", ("v-qqq-jb1-bb",), "as B, V2 day read AND Rule One must both allow")]


def main():
    days = b88.load()
    cards_json = {k: b107.core.read_json(os.path.join(b107.REPO, "trader-desk", v)) for k, v in b107.CARD_FILES.items()}
    tb, asof = b105.load_bars(os.path.join(DIR, "qqq_iex_1m_1214.json"), b107.TODAY)
    tq, _ = b105.load_bars(os.path.join(DIR, "tqqq_iex_1m_1214.json"), b107.TODAY)
    nraw = len(tb)
    tb = b107.fill_minutes(tb)
    ib = b89.align(tb, tq) if tq else None
    pb, _ = b105.load_bars(b107.PREV_FILE, b107.PREV)
    srt = sorted(d for d in days if d < b107.PREV)
    rd = {d: [dict(x) for x in days[d]] for d in srt[-30:]}
    long_ = {d: days[d] for d in srt[-120:]}
    if pb:
        rd[b107.PREV] = pb
        long_[b107.PREV] = pb
    rd[b107.TODAY] = tb
    long_[b107.TODAY] = tb
    G = b107.Gates(b105.Lines(rd), b95.Trend(rd), b106.V2([(d, rd[d]) for d in sorted(rd)]))
    pvt = b88.pivot_table(long_)
    prevs = [d for d in sorted(long_) if d < b107.TODAY]
    h14 = [dix.moves(long_[d]) for d in prevs[-14:]]
    pc = long_[prevs[-1]][-1]["c"]
    dprev = [{"o": long_[d][0]["o"], "h": max(x["h"] for x in long_[d]), "l": min(x["l"] for x in long_[d]),
              "c": long_[d][-1]["c"]} for d in prevs[-30:]]
    print("Batch 110: replay of Mon 14 Dec 2026 with the evening's changes. Information only.")
    print("QQQ bars %d (%d from the file), TQQQ bars %s, history to %s, file time %s NY" % (
        len(tb), nraw, len(tq) if tq else 0, prevs[-1], dt.datetime.fromtimestamp(asof, NY).strftime("%H:%M")))
    print("Day: open %.2f high %.2f low %.2f close %.2f" % (tb[0]["o"], max(b["h"] for b in tb),
                                                         min(b["l"] for b in tb), tb[-1]["c"]))
    print()
    for tag, mode, gname, jbs, what in RUNS:
        D = b107.prep_day(b107.TODAY, tb, h14, pc, 0.0, pvt.get(b107.TODAY), dprev, None, ib, cards_json)
        b109.jb_events(D)
        cards = [c for c in b107.CARDS if c.get("desk", True)] + [c for c in b109.JB if c["cid"] in jbs]
        log = []
        rows = b108.sim_desk(cards, b109.counted_gate(G.fn(gname)), [D], mode, log)
        tot = sum(r[3] for r in rows)
        print("RUN %s  %s  (exit %s, gate %s): %d trades, %d won, total $%+.2f" % (
            tag, what, mode, gname, len(rows), sum(1 for r in rows if r[3] > 0), tot))
        per = {}
        for x in sorted(log, key=lambda x: (x["e"], x["name"])):
            print("     %-15s %s %s %4d @%8.2f stop %8.2f -> %s %8.2f %-6s $%+8.2f" % (
                x["name"], hm(tb[x["e"]]["m"]), "LONG " if x["side"] > 0 else "SHORT", x["q"], x["P"], x["S0"],
                hm(tb[x["j"]]["m"]), x["x"], x["why"], x["pnl"]))
            per[x["name"]] = per.get(x["name"], 0.0) + x["pnl"]
        print("     by line: " + ", ".join("%s $%+.0f" % kv for kv in sorted(per.items(), key=lambda kv: -kv[1])))
        print()


if __name__ == "__main__":
    main()
