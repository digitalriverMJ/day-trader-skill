#!/usr/bin/env python3
"""Note memory: keep the brain uncluttered without forgetting anything that matters.

Jose, Fri 18 Dec 2026 ~16:15 ET, after a reel on Caudal (a decaying relevance score for agent memory): "use that if
it helps, so that it keeps the brain less cluttered. And you score weekly what was, what is, and what's happening.
What was, if it still keeps getting forgotten, then what would happen next?"

What it does (information only; it never deletes a row, never edits a rule, card or lesson):
- Every TOPIC (a note tag, or a finding's family) gets a score: each mention adds 1, and each mention fades by half
  every HALF_LIFE_DAYS days. A topic talked about often stays high; a topic nobody mentions fades.
- Tiers: ACTIVE (score >= 1.0), FADING (0.3 to 1.0), BACKGROUND (under 0.3).
- PINNED topics never fade and are always shown: rules, decisions, safety, incidents (PIN_TAGS). Jose's lessons,
  incidents.jsonl, the trial ledger and dead-end findings are permanent records and are not governed by this file.
- Weekly (Fridays, from analyst.py run), three lists: WHAT WAS (topics that fell out of ACTIVE this week), WHAT IS
  (ACTIVE now), WHAT'S HAPPENING (new or rising topics).
- WHAT HAPPENS NEXT to a topic that keeps fading: after BACKGROUND_WEEKS weeks in BACKGROUND it is written once to
  memory_digest.md (topic, dates, note count, linked findings, last note) and stops printing at night. Nothing is
  lost. If the topic is mentioned again, it RETURNS: the nightly run flags it and prints its digest and last notes,
  so the brain re-reads the old context before thinking about the new one.

Usage: note_memory.py now [--date D] | weekly [--date D]
"""
import argparse
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEARN = os.path.join(ROOT, "trader", "desk", "learn")
NOTES = os.path.join(LEARN, "analyst_notes.jsonl")
FINDINGS = os.path.join(LEARN, "findings.jsonl")
STATE = os.path.join(LEARN, "note_memory.json")
DIGEST = os.path.join(LEARN, "memory_digest.md")

HALF_LIFE_DAYS = 7.0
ACTIVE, FADING = 1.0, 0.3
BACKGROUND_WEEKS = 4
PIN_TAGS = {"jose_rule_view", "decision", "rule", "safety", "incident", "plan", "naming"}
SKIP_TAGS = {"chart"}          # a picture tag says nothing about the topic


