"""Earnings dates from SEC EDGAR for every stock on the no-hindsight top-100 list (ROOT/top100_by_day.json).
An earnings release = an 8-K with Item 2.02 (Results of Operations). Writes ROOT/sec/earnings.json:
{symbol: [[acceptance date, acceptance time "HH:MM:SS"], ...]}, both in NEW YORK time (EDGAR gives UTC;
fixed 4 Dec 2026 before any test used these times). Research only.

SEC requires every automated request to name a contact (https://www.sec.gov/os/accessing-edgar-data).
The contact is read from the SEC_USER_AGENT environment variable at run time and is never written to
any file. Requests are paced well under SEC's 10-a-second limit.
Known gaps: company_tickers.json lists only CURRENT tickers, so delisted or renamed names are missing
(the script prints them), and a reused ticker maps to today's company.
"""
import datetime
import json
import os
import sys
import time
import urllib.request
import zoneinfo

ROOT = os.environ.get("RESEARCH_DATA", os.path.join("trader", "research"))
UA = os.environ.get("SEC_USER_AGENT", "").strip()
NY = zoneinfo.ZoneInfo("America/New_York")


def get(url):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.loads(r.read().decode("utf-8"))
            time.sleep(0.15)
            return data
        except Exception as e:  # noqa: BLE001
            if getattr(e, "code", None) == 404:
                return None
            time.sleep(2 ** attempt)
    raise RuntimeError("failed: " + url)


def ny_time(acc):
    """EDGAR's acceptanceDateTime is UTC ("...Z"); returns (New York date, "HH:MM:SS")."""
    t = datetime.datetime.strptime(acc[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc)
    t = t.astimezone(NY)
    return t.date().isoformat(), t.strftime("%H:%M:%S")


def rows_of(block):
    out = []
    for form, fd, acc, items in zip(block["form"], block["filingDate"], block["acceptanceDateTime"], block["items"]):
        if form == "8-K" and "2.02" in (items or "").split(","):
            out.append(list(ny_time(acc)))
    return out


def main(argv=None):
    """Default: the top-100 list from 2021-09-01 to ROOT/sec/earnings.json. Options (batch 27):
    --since YYYY-MM-DD, --out FILE (in ROOT/sec), and symbols after the options replace the list."""
    args = list(sys.argv[1:] if argv is None else argv)
    since, out_name = "2021-09-01", "earnings.json"
    while args and args[0].startswith("--"):
        flag, val = args.pop(0), args.pop(0)
        if flag == "--since":
            since = val
        elif flag == "--out":
            out_name = os.path.basename(val)
    if "@" not in UA:
        sys.exit("Set SEC_USER_AGENT to a name and contact email (SEC policy). Not stored anywhere.")
    os.makedirs(os.path.join(ROOT, "sec"), exist_ok=True)
    if args:
        syms = sorted(set(args))
    else:
        top = json.load(open(os.path.join(ROOT, "top100_by_day.json")))
        syms = sorted({s for v in top.values() for s in v})
    tick = get("https://www.sec.gov/files/company_tickers.json")
    cik = {}
    for v in tick.values():
        cik.setdefault(v["ticker"].upper().replace("-", "."), v["cik_str"])
    out, missing = {}, []
    for n, s in enumerate(syms):
        c = cik.get(s.upper().replace("-", "."))
        if c is None:
            missing.append(s)
            continue
        sub = get("https://data.sec.gov/submissions/CIK%010d.json" % c)
        if not sub:
            missing.append(s)
            continue
        rows = rows_of(sub["filings"]["recent"])
        oldest = min(sub["filings"]["recent"]["filingDate"] or ["9999"])
        if oldest > since:
            for f in sub["filings"].get("files", []):
                if f.get("filingTo", "9999") < since:
                    continue
                more = get("https://data.sec.gov/submissions/" + f["name"])
                if more:
                    rows += rows_of(more)
        out[s] = sorted({tuple(r) for r in rows if r[0] >= since})
        if n % 25 == 0:
            print("%d/%d %s %d releases" % (n, len(syms), s, len(out[s])), flush=True)
    json.dump(out, open(os.path.join(ROOT, "sec", out_name), "w"))
    print("symbols %d, with CIK %d, missing %d: %s" % (len(syms), len(out), len(missing), " ".join(missing)))


if __name__ == "__main__":
    main()
