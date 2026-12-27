#!/usr/bin/env python3
"""CREDIBILITY MODEL for window 4 (Jose, 27 Dec 2026 UTC: a probability model using credibility theory for the missing
data, plus logic tests). Written and committed before any new result. It informs; it changes no card, size or order.

THE PROBLEM. A card needs about 350 live trades to prove itself. Credibility theory (Buhlmann 1967; Buhlmann and
Straub 1970; the same maths as empirical Bayes, Efron and Morris 1973) fills the gap honestly: a thin record is pulled
towards what is known from related records. It never invents trades.

THE MODEL. R = net / $100 a trade, after the lab's costs. For idea c in market m:
  edge(c, m) = mu + a(c) + b(c, m);  mu ~ N(0, 0.05^2), a ~ N(0, tau^2), b ~ N(0, omega^2)
  tau ~ half-normal(0.05), omega ~ half-normal(0.03): integrated over a grid, weighted by the likelihood
  measured mean = edge + noise; noise covariance from the trades, matched by day (SPY and QQQ trades on one day are NOT
  two independent facts).
  Records used: every W4 idea on QQQ, FAILS INCLUDED (this is what corrects for picking winners; w4-gap-confirm and
  -early are left out as copies of w4-gap-confirm-0945); failed ideas on the older years only (their sealed years stay
  shut); the two live cards on all years, and the same two cards, unchanged, on SPY, IWM and DIA (evidence, not trading).
  "After real prices" subtracts the +5 second quote cost measured by research/fill_check.py: 0.0049 R and 0.0140 R.
OUTPUT: credibility Z of the QQQ record, edge after the pull, 90% range, chance the edge is above zero, chance the next
  20 / 100 / 250 trades end in profit (adding year-to-year change, DerSimonian-Laird on calendar years), and the number
  of live trades that weigh as much as everything known so far.

DOES THE MODEL ITSELF WORK? (check M1) Fit on Apr 2016 to Jun 2020, predict each idea's Jul 2020 to 25 Dec 2024 mean.
  M1 holds if the pulled forecasts have a smaller mean squared error than the raw averages. Also shown: always zero.

LOGIC TESTS. "If the card's story is true, what else must be true?" One-sided, predictions fixed here.
  IMPULSE story: one-sided demand at the open keeps arriving through the day. GAP story: the same, for gap demand.
  L1 other markets: the unchanged card earns more than 0 on SPY, IWM, DIA (average of the three each day).
  L2 dose: the larger the first move (impulse: against its 20-day normal; gap: gap size), the better (rank correlation).
  L3 family: better when the other three markets moved the same way up to the decision minute.
  L4 volume: better when volume up to the decision minute is above its own 20-day average.
  L5 clock (impulse only): the open beats the same 5-minute rule started at 11:00, 12:00 and 13:00.
  L6 keeps arriving: trades still open at 10:30 go on earning after 10:30 (price at the 10:30 open to the exit).
  L7 both ways: the weaker side (long or short) also earns more than 0, so it is not only a rising market.
  Verdict per test: HOLDS = p < 0.05 on QQQ and the same sign in at least 2 of SPY, IWM, DIA (L1: p < 0.05 for the
  average and at least 2 of 3 above 0). LEANS = right sign on QQQ and in at least 2 of the 3. Otherwise AGAINST.
  L2 to L4: 5,000 shuffles, seed 27. Thirteen tests: by luck alone up to 0.65 would reach p < 0.05 on QQQ.
  A HOLDS is a lead, never a rule change: a new card version, one test, Jose's yes, and new live days.
LIMITS: the ideas' records overlap in days; the cards were chosen after peeks at QQQ, and SPY / DIA / IWM move with QQQ;
  1 cent a share is light for DIA; exits on minute bars. So the chances below are on the kind side, not exact.

Usage (LEARNER_DATA = folder with SYMBOL-1min-YEAR.json for QQQ, SPY, IWM, DIA):
  credibility.py run                       everything above; writes trader/research/learner/credibility.json
  credibility.py idea CARDFILE             the same pull for another W4 card whose sealed look is already done (added 27 Dec
                                           after w4-opex-fade passed; same model; 0.0049 R quote cost; no logic tests)
  credibility.py live CARD R [R ...]       update with live results in R (net $ / $ risked), e.g. live w4-open-impulse 1 -1
"""
import json
import math
import os
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lab  # noqa: E402

