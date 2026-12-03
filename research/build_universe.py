"""Build the full-Nasdaq research universe (common stocks and ADRs, delisted names included)
from Alpaca asset lists saved as JSON (get_all_assets with exchange=NASDAQ, status active and
status inactive; either a plain list or the MCP tool's {"data": {"result": [...]}} shape).
Funds, ETFs, warrants, units, rights, preferreds and notes are dropped.
Usage: python3 build_universe.py ACTIVE.json INACTIVE.json  ->  $RESEARCH_DATA/universe.json"""
import json
import os
import re
import sys

ROOT = os.environ.get("RESEARCH_DATA", os.path.join("trader", "research"))
BAD = re.compile(r"\b(etf|etn|fund|ishares|proshares|direxion|invesco|index|warrants?|units?|rights?|preferred|"
                 r"notes?|debentures?|subordinated|perpetual|depositary shares each|exchange[- ]traded|ultra|"
                 r"leveraged|2x|3x|-1x|bull|bear|daily target)\b", re.I)


def assets(path):
    doc = json.load(open(path))
    return doc["data"]["result"] if isinstance(doc, dict) else doc


def main(paths):
    keep = {}
    for p in paths:
        for a in assets(p):
            s, n = a["symbol"], a.get("name") or ""
            if a.get("exchange") != "NASDAQ" or a.get("class") != "us_equity":
                continue
            if re.fullmatch(r"[A-Z]{1,5}", s) and not BAD.search(n):
                keep[s] = {"symbol": s, "name": n, "status": a["status"]}
    os.makedirs(ROOT, exist_ok=True)
    rows = sorted(keep.values(), key=lambda k: k["symbol"])
    json.dump(rows, open(os.path.join(ROOT, "universe.json"), "w"), indent=0)
    print(len(rows), "symbols,", sum(r["status"] == "inactive" for r in rows), "inactive")


if __name__ == "__main__":
    main(sys.argv[1:])
