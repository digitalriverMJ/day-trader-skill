"""Batch 109: THE JB LINES (JB-1, JB-1x, JB-2) UNDER THE +$400 PER-LINE TAKE, inside the whole desk.
Jose, 14 Dec 2026 evening, after batch 108d (which had no JB lines): "Backtest JB lines".
Research only: no orders, no broker calls, nothing here changes trader-desk/, the keeper, a card or a trigger.
THESE RULES WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN. Any later change is added below as a labelled
AMENDMENT.

ENGINE: batch 108's sim_desk (research/run_batch108.py, unchanged), gate LIVE (Rule Number One as live; for the JB
lines desk.card_filter gives F4, as live), $750 daily loss limit on new entries, 1 cent a share a side, Major's
exits (stop leg at the card's stop, $100 risk sizing, at +$200 lock +$100 then trail 0.5%), 15:54 flatten.
Variants: S200 (the old shared +$200 take across every open line in the same symbol and side) and P400 (each line
its own +$400 take, as live from Tue 15 Dec 2026).
THE DESK: batch 108's ten lines plus JB-1, JB-1x and JB-2, all together in one account minute by minute.

THE JB LINES, as research/jb1_bb.py, jb1x_bb.py and jb2_bb.py run live (JB_RULE=major):
  Bars: QQQ 1-minute regular-session bars of the day from 09:30 (the research data, not IEX).
  Bands: Bollinger 20 closes, 2 population std, at bar i (bars i-19..i); middle band m_i.
  JB-1 short: bar i closes below the lower band and m_i < m_(i-1); long: closes above the upper band and m_i > m_(i-1).
  i >= 20 (live needs 21 bars).
  JB-2: the same break, and bars i-1 and i are both "strong" the same colour (close - open with |body| >= 60% of
  the high-low range and range >= the mean range of the 20 bars before it; red for a short, green for a long);
  i-1 >= 20.
  Entry: at the open of bar i+1 (P). Stop: m_i + 0.10 for a short (m_i - 0.10 for a long), never more than 0.25%
  from P (stop = min(m_i + 0.10, P x 1.0025) short; max(m_i - 0.10, P x 0.9975) long). Skipped when the risk
  |P - stop| <= 0.02. Shares = floor(100 / risk). No entry when bar i+1 starts at or after 15:30.
  At most 3 entries a day per line, one open at a time (the engine never opens a line that is open; a line may
  enter again from the minute after its exit).
  JB-1x is a copy of JB-1 with its own count (live both take the same signals), so its trades equal JB-1's.
  NOT MODELLED: the live "no entry while the account holds QQQ the other way" check (it depends on every other
  line's live shares) and IEX vs consolidated bar differences.

REPORT: desk totals for S200 and P400; per line (all 13): trades, won %, avg win / loss, biggest win / loss, total
$, own max drawdown, dev / check / hold-out $, exits (take / trail / stop / signal / flat / close), and the change
S200 -> P400. INFORMATION only: no pass rule, nothing is recommended or approved by this batch.
CHECKS: JB-1 and JB-1x rows equal (same trades and $); the JB events counted per year.
PERIODS: dev 2016-2021, check 2022-2023, hold-out 2024-end (run_batch105.PERIODS).
Usage: python3 -I research/run_batch109.py > trader/research/batch109_out.txt

AMENDMENTS: none.
"""
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch108 as b108  # noqa: E402
import run_batch108d as b108d  # noqa: E402

b107, b105, b106, b95, b88 = b108.b107, b108.b105, b108.b106, b108.b95, b108.b88
cents_stop = b108.cents_stop
PERIODS = b108.PERIODS
JB = [
    {"cid": "v-qqq-jb1-bb", "name": "JB-1", "kind": "enter", "src": "jb1", "stop": ("index",), "sym": "QQQ"},
    {"cid": "v-qqq-jb1x-bb", "name": "JB-1x", "kind": "enter", "src": "jb1", "stop": ("index",), "sym": "QQQ"},
    {"cid": "v-qqq-jb2-bb", "name": "JB-2", "kind": "enter", "src": "jb2", "stop": ("index",), "sym": "QQQ"},
]
MAXN = 3
LAST_ENTRY_M = 15 * 60 + 30


def band(c, i):
    w = c[i - 19:i + 1]
    m = sum(w) / 20.0
    s = st.pstdev(w)
    return m + 2 * s, m, m - 2 * s


def strong(B, i):
    x = B[i]
    rg = x["h"] - x["l"]
    if rg <= 0 or i < 20:
        return None
    avg = sum(y["h"] - y["l"] for y in B[i - 20:i]) / 20.0
    if abs(x["c"] - x["o"]) >= 0.6 * rg and rg >= avg:
        return -1 if x["c"] < x["o"] else (1 if x["c"] > x["o"] else None)
    return None


def jb_events(D):
    """Adds D['ev']['jb1'] and D['ev']['jb2']: (signal bar i, side, stop) with the entry at i + 1."""
    B = [b for b in D["B"]]
    k0 = next((i for i, b in enumerate(B) if b is not None and b["m"] >= 570), None)
    ev1, ev2 = [], []
    if k0 is not None:
        sub = B[k0:]
        if all(b is not None for b in sub):
            c = [b["c"] for b in sub]
            for i in range(20, len(sub) - 1):
                g = k0 + i
                if g + 1 >= D["F"]:
                    break
                if sub[i + 1]["m"] >= LAST_ENTRY_M:
                    break
                u, m, lo = band(c, i)
                _, m0, _ = band(c, i - 1) if i >= 20 else (None, None, None)
                side = -1 if (c[i] < lo and m < m0) else (1 if (c[i] > u and m > m0) else 0)
                if not side:
                    continue
                P = sub[i + 1]["o"]
                stop = min(m + 0.10, P * 1.0025) if side < 0 else max(m - 0.10, P * 0.9975)
                if abs(P - stop) <= 0.02 or side * (P - stop) <= 0:
                    continue
                ev1.append((g, side, stop))
                if i - 1 >= 20 and strong(sub, i) == side and strong(sub, i - 1) == side:
                    ev2.append((g, side, stop))
    D["ev"]["jb1"], D["ev"]["jb2"] = ev1, ev2