SAVE = os.path.join(lab.OUT, "credibility.json")
MK = ["QQQ", "SPY", "IWM", "DIA"]
LIVE = {"w4-open-impulse": 4, "w4-gap-confirm-0945": 14}          # card -> decision minute
QUOTE = {"w4-open-impulse": 0.0049, "w4-gap-confirm-0945": 0.0140}
# the two learning models need W4's own model data: their recorded ledger results (mean, sd, trades) are used instead.
# Added after the first run stopped on them, before any card result was seen.
RECORDED = {"w4-ridge-wf": (-0.0035, 0.6416, 140), "w4-ridge-xasset": (0.0323, 0.5629, 82), "w4-smooth-long": (0.058, 0.7007, 407)}
COPIES = ("w4_gap_confirm.py", "w4_gap_confirm_early.py", "desk_drift_burst.py")       # the last one was stopped untested
SPLIT, S0 = "2020-07-01", 0.05
TAUS, OMS = np.linspace(0.001, 0.15, 40), np.linspace(0.0005, 0.09, 30)
Phi = lambda z: 0.5 * math.erfc(-z / math.sqrt(2))  # noqa: E731


def load(sym, src):
    """lab.load for another symbol: same loader, same sessions rule."""
    with tempfile.TemporaryDirectory() as d:
        for y in range(2016, 2028):
            p = os.path.join(src, "%s-1min-%d.json" % (sym, y))
            if os.path.exists(p):
                os.symlink(os.path.abspath(p), os.path.join(d, "QQQ-1min-%d.json" % y))
        lab.DATA = d
        try:
            return lab.load(True)
        finally:
            lab.DATA = src


def signal(card, days, i, s=0):
    """The two cards' rules, written straight from their files; s moves the impulse's start minute (test L5 only)."""
    D = days[i]
    if card == "w4-open-impulse":
        if i < 20:
            return None
        k, mv = s + 4, D.c[s + 4] / D.o[s] - 1
        av = np.mean([abs(p.c[s + 4] / p.o[s] - 1) for p in days[i - 20:i]])
        if av <= 0 or mv == 0 or abs(mv) < av:
            return None
        side, dose = (1 if mv > 0 else -1), abs(mv) / av
    else:
        if i < 1:
            return None
        k, g = 14, D.o[0] / days[i - 1].c[-1] - 1
        if abs(g) < 0.0035 or g * (D.c[14] / D.o[0] - 1) <= 0:
            return None
        side, dose = (1 if g > 0 else -1), abs(g)
    p = float(D.c[k])
    return k, dose, {"side": side, "stop": p * (1 - side * 0.01), "take": None, "hold": None}


def trades(card, days, s=0):
    out = []
    for i in range(len(days)):
        z = signal(card, days, i, s)
        t = lab.fill(days[i], z[0] + 1, z[2]) if z else None
        if t:
            t.update(i=i, dose=z[1], R=t["net"] / lab.RISK)
            out.append(t)
    return out


def rec(T):
    """(mean, squared standard error, sd per trade, n) of a trade list, clustered by day."""
    x = {}
    for t in T:
        x.setdefault(t["date"], []).append(t["net"] / lab.RISK)
    a, n = np.array([sum(v) for v in x.values()]), len(T)
    m = a.sum() / n
    c = np.array([len(v) for v in x.values()])
    return float(m), float(((a - m * c) ** 2).sum() / n ** 2), float(np.std([t["net"] / lab.RISK for t in T])), n


