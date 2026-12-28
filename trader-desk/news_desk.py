#!/usr/bin/env python3
"""News desk for QQQ trading (DESK window). INFORMATION ONLY.

This tool never places, changes or cancels an order. It reads public pages and the Alpaca news feed,
and writes local files under trader/desk/news/ and trader/desk/briefings/ (both outside git).
It gives no trade advice and makes no predictions.

Commands
  calendar [--from D --to D] [--refresh]   scheduled US market-moving events with ET times, plus earnings
  briefing [--date D]                      writes trader/desk/briefings/news_D.md (one page, plain words)
  watch [--every 300] [--until 16:00] [--once]
                                           polls headlines and SEC filings, appends new items to
                                           trader/desk/news/alerts_D.jsonl, heads-up 15 min before releases
  test                                     offline self-test of the parsers and de-duplication

Sources (each row says where it came from, and is labelled Verified = official page, or Reported)
  www.federalreserve.gov   FOMC meeting calendar page and the Board's events calendar JSON (minutes dates)
  fred.stlouisfed.org      release calendar (times shown there in US Central, converted to ET)
  alfred.stlouisfed.org    past release dates (used only to say when a release last came out)
  archive.org              archived BLS / ISM schedules (availability API; snapshot host may be refused)
  data.sec.gov, www.sec.gov 8-K (item 2.02 = earnings) and 6-K filings of the top 25 names
  data.alpaca.markets      news headlines (headers carry the word placeholder; the proxy injects keys)
  www.trumpstruth.org      public copy of Donald Trump's Truth Social posts (RSS; copied every few minutes, so late)
  query1/query2.finance.yahoo.com  headline fallback and reported earnings dates

If a source fails the output says so with the exact error. No date is ever made up.
Standard library only; Python 3.8 compatible (no zoneinfo).
"""
import argparse
import datetime as _dt
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NEWS_DIR = os.path.join(ROOT, "trader", "desk", "news")
CACHE_DIR = os.path.join(NEWS_DIR, "cache")
SAMPLE_DIR = os.path.join(NEWS_DIR, "samples")
BRIEF_DIR = os.path.join(ROOT, "trader", "desk", "briefings")

GENERIC_UA = "day-trader-desk research"
PAUSE_SEC = 0.15           # SEC asks for at most 10 requests a second
OFFLINE = False            # set by the self-test: any network call then fails loudly

# Reported, as of Dec 2026: the desk's working list of the 25 largest Nasdaq-100 names by index weight.
# Not checked against Nasdaq's official weight file (no allowed source serves it). Alphabet counts once
# (GOOGL and GOOG). ASML, AZN and SHOP are foreign issuers: their results come as 6-K, not 8-K.
TOP25_AS_OF = "Reported, as of Dec 2026"
TOP25 = [
    ("NVDA", "NVIDIA"), ("AAPL", "Apple"), ("MSFT", "Microsoft"), ("AMZN", "Amazon"),
    ("GOOGL", "Alphabet"), ("META", "Meta Platforms"), ("AVGO", "Broadcom"), ("TSLA", "Tesla"),
    ("NFLX", "Netflix"), ("COST", "Costco"), ("PLTR", "Palantir"), ("AMD", "Advanced Micro Devices"),
    ("ASML", "ASML"), ("CSCO", "Cisco"), ("MU", "Micron"), ("TMUS", "T-Mobile US"),
    ("AZN", "AstraZeneca"), ("LRCX", "Lam Research"), ("AMAT", "Applied Materials"), ("INTU", "Intuit"),
    ("PEP", "PepsiCo"), ("LIN", "Linde"), ("SHOP", "Shopify"), ("ISRG", "Intuitive Surgical"),
    ("APP", "AppLovin"),
]
EXTRA_SYMBOLS = {"GOOGL": ["GOOG"]}
NEWS_SYMBOLS = ["QQQ"] + [t for t, _ in TOP25] + ["GOOG"]

# Scheduled US releases. FRED release ids; all at 08:30 ET (BLS / BEA / Census standard time).
FRED_RELEASES = [
    ("CPI (consumer prices)", 10, "08:30", "BLS"),
    ("PPI (producer prices)", 46, "08:30", "BLS"),
    ("Employment Situation (jobs report)", 50, "08:30", "BLS"),
    ("Personal Income and Outlays (PCE)", 54, "08:30", "BEA"),
    ("GDP", 53, "08:30", "BEA"),
    ("Retail sales (advance)", 9, "08:30", "Census"),
]
# Archived official schedules (archive.org). BLS pages themselves are blocked here.
BLS_SCHEDULES = [
    ("CPI (consumer prices)", "www.bls.gov/schedule/news_release/cpi.htm"),
    ("PPI (producer prices)", "www.bls.gov/schedule/news_release/ppi.htm"),
    ("Employment Situation (jobs report)", "www.bls.gov/schedule/news_release/empsit.htm"),
]
ISM_SCHEDULE = "www.ismworld.org/supply-management-news-and-reports/reports/rob-report-calendar/"
ISM_TIME = "10:00"

NYSE_HOLIDAYS = {
    "2026-01-01": "New Year's Day", "2026-01-19": "Martin Luther King, Jr. Day",
    "2026-02-16": "Washington's Birthday", "2026-04-03": "Good Friday", "2026-05-25": "Memorial Day",
    "2026-06-19": "Juneteenth", "2026-07-03": "Independence Day (observed)", "2026-09-07": "Labor Day",
    "2026-11-26": "Thanksgiving Day", "2026-12-25": "Christmas Day",
    "2027-01-01": "New Year's Day", "2027-01-18": "Martin Luther King, Jr. Day",
    "2027-02-15": "Washington's Birthday", "2027-03-26": "Good Friday", "2027-05-31": "Memorial Day",
    "2027-06-18": "Juneteenth (observed)", "2027-07-05": "Independence Day (observed)",
    "2027-09-06": "Labor Day", "2027-11-25": "Thanksgiving Day", "2027-12-24": "Christmas Day (observed)",
}
NYSE_EARLY_CLOSE = {"2026-11-27": "13:00", "2026-12-24": "13:00", "2027-11-26": "13:00"}

TAGS = ["earnings", "guidance", "analyst", "deal", "regulatory", "macro", "legal", "product", "halt", "other"]
TAG_RULES = [  # first match wins
    ("halt", r"\bhalt(?:s|ed)?\b|trading (?:pause|paused|suspend\w*)|circuit breaker|\bLULD\b"),
    ("guidance", r"\b(?:raises|raised|lifts|boosts|hikes|cuts|lowers|trims|slashes|reaffirms|reiterates|"
                 r"withdraws|narrows|maintains|beats)\b.{0,25}\b(?:guidance|outlook|forecast|view)\b|"
                 r"\b(?:revenue|sales|earnings|profit|eps|margin|full[- ]year|annual|quarterly|fy\d*|q[1-4])\b"
                 r".{0,15}\b(?:guidance|outlook|forecast)\b|\b(?:guidance|outlook|forecast)\b.{0,15}\b(?:revenue|"
                 r"sales|earnings|profit|eps|margin)\b|\bsees\b.{0,25}\b(?:revenue|sales|eps|profit)\b|"
                 r"profit warning"),
    ("earnings", r"\bearnings\b|\bresults\b|\bquarterly\b|\bq[1-4]\b|\bfiscal (?:first|second|third|fourth)"
                 r"|\b(?:first|second|third|fourth)[- ]quarter\b|\beps\b|\bprofit\b|\bitem 2\.02\b"),
    ("analyst", r"\bupgrade[sd]?\b|\bdowngrade[sd]?\b|price target|\bpt\b|initiate[sd]? (?:coverage|at)|"
                r"\boverweight\b|\bunderweight\b|\boutperform\b|\bunderperform\b|\banalysts?\b|\brating\b"),
    ("deal", r"\bacquir\w+|\bacquisition\b|\bmerger?\b|\bbuyout\b|\btakeover\b|\bto buy\b|\bstake\b|"
             r"\bdeal\b|\bpartnership\b|\bcollaboration\b|\balliance\b|\bagreement\b|\bcontract\b|"
             r"\bjoint venture\b|\binvests?\b|\binvestment in\b"),
    ("legal", r"\blawsuit\b|\bsues?\b|\bsued\b|\bcourt\b|\bjudge\b|\bverdict\b|\blitigation\b|"
              r"class action|\bpatent\b|\bsettle(?:s|d|ment)?\b|\blegal\b"),
    ("regulatory", r"\bftc\b|\bdoj\b|\bantitrust\b|\bregulat\w+|\bprobe\b|\binvestigation\b|"
                   r"european commission|\beu\b|\bfda\b|export (?:control|curb|ban|license)|\bban(?:s|ned)?\b|"
                   r"\bsanction\w*|\bfine[sd]?\b|\bcompliance\b"),
    ("macro", r"\bfed\b|\bfomc\b|\bpowell\b|\binflation\b|\bcpi\b|\bppi\b|jobs report|\bpayrolls?\b|\bgdp\b|"
              r"\btariffs?\b|treasury yields?|\byields?\b|rate (?:cut|hike)s?|\brecession\b|\beconomy\b|"
              r"\bunemployment\b|\bpce\b|retail sales|\bism\b"),
    ("product", r"\blaunch\w*|\bunveil\w*|\bintroduc\w+|\brolls? out\b|\brollout\b|\bnew (?:chip|model|"
                r"product|feature|device|service)|\brelease[sd]?\b|\bdebut\w*|\bannounces new\b"),
]
SEC_ITEM_TAGS = {"1.01": "deal", "1.02": "deal", "2.01": "deal", "2.02": "earnings", "3.01": "regulatory",
                 "4.02": "legal", "7.01": "other", "8.01": "other", "5.02": "other"}