def counted_gate(gate):
    n = {}

    def g(card, D, E, side):
        key = (D["d"], card["cid"])
        if card["src"] in ("jb1", "jb2") and n.get(key, 0) >= MAXN:
            return False
        ok = gate(card, D, E, side)
        if ok and card["src"] in ("jb1", "jb2"):
            n[key] = n.get(key, 0) + 1
        return ok
    return g


def main():
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _cj = b107.build_days(days)
    print("Batch 109: JB-1, JB-1x, JB-2 under the +$400 per-line take, inside the whole desk. Information only.")
    print("Trade days %d (%s..%s); TQQQ days %d" % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"],
                                                    sum(1 for D in DAYS if D["TQ"] is not None)))
    per_year = {}
    for D in DAYS:
        jb_events(D)
        y = D["d"][:4] if isinstance(D["d"], str) else str(D["d"].year)
        a = per_year.setdefault(y, [0, 0])
        a[0] += len(D["ev"]["jb1"])
        a[1] += len(D["ev"]["jb2"])
    print("JB signals per year (JB-1 / JB-2, before the gate, the 3-a-day cap and one-open-at-a-time): "
          + ", ".join("%s %d/%d" % (y, a[0], a[1]) for y, a in sorted(per_year.items())))
    base_gate = b107.Gates(lines, trend, v2).fn(b108.GATE)
    dcards = [c for c in b107.CARDS if c.get("desk", True)] + JB
    res = {v: b108.sim_desk(dcards, counted_gate(base_gate), DAYS, v) for v in ("S200", "P400")}
    for v in ("S200", "P400"):
        a = sorted((r[0], r[1], r[2], round(r[3], 6), r[5]) for r in res[v] if r[6] == "v-qqq-jb1-bb")
        b = sorted((r[0], r[1], r[2], round(r[3], 6), r[5]) for r in res[v] if r[6] == "v-qqq-jb1x-bb")
        print("CHECK %s JB-1 vs JB-1x: %d and %d trades, %s" % (v, len(a), len(b), "equal" if a == b else "DIFFER"))
    print()
    print("DESK-WIDE (13 lines with the JB lines), gate LIVE, $750 daily loss limit")
    for v in ("S200", "P400"):
        rows = res[v]
        per = [sum(r[3] for r in rows if b105.in_p(r[0], pp)) for pp in PERIODS]
        print("   %-5s trades %6d total $%+9.0f max drawdown $%7.0f | dev $%+8.0f check $%+8.0f hold $%+8.0f"
              % (v, len(rows), sum(r[3] for r in rows), b108d.maxdd([r[3] for r in rows]), per[0], per[1], per[2]))
    jbt = {v: sum(r[3] for r in res[v] if r[6].startswith("v-qqq-jb")) for v in res}
    print("   the three JB lines together: S200 $%+.0f, P400 $%+.0f" % (jbt["S200"], jbt["P400"]))
    print()
    for c in dcards:
        rows = [r for r in res["P400"] if r[6] == c["cid"]]
        p = [r[3] for r in rows]
        w = [x for x in p if x > 0]
        lo = [x for x in p if x <= 0]
        n = len(p) or 1
        ex = {}
        for r in rows:
            ex[r[5]] = ex.get(r[5], 0) + 1
        per = [sum(r[3] for r in rows if b105.in_p(r[0], pp)) for pp in PERIODS]
        s200 = [r for r in res["S200"] if r[6] == c["cid"]]
        stp = ("middle band +/- 0.10, at most 0.25% from the entry" if c["src"] in ("jb1", "jb2")
               else b108d.stop_text(c))
        print("== %s (%s, %s)  stop: %s" % (c["name"], c["cid"], c["sym"], stp))
        print("   P400: trades %d | won %d (%.1f%%) | avg win $%+.2f | avg loss $%+.2f | biggest win $%+.0f |"
              " biggest loss $%+.0f" % (len(p), len(w), 100.0 * len(w) / n, sum(w) / (len(w) or 1),
                                        sum(lo) / (len(lo) or 1), max(p or [0]), min(p or [0])))
        print("   P400: total $%+.0f | avg a trade $%+.2f | own max drawdown $%.0f | dev $%+.0f check $%+.0f hold $%+.0f"
              % (sum(p), sum(p) / n, b108d.maxdd(p), per[0], per[1], per[2]))
        print("   P400 exits: " + ", ".join("%s %d (%.1f%%)" % (k, ex.get(k, 0), 100.0 * ex.get(k, 0) / n)
                                            for k in ("take", "trail", "stop", "signal", "flat", "close")))
        print("   S200 (old shared +$200): trades %d total $%+.0f | change with P400 $%+.0f"
              % (len(s200), sum(r[3] for r in s200), sum(p) - sum(r[3] for r in s200)))
        print()


if __name__ == "__main__":
    main()
