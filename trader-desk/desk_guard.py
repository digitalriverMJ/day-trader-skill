#!/usr/bin/env python3
"""The desk's guard: Jose's YES bound to the exact ticket, a tamper-evident approval log, and a HALT file.

Approved by Jose on 5 Dec 2026 ("Yes Yes", with a review once it is added). Ideas from three outside
repos read on 5 Dec 2026 (claude-ads: approval bound to a plan hash; Vibe-Trading: a halt file and a
hash-chained ledger). No code was copied. Nothing here places, changes or cancels an order.

1. YES bound to the ticket. When Jose says YES to a ticket, `record_yes` stores the ticket, a snapshot
   of the moment (price, position, cash) and the SHA-256 fingerprint of the ticket. Right before the
   order is sent (or a simulated fill is logged), `check_send` recomputes the fingerprint of the
   ticket about to go out and compares a fresh snapshot. The YES no longer counts, and Jose is asked
   again, when:
     - the ticket differs in any field (symbol, side, quantity, type, prices, time in force);
     - the price moved more than MAX_MOVE_PCT from the snapshot (opening orders only);
     - the position changed (a fill, a partial fill or a manual trade happened in between);
     - the YES is older than MAX_AGE_MIN minutes (opening orders only);
     - the desk is HALTED (opening orders only; getting out is never blocked).
   MAX_MOVE_PCT and MAX_AGE_MIN are Judgment defaults, open to Jose's change.
2. Tamper-evident log. trader/desk/approvals.jsonl (out of git): one JSON line per YES, each carrying
   the hash of the line before it. Editing or deleting any earlier line breaks the chain, and
   `verify_chain` says where.
3. HALT file. trader/desk/HALT (out of git). While it exists no new entry ticket may be shown or
   approved; exits, the kill-switch tickets and flattening still work. Only Jose's own words lift it.
"""

import datetime
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk_core as core  # noqa: E402

# Fixed place whatever folder a check runs from: <repo>/trader/desk/ (DESK_GUARD_DIR overrides, for tests).
GUARD_DIR = os.environ.get("DESK_GUARD_DIR") or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "trader", "desk")
HALT = os.path.join(GUARD_DIR, "HALT")
APPROVALS = os.path.join(GUARD_DIR, "approvals.jsonl")
MAX_MOVE_PCT = 0.25
MAX_AGE_MIN = 10
GENESIS = "0" * 64


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def fingerprint(order):
    """SHA-256 of the ticket's fields, independent of key order and of number formatting."""
    norm = {k: (str(v) if not isinstance(v, (dict, list)) else v) for k, v in (order or {}).items() if v is not None}
    return hashlib.sha256(canon(norm).encode()).hexdigest()


def is_yes(text):
    words = re.findall(r"[a-z']+", str(text or "").lower())
    return bool(words) and ("yes" in words or words[0] == "y")


def is_opening(order, position_qty):
    """True when the order opens or adds to a position; False when it only reduces or closes one."""
    side = str(order.get("side", "")).lower()
    qty = float(order.get("qty") or 0)
    pos = float(position_qty or 0)
    if side == "sell":
        return not (pos > 0 and qty <= pos)
    return not (pos < 0 and qty <= -pos)


# ---------------------------------------------------------------- HALT
def halted(path=None):
    """The halt record (dict) when the desk is halted, else None."""
    path = path or HALT
    if not os.path.exists(path):
        return None
    return core.read_json(path, None) or {"reason": "HALT file present", "at": "?"}


def halt(reason, now=None, path=None):
    path = path or HALT
    doc = {"reason": str(reason or "no reason given"), "at": (now or core.now_ny()).strftime("%Y-%m-%d %H:%M"),
           "rule": "No new entry tickets. Exits, kill-switch tickets and flattening still work. Only Jose's words lift it."}
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    core.write_json(path, doc)
    return doc


def resume(words, path=None):
    path = path or HALT
    if not is_yes(words) and "resume" not in str(words or "").lower():
        raise core.DeskError("lifting the HALT needs Jose's own words (a YES or 'resume'): nothing changed")
    if os.path.exists(path):
        os.remove(path)
        return True
    return False