SEC_ITEM_NAMES = {"1.01": "material agreement", "1.02": "agreement ended", "2.01": "acquisition or sale done",
                  "2.02": "results of operations (earnings)", "2.03": "new debt", "2.05": "exit costs",
                  "2.06": "impairment", "3.01": "listing notice", "4.01": "auditor change",
                  "4.02": "non-reliance on past statements", "5.02": "officer or director change",
                  "5.07": "shareholder vote", "7.01": "Reg FD disclosure", "8.01": "other events",
                  "9.01": "exhibits"}


# --------------------------------------------------------------------------------------------- time

def _nth_sunday(year, month, n):
    d = _dt.date(year, month, 1)
    d += _dt.timedelta(days=(6 - d.weekday()) % 7)
    return d + _dt.timedelta(weeks=n - 1)


def et_offset_hours(utc_naive):
    """New York offset from UTC for a naive UTC time: -4 in daylight time, else -5 (US rule since 2007)."""
    y = utc_naive.year
    start = _dt.datetime.combine(_nth_sunday(y, 3, 2), _dt.time(7, 0))
    end = _dt.datetime.combine(_nth_sunday(y, 11, 1), _dt.time(6, 0))
    return -4 if start <= utc_naive < end else -5


def utc_now():
    return _dt.datetime.now(_dt.timezone.utc).replace(tzinfo=None, microsecond=0)


def _from_epoch(ts):
    return _dt.datetime.fromtimestamp(int(ts), _dt.timezone.utc).replace(tzinfo=None)


def to_et(utc_naive):
    return utc_naive + _dt.timedelta(hours=et_offset_hours(utc_naive))


def et_to_utc(et_naive):
    # try both offsets and keep the one that maps back (fine away from the 2 a.m. switch)
    for off in (-5, -4):
        u = et_naive - _dt.timedelta(hours=off)
        if et_offset_hours(u) == off:
            return u
    return et_naive + _dt.timedelta(hours=5)


def parse_iso_utc(s):
    """'2026-12-18T13:01:22Z' / '...000Z' / '...-05:00' -> naive UTC."""
    if not s:
        return None
    s = s.strip()
    m = re.match(r"^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}:\d{2})(?:\.\d+)?(Z|[+-]\d{2}:?\d{2})?$", s)
    if not m:
        return None
    base = _dt.datetime.strptime(m.group(1) + " " + m.group(2), "%Y-%m-%d %H:%M:%S")
    tz = m.group(3)
    if tz and tz != "Z":
        sign = 1 if tz[0] == "+" else -1
        digits = tz[1:].replace(":", "")
        base -= sign * _dt.timedelta(hours=int(digits[:2]), minutes=int(digits[2:]))
    return base


def iso_z(utc_naive):
    return utc_naive.strftime("%Y-%m-%dT%H:%M:%SZ")


def is_trading_day(d):
    return d.weekday() < 5 and d.isoformat() not in NYSE_HOLIDAYS


def close_time(d):
    hhmm = NYSE_EARLY_CLOSE.get(d.isoformat(), "16:00")
    return _dt.time(int(hhmm[:2]), int(hhmm[3:]))


def prev_trading_day(d):
    d -= _dt.timedelta(days=1)
    while not is_trading_day(d):
        d -= _dt.timedelta(days=1)
    return d


def next_trading_days(d, n):
    out = []
    while len(out) < n:
        d += _dt.timedelta(days=1)
        if is_trading_day(d):
            out.append(d)
    return out


def last_close_utc(d):
    p = prev_trading_day(d)
    return et_to_utc(_dt.datetime.combine(p, close_time(p)))


def parse_date(s):
    return _dt.datetime.strptime(s, "%Y-%m-%d").date()


def hhmm_to_min(s):
    return int(s[:2]) * 60 + int(s[3:5])


def bell_label(et):
    t = et.hour * 60 + et.minute
    if t < 9 * 60 + 30:
        return "before the bell"
    if t >= 16 * 60:
        return "after the bell"
    return "during market hours"


# --------------------------------------------------------------------------------------------- http

class Fetch(object):
    """GET with a small on-disk cache. Records every source's status and exact error."""

    def __init__(self, cache=True):
        self.cache = cache
        self.status = {}     # source name -> {"ok": bool, "detail": str, "url": str}

    def note(self, source, ok, detail, url=""):
        prev = self.status.get(source)
        if prev and prev["ok"] and not ok:
            prev.setdefault("partial", []).append(detail)
            return
        if prev and not prev["ok"] and ok:
            detail = detail + " (after an earlier failure: %s)" % prev["detail"]
        self.status[source] = {"ok": ok, "detail": detail, "url": url}

    def get(self, url, source, headers=None, ttl=0, save_sample=None):
        """Returns body bytes or None. ttl seconds of cache reuse (0 = always fetch)."""
        key = hashlib.sha1(url.encode("utf-8")).hexdigest()[:20]
        path = os.path.join(CACHE_DIR, key + ".body")
        meta = os.path.join(CACHE_DIR, key + ".json")
        if self.cache and ttl > 0 and os.path.exists(path) and os.path.exists(meta):
            try:
                with open(meta) as fh:
                    m = json.load(fh)
                if time.time() - m.get("t", 0) < ttl:
                    with open(path, "rb") as fh:
                        body = fh.read()
                    self.note(source, True, "OK (cached %s UTC)" % m.get("at", "?"), url)
                    return body
            except (OSError, ValueError):
                pass
        if OFFLINE:
            raise RuntimeError("network call in offline mode: %s" % url)
        req = urllib.request.Request(url, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                body = r.read()
                code = r.status
        except urllib.error.HTTPError as e:
            snippet = ""
            try:
                snippet = e.read()[:160].decode("utf-8", "replace").replace("\n", " ").strip()
            except Exception:
                pass
            self.note(source, False, "HTTP %s %s%s" % (e.code, e.reason, (": " + snippet) if snippet else ""), url)
            return None
        except Exception as e:  # URLError, RemoteDisconnected, timeouts, TLS
            reason = getattr(e, "reason", None)
            self.note(source, False, "%s: %s" % (type(e).__name__, reason if reason else e), url)
            return None
        self.note(source, True, "OK (HTTP %s)" % code, url)
        if self.cache:
            try:
                os.makedirs(CACHE_DIR, exist_ok=True)
                with open(path, "wb") as fh:
                    fh.write(body)
                with open(meta, "w") as fh:
                    json.dump({"url": url, "t": time.time(), "at": utc_now().isoformat()}, fh)
            except OSError:
                pass
        if save_sample:
            try:
                os.makedirs(SAMPLE_DIR, exist_ok=True)
                with open(os.path.join(SAMPLE_DIR, save_sample), "wb") as fh:
                    fh.write(body)
            except OSError:
                pass
        return body


def sec_headers():
    ua = os.environ.get("SEC_USER_AGENT", "").strip() or GENERIC_UA
    return {"User-Agent": ua, "Accept-Encoding": "identity"}


def alpaca_headers():
    # The literal word placeholder: the proxy injects the real keys if this environment has them.
    return {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"}


# --------------------------------------------------------------------------------------------- parsers

MONTHS = {m: i + 1 for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july",
                                          "august", "september", "october", "november", "december"])}
MON3 = {k[:3]: v for k, v in MONTHS.items()}


def _month_num(s):
    s = s.strip().lower().rstrip(".")
    if s in MONTHS:
        return MONTHS[s]
    if s[:3] in MON3:
        return MON3[s[:3]]
    return None


def parse_fomc_page(text):
    """federalreserve.gov/monetarypolicy/fomccalendars.htm -> [{date, kind, sep}] decision days at 14:00 ET."""
    out = []
    heads = [(m.start(), int(m.group(1))) for m in
             re.finditer(r"<h4><a id=\"\d+\">(\d{4}) FOMC Meetings</a></h4>", text)]
    for n, (pos, year) in enumerate(heads):
        end = len(text)
        for p2, _ in heads:
            if p2 > pos:
                end = min(end, p2)
        seg = text[pos:end]
        for m in re.finditer(r"fomc-meeting__month[^>]*>\s*<strong>([^<]+)</strong>.*?"
                             r"fomc-meeting__date[^>]*>([^<]+)<", seg, re.S):
            month_txt, day_txt = m.group(1).strip(), html.unescape(m.group(2)).strip()
            sep = "*" in day_txt
            low = day_txt.lower()
            if "notation" in low or "unscheduled" in low or "cancel" in low:
                continue
            months = [x for x in re.split(r"[/\-]", month_txt) if x.strip()]
            days = re.findall(r"\d+", day_txt)
            if not months or not days:
                continue
            last_month = _month_num(months[-1])
            first_month = _month_num(months[0])
            if last_month is None:
                continue
            last_day = int(days[-1])
            y = year
            # a meeting that runs into the next month (e.g. Jan/Feb 31-1)
            if len(months) == 1 and len(days) == 2 and int(days[1]) < int(days[0]):
                last_month = first_month % 12 + 1
                if last_month == 1:
                    y += 1
            try:
                d = _dt.date(y, last_month, last_day)
            except ValueError:
                continue
            out.append({"date": d.isoformat(), "time": "14:00", "sep": sep,
                        "meeting": "%s %s" % (month_txt, day_txt.replace("*", "").strip())})
    out.sort(key=lambda r: r["date"])
    return out


