"""Stage 5: settle the ambiguous entry minutes with the SIP trade tape.
For each (day, symbol, minute) where the entry minute touched both the breakout level and the stop,
read every trade in that minute in order: the first print through the level is the entry; a later
print at or through the stop means stopped in the entry minute. Prints that do not set bar highs/lows
(odd lots and similar conditions) are ignored. Writes ticks.json = {"day|sym": "stop" | "ok" | "none"}."""
import json
import os
import sys
import threading
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apx  # noqa: E402
import stage4_sim as s4  # noqa: E402

ROOT = os.environ.get("RESEARCH_DATA", os.path.join("trader", "research"))
SKIP = set("BCGHIMNPQRTUVWZ479")
OUT = os.path.join(ROOT, "ticks.json")


def trades(sym, t0):
    s = apx.datetime.datetime(1970, 1, 1) + apx.datetime.timedelta(seconds=t0).strftime("%Y-%m-%dT%H:%M:%SZ")
    e = apx.datetime.datetime(1970, 1, 1) + apx.datetime.timedelta(seconds=t0 + 60).strftime("%Y-%m-%dT%H:%M:%SZ")
    out, token = [], None
    while True:
        p = {"symbols": sym, "start": s, "end": e, "limit": 10000, "feed": "sip"}
        if token:
            p["page_token"] = token
        url = "https://data.alpaca.markets/v2/stocks/trades?" + urllib.parse.urlencode(p)
        doc = get_url(url)
        rows = (doc.get("trades") or {}).get(sym, [])
        out.extend(rows)
        token = doc.get("next_page_token")
        if not token:
            return out


def get_url(url, tries=8):
    import urllib.request
    import urllib.error
    wait = 2.0
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=apx.HDR), timeout=60) as r:
                doc = json.loads(r.read().decode("utf-8", "replace"))
            time.sleep(apx.PAUSE)
            return doc
        except urllib.error.HTTPError as e:
            code = e.code
            e.close()
            if code in (429, 500, 502, 503, 504) and k < tries - 1:
                time.sleep(wait)
                wait = min(wait * 2, 60)
                continue
            raise RuntimeError("HTTP %d trades" % code)
        except OSError:
            if k < tries - 1:
                time.sleep(wait)
                wait = min(wait * 2, 60)
                continue
            raise


def judge(p, res, tape):
    d = p["dir"]
    level = p["orh"] if d > 0 else p["orl"]
    entered = False
    for tr in tape:
        if set(tr.get("c") or []) & SKIP:
            continue
        px = tr["p"]
        if not entered:
            if (d > 0 and px >= level) or (d < 0 and px <= level):
                entered = True
            continue
        if (d > 0 and px <= res["stop"]) or (d < 0 and px >= res["stop"]):
            return "stop"
    return "ok" if entered else "none"


def main():
    picks = json.load(open(os.path.join(ROOT, "picks.json")))
    amb = json.load(open(os.path.join(ROOT, "ambiguous.json")))
    done = json.load(open(OUT)) if os.path.exists(OUT) else {}
    jobs = []
    for d, rows in sorted(amb.items()):
        pmap = {p["sym"]: p for p in picks[d]}
        m1 = None
        for sym, t in rows:
            if "%s|%s" % (d, sym) in done:
                continue
            if m1 is None:
                m1 = json.load(open(os.path.join(ROOT, "min1", d + ".json")))
            res = s4.sim_one(pmap[sym], m1.get(sym, []), 0.0, True)
            jobs.append((d, sym, t, pmap[sym], res))
    print("stage5 jobs", len(jobs), "already", len(done), flush=True)
    lock = threading.Lock()
    it = iter(jobs)
    count = [0]

    def worker():
        while True:
            with lock:
                job = next(it, None)
            if job is None:
                return
            d, sym, t, p, res = job
            v = judge(p, res, trades(sym, t))
            with lock:
                done["%s|%s" % (d, sym)] = v
                count[0] += 1
                if count[0] % 500 == 0:
                    json.dump(done, open(OUT, "w"))
                    print("stage5 %d/%d" % (count[0], len(jobs)), flush=True)

    ths = [threading.Thread(target=worker) for _ in range(2)]
    for th in ths:
        th.start()
    for th in ths:
        th.join()
    json.dump(done, open(OUT, "w"))
    print("stage5 DONE", flush=True)


if __name__ == "__main__":
    main()