def covs(sets):
    """Noise covariance of the four markets' means, matched by day."""
    e = [{t["date"]: t["R"] - np.mean([u["R"] for u in T]) for t in T} for T in sets]
    return np.array([[sum(a[d] * b[d] for d in a if d in b) / len(a) / len(b) for b in e] for a in e])


def posterior(y, S, idea, target):
    """y: means; S: noise covariance; idea: idea number of each mean; target: which mean's true edge. -> mean, sd, Z"""
    y, idea = np.asarray(y, float), np.asarray(idea)
    same, n = (idea[:, None] == idea[None, :]).astype(float), len(y)
    rows = []
    for ta in TAUS:
        for om in OMS:
            P = S0 ** 2 + ta ** 2 * same + om ** 2 * np.eye(n)
            V = P + S
            L = np.linalg.cholesky(V)
            z = np.linalg.solve(L, y)
            lp = -0.5 * z @ z - np.log(np.diag(L)).sum() - ta ** 2 / 2 / 0.05 ** 2 - om ** 2 / 2 / 0.03 ** 2
            w = np.linalg.solve(V, P[target])
            rows.append((lp, w @ y, P[target, target] - w @ P[target], w[target]))
    lp, m, v, z = np.array(rows).T
    p = np.exp(lp - lp.max())
    p /= p.sum()
    mm = p @ m
    return float(mm), float(math.sqrt(p @ (v + (m - mm) ** 2))), float(p @ z)


def year_change(T):
    """DerSimonian-Laird: true variance of the edge between calendar years (0 = steady)."""
    g = {}
    for t in T:
        g.setdefault(t["date"][:4], []).append(t["R"])
    g = {y: v for y, v in g.items() if len(v) >= 10}
    m, w = np.array([np.mean(v) for v in g.values()]), np.array([len(v) / np.var(v, ddof=1) for v in g.values()])
    q = (w * (m - (w @ m) / w.sum()) ** 2).sum()
    return max(0.0, (q - len(m) + 1) / (w.sum() - (w ** 2).sum() / w.sum())), {y: round(float(np.mean(v)), 3)
                                                                               for y, v in g.items()}


def tell(name, m, s, sd, yv, cost):
    print("  edge %+.3f R a trade (90%% range %+.3f to %+.3f) | chance it is above zero %.0f%% | after real prices %+.3f R, "
          "%.0f%%" % (m, m - 1.645 * s, m + 1.645 * s, 100 * Phi(m / s), m - cost, 100 * Phi((m - cost) / s)))
    for n in (20, 100, 250):
        print("  next %3d trades end in profit: %.0f%%" % (n, 100 * Phi((m - cost) / math.sqrt(s * s + yv + sd * sd / n))))
    print("  live trades that weigh as much as everything known so far: %d" % round(sd * sd / (s * s)))


def one_sided(x):
    x = np.asarray(x, float)
    return float(x.mean()), 1 - Phi(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))


def shuffle(x, r, rng):
    """One-sided p that x goes with r (correlation; x is ranks or a 0/1 flag)."""
    x, r = np.asarray(x, float), np.asarray(r, float)
    x, r = x - x.mean(), r - r.mean()
    c = x @ r
    return float(c / math.sqrt((x @ x) * (r @ r))), float((1 + sum(x @ rng.permutation(r) >= c for _ in range(5000))) / 5001)


