"""W4 card w4-ridge-wf: a walk-forward ridge model that combines many weak signals (pre-registered, one try)."""
import hashlib
import json
import math
import os

import numpy as np

ID = "w4-ridge-wf"
WHY = (
    "Design from the literature (reading_log.md, 27 Dec): with many weak signals, ridge beats sparse and tree models "
    "(Shen and Xiu, via Chicago Booth Review); combining weak predictors beats single ones (Rapach, Strauss and Zhou 2010, "
    "RFS); walk-forward with an embargo is the honest test (Lopez de Prado 2018, ch. 7); intraday market predictability "
    "is real but thin and fading (Huddleston, Liu and Stentoft 2023; Aleti, Bollerslev and Siggaard 2025). "
    "RULE. Decision minutes 09:44, 10:44, 11:44, 12:44, 13:44 (k = 14, 74, 134, 194, 254), one position at a time. At each, "
    "15 features (FEATURES below, each with its reason) known at that minute are fed to two ridge models fitted on past "
    "days only: one predicts the R after costs of a LONG, the other of a SHORT, where the trade is: fill at the next open, "
    "stop 1% from the signal price, take capped at 1R by the lab, out at the 15:54 flat (the lab's own exits). Trade the "
    "side with the larger prediction only if it is above MARGIN = 0.05 R (costs are already inside the target; the margin "
    "is fixed before fitting). "
    "SCHEDULE. Retrained once a year on 1 Jan, expanding window from 2016-04-01, embargo 7 calendar days before the year "
    "starts; first model for 2019 (2016-2018 trade nothing). Features standardised inside each training window. Ridge "
    "alpha chosen inside each training window only: grid 0.1, 1, 10, 100, 1000, 10000, the last 25% of the window as "
    "validation after a 7-day gap, minimum validation squared error averaged over both models, then refit on the window. "
    "The model for 2025 on (sealed years and live) is fitted on older years only, ending 7 days before 2024-12-26, and "
    "frozen. Model file models/w4_ridge_wf.json, built by research/learner/ml_build.py; its sha256 is MODEL_SHA below "
    "and the card refuses to trade if the file differs. "
    "HONEST NOTE: my earlier peeks (17) and tries (13) on these older years are in my head and shaped the feature list "
    "(e.g. the opening impulse, gap, trend so far); the walk-forward fit keeps each prediction out of sample, but my "
    "choice of features is not. The plumbing was checked on shuffled targets before the real fit (no edge expected).")

DECISIONS = (14, 74, 134, 194, 254)
MINUTES = list(DECISIONS)
MARGIN, STOP_PCT = 0.05, 0.01
MODEL_SHA = "efc8c868d98702b96329a9f05aedb5820cae67496a359885eaa3a340f5b2f6b3"            # sha256 of models/w4_ridge_wf.json (built 27 Dec 2026 by ml_build.py build)

# name: reason
FEATURES = [
    ("trend_open", "move from the 09:30 open, in units of the 14-day average |open-to-close|: intraday trend so far"),
    ("ret15", "last 15 minutes' move (same units): short-term push or exhaustion"),
    ("ret60", "last 60 minutes' move (or since the open): medium-term push"),
    ("gap", "overnight gap (same units): overnight information and its typical partial give-back"),
    ("impulse5", "first-5-minute move over its 20-day average size: opening one-sided flow (W4 try 10)"),
    ("range_pos", "where the price sits in today's range so far (-0.5 low .. +0.5 high)"),
    ("vwap_dist", "distance from session VWAP (same units): who is ahead today, buyers or sellers"),
    ("day_range", "log of today's range so far over the 14-day average daily range: how active the day is"),
    ("relvol", "log of today's volume so far over the 20-day average volume to the same minute: participation"),
    ("prev_ret", "yesterday's close-to-close move (same units): one-day reversal/continuation"),
    ("prev_clv", "where yesterday closed in its range (-0.5 .. +0.5): late pressure yesterday"),
    ("ret5d", "last 5 days' move to yesterday's close, over sqrt(5) units: short-term trend"),
    ("vol_regime", "log of the 14-day over the 60-day average daily range: volatility regime"),
    ("efficiency", "|move from open| over the sum of |1-minute moves|: trend cleanliness so far"),
    ("tod", "the decision minute as a share of the session: time of day"),
]


