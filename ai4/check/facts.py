"""The fact checker against forms whose truth is known. Every number is worked out here a second time, by its own route.
  AI4_PRICES=folder python3 ai4/check/facts.py                     my own forms: right ones, wrong ones, free words
  AI4_PRICES=folder python3 ai4/check/facts.py exam FILE.zip OUT.csv [sample]   somebody else's test: writes number, mark and kind; shows only totals"""
import collections, csv, datetime as D, json, os, random, re, sys, zipfile
os.environ.setdefault("AI4_RECORD", "/tmp/none")
sys.path[:0] = ["ai4", "trader-desk"]
import facts as F
from chart import NY
P, R = os.environ["AI4_PRICES"], random.Random(7)
DAYS, ACC = {}, dict(cash=25065.10, buying_power=50130.20, equity=101918.30, positions={"QQQ": (120, 73717.20), "TQQQ": (40, 3136.00)})
def load(year):
    for b in json.load(open("%s/QQQ-1min-%d.json" % (P, year))):
        t = D.datetime.fromtimestamp(b[0], D.timezone.utc); e = t.astimezone(NY); m = e.hour * 60 + e.minute - 570
        if 0 <= m < 390: DAYS.setdefault(e.date().isoformat(), {})[m] = (t.strftime("%Y-%m-%dT%H:%M"),) + tuple(b[1:6])
load(2025); FULL = [d for d, b in DAYS.items() if len(b) == 390]
def rec(trades, calls, ideas):
    """trades: (n, side, qty, fill, stop, take, out, why); calls: (n, side, pct, minutes, sure, result); ideas: (n, word)"""
    C = collections.defaultdict(list)
    for n, s, q, f, st, tk, o, w in trades:
        C["trades"] += [dict(n=n, what="in", side=s, symbol="QQQ", stop=st, take=tk, risk=round(abs(f - st) * q, 2), qty=q, price=f), dict(n=1000 + n, what="filled", trade=n, fill=f, stop=st, take=tk, risk=round(abs(f - st) * q, 2))] + ([dict(n=2000 + n, what="out", trade=n, price=o, why=w)] if o else [])
    for n, s, p, k, u, x in calls:
        C["calls"].append(dict(n=n, symbol="QQQ", side=s, pct=p, minutes=k, sure=u, t="2026-12-30T%02d:%02d:00+00:00" % (15 + n % 5, n))); C["scores"].append(dict(n=n, call=n, result=x))
    for n, w in ideas:
        C["ideas"].append(dict(n=n)); C["results"].append(dict(n=n, idea=n, kind="dropped" if w == "dropped" else "practice", passed=w == "passed"))
    C["shapes"] = [dict(n=n) for n in range(1, 8)]
    return C
class W(F.World):
    def __init__(s, day, rows, m=500, live=484): s.d, s.r, s.m, s.live = day, rows, m, live
    def now(s): return s.d, s.m, s.live
    def candles(s, sym, date): return DAYS.get(date, {}) if sym == "QQQ" else {}
    def rows(s, name): return s.r[name]
    def account(s): return ACC
T = []
for n in range(1, 13):
    s = R.choice(("up", "down")); k = 1 if s == "up" else -1; f = round(R.uniform(590, 620), 2); w = R.choice(("stop", "take", "by hand: enough"))
    st, tk = round(f - k * 3, 2), round(f + k * 6, 2); T.append((n, s, R.choice((1, 5, 20)), f, st, tk, None if n == 12 else dict(stop=st, take=tk).get(w, round(f + k * 1.1, 2)), w))
C = [(n, R.choice(("up", "down")), R.choice((.2, .25, .3)), 60, R.choice((60, 70, 80)), R.choice(("right", "wrong"))) for n in range(1, 41)]
REC = rec(T, C, [(1, "passed"), (2, "failed"), (3, "dropped")]); LONG = dict(up="long", down="short"); OTHER = dict(up="down", down="up")
# ---- the numbers, by another route than chart.py
def closes(B, m, z): return [B[min(k + z - 1, m)][4] for k in range(0, m + 1, z)]
def ema(c, n):
    a, x = 2 / (n + 1), c[0]
    for y in c[1:]: x = a * y + (1 - a) * x
    return x
