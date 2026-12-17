#!/usr/bin/env python3
"""Fact check in code: every number in a draft must be found in a source, or worked out from sourced numbers.

Jose, Thu 17 Dec 2026: "an anti-hallucination type tool as well". It enforces rules 1b and 2 of
trader-desk/FACT_CHECK.md (approved 7 Dec 2026): before a report goes to Jose and Major, list every number in the
draft and check each against the raw source (a tool output, a log, a backtest file), never against memory or the
draft itself. It reads only; it changes nothing.

What it reports for each number in the draft:
  ok          the same value is in a source (compared at the draft's own decimals; $, commas and + ignored)
  sum         not in a source, but it is the sum or difference of 2 to 4 numbers that ARE sourced (a total)
  WRONG SIGN  the source has the same size with the opposite sign: a made-up number (FACT_CHECK.md rule 2)
  ROUNDED     the source has it at more decimals and the draft rounded it differently (a slip to fix)
  NOT FOUND   no source and no sum: fetch it, or replace it with "[] (not fetched)"
Skipped as not facts: clock times (11:45, 11:45:30), dates (2026-12-17, 17 Dec), bare years (2016 to 2021) and
whole numbers up to 31 with no $ or decimals (counts like "3 windows"). Use --strict to check those too.

Usage:
  python3 fact_check.py --draft draft.md --source alpaca_w1.json --source w2.txt [--strict]
  echo "Window 1 day +$1,082.55" | python3 fact_check.py --source w1.txt
Exit code 0 when every number is ok or a sum, 1 otherwise (so a script can refuse to send).
"""
import argparse
import itertools
import json
import re
import sys

NUM = re.compile(r"(?<![\w.])([-+−]?)\s?(\$)?\s?(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(%)?")
TIME = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b")
DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:T[\d:.+-]+)?\b|\b\d{1,2}\s(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
                  r"[a-z]*\b|\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s\d{1,2}\b")
IDS = re.compile(r"\b[A-Z]{1,6}\d[\w-]*\b|\b[a-z]+[-_]\w*\d\w*\b|\b\w*\d+[a-z]+\w*\b")


def blank(text, pattern):
    return pattern.sub(lambda m: " " * len(m.group(0)), text)


def numbers(text, strict=False):
    """[(raw text, value, decimals, has_dollar)] in the order they appear."""
    t = blank(blank(blank(text, DATE), TIME), IDS)
    out = []
    for m in NUM.finditer(t):
        sign, dollar, whole, frac, pct = m.groups()
        dec = len(frac) - 1 if frac else 0
        v = float(whole.replace(",", "") + (frac or ""))
        if sign in ("-", "−"):
            v = -v
        if not strict and not dollar and not frac and not pct and (abs(v) <= 31 or 1990 <= v <= 2100):
            continue                     # small counts and bare years (2016-2021) are labels, not facts
        out.append((m.group(0).strip(), v, dec, bool(dollar)))
    return out


def source_values(paths):
    vals = []
    for p in paths:
        txt = open(p).read()
        try:
            obj = json.loads(txt)
            stack = [obj]
            while stack:
                x = stack.pop()
                if isinstance(x, dict):
                    stack.extend(x.values())
                elif isinstance(x, list):
                    stack.extend(x)
                elif isinstance(x, (int, float)) and not isinstance(x, bool):
                    vals.append(float(x))
                elif isinstance(x, str):
                    try:
                        vals.append(float(x.replace(",", "")))
                    except ValueError:
                        vals += [v for _, v, _, _ in numbers(x, strict=True)]
        except ValueError:
            vals += [v for _, v, _, _ in numbers(txt, strict=True)]
    return vals


def same(a, b, dec):
    return round(a, dec) == round(b, dec)


def check(draft_nums, src, max_terms=4):
    res, sourced = [], []
    for raw, v, dec, _ in draft_nums:
        if any(same(v, s, dec) for s in src):
            res.append((raw, "ok", ""))
            sourced.append(v)
        elif any(same(-v, s, dec) for s in src) and v != 0:
            res.append((raw, "WRONG SIGN", "the source has %s" % (-v)))
        elif any(abs(s - v) < 10 ** -dec and round(s, dec) != round(v, dec) for s in src):
            near = min(src, key=lambda s: abs(s - v))
            res.append((raw, "ROUNDED", "the source has %s" % near))
        else:
            res.append((raw, None, ""))
    pool = sorted(set(sourced))
    final = []
    for (raw, st, note), (_, v, dec, _) in zip(res, draft_nums):
        if st is None:
            hit = None
            for n in range(2, max_terms + 1):
                for combo in itertools.combinations(pool, n):
                    for signs in itertools.product((1, -1), repeat=n - 1):
                        tot = combo[0] + sum(s * c for s, c in zip(signs, combo[1:]))
                        if same(tot, v, dec):
                            hit = "%s" % combo[0] + "".join(" %s %s" % ("+" if s > 0 else "-", c)
                                                           for s, c in zip(signs, combo[1:]))
                            break
                    if hit:
                        break
                if hit or len(pool) > 40:
                    break
            st, note = ("sum", "= " + hit) if hit else ("NOT FOUND", "fetch it or write [] (not fetched)")
        final.append((raw, st, note))
    return final


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft", help="the draft text (default: read from stdin)")
    ap.add_argument("--source", action="append", default=[], help="a raw source file (repeat for several)")
    ap.add_argument("--strict", action="store_true", help="also check small whole numbers")
    a = ap.parse_args()
    text = open(a.draft).read() if a.draft else sys.stdin.read()
    if not a.source:
        raise SystemExit("refused: no source given. A number with no source is unchecked by definition.")
    src = source_values(a.source)
    nums = numbers(text, a.strict)
    rows = check(nums, src)
    bad = [r for r in rows if r[1] not in ("ok", "sum")]
    print("Fact check: %d number(s) in the draft, %d source value(s) from %d file(s)" % (
        len(nums), len(src), len(a.source)))
    for raw, st, note in rows:
        print("  %-12s %-16s %s" % (st, raw, note))
    print("RESULT: %s" % ("every number is sourced or a sum of sourced numbers" if not bad else
                          "%d number(s) to fix before sending" % len(bad)))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
