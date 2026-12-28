"""ACCOUNT 2 WITH THE LOOK GATE (free-shadow-live-v2): research/free_shadow_live.py plus ONE change.

Jose, 28 Dec 2026, desk window: "every window must trade only with live windows. No window can trade blind."
Pre-registered before this code: research/cards/free-shadow-live-v2.json and research/free_shadow_live_v2_prereg.md.

The only change: before a NEW entry is sent, the runner reads trader/desk/shadow_acct/look_gate.json, a standing
look that window 2's session writes from the live chart about every 5 minutes. The entry goes out (exactly as v1
would send it) only if the look is at most 6 minutes old and allows that side:
    allow "long" -> longs only, "short" -> shorts only, "both" -> either, "none" -> no entry.
No file, a broken file or a stale look = no entry. A skipped entry prints SKIP-LOOK, goes to look_skips.jsonl, and
is followed on paper with free_shadow.py's own engine (`skips DATE`). Exits, stops, the keeper, the take, the close
half of a flip and the 15:54 flat are NEVER gated: they are v1's code, untouched.

v1 (research/free_shadow_live.py) is imported, not edited. This file's name ends in free_shadow_live.py on purpose,
so the desk's 15:56 flat check (trader-desk/flat_check.py) still sees the runner while it is alive.

Usage (keys never printed or stored; a proxy injects the real ones):
  ... python3 research/gated_free_shadow_live.py check
  ... SHADOW_ACCOUNT_NUMBER=PA3U28DVH python3 research/gated_free_shadow_live.py run --live
  ... python3 research/gated_free_shadow_live.py run --replay DATE [--look-file F]   (F: one look, or a JSONL of looks)
  python3 research/gated_free_shadow_live.py look long|short|both|none "why" PRICE    write the standing look
  python3 research/gated_free_shadow_live.py gate                                     print the look and its age
  python3 research/gated_free_shadow_live.py skips [DATE]                             skipped entries, on paper
"""
import argparse
import datetime as dt
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import free_shadow_live as L  # noqa: E402  (v1, unchanged)

CARD = "research/cards/free-shadow-live-v2.json"
GATE = os.path.join(L.BASE, "look_gate.json")
SKIPS = "look_skips.jsonl"
MAX_AGE = 360                 # seconds: a look older than 6 minutes allows nothing
ALLOWS = {"long": (1,), "short": (-1,), "both": (1, -1), "none": ()}

L.CARD = CARD                 # START lines and new ledgers name the v2 card; nothing else of v1 is changed


def parse_t(s):
    t = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("look time has no zone")
    return t.timestamp()


def read_looks(path):
    """One look (a JSON object) or a JSONL of looks, oldest first. [] when missing or unreadable."""
    try:
        txt = open(path).read().strip()
    except OSError:
        return []
    if not txt:
        return []
    try:
        x = json.loads(txt)
        return [x] if isinstance(x, dict) else []
    except ValueError:
        out = []
        for ln in txt.splitlines():
            try:
                y = json.loads(ln)
                if isinstance(y, dict):
                    out.append(y)
            except ValueError:
                continue
        return out


def decide(looks, side, at_ts):
    """(allowed, reason, look). The newest look stamped at or before at_ts is the one that counts."""
    good = []
    for x in looks:
        try:
            ts = parse_t(x["t"])
        except (KeyError, ValueError, TypeError):
            continue
        if ts <= at_ts + 1:
            good.append((ts, x))
    if not good:
        return False, "no look on file", None
    ts, x = max(good, key=lambda g: g[0])
    allow = str(x.get("allow", "")).lower()
    if allow not in ALLOWS:
        return False, "the look's allow %r is not long/short/both/none" % x.get("allow"), x
    age = at_ts - ts
    if age > MAX_AGE:
        return False, "the look is %d s old (over %d s)" % (age, MAX_AGE), x
    if side not in ALLOWS[allow]:
        return False, "the look allows %s, this entry is %s" % (allow, L.SIDEW[side]), x
    return True, "look %s (%d s old): %s" % (allow, age, x.get("why", "")), x


class GatedRunner(L.Runner):
    look_file = GATE
    gate_on = True            # replay without --look-file: off, the v1 replay

    def enter(self, line, side, qty, stop, ref, why, sim_key, entry_hm):
        if not self.gate_on:
            return super().enter(line, side, qty, stop, ref, why, sim_key, entry_hm)
        at_ts = self.clock if self.clock is not None else time.time()
        ok, reason, look = decide(read_looks(self.look_file), side, at_ts)
        if ok:
            return super().enter(line, side, qty, stop, ref, why + " | " + reason, sim_key, entry_hm)
        key, name, ids, card = line
        rec = {"day": self.day.isoformat(), "at": self.stamp(), "line": key, "name": name, "symbol": card["sym"],
               "side": side, "qty": qty, "ref": ref, "stop": round(stop, 2), "sim_key": sim_key,
               "entry_hm": entry_hm, "why_signal": why, "reason": reason, "look": look}
        with open(os.path.join(self.dir, SKIPS), "a") as f:
            f.write(json.dumps(rec) + "\n")
        self.say("SKIP-LOOK", line, "%s %s %d not sent (ref %.2f, stop %.2f): %s; followed on paper" % (
            card["sym"], L.SIDEW[side], qty, ref, stop, reason))
        return None