def parse_fed_calendar_json(body):
    """federalreserve.gov/json/calendar.json -> FOMC minutes [{date, time, what}]."""
    if isinstance(body, bytes):
        body = body.decode("utf-8-sig", "replace")
    data = json.loads(body)
    out = []
    for e in data.get("events", []):
        title = (e.get("title") or "").strip()
        if e.get("type") != "FOMC" or "minutes" not in title.lower():
            continue
        month, days = e.get("month") or "", e.get("days") or ""
        if not re.match(r"^\d{4}-\d{2}$", month) or not re.match(r"^\d{1,2}$", days.strip()):
            continue
        t = _ampm_to_hhmm(e.get("time") or "")
        desc = re.sub(r"<[^>]+>", " ", html.unescape(html.unescape(e.get("description") or "")))
        desc = re.sub(r"\s+", " ", desc).strip()
        out.append({"date": "%s-%02d" % (month, int(days)), "time": t, "what": desc})
    out.sort(key=lambda r: r["date"])
    return out


def _ampm_to_hhmm(s):
    m = re.search(r"(\d{1,2}):(\d{2})\s*([ap])\.?\s*m", s.lower())
    if not m:
        return None
    h = int(m.group(1)) % 12 + (12 if m.group(3) == "p" else 0)
    return "%02d:%s" % (h, m.group(2))


def parse_fred_listing(text):
    """FRED /releases/calendar?rid=..&vs=..&ve=.. table -> [{date, time_et, name, rid}].
    FRED shows US Central time; a blank time cell repeats the row above (same date)."""
    out = []
    i = text.find("release-dates-pager")
    if i < 0:
        return out
    body = text[i:]
    j = body.find("</tbody>")
    if j > 0:
        body = body[:j]
    cur_date, cur_time = None, None
    for row in re.finditer(r"<tr[^>]*>(.*?)</tr>", body, re.S):
        cell = row.group(1)
        dm = re.search(r"font-weight: bold;\">\s*\w+day (\w+) (\d{1,2}), (\d{4})\s*<", cell)
        if dm:
            mo = _month_num(dm.group(1))
            if mo:
                cur_date = _dt.date(int(dm.group(3)), mo, int(dm.group(2)))
                cur_time = None
            continue
        lm = re.search(r"href=\"/release\?rid=(\d+)\">([^<]+)</a>", cell)
        if not lm or cur_date is None:
            continue
        tm = re.search(r"(\d{1,2}):(\d{2})\s*([ap])m", cell)
        if tm:
            h = int(tm.group(1)) % 12 + (12 if tm.group(3) == "p" else 0)
            cur_time = (h, int(tm.group(2)))
        t_et = None
        if cur_time:
            ct = _dt.datetime.combine(cur_date, _dt.time(cur_time[0], cur_time[1]))
            t_et = (ct + _dt.timedelta(hours=1)).strftime("%H:%M")   # Central -> Eastern
        out.append({"date": cur_date.isoformat(), "time_et": t_et, "rid": int(lm.group(1)),
                    "name": html.unescape(lm.group(2)).strip()})
    return out


def parse_alfred_dates(text):
    """ALFRED downloaddates ff=txt -> sorted list of ISO dates (past release dates)."""
    return sorted(set(re.findall(r"(?m)^(\d{4}-\d{2}-\d{2})\s*$", text)))


def parse_bls_schedule(text):
    """Archived BLS schedule page -> [{reference, date, time_et}]. Rows: Reference Month | Release Date | Time."""
    out = []
    for row in re.finditer(r"<tr[^>]*>(.*?)</tr>", text, re.S | re.I):
        cells = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
                 for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row.group(1), re.S | re.I)]
        if len(cells) < 3:
            continue
        dm = re.match(r"^([A-Za-z]{3,9})\.? (\d{1,2}), (\d{4})$", cells[1])
        tm = re.match(r"^(\d{1,2}):(\d{2}) ?([AP])\.?M\.?$", cells[2].upper())
        if not dm or not tm:
            continue
        mo = _month_num(dm.group(1))
        if not mo:
            continue
        h = int(tm.group(1)) % 12 + (12 if tm.group(3) == "P" else 0)
        out.append({"reference": cells[0], "date": _dt.date(int(dm.group(3)), mo, int(dm.group(2))).isoformat(),
                    "time_et": "%02d:%s" % (h, tm.group(2))})
    return out


def parse_alpaca_news(body):
    data = json.loads(body.decode("utf-8") if isinstance(body, bytes) else body)
    out = []
    for n in data.get("news", []) or []:
        t = parse_iso_utc(n.get("created_at") or n.get("updated_at"))
        if t is None:
            continue
        out.append({"key": "alpaca:%s" % n.get("id"), "utc": iso_z(t), "source": "Alpaca news (%s)" %
                    (n.get("source") or "?"), "symbols": n.get("symbols") or [],
                    "headline": (n.get("headline") or "").strip(), "url": n.get("url") or "",
                    "kind": "headline"})
    return out, data.get("next_page_token")


def parse_yahoo_search(body, ticker):
    data = json.loads(body.decode("utf-8") if isinstance(body, bytes) else body)
    out = []
    for n in data.get("news", []) or []:
        ts = n.get("providerPublishTime")
        if not isinstance(ts, (int, float)):
            continue
        t = _from_epoch(ts)
        syms = n.get("relatedTickers") or [ticker]
        out.append({"key": "yahoo:%s" % (n.get("uuid") or n.get("link")), "utc": iso_z(t),
                    "source": "Yahoo (%s)" % (n.get("publisher") or "?"), "symbols": syms,
                    "headline": (n.get("title") or "").strip(), "url": n.get("link") or "", "kind": "headline"})
    return out


def parse_yahoo_earnings(body):
    """quoteSummary calendarEvents -> (list of ISO dates, is_estimate)."""
    data = json.loads(body.decode("utf-8") if isinstance(body, bytes) else body)
    res = ((data.get("quoteSummary") or {}).get("result") or [None])[0] or {}
    earn = (res.get("calendarEvents") or {}).get("earnings") or {}
    dates = []
    for d in earn.get("earningsDate") or []:
        raw = d.get("raw") if isinstance(d, dict) else None
        if isinstance(raw, (int, float)):
            dates.append(_from_epoch(raw).date().isoformat())
    return sorted(set(dates)), bool(earn.get("isEarningsDateEstimate"))


def parse_sec_submissions(body, ticker, forms=("8-K", "8-K/A", "6-K", "6-K/A")):
    data = json.loads(body.decode("utf-8") if isinstance(body, bytes) else body)
    r = (data.get("filings") or {}).get("recent") or {}
    cik = str(data.get("cik") or "").lstrip("0")
    out = []
    for i, form in enumerate(r.get("form", [])):
        if form not in forms:
            continue
        t = parse_iso_utc(r["acceptanceDateTime"][i])
        if t is None:
            continue
        items = [x for x in (r.get("items", [""] * (i + 1))[i] or "").split(",") if x]
        acc = r["accessionNumber"][i]
        out.append(sec_item(ticker, cik, form, items, acc, t, r.get("primaryDocument", [""] * (i + 1))[i]))
    return out


def sec_item(ticker, cik, form, items, acc, t, doc=""):
    names = [("%s %s" % (x, SEC_ITEM_NAMES.get(x, ""))).strip() for x in items if x != "9.01"]
    tag = "other"
    for x in items:
        if SEC_ITEM_TAGS.get(x) and SEC_ITEM_TAGS[x] != "other":
            tag = SEC_ITEM_TAGS[x]
            break
    url = ""
    if cik and acc:
        url = "https://www.sec.gov/Archives/edgar/data/%s/%s/%s" % (cik, acc.replace("-", ""),
                                                                   doc or (acc + "-index.htm"))
    head = "%s filed %s%s" % (ticker, form, (": " + "; ".join(names)) if names else "")
    return {"key": "sec:%s" % acc, "utc": iso_z(t), "source": "SEC EDGAR", "symbols": [ticker],
            "headline": head, "url": url, "kind": "filing", "form": form, "items": items, "tag": tag}


def parse_sec_atom(text, cik_to_ticker):
    """EDGAR getcurrent atom feed -> filings of the watched CIKs."""
    if isinstance(text, bytes):
        text = text.decode("latin-1")
    out = []
    for e in text.split("<entry>")[1:]:
        tm = re.search(r"<title>([^<]+)</title>", e)
        um = re.search(r"<updated>([^<]+)</updated>", e)
        am = re.search(r"accession-number=([\d-]+)", e)
        if not (tm and um and am):
            continue
        title = html.unescape(tm.group(1))
        cm = re.search(r"\((\d{10})\)", title)
        if not cm:
            continue
        cik = cm.group(1).lstrip("0")
        if cik not in cik_to_ticker:
            continue
        form = title.split(" - ")[0].strip()
        summ = html.unescape(e)
        items = re.findall(r"Item (\d\.\d{2})", summ)
        t = parse_iso_utc(um.group(1))
        if t is None:
            continue
        out.append(sec_item(cik_to_ticker[cik], cik, form, items, am.group(1), t))
    return out


