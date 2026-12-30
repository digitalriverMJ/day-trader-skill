"""The training ground: fifty old charts that grow like live, on 5, 3 and 1 minutes (the owner, 30 Dec 2026). It runs inside steps.py, after the six
first charts and only while the market is closed. What a chart held in the end is locked in the pack. The key isn't on this machine and not with my
manager: the consultant gives it for one chart at a time, after my last step of that chart is saved. The open part of a chart, up to my last step, is only packed, not locked. This is a teaching pack, not a sealed one: a fingerprint in it is no lock."""
import base64
import hashlib
import hmac
import json
import os
import re
import zlib

import record

STEPS, EVERY, SOON, CLOSE, COST = 4, 5, 10, 5, .02         # steps; minutes between two; a growing shape counts when it stands so many minutes later; percent of the height; percent for in and out
LAST_IN, FLAT = 360, 384                                   # 15:30 and 15:54, as live
HELP = ("VWAP", "averages", "band", "RSI", "volume", "support", "resistance", "nothing")
TRADE = re.compile(r"\bTrade (up|down)\. Stop (\d\.\d{1,2})\. Take (\d{1,2}\.\d{1,2})\.")
HELPED = re.compile(r"\bHelped: (%s)\." % "|".join(HELP))
FORM = ('The sentence: what I see, in at least 5 words. Then "I wait." or "Trade down. Stop 0.40. Take 0.80." (percent, as live). Then "Helped: X." with one of %s. "none" means no shape stands on the chart; a shape that still stands I name again at every step.' % ", ".join(HELP))
BARE = "Fifty charts alone prove nothing. They show me what to look at next."


def stream(key, n):
    out = b""
    while len(out) < n:
        out += hmac.new(key, len(out).to_bytes(8, "big"), hashlib.sha256).digest()
    return out[:n]


def shut(obj, key):
    x = zlib.compress(json.dumps(obj).encode())
    x = bytes(a ^ b for a, b in zip(x, stream(key, len(x))))
    return base64.b64encode(hmac.new(key, x, hashlib.sha256).digest() + x).decode()


def opened(text, key):
    x = base64.b64decode(text)
    if not hmac.compare_digest(x[:32], hmac.new(key, x[32:], hashlib.sha256).digest()):
        raise ValueError("this key doesn't fit this chart")
    return json.loads(zlib.decompress(bytes(a ^ b for a, b in zip(x[32:], stream(key, len(x) - 32)))))


def pack(name="pack"):
    import exam
    x = exam.of_manager("ground/%s.json" % name)
    return json.loads(x) if x else None


# ---- what a chart shows at a minute, from the candles alone
def walk(M):
    import eyes
    return list(eyes.path(M)), eyes.turns("QQQ", M).all


def shapes(M, upto):
    """(open now, standing within SOON minutes with a middle that is made already): [(kind, go, dead)]. The big book and the small one."""
    import eyes
    now, soon = [], []
    for share in (1, eyes.SMALL):
        P, T = list(eyes.path(M[:upto])), eyes.turns("QQQ", M[:upto], share).all
        D, mids = eyes.drawn(T, P), {t[2] for t in T}
        now += [x for x in D if x[4] == "open"]
        P2, T2 = list(eyes.path(M[:upto + SOON])), eyes.turns("QQQ", M[:upto + SOON], share).all
        soon += [x for x in eyes.drawn(T2, P2) if x[1] > P[-1][0] and x[2] in mids and x[:4] not in {y[:4] for y in D}]
    name = lambda L: [("M" if x[0] == 1 else "W", x[2], x[3]) for x in L]
    return name(now), name(soon)


