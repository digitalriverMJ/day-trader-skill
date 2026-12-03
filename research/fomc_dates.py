"""Scheduled FOMC statement days (the last day of each scheduled meeting), 2016-2026, read from the
Federal Reserve's own calendar pages. Unscheduled meetings, cancelled meetings and notation votes are
left out. Writes ROOT/fomc.json = ["YYYY-MM-DD", ...].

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


def main():
    out = set()
    t = page("fomccalendars.htm")
    for m in re.finditer(r"(\d{4}) FOMC Meetings(.*?)(?=\d{4} FOMC Meetings|$)", t, re.S):
        y = m.group(1)
        for mon, days in re.findall(r"fomc-meeting__month[^>]*>\s*<strong>([^<]+)</strong>.*?fomc-meeting__date[^>]*>([^<]+)<",
                                    m.group(2), re.S):
            if "notation" in days.lower() or "unscheduled" in days.lower():
                continue
            out.add(last_day(y, mon, days))
    for y in range(2016, 2021):
        t = page("fomchistorical%d.htm" % y)
        for head in set(re.findall(r"<h5[^>]*>([^<]*Meeting - %d)</h5>" % y, t)):
            if "unscheduled" in head.lower() or "cancelled" in head.lower():
                continue
            words = re.findall(r"[A-Za-z]+", head.split("Meeting")[0])
            days = re.findall(r"\d+", head.split("Meeting")[0])
            out.add(last_day(y, words[-1], days[-1]))
    dates = sorted(d.isoformat() for d in out if 2016 <= d.year <= 2026)
    json.dump(dates, open(os.path.join(ROOT, "fomc.json"), "w"))
    by = {}
    for d in dates:
        by[d[:4]] = by.get(d[:4], 0) + 1
    print(len(dates), "statement days;", by)


if __name__ == "__main__":
    main()