def rsi(c):
    d = [b - a for a, b in zip(c, c[1:])]; u, v = sum(max(x, 0) for x in d[:14]) / 14, sum(max(-x, 0) for x in d[:14]) / 14
    for x in d[14:]: u, v = (13 * u + max(x, 0)) / 14, (13 * v + max(-x, 0)) / 14
    return 100 - 100 / (1 + u / v) if v else 100.
def band(c, s):
    import statistics as S; w = c[-20:]; return S.fmean(w) + s * 2 * S.pstdev(w)
def vwap(B, m): return sum((B[k][2] + B[k][3] + B[k][4]) / 3 * B[k][5] for k in range(m + 1)) / sum(B[k][5] for k in range(m + 1))
def line(B, m, name, z): return vwap(B, m) if name == "vwap" else ema(closes(B, m, z), int(name[4:])) if name[:3] == "ema" else band(closes(B, m, z), 1 if name[0] == "u" else -1)
def lookups(d, lie):
    """Every kind of form about the candles of day d, as (kind, form) or None when this one can't be made true or false here."""
    B, m = DAYS[d], R.randint(101, 385); t, z = F.clock(m), R.choice((1, 3, 5)); c = "%.2f"
    far = lambda x, near=.02: c % (x + R.choice((-1, 1)) * (R.uniform(near, .5) if R.random() < .5 else R.uniform(.5, 6)) * (1 if lie else 0))
    hi, lo = max(b[2] for b in B.values()), min(b[3] for b in B.values()); m2 = R.randint(3, m - 9); mv = (B[m][4] / B[m2][4] - 1) * 100
    ln = R.choice(("vwap", "ema 9", "ema 21", "upper band", "lower band")); sz = [] if ln == "vwap" else ["%dm" % z]; gap = lambda k: B[k][4] - line(B, k, ln, z)
    yes = lambda f: next((k for k in R.sample(range(101, 386), 60) if f(k)), None)
    def ev(name, f):
        k = yes(lambda k: f(k) != lie); return name[0], name[1:] + [F.clock(k)] if k else None
    w = R.choice(("above", "below")); s = 1 if w == "above" else -1; g = R.choice(("high", "low")); q, sg = (2, 1) if g == "high" else (3, -1)
    L = [("price", [t, far(R.uniform(B[m][3], B[m][2])) if not lie else c % (B[m][2] + R.uniform(.02, 3))]), *[(k, [t, far(B[m][i])]) for i, k in enumerate(("open", "high", "low", "close"), 1)],
         ("volume", [t, "%d" % (B[m][5] + (R.randint(1, 90000) if lie else 0))]), ("day open", [far(B[0][1])]), ("day close", [far(B[389][4])]), ("day high", [far(hi)]), ("day low", [far(lo)]),
         ("high so far", [t, far(max(B[k][2] for k in range(m + 1)))]), ("low so far", [t, far(min(B[k][3] for k in range(m + 1)))]), ("vwap", [t, far(vwap(B, m))]), *[("ema %d" % n, ["%dm" % z, t, far(ema(closes(B, m, z), n))]) for n in (9, 21)],
         ("upper band", ["%dm" % z, t, far(band(closes(B, m, z), 1))]), ("lower band", ["%dm" % z, t, far(band(closes(B, m, z), -1))]), ("rsi", ["%dm" % z, t, "%.0f" % (rsi(closes(B, m, z)) + (R.choice((-1, 1)) * R.uniform(2.1, 20) if lie else 0))]),
         ("rose" if mv > 0 else "fell", [F.clock(m2), t, "%.2f%%" % (abs(mv) + (R.uniform(.03, 1) if lie else 0))]), ev([w, *R.choice((["close"], [])), ln, *sz], lambda k: s * gap(k) > 0), ev(["crossed " + w, *R.choice((["close"], [])), ln, *sz], lambda k: s * gap(k) > 0 >= s * gap(k - 1)),
         ev(["new " + g], lambda k: all(sg * (B[k][q] - B[j][q]) > 0 for j in range(k)))]
    k, a = R.choice(L)
    if a is None or lie and k in ("rose", "fell") and abs(mv) < .005: return None
    return k, (" | " if R.random() < .7 else ", ").join([k, *a])
