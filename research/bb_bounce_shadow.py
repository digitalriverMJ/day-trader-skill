"""Shadow log for v-qqq-bb-bounce (batch 93 rules, unchanged). No orders.
Jose, 11 Dec 2026: new ideas go to shadow trading only.
Usage: python3 bb_bounce_shadow.py [YYYY-MM-DD] -> appends one line to trader/desk/bounce_shadow.jsonl
"""
import datetime
import json
import os
import sys
import urllib.request
import zoneinfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_batch93 as b93  # noqa: E402

NY = zoneinfo.ZoneInfo("America/New_York")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "trader", "desk", "bounce_shadow.jsonl")
HDR = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
       "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")}


def get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=HDR)))


def bars(day):
    out, tok = [], None
    while True:
        u = ("https://data.alpaca.markets/v2/stocks/QQQ/bars?timeframe=1Min&feed=iex&limit=10000"
             "&start=%sT13:00:00Z&end=%sT22:00:00Z" % (day, day)) + ("&page_token=" + tok if tok else "")
        d = get(u)
        out += d.get("bars") or []
        tok = d.get("next_page_token")
        if not tok:
            return out


def main():
    day = datetime.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else datetime.datetime.now(NY).date()
    rows = []
    for x in bars(day.isoformat()):
        t = datetime.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(NY)
        hm = t.hour * 60 + t.minute
        if 570 <= hm < 960:
            rows.append((hm, x["o"], x["h"], x["l"], x["c"], x["v"]))
    prev = get("https://data.alpaca.markets/v2/stocks/QQQ/bars?timeframe=1Day&feed=iex&limit=5&start=%s&end=%s"
               % ((day - datetime.timedelta(days=7)).isoformat(), (day - datetime.timedelta(days=1)).isoformat()))["bars"]
    prevc = prev[-1]["c"]
    t = b93.day_trade(rows, prevc)
    rec = {"date": day.isoformat(), "card": "v-qqq-bb-bounce", "label": "shadow, not a trade", "prev_close": prevc}
    if t:
        rec.update({"entry": t["entry"], "variants_met": [k for k, v in t["feats"].items() if v],
                    "usd_mid_target_after_costs": round(t["res"]["mid"][0], 2), "r_mid": round(t["res"]["mid"][1], 3),
                    "usd_2R_after_costs": round(t["res"]["2R"][0], 2)})
    else:
        rec["signal"] = "none"
    with open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec))


if __name__ == "__main__":
    main()
