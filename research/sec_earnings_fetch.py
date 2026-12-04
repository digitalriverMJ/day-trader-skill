"""Earnings dates from SEC EDGAR for every stock on the no-hindsight top-100 list (ROOT/top100_by_day.json).
An earnings release = an 8-K with Item 2.02 (Results of Operations). Writes ROOT/sec/earnings.json:
{symbol: [[filing date, acceptance time "HH:MM:SS"], ...]}. Research only.

SEC requires every automated request to name a contact (https://www.sec.gov/os/accessing-edgar-data).
The contact is read from the SEC_USER_AGENT environment variable at run time and is never written to
any file. Requests are paced well under SEC's 10-a-second limit.
Known gaps: company_tickers.json lists only CURRENT tickers, so delisted or renamed names are missing
(the script prints them), and a reused ticker maps to today's company.
"""
import json
import os
import sys
import time
import urllib.request

ROOT = os.environ.get("RESEARCH_DATA", os.path.join("trader", "research"))
UA = os.environ.get("SEC_USER_AGENT", "").strip()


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


def rows_of(block):
    out = []
    for form, fd, acc, items in zip(block["form"], block["filingDate"], block["acceptanceDateTime"], block["items"]):
        if form == "8-K" and "2.02" in (items or "").split(","):
            out.append([fd, acc[11:19]])
    return out


def main():
    if "@" not in UA:
        sys.exit("Set SEC_USER_AGENT to a name and contact email (SEC policy). Not stored anywhere.")
    os.makedirs(os.path.join(ROOT, "sec"), exist_ok=True)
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
        if oldest > "2021-09-01":
            for f in sub["filings"].get("files", []):
                if f.get("filingTo", "9999") < "2021-09-01":
                    continue
                more = get("https://data.sec.gov/submissions/" + f["name"])
                if more:
                    rows += rows_of(more)
        out[s] = sorted({tuple(r) for r in rows if r[0] >= "2021-09-01"})
        if n % 25 == 0:
            print("%d/%d %s %d releases" % (n, len(syms), s, len(out[s])), flush=True)
    json.dump(out, open(os.path.join(ROOT, "sec", "earnings.json"), "w"))
    print("symbols %d, with CIK %d, missing %d: %s" % (len(syms), len(out), len(missing), " ".join(missing)))


if __name__ == "__main__":
    main()