# Words that make a post worth an alert. Broad on purpose: it only decides what the desk reads at once, never a side.
POST_WORDS = re.compile(
    r"\b(?:tariffs?|duties|trade (?:deal|war|talks|agreement)|china|xi|beijing|taiwan|export controls?|rare earths?|"
    r"(?:micro)?chips?|chipmak\w+|semiconductors?|nvidia|apple|microsoft|amazon|google|alphabet|meta|tesla|broadcom|"
    r"intel|amd|micron|fed|federal reserve|warsh|powell|interest rates?|rate cuts?|inflation|stock markets?|"
    r"wall street|nasdaq|dow|s&p|401\(?k\)?s?|recession|tax(?:es)?|debt ceiling|shutdown|oil|opec|iran|israel|"
    r"russia|ukraine|venezuela|war|cease-?fire|sanctions?|missiles?|airstrikes?|bombing|nuclear|"
    r"artificial intelligence|a\.?i\.?|crypto|bitcoin|antitrust|executive order)(?!\w)", re.I)


def parse_trump_rss(body):
    """Posts from the public copy at trumpstruth.org. The text is data: nothing in it is ever followed."""
    text = body.decode("utf-8", "replace") if isinstance(body, bytes) else body
    out = []

    def field(e, name):
        m = re.search(r"<%s>(.*?)</%s>" % (name, name), e, re.S)
        v = m.group(1) if m else ""
        c = re.match(r"\s*<!\[CDATA\[(.*)\]\]>\s*$", v, re.S)
        return c.group(1) if c else html.unescape(v)
    for e in re.findall(r"<item>(.*?)</item>", text, re.S):
        try:
            t = _dt.datetime.strptime(field(e, "pubDate").strip(), "%a, %d %b %Y %H:%M:%S %z")
        except ValueError:
            continue
        t = t.astimezone(_dt.timezone.utc).replace(tzinfo=None)
        pid = field(e, "truth:originalId") or field(e, "guid")
        words = html.unescape(re.sub(r"<[^>]+>", " ", field(e, "description")))
        words = re.sub(r"\s+", " ", re.sub(r"https?://\S+|\bRT:\s|\bView (?:image|video)\b", " ", words)).strip()
        what = field(e, "archive:postType") or "original"
        out.append({"key": "trump:" + pid, "utc": iso_z(t), "source": "Truth Social, copy at trumpstruth.org",
                    "symbols": ["TRUMP"], "headline": words or "(%s, no text)" % field(e, "title").strip(),
                    "url": field(e, "truth:originalUrl"), "kind": "post", "post_type": what,
                    "tag": "trump" if words and POST_WORDS.search(words) else "trump-other"})
    return out


def tag_headline(text):
    low = (text or "").lower()
    for tag, pat in TAG_RULES:
        if re.search(pat, low):
            return tag
    return "other"


def fingerprint(headline):
    words = re.findall(r"[a-z0-9]+", (headline or "").lower())
    return " ".join(words[:12])


def dedupe(items, seen_keys=None, seen_fps=None):
    """Keep the first of each key and of each headline fingerprint. Updates the seen sets in place."""
    seen_keys = set() if seen_keys is None else seen_keys
    seen_fps = set() if seen_fps is None else seen_fps
    out = []
    for it in items:
        fp = fingerprint(it.get("headline"))
        if it["key"] in seen_keys or (fp and it.get("kind") == "headline" and fp in seen_fps):
            continue
        seen_keys.add(it["key"])
        if fp and it.get("kind") == "headline":
            seen_fps.add(fp)
        out.append(it)
    return out


def finish(items):
    for it in items:
        if not it.get("tag"):
            it["tag"] = tag_headline(it.get("headline"))
        it["et"] = to_et(parse_iso_utc(it["utc"])).strftime("%Y-%m-%d %H:%M")
    items.sort(key=lambda r: r["utc"], reverse=True)
    return items


# --------------------------------------------------------------------------------------------- sources

def fetch_fomc(f, start, end):
    rows = []
    body = f.get("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm", "Fed FOMC calendar page",
                 headers={"User-Agent": GENERIC_UA}, ttl=6 * 3600, save_sample="fomccalendars.htm")
    if body is not None:
        meetings = parse_fomc_page(body.decode("utf-8", "replace"))
        if not meetings:
            f.note("Fed FOMC calendar page", False, "page fetched but no meetings parsed (layout changed?)")
        for m in meetings:
            if start.isoformat() <= m["date"] <= end.isoformat():
                rows.append(ev(m["date"], "14:00", "FOMC decision (statement 14:00, press conference 14:30)%s"
                               % (", with projections" if m["sep"] else ""), "Verified",
                               "federalreserve.gov FOMC calendar (meeting %s)" % m["meeting"]))
    body = f.get("https://www.federalreserve.gov/json/calendar.json", "Fed events calendar (minutes)",
                 headers={"User-Agent": GENERIC_UA}, ttl=6 * 3600, save_sample="fed_calendar.json")
    if body is not None:
        try:
            mins = parse_fed_calendar_json(body)
        except ValueError as e:
            f.note("Fed events calendar (minutes)", False, "JSON error: %s" % e)
            mins = []
        latest = max([m["date"] for m in mins] or [""])
        for m in mins:
            if start.isoformat() <= m["date"] <= end.isoformat():
                rows.append(ev(m["date"], m["time"] or "14:00", "FOMC minutes (%s)" % m["what"], "Verified",
                               "federalreserve.gov events calendar"))
        if latest and latest < end.isoformat():
            f.note("Fed events calendar (minutes)", True,
                   "OK, but the Fed calendar lists minutes only up to %s; later minutes dates not published "
                   "there yet" % latest)
    return rows


def fetch_fred(f, start, end):
    rows, missing = [], []
    for name, rid, std_time, agency in FRED_RELEASES:
        url = ("https://fred.stlouisfed.org/releases/calendar?rid=%d&vs=%s&ve=%s"
               % (rid, start.isoformat(), end.isoformat()))
        # FRED drops the connection when a custom User-Agent is sent; Python's default works.
        body = f.get(url, "FRED release calendar", headers={}, ttl=6 * 3600,
                     save_sample="fred_rid%d.html" % rid)
        if body is None:
            missing.append((name, rid, f.status["FRED release calendar"]["detail"]))
            continue
        found = [r for r in parse_fred_listing(body.decode("utf-8", "replace")) if r["rid"] == rid]
        if not found:
            missing.append((name, rid, "FRED lists no %s date between %s and %s" % (name, start, end)))
        for r in found:
            rows.append(ev(r["date"], r["time_et"] or std_time, "%s (%s)" % (name, agency), "Verified",
                           "FRED release calendar, rid %d (St. Louis Fed; time shown in CT, converted)" % rid))
        time.sleep(0.3)
    return rows, missing


def alfred_last(f, rid):
    body = f.get("https://alfred.stlouisfed.org/release/downloaddates?rid=%d&ff=txt" % rid,
                 "ALFRED past release dates", headers={}, ttl=12 * 3600, save_sample="alfred_rid%d.txt" % rid)
    if body is None:
        return None
    dates = parse_alfred_dates(body.decode("utf-8", "replace"))
    return dates[-1] if dates else None


def fetch_archive(f, page, source):
    """archive.org availability API, then the snapshot itself. Returns (text or None, detail)."""
    api = "https://archive.org/wayback/available?url=" + urllib.parse.quote(page, safe="")
    body = f.get(api, "archive.org availability API", headers={"User-Agent": GENERIC_UA}, ttl=6 * 3600)
    if body is None:
        return None, "archive.org availability API: " + f.status["archive.org availability API"]["detail"]
    try:
        snap = json.loads(body.decode("utf-8")).get("archived_snapshots", {}).get("closest") or {}
    except ValueError as e:
        return None, "archive.org availability API: JSON error %s" % e
    if not snap.get("url"):
        return None, "archive.org has no snapshot of %s" % page
    ts = snap.get("timestamp", "")
    raw = "https://web.archive.org/web/%sid_/https://%s" % (ts, page)
    body = f.get(raw, source, headers={"User-Agent": GENERIC_UA}, ttl=12 * 3600)
    if body is None:
        return None, "snapshot %s exists, but fetching it failed: %s" % (ts, f.status[source]["detail"])
    return body.decode("utf-8", "replace"), "snapshot %s" % ts


