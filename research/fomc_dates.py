"""Scheduled FOMC statement days (the last day of each scheduled meeting), 2016-2026, read from the
Federal Reserve's own calendar pages. Unscheduled meetings, cancelled meetings, conference calls and
notation votes are left out. Writes ROOT/fomc.json = ["YYYY-MM-DD", ...].
    python3 fomc_dates.py                                   # 2016-2026 -> fomc.json
    python3 fomc_dates.py --since 1999 --out fomc_1999.json # 1999-2026 (batch 30)

Pages read (saved first with curl into ROOT/fed/):
  https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm        (2021 on)
  https://www.federalreserve.gov/monetarypolicy/fomchistoricalYYYY.htm   (2016-2020)
"""
import datetime
import html
import json
import os
import re
import urllib.request

ROOT = os.environ.get("RESEARCH_DATA", os.path.join("trader", "research"))
MONTHS = {m: i + 1 for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july",
                                          "august", "september", "october", "november", "december"])}
SHORT = {m[:3]: i for m, i in MONTHS.items()}


def page(name):
    p = os.path.join(ROOT, "fed", name)
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        url = "https://www.federalreserve.gov/monetarypolicy/" + name
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-script"}), timeout=60) as r:
            open(p, "wb").write(r.read())
    return html.unescape(open(p, encoding="utf-8", errors="replace").read())


def last_day(y, month_text, days_text):
    mon = month_text.strip().lower().split("/")[-1]
    m = MONTHS.get(mon) or SHORT[mon[:3]]
    d = int(re.findall(r"\d+", days_text)[-1])
    return datetime.date(int(y), m, d)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", type=int, default=2016)
    ap.add_argument("--out", default="fomc.json")
    a = ap.parse_args(argv)
    out = set()
    t = page("fomccalendars.htm")
    for m in re.finditer(r"(\d{4}) FOMC Meetings(.*?)(?=\d{4} FOMC Meetings|$)", t, re.S):
        y = m.group(1)
        for mon, days in re.findall(r"fomc-meeting__month[^>]*>\s*<strong>([^<]+)</strong>.*?fomc-meeting__date[^>]*>([^<]+)<",
                                    m.group(2), re.S):
            if "notation" in days.lower() or "unscheduled" in days.lower():
                continue
            out.add(last_day(y, mon, days))
    for y in range(a.since, 2021):
        t = page("fomchistorical%d.htm" % y)
        for head in set(re.findall(r"<h5[^>]*>([^<]*Meeting - %d)</h5>" % y, t)):
            if "unscheduled" in head.lower() or "cancelled" in head.lower():
                continue
            words = re.findall(r"[A-Za-z]+", head.split("Meeting")[0])
            days = re.findall(r"\d+", head.split("Meeting")[0])
            out.add(last_day(y, words[-1], days[-1]))
    # One meeting listed as two (2003: "September 15 Meeting" and "September 16 Meeting"; the statement
    # came on the 16th): days at most 2 calendar days apart count once, on the later day.
    days = sorted(d for d in out if a.since <= d.year <= 2026)
    days = [d for i, d in enumerate(days) if i + 1 == len(days) or (days[i + 1] - d).days > 2]
    dates = [d.isoformat() for d in days]
    json.dump(dates, open(os.path.join(ROOT, a.out), "w"))
    by = {}
    for d in dates:
        by[d[:4]] = by.get(d[:4], 0) + 1
    print(len(dates), "statement days;", by)


if __name__ == "__main__":
    main()
