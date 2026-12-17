"""Drift baselines: every backtest trade of each live card, for the drift alarm (trader-desk/drift_alarm.py).

Jose, Thu 17 Dec 2026: build the drift alert (rank 3 of the learning loop). The alarm compares each card's LIVE
trades with what its backtest says is normal, and its alarm level is set by replaying the backtest trades thousands
of times. This file only EXPORTS the backtest trades; it tests no new rule, so it adds no trial to the ledger.

Run: batch 149's engine, TP100 only (take +$100 per line = the rule live today, on batch 139's G4BASE desk: the ten
desk lines + JB-1, 2016-04-01..2026-12-10, 1 cent a share a side). Reproduction check first: the run must equal
batch 144's TP100 row (trader/research/batch144_out.txt) exactly, or nothing is written.
R per trade = net $ / 100, since every line risks $100 at its own stop (shares = floor(100 / |entry - stop|)).
Output (outside git): trader/research/drift_baselines.json = {card id: {"name", "dates", "R"}}.
Research only: no orders, no broker calls, no change to a card, a runner or a schedule.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch149_take as b149  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "trader", "research", "drift_baselines.json")


def main():
    DAYS, cards = b149.b144.prepare()
    rows, _ = b149.run_job(("TP100", 1))[1]
    ref = b149.b133.ref_row(b149.B144_OUT, "TP100")
    ok, txt = b149.b131.same_as(ref, rows)
    print("CHECK TP100 vs batch 144's TP100 row %s: %s -> %s" % (ref, txt, "same" if ok else "FAILED CHECK"))
    if not ok:
        print("FAILED CHECK: nothing written.")
        return 1
    out = {}
    for r in sorted(rows, key=lambda r: (r[0], r[1])):
        cid = r[6]
        c = out.setdefault(cid, {"name": b149.SHORT.get(cid, cid), "dates": [], "R": []})
        c["dates"].append(str(r[0]))
        c["R"].append(round(r[3] / 100.0, 4))
    meta = {"_about": "Backtest trades per live card for trader-desk/drift_alarm.py. Batch 149 engine, TP100 (live "
                      "rule), G4BASE, %s..%s, 1 cent a share a side, R = net $ / 100. Reproduction of batch 144's "
                      "TP100 row: same." % (DAYS[0]["d"], DAYS[-1]["d"])}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(dict(meta, cards=out), f)
    print("Wrote %s: %s" % (OUT, ", ".join("%s %d" % (v["name"], len(v["R"])) for v in out.values())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