def mark(M, r, first):
    upto = first + (r["step"] - 1) * EVERY
    now, soon = shapes(M, upto)
    if r["kind"] == "none":
        return "missed" if now else "right"
    fits = lambda x, both: x[0] == r["kind"] and abs(x[1] - r["go"]) <= abs(x[1] - x[2]) * CLOSE / 100 and (not both or abs(x[2] - r["dead"]) <= abs(x[1] - x[2]) * CLOSE / 100)
    return ("right" if any(fits(x, True) for x in now) else "right, early" if any(fits(x, False) for x in soon) else
            "wrong prices" if any(x[0] == r["kind"] for x in now) else "no shape")


def play(M, r, first, take=None):
    """What the trade of this step brought, in risks, after costs. In at the go price when it breaks, or at once when no shape was named.
    When one minute touches the stop and the take, the stop counts."""
    s, at, go, stop = (1 if r["side"] == "up" else -1), first + (r["step"] - 1) * EVERY, r["go"], r["stop"]
    take, paid = take or r["take"], None
    for m in range(at, min(FLAT + 1, len(M))):
        o, h, lo = M[m][1:4]
        best, worst = (h, lo) if s > 0 else (lo, h)
        if paid is None:
            if m >= LAST_IN:
                return dict(end="never broke", r=None)
            if go is None:
                paid = o
            elif (best - go) * s > 0:
                paid = max(o * s, go * s) * s
            elif (r["dead"] - worst) * s > 0:
                return dict(end="died before it broke", r=None)
            else:
                continue
        if m >= FLAT:
            return dict(end="flat at 15:54", r=round(((o - paid) * s / paid * 100 - COST) / stop, 2))
        if (worst - paid) * s <= -paid * stop / 100:
            return dict(end="stop", r=round((-stop - COST) / stop, 2))
        if (best - paid) * s >= paid * take / 100:
            return dict(end="take", r=round((take - COST) / stop, 2))
    return dict(end="flat at the end", r=round(((M[-1][4] - paid) * s / paid * 100 - COST) / stop, 2)) if paid else dict(end="never broke", r=None)


# ---- my side
def rows():
    return [r for r in record.read("steps") if r["what"].startswith("ground")]


def now(A=None):
    """(chart of the pack, step 0 to 3) or (None, how many are done)."""
    A = A or pack()
    if not A:
        return None, 0
    said = [r for r in rows() if r["what"] == "ground said"]
    for c in A["charts"]:
        k = sum(r["chart"] == c["n"] for r in said)
        if k < STEPS:
            return c, k
    return None, len(A["charts"])


def seen_of(c, k):
    return [tuple(x) for x in json.loads(zlib.decompress(base64.b64decode(c["seen"])))][:c["first"] + k * EVERY]


def rsi(M):
    import chart
    return "\nRSI: " + ", ".join("%d minutes %.0f" % (z, chart.measures(M, z)["rsi"][-1]) for z in (5, 3, 1) if chart.measures(M, z)["rsi"][-1] is not None)


def file(c, k):
    return "ground_%d_%d.png" % (c["n"], k + 1)


def results(A):
    """Opens every finished chart whose key has come, marks it once, and tells me."""
    K, R = pack("keys") or {}, rows()
    for c in A["charts"]:
        S = [r for r in R if r["what"] == "ground said" and r["chart"] == c["n"]]
        if len(S) < STEPS or str(c["n"]) not in K or any(r["what"] == "ground result" and r["chart"] == c["n"] for r in R):
            continue
        x = opened(c["rest"], bytes.fromhex(K[str(c["n"])]))
        M = [tuple(b) for b in x["candles"]]
        marks, t = [mark(M, r, c["first"]) for r in S], next((r for r in S if r["side"]), None)
        out = play(M, t, c["first"]) if t else dict(end="no trade", r=None)
        if t:
            out["inside"] = bool(t["go"]) and t["stop"] < abs(t["go"] - t["dead"]) / t["go"] * 100 - .02
            out["three"] = play(M, t, c["first"], 3 * t["stop"])["r"]              # counted only: the owner, 30 Dec 2026, "it's best not to do that" now
        record.add("steps", what="ground result", chart=c["n"], level=c["level"], kind=x["kind"], day_kind=x["day_kind"], marks=marks, helped=t["helped"] if t else None, side=t["side"] if t else None, **out)
        print("RESULT of chart %d: it held %s, on a %s day. My four steps: %s." % (c["n"], x["words"], x["day_kind"], "; ".join(marks)))
        print("  " + ("my trade %s: %s%s%s" % (t["side"], out["end"], "" if out["r"] is None else ", %+.2f risks after costs" % out["r"], ". My stop stood inside the shape" if out["inside"] else "") if t else "I took no trade"))