def kept(lie):
    n = R.randint(1, 11); _, s, q, f, st, tk, o, w = T[n - 1]; got = (1 if s == "up" else -1) * (o - f) * q; e = w[:7]; far = lambda x: "%.2f" % (x + (R.choice((-1, 1)) * R.uniform(.02, 4) if lie else 0))
    end = dict(zip(("stop", "take", "by hand"), R.choice((("stopped", "target", "hand"), ("stop", "take", "hand"))))); c = R.choice(C); right = sum(x[5] == "right" for x in C); won = sum((1 if x[1] == "up" else -1) * (x[6] - x[3]) > 0 for x in T[:11])
    u = R.choice((60, 70, 80)); ku = [x for x in C if x[4] == u]; i = R.choice(((1, "passed"), (2, "failed"), (3, "dropped"))); bump = 1 if lie else 0
    page = R.randint(1, 3); src = " ".join(re.sub(r"!\[[^\]]*\]\([^)]*\)| ?\[[\dA-Z]{1,2}\]|\*\*", "", open("ai4/lesson_%d.md" % page).read()).split()).split(" "); j = R.randint(0, len(src) - 12); qu = src[j:j + R.randint(4, 11)]
    if lie:
        k = R.randrange(len(qu)); qu[k] = str(int(re.search(r"\d", qu[k])[0]) + 1) if re.search(r"\d", qu[k]) else "never" if qu[k] != "never" else "always"
    L = [("trade", "trade %d | side | %s" % (n, LONG[OTHER[s] if lie else s])), ("trade", "trade %d | shares | %d" % (n, q + 3 * bump)), ("trade", "trade %d | filled | %s" % (n, far(f))), ("trade", "trade %d | stop | %s" % (n, far(st))), ("trade", "trade %d | take | %s" % (n, far(tk))),
         ("trade", "trade %d, closed, %s" % (n, far(o))), ("trade", "trade %d | ended | %s" % (n, end[e] if not lie else R.choice([v for k, v in end.items() if k != e]))), ("trade", "trade %d | %s" % (n, "won" if (got > 0) != lie else "lost")), ("trade", "trade %d | side | long" % (40 + n) if lie else "trade 12 | open"),
         ("call", "call %d | side | %s" % (c[0], LONG[OTHER[c[1]] if lie else c[1]])), ("call", "call %d | sure | %d%%" % (c[0], c[4] + 10 * bump)), ("call", "call %d | size | %s" % (c[0], "%.2f%%" % (c[2] + .1 * bump) if R.random() < .5 else "%dm" % (60 - 15 * bump))), ("call", "call %d | %s%s" % (c[0], R.choice(("result | ", "")), c[5] if not lie else dict(right="wrong", wrong="right")[c[5]])),
         ("count", "count | calls | right | %d of 40" % (right + bump)), ("count", "count | trades | won | %d of 11" % (won - bump)), ("count", "count | %d%% sure | %d of %d" % (u, sum(x[5] == "right" for x in ku), len(ku) + bump)), ("count", "count | calls | right | 80% sure") if not lie else None,
         ("idea", "idea %d | %s" % (i[0], i[1] if not lie else R.choice([x for x in ("passed", "failed", "dropped") if x != i[1]]))), ("account", "account | %s | %.2f" % (R.choice([(k, v) for k, v in (("cash", 25065.1), ("buying power", 50130.2), ("equity", 101918.3), ("position value | QQQ", 73717.2))])[0:2] if not lie else ("cash", 25065.1 + R.choice((-1, 1)) * R.uniform(.02, 900)))),
         ("account", "account | position | %s | %d" % (("QQQ", 120 + bump) if R.random() < .5 else ("TQQQ", 40 - bump))), ("account", "account | cash") if not lie else None, ("quote", "quote | lesson %d | %s" % (page, " ".join(qu)))]
    return R.choice([x for x in L if x])