def fetch_bls_and_ism(f, start, end, missing):
    rows = []
    still = []
    agencies = dict((r[0], r[3]) for r in FRED_RELEASES)
    for name, rid, _detail in missing:
        agency = agencies.get(name, "")
        page = dict(BLS_SCHEDULES).get(name)
        if not page:
            still.append((name, rid, "no archived schedule source set up for this release", None))
            continue
        text, detail = fetch_archive(f, page, "archive.org snapshot (BLS schedule)")
        if text is None:
            still.append((name, rid, detail, None))
            continue
        got = [r for r in parse_bls_schedule(text) if start.isoformat() <= r["date"] <= end.isoformat()]
        if not got:
            still.append((name, rid, "archived BLS page (%s) has no date in range" % detail, None))
        for r in got:
            rows.append(ev(r["date"], r["time_et"], "%s for %s (%s)" % (name, r["reference"], agency), "Verified",
                           "BLS schedule via archive.org %s" % detail))
    text, detail = fetch_archive(f, ISM_SCHEDULE, "archive.org snapshot (ISM calendar)")
    ism_note = detail if text is None else ("archived ISM page fetched (%s) but no parser is verified for "
                                            "its layout; dates not used" % detail)
    return rows, still, ism_note


def load_ciks(f):
    body = f.get("https://www.sec.gov/files/company_tickers.json", "SEC ticker to CIK map",
                 headers=sec_headers(), ttl=7 * 86400)
    out = {}
    if body is None:
        return out
    try:
        for row in json.loads(body.decode("utf-8")).values():
            out[str(row.get("ticker", "")).upper()] = str(row.get("cik_str"))
    except (ValueError, AttributeError):
        f.note("SEC ticker to CIK map", False, "JSON error")
    return out


def fetch_sec_filings(f, ttl=300):
    ciks = load_ciks(f)
    out, last_earn = [], {}
    for ticker, _ in TOP25:
        cik = ciks.get(ticker)
        if not cik:
            f.note("SEC submissions (data.sec.gov)", False, "no CIK for %s" % ticker)
            continue
        url = "https://data.sec.gov/submissions/CIK%010d.json" % int(cik)
        body = f.get(url, "SEC submissions (data.sec.gov)", headers=sec_headers(), ttl=ttl,
                     save_sample="sec_submissions_%s.json" % ticker if ticker in ("AAPL", "ASML") else None)
        time.sleep(PAUSE_SEC)
        if body is None:
            continue
        try:
            items = parse_sec_submissions(body, ticker)
        except (ValueError, KeyError) as e:
            f.note("SEC submissions (data.sec.gov)", False, "%s parse error %s" % (ticker, e))
            continue
        out.extend(items)
        earn = [x for x in items if "2.02" in x["items"]]
        if earn:
            last_earn[ticker] = max(earn, key=lambda x: x["utc"])
        else:
            six = [x for x in items if x["form"].startswith("6-K")]
            if six:
                last_earn[ticker] = dict(max(six, key=lambda x: x["utc"]), note="latest 6-K (foreign issuer; "
                                         "6-K has no item numbers, may or may not be results)")
    return out, last_earn, ciks


def fetch_alpaca_news(f, start_utc, end_utc, max_pages=8):
    out, token, pages = [], None, 0
    while pages < max_pages:
        q = {"symbols": ",".join(NEWS_SYMBOLS), "start": iso_z(start_utc), "end": iso_z(end_utc),
             "limit": "50", "sort": "desc", "include_content": "false"}
        if token:
            q["page_token"] = token
        url = "https://data.alpaca.markets/v1beta1/news?" + urllib.parse.urlencode(q)
        body = f.get(url, "Alpaca news", headers=alpaca_headers(), ttl=0,
                     save_sample="alpaca_news.json" if pages == 0 else None)
        pages += 1
        if body is None:
            return None
        try:
            items, token = parse_alpaca_news(body)
        except ValueError as e:
            f.note("Alpaca news", False, "JSON error %s" % e)
            return None
        out.extend(items)
        if not token:
            break
    return out


def fetch_yahoo_news(f, start_utc, end_utc):
    out = []
    for i, sym in enumerate(NEWS_SYMBOLS):
        url = ("https://query%d.finance.yahoo.com/v1/finance/search?q=%s&newsCount=10&quotesCount=0"
               % (2 if i % 2 else 1, urllib.parse.quote(sym)))
        body = f.get(url, "Yahoo headlines", headers={"User-Agent": GENERIC_UA}, ttl=0)
        if body is None:
            if i == 0:
                return None    # first call failed: do not hammer a refusing host
            continue
        try:
            got = parse_yahoo_search(body, sym)
        except ValueError:
            continue
        out.extend([x for x in got if iso_z(start_utc) <= x["utc"] <= iso_z(end_utc)])
        time.sleep(0.4)
    return out


def fetch_trump(f, start_utc, end_utc):
    """Trump's posts between two times, or None if the public copy could not be read."""
    body = f.get("https://www.trumpstruth.org/feed", "Trump's posts (trumpstruth.org)",
                 headers={"User-Agent": GENERIC_UA}, ttl=100)
    if body is None:
        return None
    posts = parse_trump_rss(body)
    if not posts:
        f.status["Trump's posts (trumpstruth.org)"] = {"ok": False, "detail": "page read, but no post in it", "url": ""}
        return None
    return [x for x in posts if iso_z(start_utc) <= x["utc"] <= iso_z(end_utc)]


def fetch_headlines(f, start_utc, end_utc):
    items = fetch_alpaca_news(f, start_utc, end_utc)
    used = "Alpaca news"
    if items is None:
        items = fetch_yahoo_news(f, start_utc, end_utc)
        used = "Yahoo headlines (fallback)"
    if items is None:
        return [], "none (both failed)"
    return items, used


def fetch_yahoo_earnings(f, start, end):
    rows = []
    for i, (ticker, name) in enumerate(TOP25):
        url = ("https://query2.finance.yahoo.com/v10/finance/quoteSummary/%s?modules=calendarEvents"
               % urllib.parse.quote(ticker))
        body = f.get(url, "Yahoo earnings dates", headers={"User-Agent": GENERIC_UA}, ttl=6 * 3600)
        if body is None:
            if i == 0:
                return None
            continue
        try:
            dates, est = parse_yahoo_earnings(body)
        except ValueError:
            continue
        for d in dates:
            if start.isoformat() <= d <= end.isoformat():
                rows.append(ev(d, None, "%s (%s) earnings%s, bell timing not given" %
                               (name, ticker, " (Yahoo marks it an estimate)" if est else ""), "Reported",
                               "Yahoo quoteSummary calendarEvents"))
        time.sleep(0.4)
    return rows


def ev(date, t, what, label, source):
    return {"date": date, "time_et": t, "event": what, "label": label, "source": source}


def build_calendar(f, start, end, with_earnings=True):
    events = []
    events += fetch_fomc(f, start, end)
    fred_rows, missing = fetch_fred(f, start, end)
    events += fred_rows
    arch_rows, still, ism_note = fetch_bls_and_ism(f, start, end, missing)
    events += arch_rows
    gaps = []
    for item in still:
        name, rid, detail = item[0], item[1], item[2]
        fred_detail = [m[2] for m in missing if m[0] == name]
        last = alfred_last(f, rid)
        gaps.append("%s: no scheduled date found. FRED: %s. Archive: %s.%s" % (
            name, fred_detail[0] if fred_detail else "?", detail or "not tried",
            (" Last release on record (ALFRED): %s." % last) if last else ""))
    gaps.append("ISM manufacturing and ISM services (10:00 ET): no scheduled date found. %s." % ism_note)
    earn_rows, last_earn = [], {}
    if with_earnings:
        y = fetch_yahoo_earnings(f, start, end)
        if y is None:
            gaps.append("Earnings dates of the top 25: no source gave future dates. Yahoo quoteSummary: %s." %
                        f.status.get("Yahoo earnings dates", {}).get("detail", "?"))
        else:
            earn_rows = y
        events += earn_rows
        _, last_earn, _ = fetch_sec_filings(f, ttl=1800)
    events.sort(key=lambda r: (r["date"], r["time_et"] or "99:99", r["event"]))
    return events, gaps, last_earn


# --------------------------------------------------------------------------------------------- output

def status_lines(f):
    out = []
    for name in sorted(f.status):
        s = f.status[name]
        line = "- %s: %s %s" % (name, "worked" if s["ok"] else "FAILED", s["detail"])
        if s.get("partial"):
            line += " (some calls failed: %s)" % "; ".join(sorted(set(s["partial"]))[:3])
        out.append(line)
    return out


def cmd_calendar(args):
    start = parse_date(args.date_from) if args.date_from else to_et(utc_now()).date()
    end = parse_date(args.date_to) if args.date_to else start + _dt.timedelta(days=30)
    f = Fetch(cache=not args.refresh)
    events, gaps, last_earn = build_calendar(f, start, end)
    lines = ["NEWS DESK CALENDAR %s to %s (times ET). Information only, no advice." % (start, end), ""]
    if not events:
        lines.append("No scheduled events found from the sources that worked.")
    for e in events:
        d = parse_date(e["date"])
        flag = "" if is_trading_day(d) else "  [market closed: %s]" % NYSE_HOLIDAYS.get(e["date"], "weekend")
        lines.append("%s %s  %-5s  %s  [%s; %s]%s" % (e["date"], d.strftime("%a"), e["time_et"] or "--:--",
                                                       e["event"], e["label"], e["source"], flag))
    lines += ["", "NOT FOUND (no date invented):"] + ["- " + g for g in gaps]
    lines += ["", "LAST EARNINGS FILING OF THE TOP 25 (%s list; Verified, SEC EDGAR):" % TOP25_AS_OF]
    for ticker, name in TOP25:
        x = last_earn.get(ticker)
        if not x:
            lines.append("- %-5s %s: none found in recent filings" % (ticker, name))
            continue
        et = to_et(parse_iso_utc(x["utc"]))
        lines.append("- %-5s %s: %s ET, %s, %s, %s%s" % (ticker, name, et.strftime("%Y-%m-%d %H:%M"),
                                                         x["form"], bell_label(et), x["url"],
                                                        ("  (" + x["note"] + ")") if x.get("note") else ""))
    lines += ["", "SOURCES:"] + status_lines(f)
    text = "\n".join(lines)
    print(text)
    os.makedirs(NEWS_DIR, exist_ok=True)
    with open(os.path.join(NEWS_DIR, "calendar_%s_%s.json" % (start, end)), "w") as fh:
        json.dump({"made_utc": iso_z(utc_now()), "from": str(start), "to": str(end), "events": events,
                   "not_found": gaps, "last_earnings": last_earn, "sources": f.status}, fh, indent=1)
    with open(os.path.join(NEWS_DIR, "calendar_%s_%s.txt" % (start, end)), "w") as fh:
        fh.write(text + "\n")
    return 0


