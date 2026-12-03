import sys, os, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import index_engine as ie
D = datetime.date
days, prev = ie.load(os.environ.get("SYM", "QQQ"))
print(os.environ.get("SYM","QQQ"), "buy-hold 2016-01-04..2026-12-02 %", ie.buy_hold(days), "| 2024-05..", ie.buy_hold(days, D(2024,5,1), None), "| 2025-09..", ie.buy_hold(days, D(2025,9,1), None))
def sub(rets, dates, a, b=None):
    rr = [r for r, d in zip(rets, dates) if d >= a and (b is None or d <= b)]
    dd = [d for d in dates if d >= a and (b is None or d <= b)]
    s = ie.stats(rr, dd); return {k: s[k] for k in ("total_pct","sharpe","t","max_dd_pct")}
for lo in (False, True):
    for vt in (False, True):
        for slip in (0.0, 0.001, 0.01, 0.02):
            s, r, d = ie.card2_all(days, prev, 0.0035, slip, long_only=lo, voltarget=vt)
            name = "%s %s slip $%.3f" % ("LONG-ONLY " if lo else "long+short", "volT<=4x" if vt else "1x      ", slip)
            print("CARD2", name, "| all:", {k: s[k] for k in ("total_pct","sharpe","t","max_dd_pct","trades")},
                  "| 2024-05+:", sub(r, d, D(2024,5,1)), "| 2025-09+:", sub(r, d, D(2025,9,1)), flush=True)
            if slip == 0.001:
                print("    by year:", s["by_year"], flush=True)