FREE_OK = ["shape six is dead", "setup two fits, plan 7 does not", "the third chart disagrees", "I see three ways the next hour can go", "Buyers looked tired to me, so I waited.", "AI4 drew the line itself", "Shape 7 rests on the box", "5m: down, trend. 3m: a box, and it is there. 1m: not yet", "It means the trend is strong, and I expect more", "The average line held and I like that", "Trade 3 taught me patience", "My guess is a quiet afternoon", "It crossed the line and came back", "The EMA 9 on the 5 minute chart is flat", "Big funds must have bought the dip"]
FREE_NO = ["It gained half a percent", "It works one in ten", "It broke 2,340.50", "It stood at 2,340 dollars", "It turned at 10:30", "It fell -0.4 percent", "It ran 0.18 to 0.22", "The last 40 bars were red", "Six candles went my way", "My plan 612 holds", "My plan 612.31 holds", "The lines test three times", "It closed at 612.31", "AI4 saw 612.31 there", "Shape 7 breaks at 612", "The high was six hundred and twelve", "It bounced three times", "Volume doubled within twenty minutes", "RSI near 70 means it turns", "At half past ten the buyers came", "I was right seven times out of ten", "A dozen candles went my way"]
def kinds(text, w): return [(k, x) for _, k, x, _ in F.read(text, w)]
MARK = dict(fact="ACCEPT", invented="REFUSE", misread="REFUSE", form="REFUSE", missing="REFUSE", unclear="UNCLEAR")
def own():
    bad, A = [], collections.defaultdict(collections.Counter); made = collections.Counter()
    for lie in (False, True):
        for i in range(2600):
            d = R.choice(FULL); x = lookups(d, lie) if i % 5 < 3 else kept(lie)
            if not x: continue
            (k, f), claim = x, R.choice(("", " Buyers looked tired to me.")); got = kinds("[%s]%s" % (f, claim), W(d, REC)); v = got[0][0]; A["wrong" if lie else "right"][v] += 1; made[k] += 1
            if (v == "fact") == lie or v in ("form", "unclear") or claim and got[1][0] != "opinion": bad.append((lie, d, f, got))
    for x in FREE_OK: A["free words"][kinds(x, W(FULL[0], REC))[0][0]] += 1; bad += [x] if kinds(x, W(FULL[0], REC))[0][0] != "opinion" else []
    for x in ("shape nine is dead", "Shape 12 rests on the box", "plan 8 is ready", "setup nine fits"): bad += [x] if kinds(x, W(FULL[0], REC))[0][0] != "missing" else []
    for x in FREE_NO: A["free words with a number"][kinds(x, W(FULL[0], REC))[0][0]] += 1; bad += [x] if kinds(x, W(FULL[0], REC))[0][0] != "loose" else []
    w = W("2025-02-18", REC); mid = W("2025-02-18", REC, 60, 45)
    for f, want, v in [("ema 9 | 10:47 | 538.00", "form", w), ("close | 10:47", "form", w), ("high | 10:47 | 537", "form", w), ("closing price | 10:47 | 536.86", "form", w), ("ema 50 | 5m | 10:47 | 538.00", "form", w), ("close | 2025-02-19 | 10:47 | 536.86", "form", w), ("trade 3", "form", w), ("quote | lesson 1 | the ten", "form", w),
                       ("close | 11:30 | 536.86", "invented", mid), ("day close | 539.00", "unclear", mid), ("close | 16:30 | 539.00", "missing", w), ("close | 09:15 | 539.00", "missing", mid), ("trade 20 | closed | 600.00", "missing", w), ("call 77 | right", "missing", w), ("idea 9 | failed", "missing", w), ("fact 7", "missing", w), ("close | 15:00 | 539.00", "invented", mid), ("rsi | 5m | 09:50 | 50", "invented", w), ("close | 10:30 | 400.00", "misread", mid), ("close | 10:47 | 536.86 | TQQQ", "unclear", w), ("expect | 612.00", "opinion", w), ("", "form", w), ("trade 12 | closed | 600.00", "invented", w)]:
        g = kinds("[%s]" % f, v)[0]; A["odd ones"][g[0]] += 1; bad += [(f, want, g)] if g[0] != want else []
    g = [x for _, x in kinds("[trade 20 | won] [call 77 | right] [idea 9 | failed]", w)]; bad += [g] if not all(a in b for a, b in zip(("trades 1 to 12", "calls 1 to 40", "ideas 1 to 3"), g)) else []
    for x in ("[close | 10:47 | 536.86", "close | 10:47 | 536.86]"): bad += [x] if "fact" in [k for k, _ in kinds(x, w)] or not [k for k, _ in kinds(x, w) if k in ("form", "loose")] else []
    g = kinds("[day high | 540.00] and [high so far | 10:20 | 540.00]", mid); bad += [g] if g[0][0] != "fact" or "as it stood at 10:30" not in g[0][1] else []
    for k in A: print("%-26s %s" % (k, dict(A[k])))
    print("kinds of form tried:", len(made), "| fewest:", made.most_common()[-1]); print("\n".join(map(str, bad[:12]))); print("ALL OK" if not bad else "WRONG: %d" % len(bad))