# ---------------------------------------------------------------- approval log
def _lines(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(x) for x in f if x.strip()]


def _record_hash(rec):
    body = {k: v for k, v in rec.items() if k != "hash"}
    return hashlib.sha256(canon(body).encode()).hexdigest()


def verify_chain(path=None):
    """(True, n) when every line links to the one before and its own hash matches; else (False, line number)."""
    path = path or APPROVALS
    prev = GENESIS
    rows = _lines(path)
    for n, rec in enumerate(rows, 1):
        if rec.get("prev") != prev or rec.get("hash") != _record_hash(rec):
            return False, n
        prev = rec["hash"]
    return True, len(rows)


def record_yes(order, snapshot, yes_text, card="", now=None, path=None, halt_path=None):
    """Store Jose's YES to this exact ticket. snapshot: {"price", "position", "cash"} at the moment of the YES."""
    path, halt_path = path or APPROVALS, halt_path or HALT
    if not is_yes(yes_text):
        raise core.DeskError("no YES in %r: nothing recorded" % (yes_text,))
    opening = is_opening(order, snapshot.get("position"))
    h = halted(halt_path)
    if h and opening:
        raise core.DeskError("the desk is HALTED (%s, since %s): no new entries, nothing recorded" % (h.get("reason"), h.get("at")))
    ok, n = verify_chain(path)
    if not ok:
        raise core.DeskError("the approval log is broken at line %d (edited or deleted?): nothing recorded; tell Jose" % n)
    rows = _lines(path)
    rec = {"seq": len(rows) + 1, "at": (now or core.now_ny()).strftime("%Y-%m-%d %H:%M:%S"), "card": card,
           "order": order, "ticket_sha256": fingerprint(order), "snapshot": snapshot, "opening": opening,
           "yes": str(yes_text), "prev": rows[-1]["hash"] if rows else GENESIS}
    rec["hash"] = _record_hash(rec)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a") as f:
        f.write(canon(rec) + "\n")
    return rec


def find(ticket_sha, path=None):
    path = path or APPROVALS
    rows = [r for r in _lines(path) if r.get("ticket_sha256") == ticket_sha]
    return rows[-1] if rows else None


def check_send(order, snapshot_now, now=None, path=None, halt_path=None,
               max_move_pct=MAX_MOVE_PCT, max_age_min=MAX_AGE_MIN):
    """Right before an order goes out: (True, [], rec) or (False, reasons, rec). False means ask Jose again."""
    path, halt_path = path or APPROVALS, halt_path or HALT
    reasons = []
    ok, n = verify_chain(path)
    if not ok:
        return False, ["the approval log is broken at line %d" % n], None
    sha = fingerprint(order)
    rec = find(sha, path)
    if rec is None:
        return False, ["no YES on record for this exact ticket (fingerprint %s...): any changed field needs a new YES" % sha[:12]], None
    snap = rec.get("snapshot") or {}
    if float(snapshot_now.get("position") or 0) != float(snap.get("position") or 0):
        reasons.append("the position changed since the YES (%s then, %s now)" % (snap.get("position"), snapshot_now.get("position")))
    if rec.get("opening"):
        h = halted(halt_path)
        if h:
            reasons.append("the desk is HALTED (%s)" % h.get("reason"))
        p0, p1 = float(snap.get("price") or 0), float(snapshot_now.get("price") or 0)
        if p0 > 0 and p1 > 0 and abs(p1 / p0 - 1) * 100 > max_move_pct:
            reasons.append("the price moved %.2f%% since the YES (%.2f then, %.2f now; limit %.2f%%)"
                           % ((p1 / p0 - 1) * 100, p0, p1, max_move_pct))
        t0 = datetime.datetime.strptime(rec["at"], "%Y-%m-%d %H:%M:%S")
        t1 = (now or core.now_ny()).replace(tzinfo=None)
        age = (t1 - t0).total_seconds() / 60
        if age > max_age_min:
            reasons.append("the YES is %.0f minutes old (limit %d)" % (age, max_age_min))
    return not reasons, reasons, rec
