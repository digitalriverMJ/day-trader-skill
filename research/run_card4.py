import sys, os, json, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import index_engine as ie
D = datetime.date
days, prev = ie.load()
print("QQQ days", len(days), days[0][0], days[-1][0])
s, e = D(2018,1,2), D(2023,9,29)
print("buy-hold QQQ paper window %", ie.buy_hold(days, s, e))
for label, comm, slip, fill in [("paper costs $0.0005/sh, fill at signal close", 0.0005, 0.0, "close"),
                                 ("+1 cent slippage each side", 0.0005, 0.01, "close"),
                                 ("our costs $0.0035 + $0.001", 0.0035, 0.001, "close"),
                                 ("paper costs, fill next minute open", 0.0005, 0.0, "next_open")]:
    r = ie.card4_all(days, comm, slip, fill, s, e)
    print("CARD4 2018-01..2023-09 |", label, "|", {k: r[k] for k in ("total_pct","sharpe","t","max_dd_pct","trades","days")})
r = ie.card4_all(days, 0.0005, 0.0, "close", D(2023,10,1), None)
print("CARD4 after publication 2023-10..2026-12, paper costs:", {k: r[k] for k in ("total_pct","sharpe","t","max_dd_pct","trades")}, "buy-hold", ie.buy_hold(days, D(2023,10,1), None))
r = ie.card4_all(days, 0.0005, 0.01, "close", D(2023,10,1), None)
print("CARD4 after publication, +1 cent:", {k: r[k] for k in ("total_pct","sharpe","t","max_dd_pct","trades")})