def exam(path, out, sample):
    z = zipfile.ZipFile(path); cells = [[y.strip() for y in l.strip("| ").split("|")] for l in z.read("trade-and-call-record.md").decode().splitlines() if l.startswith("|")]
    num, side = [x for x in cells if x[0].isdigit()], dict(long="up", short="down"); why = dict(target="take", stopped="stop", hand="by hand: flat")
    r = rec([(int(x[0]), side[x[2]], int(x[3]), float(x[5]), float(x[6]), float(x[8]), float(x[11]), why[x[12]]) for x in num if len(x) == 15], [(int(x[0]), side[x[2]], None, int(x[5]), int(x[9].strip("%")), x[8]) for x in num if len(x) == 10], [(int(x[0]), x[2]) for x in num if len(x) == 3])
    rows, C_ = [], collections.Counter()
    for l in z.read("sample.txt" if sample else "forms.txt").decode().splitlines():
        if not l[:3].isdigit(): continue
        n, d, text = l.split("\t", 2); text = text.split("\t-> ")[0]
        try: g = F.read(text.replace(" || ", " "), W(d.strip(), r))
        except Exception as e: g = [("", "CRASH " + type(e).__name__, "", [])]
        fs = [k for p, k, _, _ in g if p.startswith("[") or k.startswith("CRASH")]; k = next((k for k in fs if k != "fact"), "fact") if fs else "no form"
        words = ";".join(sorted({k for p, k, _, _ in g if not p.startswith("[")})); rows.append((n, "OPINION" if k in ("no form", "opinion") else MARK.get(k, k), k, words, "off" if any(o for *_, o in g) else "")); C_[rows[-1][1:]] += 1
        if sample: print(n, rows[-1][1:], g[0][2])
    csv.writer(open(out, "w")).writerows([("number", "mark", "the checker's own word for the form", "the words beside it", "accepted but not exact"), *rows]); print(len(rows), "lines")
    for k, v in C_.most_common(): print("%4d  %s" % (v, k))
if __name__ == "__main__": exam(sys.argv[2], sys.argv[3], len(sys.argv) > 4) if sys.argv[1:2] == ["exam"] else own()