def _rows(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    return out


def _day(t):
    try:
        return datetime.date.fromisoformat(str(t)[:10])
    except ValueError:
        return None


def mentions(upto):
    """(topic, date, source, text) for every note tag and finding family up to and including `upto`."""
    out = []
    for n in _rows(NOTES):
        d = _day(n.get("t"))
        if d is None or d > upto:
            continue
        pinned = "decision" in str(n.get("kind", "")).lower()
        for tag in n.get("tags") or []:
            tag = str(tag).lower()
            if tag in SKIP_TAGS:
                continue
            out.append((tag, d, "note", n.get("text", ""), pinned or tag in PIN_TAGS))
    for f in _rows(FINDINGS):
        d = _day(f.get("t"))
        if d is None or d > upto or not f.get("family"):
            continue
        out.append((str(f["family"]).lower(), d, f.get("id", "finding"), f.get("text", ""), False))
    return out


def scores(upto):
    s, info = {}, {}
    for topic, d, src, text, pinned in mentions(upto):
        age = (upto - d).days
        s[topic] = s.get(topic, 0.0) + 0.5 ** (age / HALF_LIFE_DAYS)
        i = info.setdefault(topic, {"first": d, "last": d, "n": 0, "pinned": False, "findings": [], "last_text": ""})
        i["first"], i["n"] = min(i["first"], d), i["n"] + 1
        if d >= i["last"]:
            i["last"], i["last_text"] = d, text
        i["pinned"] = i["pinned"] or pinned
        if src.startswith("F"):
            i["findings"].append(src)
    return s, info


def tier(score, pinned):
    if pinned:
        return "PINNED"
    return "ACTIVE" if score >= ACTIVE else ("FADING" if score >= FADING else "BACKGROUND")


def _state():
    try:
        with open(STATE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"weeks": {}, "background_streak": {}, "digested": {}}


def _save(st):
    with open(STATE, "w") as f:
        json.dump(st, f, indent=1, sort_keys=True)


def cmd_now(day):
    """Nightly: the topics in mind now, and any topic that came back from the digest."""
    s, info = scores(day)
    st = _state()
    rows = sorted(s.items(), key=lambda kv: -kv[1])
    shown = [(t, v) for t, v in rows if tier(v, info[t]["pinned"]) in ("PINNED", "ACTIVE")]
    print("Topics in mind (score fades by half every %g days; PINNED never fades):" % HALF_LIFE_DAYS)
    for t, v in shown[:15]:
        print("  %-22s %-7s %5.2f  last %s  (%d mentions)" % (t, tier(v, info[t]["pinned"]), v, info[t]["last"], info[t]["n"]))
    quiet = [t for t, v in rows if tier(v, info[t]["pinned"]) in ("FADING", "BACKGROUND")]
    if quiet:
        print("  fading or background (kept, not shown in full): %s" % ", ".join(quiet[:20]))
    back = [t for t in st.get("digested", {}) if t in info and info[t]["last"] > datetime.date.fromisoformat(st["digested"][t])]
    for t in back:
        print("RETURNED: '%s' was in the memory digest since %s and was mentioned again on %s. Re-read its digest entry "
              "in %s and its last note before using it: %s" % (t, st["digested"][t], info[t]["last"], DIGEST, info[t]["last_text"][:300]))
        del st["digested"][t]
        st["background_streak"][t] = 0
    if back:
        _save(st)


def cmd_weekly(day):
    """Fridays: what was, what is, what's happening, and what happens next to what keeps fading."""
    s, info = scores(day)
    st = _state()
    prev_key = max([k for k in st["weeks"] if k < day.isoformat()], default=None)
    prev = st["weeks"].get(prev_key, {}) if prev_key else {}
    now_t = {t: tier(v, info[t]["pinned"]) for t, v in s.items()}
    prev_t = {t: tier(v, False) for t, v in prev.items()}
    was = sorted(t for t in prev_t if prev_t[t] == "ACTIVE" and now_t.get(t) in ("FADING", "BACKGROUND"))
    is_ = sorted((t for t in now_t if now_t[t] in ("PINNED", "ACTIVE")), key=lambda t: -s[t])
    happening = sorted((t for t in s if t not in prev or s[t] > 1.5 * prev.get(t, 0.0)), key=lambda t: -s[t])
    print("WEEKLY MEMORY %s (vs %s)" % (day, prev_key or "no earlier week"))
    print("  WHAT WAS (fell out of mind this week): %s" % (", ".join(was) or "none"))
    print("  WHAT IS (in mind now): %s" % (", ".join("%s %.1f" % (t, s[t]) for t in is_[:15]) or "none"))
    print("  WHAT'S HAPPENING (new or rising): %s" % (", ".join("%s %.1f" % (t, s[t]) for t in happening[:15]) or "none"))
    digest_now = []
    for t, tr in now_t.items():
        streak = st["background_streak"].get(t, 0)
        st["background_streak"][t] = streak + 1 if tr == "BACKGROUND" else 0
        if st["background_streak"][t] >= BACKGROUND_WEEKS and t not in st["digested"]:
            digest_now.append(t)
    if digest_now:
        with open(DIGEST, "a") as f:
            for t in sorted(digest_now):
                i = info[t]
                f.write("- %s: %s to %s, %d mentions, findings %s. Last note: %s (digested %s after %d weeks in "
                        "background; comes back if mentioned again)\n" % (
                            t, i["first"], i["last"], i["n"], ",".join(i["findings"][-5:]) or "none",
                            i["last_text"][:240].replace("\n", " "), day, BACKGROUND_WEEKS))
                st["digested"][t] = day.isoformat()
    print("  WHAT NEXT for what keeps fading: %d weeks in BACKGROUND -> one line in memory_digest.md, no longer printed "
          "at night, never deleted; a new mention brings it back (RETURNED). Digested this week: %s"
          % (BACKGROUND_WEEKS, ", ".join(sorted(digest_now)) or "none"))
    st["weeks"][day.isoformat()] = {t: round(v, 4) for t, v in s.items()}
    _save(st)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["now", "weekly"])
    ap.add_argument("--date", default=None)
    a = ap.parse_args(argv)
    day = datetime.date.fromisoformat(a.date) if a.date else datetime.date.today()
    (cmd_now if a.cmd == "now" else cmd_weekly)(day)
    return 0


if __name__ == "__main__":
    sys.exit(main())