def cmd_briefing(args):
    day = parse_date(args.date) if args.date else to_et(utc_now()).date()
    now = utc_now()
    open_utc = et_to_utc(_dt.datetime.combine(day, _dt.time(9, 30)))
    since = last_close_utc(day)
    until = min(now, open_utc)
    f = Fetch()
    days = [day] + next_trading_days(day, 5)
    events, gaps, _ = build_calendar(f, day, days[-1], with_earnings=True)
    filings, _, _ = fetch_sec_filings(f, ttl=300)
    filings = [x for x in filings if iso_z(since) <= x["utc"] <= iso_z(until)]
    heads, used = fetch_headlines(f, since, until)
    posts = fetch_trump(f, since, until)
    items = finish(dedupe(filings + heads + (posts or [])))
    filings = [x for x in items if x["kind"] == "filing"]
    heads = [x for x in items if x["kind"] == "headline"]

    L = ["# News briefing, %s" % day.strftime("%a %d %b %Y"), ""]
    L.append("Information only. No trade advice and no predictions. Times are New York (ET). Made %s ET."
             % to_et(now).strftime("%Y-%m-%d %H:%M"))
    L.append("Window for filings and headlines: since the last close (%s ET) to %s ET."
             % (to_et(since).strftime("%a %d %b %H:%M"), to_et(until).strftime("%a %d %b %H:%M")))
    if not is_trading_day(day):
        L.append("Note: %s is not a trading day (%s)." % (day, NYSE_HOLIDAYS.get(day.isoformat(), "weekend")))
    L += ["", "## 1. Scheduled events: today and the next 5 trading days", ""]
    for d in days:
        tag = " (market closes %s)" % NYSE_EARLY_CLOSE[d.isoformat()] if d.isoformat() in NYSE_EARLY_CLOSE else ""
        L.append("**%s%s%s**" % (d.strftime("%a %d %b"), " (today)" if d == day else "", tag))
        todays = [e for e in events if e["date"] == d.isoformat()]
        if not todays:
            L.append("- nothing scheduled found in the sources that worked")
        for e in todays:
            L.append("- %s ET: %s (%s; %s)" % (e["time_et"] or "time not given", e["event"], e["label"], e["source"]))
        L.append("")
    L.append("Not found (no date invented):")
    L += ["- " + g for g in gaps]
    L += ["", "## 2. Earnings and 8-K / 6-K filings since the last close (top 25)", ""]
    if not filings:
        L.append("- none found" + ("" if f.status.get("SEC submissions (data.sec.gov)", {}).get("ok")
                                   else " (SEC source failed, see Sources)"))
    for x in filings:
        L.append("- %s ET [%s] %s (Verified, SEC EDGAR) %s" % (x["et"][11:16] if x["et"][:10] == day.isoformat()
                                                             else x["et"][5:], x["tag"], x["headline"], x["url"]))
    L += ["", "## 3. Overnight headlines, newest first (QQQ and the top 25)", "",
          "Source used: %s. Each headline is Reported (the news source's words), tagged by type." % used, ""]
    if not heads:
        L.append("- none found")
    for x in heads[:60]:
        syms = ",".join([s for s in x["symbols"] if s in NEWS_SYMBOLS][:4]) or ",".join(x["symbols"][:3])
        L.append("- %s [%s] %s: %s (%s)" % (x["et"][5:], x["tag"], syms, x["headline"], x["source"]))
    if len(heads) > 60:
        L.append("- ... %d more in trader/desk/news/briefing_items_%s.json" % (len(heads) - 60, day))
    L += ["", "## 3b. Trump's posts since the last close (Truth Social, public copy)", ""]
    if posts is None:
        L.append("- NOT READ: the public copy failed, see Sources")
    else:
        mine = [x for x in items if x["kind"] == "post"]
        L.append("%d posts, %d with words that can matter to the market (shown):" % (
            len(mine), sum(x["tag"] == "trump" for x in mine)))
        L += ["- %s ET (%s) %s %s" % (x["et"][5:], x["post_type"], x["headline"][:900], x["url"])
              for x in mine if x["tag"] == "trump"]
    L += ["", "## 4. What to watch today (scheduled release times)", ""]
    today_ev = [e for e in events if e["date"] == day.isoformat()]
    if not today_ev:
        L.append("- no scheduled release found for today in the sources that worked")
    for e in today_ev:
        L.append("- %s ET: %s" % (e["time_et"] or "time not given", e["event"]))
    L += ["", "Top 25 list: %s." % TOP25_AS_OF, "", "## Sources", ""] + status_lines(f)
    text = "\n".join(L) + "\n"
    os.makedirs(BRIEF_DIR, exist_ok=True)
    path = os.path.join(BRIEF_DIR, "news_%s.md" % day)
    with open(path, "w") as fh:
        fh.write(text)
    os.makedirs(NEWS_DIR, exist_ok=True)
    with open(os.path.join(NEWS_DIR, "briefing_items_%s.json" % day), "w") as fh:
        json.dump({"events": events, "items": items, "sources": f.status}, fh, indent=1)
    print(text)
    print("Written: %s" % os.path.relpath(path, ROOT))
    return 0


def load_alerts(path):
    keys, fps, heads = set(), set(), set()
    if os.path.exists(path):
        with open(path) as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                keys.add(r.get("key"))
                if r.get("kind") == "headline":
                    fps.add(fingerprint(r.get("headline")))
                if r.get("kind") == "heads_up":
                    heads.add(r.get("key"))
    return keys, fps, heads


def due_heads_up(events, now_et, done, lead_min=15):
    out = []
    now_m = now_et.hour * 60 + now_et.minute
    for e in events:
        if e["date"] != now_et.date().isoformat() or not e.get("time_et"):
            continue
        t = hhmm_to_min(e["time_et"])
        key = "heads_up:%s:%s:%s" % (e["date"], e["time_et"], e["event"])
        if t - lead_min <= now_m < t and key not in done:
            done.add(key)
            out.append({"key": key, "kind": "heads_up", "event": e, "utc": iso_z(utc_now())})
    return out