L.Runner = GatedRunner        # run_clock / run_replay in v1 build the runner by this name


def write_look(allow, why, price):
    allow = allow.lower()
    if allow not in ALLOWS:
        raise SystemExit("allow must be long, short, both or none")
    x = {"t": dt.datetime.now(L.NY).isoformat(timespec="seconds"), "allow": allow, "why": why, "price": float(price)}
    os.makedirs(os.path.dirname(GATE), exist_ok=True)
    tmp = GATE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(x, f)
    os.replace(tmp, GATE)
    with open(os.path.join(os.path.dirname(GATE), "look_gate_log.jsonl"), "a") as f:
        f.write(json.dumps(x) + "\n")
    print("look written %s: allow %s at %.2f (%s)" % (x["t"], allow, x["price"], why))


def show_gate():
    looks = read_looks(GATE)
    if not looks:
        print("no look on file (%s): every entry would be skipped" % GATE)
        return 1
    x = looks[-1]
    try:
        age = time.time() - parse_t(x["t"])
    except (KeyError, ValueError, TypeError):
        print("the look on file is broken: every entry would be skipped")
        return 1
    print("look %s allow %s, %d s old%s: %s" % (x["t"], x.get("allow"), age,
                                              " (STALE: entries skipped)" if age > MAX_AGE else "", x.get("why")))
    return 0


def show_skips(day, mode_dir):
    """Every skipped entry of DAY, followed on paper with free_shadow.py's engine on that day's bars."""
    path = os.path.join(mode_dir, SKIPS)
    rows = [json.loads(l) for l in open(path)] if os.path.exists(path) else []
    rows = [r for r in rows if r["day"] == day.isoformat()]
    if not rows:
        print("no skipped entries on %s" % day)
        return 0
    X = L.fs.fetch(day, "sip" if day < L.now().date() else "iex", None)
    if "error" in X:
        print("bars for %s: %s" % (day, X["error"]))
        return 1
    D, sims = L.signals(X)
    B = D["B"]
    tot = 0.0
    for r in rows:
        mt = next((x for x in sims.get(r["line"], []) if "%d|%d" % (B[x["e"]]["t"], x["side"]) == r["sim_key"]), None)
        if mt is None:
            print("%s %-14s %s %s %d: the engine no longer shows this trade | %s" % (
                r["at"], r["name"], r["symbol"], L.SIDEW[r["side"]], r["qty"], r["reason"]))
            continue
        usd = mt["pnl"] * r["qty"] / max(1, mt["q"])
        tot += usd
        print("%s %-14s %s %s %d ref %.2f stop %.2f -> engine exit %s at %s (%.2f): $%+.2f on paper | %s" % (
            r["at"], r["name"], r["symbol"], L.SIDEW[r["side"]], r["qty"], r["ref"], r["stop"], mt["why"],
            L.hm(B[min(mt["j"], len(B) - 1)]["m"]), mt["x"], usd, r["reason"]))
    print("skipped entries %d, on paper $%+.2f (engine fills and exits, not live fills)" % (len(rows), tot))
    return 0


def main():
    a = sys.argv[1:]
    if a and a[0] == "look":
        if len(a) != 4:
            raise SystemExit('usage: look long|short|both|none "why" PRICE')
        write_look(a[1], a[2], a[3])
        return 0
    if a and a[0] == "gate":
        return show_gate()
    if a and a[0] == "skips":
        day = L.core.parse_date(a[1]) if len(a) > 1 else L.now().date()
        live_dir = L.BASE
        rep_dir = os.path.join(L.BASE, "replay", day.isoformat())
        return show_skips(day, rep_dir if "--replay" in a else live_dir)
    if a and a[0] == "run" and "--replay" in a:
        ap = argparse.ArgumentParser()
        ap.add_argument("cmd")
        ap.add_argument("--replay", required=True)
        ap.add_argument("--feed", choices=["iex", "sip"], default="iex")
        ap.add_argument("--look-file")
        o = ap.parse_args(a)
        if o.look_file:
            GatedRunner.look_file = o.look_file
        else:
            GatedRunner.gate_on = False
            print("FS2 REPLAY: no --look-file, so the gate is off (the v1 replay, for comparison)")
        day = L.core.parse_date(o.replay)
        rdir = os.path.join(L.BASE, "replay", day.isoformat())
        if os.path.exists(os.path.join(rdir, SKIPS)):
            os.remove(os.path.join(rdir, SKIPS))
        return L.run_replay(day, o.feed)
    return L.main()


if __name__ == "__main__":
    sys.exit(main())