def logic(card, days, T):
    rng, k, out = np.random.default_rng(27), LIVE[card], {}
    at = {m: {d.date.isoformat(): d for d in days[m]} for m in MK}
    A = {}
    for m in MK:
        A[m] = [[t["R"] for t in T[m]], [t["dose"] for t in T[m]]]
        fam, vol, late = [], [], []
        for t in T[m]:
            o = [at[x].get(t["date"]) for x in MK if x != m]
            fam.append(float(all(d is not None and t["side"] * (d.c[k] - d.o[0]) > 0 for d in o)))
            p = days[m][max(0, t["i"] - 20):t["i"]]
            vol.append(float(days[m][t["i"]].v[:k + 1].sum() > np.mean([d.v[:k + 1].sum() for d in p])))
            if t["j"] > 60:
                late.append(t["side"] * (t["x"] - days[m][t["i"]].o[60]) / abs(t["px"] - t["stop"]))
        A[m] += [fam, vol, late]
    day = {}
    for m in MK[1:]:
        for t in T[m]:
            day.setdefault(t["date"], []).append(t["R"])
    mean, p = one_sided([np.mean(v) for v in day.values()])
    each = [float(np.mean(A[m][0])) for m in MK[1:]]
    out["L1 other markets"] = (mean, p, each)

    def add(name, f):
        v = [f(m) for m in MK]
        out[name] = (v[0][0], v[0][1], [x[0] for x in v[1:]])

    rank = lambda v: np.argsort(np.argsort(v))  # noqa: E731
    add("L2 dose", lambda m: shuffle(rank(A[m][1]), A[m][0], rng))
    for name, c in (("L3 family", 2), ("L4 volume", 3)):
        def diff(m, c=c):
            f, r = np.array(A[m][c]), np.array(A[m][0])
            return float(r[f == 1].mean() - r[f == 0].mean()), shuffle(f, r, rng)[1]
        add(name, diff)
        print("    %s: QQQ %d yes, %d no" % (name, sum(A["QQQ"][c]), len(A["QQQ"][c]) - sum(A["QQQ"][c])))
    if card == "w4-open-impulse":
        def clock(m):
            b = [t["R"] for s in (90, 150, 210) for t in trades(card, days[m], s)]
            a = A[m][0]
            d = np.mean(a) - np.mean(b)
            return float(d), 1 - Phi(d / math.sqrt(np.var(a) / len(a) + np.var(b) / len(b)))
        add("L5 clock", clock)
    add("L6 keeps arriving", lambda m: one_sided(A[m][4]))
    add("L7 both ways", lambda m: min((one_sided([t["R"] for t in T[m] if t["side"] == s]) for s in (1, -1)),
                                     key=lambda v: v[0]))
    for n, (v, p, o) in out.items():
        ok = sum(x > 0 for x in o) >= 2 and v > 0
        verdict = "HOLDS" if ok and p < 0.05 else "LEANS" if ok else "AGAINST"
        out[n] = [round(v, 4), round(p, 4), [round(x, 4) for x in o], verdict]
        print("  %-18s %-7s QQQ%s %+.3f, p %.3f | SPY %+.3f IWM %+.3f DIA %+.3f" % (
            n, verdict, "*" if n.startswith("L1") else " ", v, p, *o))
    return out