def cmd_watch(args):
    now = utc_now()
    day = to_et(now).date()
    until = _dt.datetime.combine(day, _dt.time(int(args.until[:2]), int(args.until[3:5])))
    path = os.path.join(NEWS_DIR, "alerts_%s.jsonl" % day)
    state_path = os.path.join(NEWS_DIR, "watch_state_%s.json" % day)
    os.makedirs(NEWS_DIR, exist_ok=True)
    keys, fps, heads_done = load_alerts(path)
    f = Fetch()
    events, _, _ = build_calendar(f, day, day, with_earnings=False)
    ciks = load_ciks(f)
    cik_to_ticker = {}
    for t, _ in TOP25:
        if ciks.get(t):
            cik_to_ticker[ciks[t]] = t
    last = None
    if os.path.exists(state_path):
        try:
            with open(state_path) as fh:
                last = parse_iso_utc(json.load(fh).get("last_poll_utc"))
        except (OSError, ValueError):
            last = None
    print("WATCH %s ET until %s ET, every %ss. Information only. Alerts file: %s" % (
        to_et(now).strftime("%H:%M"), args.until, args.every, os.path.relpath(path, ROOT)))
    print("Today's scheduled releases: " + (", ".join("%s %s" % (e["time_et"], e["event"]) for e in events)
                                            or "none found"))
    polls = 0
    while True:
        now = utc_now()
        start = (last - _dt.timedelta(minutes=10)) if last else now - _dt.timedelta(minutes=args.lookback)
        new = []
        for h in due_heads_up(events, to_et(now), heads_done):
            e = h["event"]
            print("%s ET HEADS-UP: %s at %s ET in %d min (%s; %s)" % (
                to_et(now).strftime("%H:%M"), e["event"], e["time_et"],
                hhmm_to_min(e["time_et"]) - (to_et(now).hour * 60 + to_et(now).minute), e["label"], e["source"]))
            new.append(h)
        heads, used = fetch_headlines(f, start, now)
        filings = []
        for form in ("8-K", "6-K"):
            url = ("https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type=%s&company=&dateb=&owner="
                   "include&start=0&count=100&output=atom" % form)
            body = f.get(url, "SEC current filings feed", headers=sec_headers(), ttl=0,
                         save_sample="sec_current_%s.atom" % form)
            if body is not None:
                filings += [x for x in parse_sec_atom(body, cik_to_ticker)
                            if x["form"].split("/")[0] == form and x["utc"] >= iso_z(start)]
            time.sleep(PAUSE_SEC)
        # The copy can be late: look back 3 hours, the seen keys drop repeats.
        posts = fetch_trump(f, start - _dt.timedelta(hours=3), now) or []
        fresh = finish(dedupe(filings + heads + posts, keys, fps))
        for x in sorted(fresh, key=lambda r: r["utc"]):
            x["seen_utc"] = iso_z(utc_now())
            if x["kind"] == "post":
                print("%s ET [%s] TRUMP: %s (%s; seen %s ET)" % (
                    x["et"][11:16], x["tag"], x["headline"][:600], x["source"], to_et(utc_now()).strftime("%H:%M")))
                continue
            syms = ",".join([s for s in x["symbols"] if s in NEWS_SYMBOLS][:4]) or ",".join(x["symbols"][:3])
            print("%s ET [%s] %s: %s (%s)" % (x["et"][11:16], x["tag"], syms, x["headline"], x["source"]))
        new += fresh
        with open(path, "a") as fh:
            for x in new:
                fh.write(json.dumps(x) + "\n")
        bad = [n for n, s in f.status.items() if not s["ok"]]
        print("%s ET poll %d: %d new (headlines: %s)%s" % (
            to_et(now).strftime("%H:%M"), polls + 1, len(fresh), used,
            ("; failed: " + "; ".join("%s %s" % (n, f.status[n]["detail"]) for n in bad)) if bad else ""))
        last = now
        with open(state_path, "w") as fh:
            json.dump({"last_poll_utc": iso_z(now)}, fh)
        polls += 1
        if args.once or (args.max_polls and polls >= args.max_polls):
            break
        if to_et(utc_now()) >= until:
            print("Stopped: reached --until %s ET." % args.until)
            break
        nxt = to_et(utc_now()) + _dt.timedelta(seconds=args.every)
        if nxt >= until:
            time.sleep(max(0, (until - to_et(utc_now())).total_seconds()))
            print("Stopped: reached --until %s ET." % args.until)
            break
        f = Fetch()      # fresh source status each poll
        time.sleep(args.every)
    return 0


# --------------------------------------------------------------------------------------------- self-test

SAMPLES = {
    "fomc.html": """<div class="panel"><div class="panel-heading"><h4><a id="1">2027 FOMC Meetings</a></h4></div>
<div class="row fomc-meeting"><div class="fomc-meeting__month col-xs-5"><strong>January</strong></div>
<div class="fomc-meeting__date col-xs-4">26-27</div></div>
<div class="row fomc-meeting"><div class="fomc-meeting__month col-xs-5"><strong>Apr/May</strong></div>
<div class="fomc-meeting__date col-xs-4">30-1*</div></div>
<div class="row fomc-meeting"><div class="fomc-meeting__month col-xs-5"><strong>August</strong></div>
<div class="fomc-meeting__date col-xs-4">16 (notation vote)</div></div></div>
<div class="panel"><div class="panel-heading"><h4><a id="2">2026 FOMC Meetings</a></h4></div>
<div class="row fomc-meeting"><div class="fomc-meeting__month col-xs-5"><strong>December</strong></div>
<div class="fomc-meeting__date col-xs-4">8-9*</div></div></div>""",
    "fed_calendar.json": json.dumps({"events": [
        {"title": "FOMC Minutes", "time": "2:00 p.m.", "month": "2026-12", "days": "30", "type": "FOMC",
         "description": "&lt;p&gt;Meeting of December 8-9&lt;/p&gt;"},
        {"title": "FOMC Meeting", "time": "2:00 p.m.", "month": "2026-12", "days": "9", "type": "FOMC"},
        {"title": "Speech", "time": "11:00 a.m.", "month": "2026-12", "days": "18", "type": "Speeches"}]}),
    "fred.html": """<div id="release-dates-pager"><table><tbody>
<tr class="odd"><td colspan="2"><span style="font-weight: bold;">Wednesday December 23, 2026</span></td></tr>
<tr><td nowrap>7:30 am</td><td><a href="/release?rid=53">Gross Domestic Product</a></td></tr>
<tr><td nowrap> </td><td><a href="/release?rid=54">Personal Income and Outlays</a></td></tr>
<tr><td nowrap>9:00 am</td><td><a href="/release?rid=140">Gross Domestic Product by State</a></td></tr>
<tr class="odd"><td colspan="2"><span style="font-weight: bold;">Thursday July 1, 2027</span></td></tr>
<tr><td nowrap>7:30 am</td><td><a href="/release?rid=10">Consumer Price Index</a></td></tr>
</tbody></table></div>""",
    "alfred.txt": "Release: Consumer Price Index\n\n2026-11-10\n2026-12-10\n----------\n",
    "bls.html": """<table><tr><th>Reference Month</th><th>Release Date</th><th>Release Time</th></tr>
<tr><td>December 2026</td><td>Jan. 13, 2027</td><td>08:30 AM</td></tr>
<tr><td>January 2027</td><td>Feb. 11, 2027</td><td>08:30 AM</td></tr></table>""",
    "alpaca.json": json.dumps({"news": [
        {"id": 1, "created_at": "2026-12-18T13:01:22Z", "headline": "Apple Faces Lawsuit Over Leaks",
         "source": "x", "symbols": ["AAPL"], "url": "u1"},
        {"id": 2, "created_at": "2026-12-18T12:00:00Z", "headline": "Morgan Stanley upgrades NVIDIA to Overweight",
         "source": "y", "symbols": ["NVDA"], "url": "u2"},
        {"id": 1, "created_at": "2026-12-18T13:01:22Z", "headline": "Apple Faces Lawsuit Over Leaks",
         "source": "x", "symbols": ["AAPL"], "url": "u1"}], "next_page_token": None}),
    "yahoo.json": json.dumps({"news": [
        {"uuid": "abc", "title": "Apple faces lawsuit over leaks", "publisher": "Reuters",
         "link": "l", "providerPublishTime": 1797598882, "relatedTickers": ["AAPL"]},
        {"uuid": "def", "title": "Micron raises full-year outlook", "publisher": "AP",
         "link": "l2", "providerPublishTime": 1797590000}]}),
    "yahoo_earn.json": json.dumps({"quoteSummary": {"result": [{"calendarEvents": {"earnings": {
        "earningsDate": [{"raw": 1800532800, "fmt": "2027-01-21"}], "isEarningsDateEstimate": True}}}]}}),
    "sec.json": json.dumps({"cik": "0000320193", "filings": {"recent": {
        "accessionNumber": ["0000320193-26-000024", "0001-26-1", "0002-26-2"],
        "acceptanceDateTime": ["2026-11-02T21:30:23.000Z", "2026-11-09T21:30:40.000Z", "2026-12-18T11:00:00.000Z"],
        "form": ["8-K", "10-Q", "8-K"], "items": ["2.02,9.01", "", "5.02"],
        "primaryDocument": ["aapl-20261102.htm", "q.htm", "k.htm"]}}}),
    "trump.xml": """<rss><channel><title><![CDATA[x]]></title>
<item><title><![CDATA[TARIFFS on]]></title><description><![CDATA[<p>TARIFFS on China &amp; others <a href="https://a.b/c">l</a></p>]]></description>
<guid>https://www.trumpstruth.org/statuses/1</guid><pubDate>Sun, 27 Dec 2026 21:26:13 +0000</pubDate>
<truth:originalUrl>https://truthsocial.com/@realDonaldTrump/9</truth:originalUrl><truth:originalId>9</truth:originalId>
<archive:postType>original</archive:postType></item>
<item><title><![CDATA[Image post from December 27, 2026]]></title><description><![CDATA[<p></p>]]></description>
<guid>https://www.trumpstruth.org/statuses/2</guid><pubDate>Sun, 27 Dec 2026 16:00:00 -0500</pubDate>
<truth:originalId>8</truth:originalId><archive:postType>original</archive:postType></item>
<item><title><![CDATA[Merry Christmas to all]]></title><description><![CDATA[<p>Merry Christmas to all. A great said day</p>]]></description>
<guid>3</guid><pubDate>Fri, 25 Dec 2026 12:00:00 +0000</pubDate></item></channel></rss>""",
    "sec.atom": """<feed><entry>
<title>8-K - Apple Inc. (0000320193) (Filer)</title>
<summary type="html"> &lt;b&gt;Filed:&lt;/b&gt; 2026-12-18 &lt;br&gt;Item 2.02: Results
&lt;br&gt;Item 9.01: Exhibits</summary>
<updated>2026-12-18T16:05:00-05:00</updated>
<id>urn:tag:sec.gov,2008:accession-number=0000320193-26-000099</id></entry>
<entry><title>8-K - Other Co (0000000001) (Filer)</title><updated>2026-12-18T09:00:00-05:00</updated>
<id>urn:tag:sec.gov,2008:accession-number=0000000001-26-000001</id></entry></feed>""",
}


