"""W4 card w4-ridge-xasset: the v1 walk-forward ridge with OTHER ETFs' minute bars as inputs (pre-registered, one try)."""
import hashlib
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import xbars  # noqa: E402

ID = "w4-ridge-xasset"
WHY = (
    "Version 2 of w4-ridge-wf (try 14, FAIL). ONLY the inputs change: v1 used QQQ's own bars and found nothing; the "
    "published intraday predictability of the market comes from OTHER information: the VIX (Ferreira and Medeiros, arXiv "
    "2112.15108: VIX the strongest predictor of SPY minute returns), cross-sectional factor returns such as size "
    "(Aleti, Bollerslev and Siggaard 2025, Management Science), constituent/sector returns (Huddleston, Liu and Stentoft "
    "2023, JFEc), and macro risk-appetite assets (credit, rates, dollar: Judgment from the macro-finance literature, no "
    "intraday paper read). Inputs are ETFs (no look-ahead from picking today's biggest stocks): VIXY, SPY, IWM, SMH, XLK, "
    "TLT, HYG, all split-adjusted, returns only (VIXY has many reverse splits). "
    "RULE, unchanged from v1: decision minutes 09:44, 10:44, 11:44, 12:44, 13:44, one position at a time; two ridge models "
    "(LONG and SHORT R after costs under the lab's exits: next open, stop 1%, 1R cap, 15:54 flat); trade the larger "
    "prediction only if above MARGIN 0.05 R; yearly refit on 1 Jan, expanding window from 2016-04-01, 7-day embargo, first "
    "trades 2019; alpha from 0.1..10000 chosen inside each window (last 25% after a 7-day gap); the 2025+ model fitted on "
    "older years only and frozen; model file pinned by MODEL_SHA. AMENDMENT before any fit or test (data coverage only): UUP was dropped because it has a full session (300+ real minutes) on only 644 of 2,246 days in 2016-2024, so it would have blocked about 70% of days; 12 inputs remain. Note: the 15-minute inputs need 15 earlier bars, so the 09:44 decision never qualifies (features() returns None for k < 15); in effect v2 decides at 10:44, 11:44, 12:44 and 13:44. If any input symbol has no session that day, no trade. "
    "Other symbols' bars come through research/learner/xbars.py, cut at the same minute k (selftest_xbars.py: cut and leak "
    "test); lab.py is unchanged. LIVE USE would need each symbol's minute bars every minute in trader.py (IEX feed; HYG prints "
    "thinly): not built. HONEST NOTE: my earlier peeks and tries on these years shaped my priors, but I have "
    "NOT looked at how these ETFs relate to QQQ before committing this card; plumbing checked on shuffled and planted "
    "targets before the real fit.")

DECISIONS = (14, 74, 134, 194, 254)
MINUTES = list(DECISIONS)
MARGIN, STOP_PCT = 0.05, 0.01
MODEL_SHA = "8b401ead92325ea87ec07046056932ccac49c8b692082906deed9e0413696c58"  # sha256 of models/w4_ridge_xasset.json (built 27 Dec 2026)
SYMS = ("VIXY", "SPY", "IWM", "SMH", "XLK", "TLT", "HYG")

FEATURES = [
    ("vixy_open", "VIXY move since its 09:30 open, in units of its 20-day average |open-to-close|: volatility shock today"),
    ("vixy_30", "VIXY's last 30 minutes (same units): a fresh change in fear"),
    ("vixy_gap", "VIXY overnight gap (same units): fear arriving before the open"),
    ("spy_vs_qqq", "SPY minus QQQ since the open (each in own units): is the broad market ahead of tech"),
    ("iwm_vs_spy", "IWM minus SPY since the open: size factor / risk appetite (factor-return predictability)"),
    ("smh_vs_qqq", "SMH minus QQQ since the open: chips leading or lagging the index they drive"),
    ("xlk_vs_qqq", "XLK minus QQQ since the open: large tech vs the Nasdaq-100 as a whole"),
    ("tlt_open", "TLT since the open: rates moving (rate-sensitive growth stocks)"),
    ("hyg_open", "HYG since the open: credit risk appetite"),
    ("spy_vs_qqq_15", "SPY minus QQQ over the last 15 minutes: a fresh divergence"),
    ("smh_vs_qqq_15", "SMH minus QQQ over the last 15 minutes: chips moving first"),
    ("hyg_gap", "HYG overnight gap: credit news overnight"),
]


def _unit(sessions):
    v = [abs(float(s["c"][-1]) / float(s["o"][0]) - 1) for s in sessions]
    return sum(v) / len(v) if v and sum(v) > 0 else None


def features(day):
    """12 inputs at the last closed bar day.k, from bars up to k (all symbols) and complete earlier sessions only."""
    k, P = day.k, day.prev
    if len(P) < 20 or k < 15:
        return None
    qo, qc = float(day.o[0]), day.c
    qu = sum(abs(float(p.c[-1]) / float(p.o[0]) - 1) for p in P[-20:]) / 20.0
    if qu <= 0:
        return None
    q_open = (float(qc[k]) / qo - 1) / qu
    q_15 = (float(qc[k]) / float(qc[k - 15]) - 1) / qu
    X = {}
    for s in SYMS:
        b = xbars.cut(s, day.date, k)
        ps = xbars.prev_sessions(s, day.date, 20)
        if b is None or len(ps) < 20:
            return None
        u = _unit(ps)
        if not u:
            return None
        o0, ck = float(b["o"][0]), float(b["c"][k])
        X[s] = {"open": (ck / o0 - 1) / u, "m15": (ck / float(b["c"][k - 15]) - 1) / u,
                "m30": (ck / float(b["c"][max(0, k - 30)]) - 1) / u,
                "gap": (o0 / float(ps[-1]["c"][-1]) - 1) / u}
    x = [X["VIXY"]["open"], X["VIXY"]["m30"], X["VIXY"]["gap"],
         X["SPY"]["open"] - q_open, X["IWM"]["open"] - X["SPY"]["open"],
         X["SMH"]["open"] - q_open, X["XLK"]["open"] - q_open,
         X["TLT"]["open"], X["HYG"]["open"],
         X["SPY"]["m15"] - q_15, X["SMH"]["m15"] - q_15, X["HYG"]["gap"]]
    return [max(-10.0, min(10.0, float(z))) for z in x]


_MODELS = None
MODEL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "w4_ridge_xasset.json")


def models():
    global _MODELS
    if _MODELS is None:
        raw = open(MODEL_FILE, "rb").read()
        if hashlib.sha256(raw).hexdigest() != MODEL_SHA:
            raise RuntimeError("w4-ridge-xasset: model file does not match MODEL_SHA")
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