def run():
    src = lab.DATA
    days = {m: load(m, src) for m in MK}
    print("sessions:", {m: "%d, %s to %s" % (len(d), d[0].date, d[-1].date) for m, d in days.items()})
    T = {c: {m: trades(c, days[m]) for m in MK} for c in LIVE}
    cards = os.path.join(HERE, "cards")
    older, ideas = [d for d in days["QQQ"] if d.date < lab.SEALED_FROM], {}
    for f in sorted(os.listdir(cards)):
        if f.endswith(".py") and f not in COPIES:
            M = lab.load_card(os.path.join(cards, f))
            ideas[M.ID] = [] if M.ID in RECORDED else lab.run(os.path.join(cards, f), older)
    for c in LIVE:                                                # my rewrite of the rules must equal the lab's own trades
        a = [(t["date"], t["side"], t["q"], round(t["net"], 6)) for t in ideas[c]]
        b = [(t["date"], t["side"], t["q"], round(t["net"], 6)) for t in T[c]["QQQ"] if t["date"] < str(lab.SEALED_FROM)]
        if a != b:
            raise SystemExit("CHECK FAILED: %s differs from the lab" % c)
    print("check: both cards equal the lab trade for trade; ideas in the model: %d" % len(ideas))

    names = sorted(ideas)
    h1 = {c: [t for t in ideas[c] if t["date"] < SPLIT] for c in names}
    h2 = {c: [t for t in ideas[c] if t["date"] >= SPLIT] for c in names}
    use = [c for c in names if len(h1[c]) >= 20 and len(h2[c]) >= 20]
    r1, r2 = [rec(h1[c]) for c in use], np.array([rec(h2[c])[0] for c in use])
    raw = np.array([r[0] for r in r1])
    pulled = np.array([posterior(raw, np.diag([r[1] for r in r1]), range(len(use)), i)[0] for i in range(len(use))])
    e = [float(((x - r2) ** 2).mean()) for x in (raw, pulled, 0 * raw)]
    print("\nM1 does the model forecast better? %d ideas, first half -> second half. Mean squared error x1000: raw %.2f, "
          "credibility %.2f, always zero %.2f -> %s" % (len(use), *[1000 * x for x in e], "HOLDS" if e[1] < e[0] else "FAILS"))
    for c, a, b, d in zip(use, raw, pulled, r2):
        print("    %-22s first half %+.3f | pulled %+.3f | second half %+.3f" % (c, a, b, d))

    save = {"M1": e, "cards": {}}
    for c in LIVE:
        rest = [n for n in names if n != c]
        R = [(RECORDED[n][0], RECORDED[n][1] ** 2 / RECORDED[n][2]) if n in RECORDED else rec(ideas[n]) for n in rest]
        X = [rec(T[c][m]) for m in MK]
        y = [r[0] for r in R] + [r[0] for r in X]
        S = np.zeros((len(y), len(y)))
        S[:len(R), :len(R)] = np.diag([r[1] for r in R])
        S[len(R):, len(R):] = covs([T[c][m] for m in MK])
        idea, j = list(range(len(R))) + [len(R)] * 4, len(R)
        q = posterior(y[:j + 1], S[:j + 1, :j + 1], idea[:j + 1], j)
        m, s, z = posterior(y, S, idea, j)
        yv, per = year_change(T[c]["QQQ"])
        sd = X[0][2]
        print("\n== %s" % c)
        print("  raw record: " + " | ".join("%s %+.3f R, %d trades, t %.2f" % (k, r[0], r[3], r[0] / math.sqrt(r[1]))
                                           for k, r in zip(MK, X)))
        print("  QQQ alone, pulled by all ideas: %+.3f R, chance above zero %.0f%%, credibility Z %.2f" % (
            q[0], 100 * Phi(q[0] / q[1]), q[2]))
        print("  with SPY, IWM and DIA added:")
        tell(c, m, s, sd, yv, QUOTE[c])
        print("  by year (R a trade):", per, "| change between years, sd %.3f R" % math.sqrt(yv))
        save["cards"][c] = {"m": m, "s": s, "sd": sd, "yv": yv, "cost": QUOTE[c], "logic": logic(c, days, T[c])}
    os.makedirs(lab.OUT, exist_ok=True)
    json.dump(save, open(SAVE, "w"), indent=1)