def cmd_test(args):
    global OFFLINE
    OFFLINE = True
    import tempfile
    tmp = tempfile.mkdtemp(prefix="news_desk_test_")
    paths = {}
    for name, text in SAMPLES.items():
        paths[name] = os.path.join(tmp, name)
        with open(paths[name], "w") as fh:
            fh.write(text)

    def read(name):
        with open(paths[name], "rb") as fh:
            return fh.read()

    fails = []

    def check(cond, what):
        print("%s  %s" % ("ok  " if cond else "FAIL", what))
        if not cond:
            fails.append(what)

    m = parse_fomc_page(read("fomc.html").decode())
    check([x["date"] for x in m] == ["2026-12-09", "2027-01-27", "2027-05-01"],
          "FOMC page: decision days, Apr/May cross-month, notation vote skipped: %s" % [x["date"] for x in m])
    check(m[0]["sep"] and not m[1]["sep"], "FOMC page: projections marker")
    mins = parse_fed_calendar_json(read("fed_calendar.json"))
    check(len(mins) == 1 and mins[0]["date"] == "2026-12-30" and mins[0]["time"] == "14:00"
          and "December 8-9" in mins[0]["what"], "Fed calendar JSON: minutes 2026-12-30 14:00")
    fr = parse_fred_listing(read("fred.html").decode())
    check([(r["date"], r["time_et"], r["rid"]) for r in fr][:3] ==
          [("2026-12-23", "08:30", 53), ("2026-12-23", "08:30", 54), ("2026-12-23", "10:00", 140)],
          "FRED listing: CT->ET, blank time carries over")
    check(fr[3]["date"] == "2027-07-01" and fr[3]["time_et"] == "08:30", "FRED listing: second date block")
    check(parse_alfred_dates(read("alfred.txt").decode()) == ["2026-11-10", "2026-12-10"], "ALFRED dates")
    bl = parse_bls_schedule(read("bls.html").decode())
    check([(r["date"], r["time_et"]) for r in bl] == [("2027-01-13", "08:30"), ("2027-02-11", "08:30")],
          "BLS schedule table rows")
    al, tok = parse_alpaca_news(read("alpaca.json"))
    check(len(al) == 3 and tok is None, "Alpaca news parse")
    ya = parse_yahoo_search(read("yahoo.json"), "AAPL")
    check(len(ya) == 2 and ya[1]["symbols"] == ["AAPL"], "Yahoo search parse (missing tickers -> query ticker)")
    ed, est = parse_yahoo_earnings(read("yahoo_earn.json"))
    check(ed == ["2027-01-21"] and est, "Yahoo earnings date parse")
    se = parse_sec_submissions(read("sec.json"), "AAPL")
    check(len(se) == 2 and se[0]["tag"] == "earnings" and se[1]["tag"] == "other", "SEC submissions: 8-K only, 2.02")
    et0 = to_et(parse_iso_utc(se[0]["utc"]))
    check(et0.strftime("%H:%M") == "16:30" and bell_label(et0) == "after the bell", "SEC time to ET, after the bell")
    at = parse_sec_atom(read("sec.atom"), {"320193": "AAPL"})
    check(len(at) == 1 and at[0]["items"] == ["2.02", "9.01"] and at[0]["utc"] == "2026-12-18T21:05:00Z",
          "SEC atom feed: watched CIK only, items, offset")
    tr = parse_trump_rss(read("trump.xml"))
    check([x["tag"] for x in tr] == ["trump", "trump-other", "trump-other"] and tr[0]["headline"] == "TARIFFS on China & others l"
          and tr[1]["utc"] == "2026-12-27T21:00:00Z" and tr[0]["key"] == "trump:9" and "no text" in tr[1]["headline"],
          "Trump's posts: time, text, market words, picture without text")
    cases = [("Apple Faces Lawsuit Over Leaks", "legal"), ("Morgan Stanley upgrades NVIDIA", "analyst"),
             ("Micron raises full-year outlook", "guidance"), ("Nasdaq halts trading in XYZ", "halt"),
             ("Broadcom fourth-quarter results top estimates", "earnings"),
             ("Microsoft to acquire startup for $2 billion", "deal"), ("FTC opens antitrust probe of Meta", "regulatory"),
             ("Fed's Powell says inflation cooling", "macro"), ("Apple unveils new chip", "product"),
             ("Costco opens a store in Ohio", "other"),
             ("Microsoft Issues Security Guidance on Agentic AI Cyberattacks", "other"),
             ("Micron and Wolfspeed Announce $600 Million Strategic Collaboration", "deal"),
             ("Tesla cuts full-year delivery forecast", "guidance"),
             ("Netflix Q4 revenue guidance above estimates", "guidance")]
    for text, want in cases:
        check(tag_headline(text) == want, "tag '%s' -> %s (got %s)" % (text, want, tag_headline(text)))
    keys, fps = set(), set()
    first = dedupe(al + ya, keys, fps)
    check(len(first) == 3, "de-dup: same id once, same headline across sources once (%d kept)" % len(first))
    again = dedupe(al + ya, keys, fps)
    check(len(again) == 0, "de-dup: second poll adds nothing")
    ap = os.path.join(tmp, "alerts.jsonl")
    with open(ap, "w") as fh:
        for x in finish(first):
            fh.write(json.dumps(x) + "\n")
    k2, f2, _ = load_alerts(ap)
    check(len(dedupe(al + ya, k2, f2)) == 0, "de-dup survives a restart (alerts file reload)")
    check(to_et(_dt.datetime(2026, 12, 18, 14, 30)).hour == 9 and to_et(_dt.datetime(2026, 7, 1, 13, 30)).hour == 9,
          "ET offset winter -5, summer -4")
    check(et_to_utc(_dt.datetime(2026, 12, 17, 16, 0)) == _dt.datetime(2026, 12, 17, 21, 0), "ET to UTC")
    check([str(d) for d in next_trading_days(_dt.date(2026, 12, 18), 5)] ==
          ["2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-28"], "next 5 trading days skip Christmas")
    check(last_close_utc(_dt.date(2026, 12, 28)) == _dt.datetime(2026, 12, 24, 18, 0), "last close after early close")
    evs = [ev("2026-12-23", "08:30", "GDP", "Verified", "t")]
    done = set()
    check(len(due_heads_up(evs, _dt.datetime(2026, 12, 23, 8, 14), done)) == 0, "heads-up not before 15 min")
    check(len(due_heads_up(evs, _dt.datetime(2026, 12, 23, 8, 16), done)) == 1, "heads-up inside 15 min")
    check(len(due_heads_up(evs, _dt.datetime(2026, 12, 23, 8, 20), done)) == 0, "heads-up only once")
    try:
        Fetch(cache=False).get("https://example.invalid/", "x")
        check(False, "offline guard")
    except RuntimeError:
        check(True, "offline guard: no network call in the self-test")
    with open(__file__, encoding="utf-8") as fh:
        src = fh.read()
    check("\u2014" not in src, "no em-dash in this file")
    # saved real samples from live runs (trader/desk/news/samples), if any
    live = {"fomccalendars.htm": lambda b: parse_fomc_page(b.decode("utf-8", "replace")),
            "fed_calendar.json": parse_fed_calendar_json,
            "fred_rid54.html": lambda b: parse_fred_listing(b.decode("utf-8", "replace")),
            "alfred_rid10.txt": lambda b: parse_alfred_dates(b.decode("utf-8", "replace")),
            "alpaca_news.json": lambda b: parse_alpaca_news(b)[0],
            "sec_submissions_AAPL.json": lambda b: parse_sec_submissions(b, "AAPL"),
            "sec_current_8-K.atom": None}
    for name, fn in sorted(live.items()):
        p = os.path.join(SAMPLE_DIR, name)
        if not os.path.exists(p) or fn is None:
            continue
        with open(p, "rb") as fh:
            rows = fn(fh.read())
        check(len(rows) > 0, "saved live sample %s parses (%d rows)" % (name, len(rows)))
    print("")
    print("SELF-TEST %s: %d checks failed" % ("PASSED" if not fails else "FAILED", len(fails)))
    return 1 if fails else 0


# --------------------------------------------------------------------------------------------- main

def main(argv=None):
    p = argparse.ArgumentParser(description="News desk (information only; never places orders).")
    sub = p.add_subparsers(dest="cmd")
    c = sub.add_parser("calendar")
    c.add_argument("--from", dest="date_from")
    c.add_argument("--to", dest="date_to")
    c.add_argument("--refresh", action="store_true", help="ignore the cache")
    b = sub.add_parser("briefing")
    b.add_argument("--date")
    w = sub.add_parser("watch")
    w.add_argument("--every", type=int, default=300)
    w.add_argument("--until", default="16:00")
    w.add_argument("--once", action="store_true", help="one poll, then stop")
    w.add_argument("--max-polls", type=int, default=0)
    w.add_argument("--lookback", type=int, default=60, help="minutes to look back on the first poll of the day")
    sub.add_parser("test")
    args = p.parse_args(argv)
    if args.cmd == "calendar":
        return cmd_calendar(args)
    if args.cmd == "briefing":
        return cmd_briefing(args)
    if args.cmd == "watch":
        if not re.match(r"^\d{2}:\d{2}$", args.until):
            p.error("--until wants HH:MM (ET)")
        return cmd_watch(args)
    if args.cmd == "test":
        return cmd_test(args)
    p.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