def features(day):
    """The 15 features at the last closed bar day.k, from day's bars up to k and complete earlier sessions only."""
    k, P = day.k, day.prev
    if len(P) < 60:
        return None
    o0, c = float(day.o[0]), day.c
    oc = [abs(float(p.c[-1]) / float(p.o[0]) - 1) for p in P[-14:]]
    a14 = sum(oc) / 14.0
    rng14 = sum(float(p.h.max() - p.l.min()) / float(p.o[0]) for p in P[-14:]) / 14.0
    rng60 = sum(float(p.h.max() - p.l.min()) / float(p.o[0]) for p in P[-60:]) / 60.0
    a5 = sum(abs(float(p.c[4]) / float(p.o[0]) - 1) for p in P[-20:]) / 20.0
    vol20 = sum(float(p.v[:k + 1].sum()) for p in P[-20:]) / 20.0
    if a14 <= 0 or rng14 <= 0 or rng60 <= 0 or a5 <= 0 or vol20 <= 0:
        return None
    pc, ppc = float(P[-1].c[-1]), float(P[-2].c[-1])
    ph, pl = float(P[-1].h.max()), float(P[-1].l.min())
    ck = float(c[k])
    hi, lo = float(day.h[:k + 1].max()), float(day.l[:k + 1].min())
    v = day.v[:k + 1]
    typ = (day.h[:k + 1] + day.l[:k + 1] + c[:k + 1]) / 3.0
    vwap = float((typ * v).sum() / v.sum()) if v.sum() > 0 else ck
    path = float(np.abs(np.diff(c[:k + 1])).sum())
    x = [
        (ck / o0 - 1) / a14,
        (ck / float(c[max(0, k - 15)]) - 1) / a14,
        (ck / float(c[max(0, k - 60)]) - 1) / a14,
        (o0 / pc - 1) / a14,
        (float(c[4]) / o0 - 1) / a5 if k >= 4 else 0.0,
        ((ck - lo) / (hi - lo) - 0.5) if hi > lo else 0.0,
        (ck - vwap) / ck / a14,
        math.log(max((hi - lo) / o0, 1e-6) / rng14),
        math.log(max(float(v.sum()), 1.0) / vol20),
        (pc / ppc - 1) / a14,
        ((pc - pl) / (ph - pl) - 0.5) if ph > pl else 0.0,
        (pc / float(P[-6].c[-1]) - 1) / a14 / math.sqrt(5),
        math.log(rng14 / rng60),
        abs(ck - o0) / path if path > 0 else 0.0,
        k / 390.0,
    ]
    return [max(-10.0, min(10.0, float(z))) for z in x]


_MODELS = None
MODEL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "w4_ridge_wf.json")


def models():
    global _MODELS
    if _MODELS is None:
        raw = open(MODEL_FILE, "rb").read()
        if hashlib.sha256(raw).hexdigest() != MODEL_SHA:
            raise RuntimeError("w4-ridge-wf: model file does not match MODEL_SHA")
        _MODELS = {int(y): m for y, m in json.loads(raw.decode())["models"].items()}
    return _MODELS


def predict(m, x):
    z = (np.array(x) - np.array(m["mean"])) / np.array(m["sd"])
    return float(z @ np.array(m["long"]["coef"]) + m["long"]["b"]), float(z @ np.array(m["short"]["coef"]) + m["short"]["b"])


def signal(day):
    if day.k not in DECISIONS:
        return None
    M = models()
    ys = [y for y in M if y <= day.date.year]
    if not ys:
        return None                      # before the first model year: no trades
    x = features(day)
    if x is None:
        return None
    pl, ps = predict(M[max(ys)], x)
    if max(pl, ps) <= MARGIN:
        return None
    side = 1 if pl >= ps else -1
    p = float(day.c[day.k])
    return {"side": side, "stop": p * (1 - side * STOP_PCT), "take": None, "hold": None}