def show(closed, draw):
    A = pack()
    if not A:
        return False
    results(A)
    c, k = now(A)
    if not c:
        scores()
        return True
    path = os.path.join(record.FOLDER, "pictures", file(c, k))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        M = seen_of(c, k)
        P, T = walk(M)
        draw(path, "OLD CHART", M, "2001-01-03", line=[(t[3], t[2]) for t in T] + [P[-1]])
    print("training ground, chart %d of %d (%s), step %d of %d. Open it with Read: %s" % (c["n"], len(A["charts"]), c["level"], k + 1, STEPS, path))
    if k == 0:
        print(FORM)
    return True


def answer(kind, go, dead, text):
    c, k = now()
    if not c or not any(r["picture"] == file(c, k) for r in record.read("views")):
        raise SystemExit("REFUSED: open the picture of this step first. python3 ai4/steps.py says which.")
    t, h, wait = TRADE.search(text), HELPED.search(text), "I wait." in text
    words = HELPED.sub("", TRADE.sub("", text)).replace("I wait.", "").split()
    if len(words) < 5 or bool(t) == wait or not h:
        raise SystemExit("REFUSED: " + FORM)
    side, stop, take = (t[1], float(t[2]), float(t[3])) if t else (None, None, None)
    if t and any(r["what"] == "ground said" and r["chart"] == c["n"] and r["side"] for r in rows()):
        raise SystemExit("REFUSED: one trade a chart, and I have it. Name what I see and write I wait.")
    if t and not (.3 <= stop <= 2 and take >= stop):
        raise SystemExit("REFUSED: as live: the stop 0.30 to 2 percent away, the take at least as far.")
    if t and kind != "none" and side != dict(M="down", W="up")[kind]:
        raise SystemExit("REFUSED: an M is traded down at its break, a W up. For the other way: none, with the reason.")
    if kind != "none" and (dead - go) * (1 if kind == "M" else -1) <= 0:
        raise SystemExit("REFUSED: an M is dead above its break, a W below.")
    record.add("steps", what="ground said", chart=c["n"], step=k + 1, kind=kind, go=go, dead=dead, side=side, stop=stop, take=take, helped=h[1], text=text)
    print("saved. Next step: python3 ai4/steps.py" if k + 1 < STEPS else
          "This chart is done. Save it: python3 ai4/save.py. Then the next: python3 ai4/steps.py. The result comes with one of the next charts.")


def scores():
    X = [r for r in rows() if r["what"] == "ground result"]
    print("training ground: %d charts opened" % len(X))
    for name in ("warm-up", "medium", "hard"):
        L = [r for r in X if r["level"] == name]
        if not L:
            continue
        m, T = [y for r in L for y in r["marks"]], [r for r in L if r["r"] is not None]
        print("%s, %d charts. Steps right %d, right early %d, missed %d, wrong prices %d, a shape that was none %d. Trades %d, won %d, together %+.2f risks" % (
            name, len(L), m.count("right"), m.count("right, early"), m.count("missed"), m.count("wrong prices"), m.count("no shape"), len(T), sum(r["r"] > 0 for r in T), sum(r["r"] for r in T)))
    for h in HELP:
        T = [r for r in X if r["helped"] == h and r["r"] is not None]
        if T:
            print("  %s helped: %d trades, together %+.2f risks" % (h, len(T), sum(r["r"] for r in T)))
    print(BARE)