def idea(path):
    src, M, base = lab.DATA, lab.load_card(path), os.path.basename(path)
    if not any(r["kind"] == "look" and r["id"] == M.ID for r in lab.rows()) and "--looked" not in sys.argv:
        raise SystemExit("refused: no sealed look on record here for %s (add --looked if window 4 has done it)" % M.ID)
    T = {}
    for m in MK:
        T[m] = lab.run(path, load(m, src))
        for t in T[m]:
            t["R"] = t["net"] / lab.RISK
    older, cards, R = [d for d in load("QQQ", src) if d.date < lab.SEALED_FROM], os.path.join(HERE, "cards"), []
    for f in sorted(os.listdir(cards)):
        if f.endswith(".py") and f not in COPIES and f != base:
            c = lab.load_card(os.path.join(cards, f)).ID
            v = RECORDED.get(c)
            R.append((v[0], v[1] ** 2 / v[2]) if v else rec(lab.run(os.path.join(cards, f), older)))
    X, j = [rec(T[m]) for m in MK], len(R)
    y, S = [r[0] for r in R] + [x[0] for x in X], np.zeros((j + 4, j + 4))
    S[:j, :j], S[j:, j:] = np.diag([r[1] for r in R]), covs([T[m] for m in MK])
    ids = list(range(j)) + [j] * 4
    q, (m, s, z), (yv, per) = posterior(y[:j + 1], S[:j + 1, :j + 1], ids[:j + 1], j), posterior(y, S, ids, j), year_change(T["QQQ"])
    print("== %s, other ideas in the model: %d" % (M.ID, j))
    print("  raw record: " + " | ".join("%s %+.3f R, %d trades, t %.2f" % (k, r[0], r[3], r[0] / math.sqrt(r[1])) for k, r in zip(MK, X)))
    print("  QQQ alone, pulled: %+.3f R, chance above zero %.0f%%, Z %.2f" % (q[0], 100 * Phi(q[0] / q[1]), q[2]))
    tell(M.ID, m, s, X[0][2], yv, 0.0049)
    g = {}
    for t in T["QQQ"]:
        g.setdefault(t["date"][:4], []).append(t["R"])
    print("  by year (R a trade, trades):", {a: (round(float(np.mean(v)), 3), len(v)) for a, v in g.items()})
    r = np.sort([t["R"] for t in T["QQQ"]])
    print("  won %.0f%% | total R %.1f, without the 5 best %.1f | dates of the last 3: %s" % (
        100 * np.mean(r > 0), r.sum(), r[:-5].sum(), [t["date"] for t in T["QQQ"][-3:]]))
    p = json.load(open(SAVE)) if os.path.exists(SAVE) else {"cards": {}}
    p["cards"][M.ID] = {"m": m, "s": s, "sd": X[0][2], "yv": yv, "cost": 0.0049}
    json.dump(p, open(SAVE, "w"), indent=1)


def health(R, m0):
    """Is a live card below its promise m0? A betting score (Waudby-Smith and Ramdas 2020, arXiv 2010.09686; Ville's
    inequality): four small bets against the card, averaged. A card that keeps its promise reaches 20 at most 5% of the
    time however often one looks. -> (score now, highest score). RED = the highest reached 20, AMBER = 5."""
    K, top, E = [1.0] * 4, 1.0, 1.0
    for r in R:
        K = [k * max(0.0, 1 - b * (r - m0)) for k, b in zip(K, (0.05, 0.10, 0.20, 0.40))]
        E = sum(K) / 4
        top = max(top, E)
    return E, top


def live(card, R):
    p, n = json.load(open(SAVE))["cards"][card], len(R)
    m0 = p["m"] - p["cost"]                                       # live fills already contain the real price
    if n:
        w = p["s"] ** 2 / (p["s"] ** 2 + p["sd"] ** 2 / n)
        m, s = m0 + w * (np.mean(R) - m0), p["s"] * math.sqrt(1 - w)
        print("%s: %d live trades, average %+.3f R, weight of the live record %.0f%%" % (card, n, np.mean(R), 100 * w))
    else:
        m, s = m0, p["s"]
    tell(card, m, s, p["sd"], p["yv"], 0.0)
    E, top = health(R, m0)
    print("  health light %s: score %.1f, highest %.1f (20 = below its promise of %+.3f R, wrong at most 5%% of the time). "
          "Information only" % ("RED" if top >= 20 else "AMBER" if top >= 5 else "GREEN", E, top, m0))


if __name__ == "__main__":
    if sys.argv[1:] == ["run"]:
        run()
    elif len(sys.argv) > 2 and sys.argv[1] == "idea":
        idea(sys.argv[2])
    elif len(sys.argv) > 2 and sys.argv[1] == "live":
        live(sys.argv[2], [float(x) for x in sys.argv[3:]])
    else:
        raise SystemExit(__doc__)
