#!/usr/bin/env python3
"""Data for Jose's window 4 idea board (private page). Reads trader/desk/learn/board/{ideas,highlights,nights,next}.jsonl (kept by the
desk, plain words), window 4's idea_memory.jsonl and idea_scorecard.jsonl (brain_export.py) and coach_log.jsonl. Writes one JSON file per source
into trader/desk/learn/board/out/. Checks before writing: every idea has a story, a status and a reason; tests agree with the night totals.
Usage: idea_board.py [--tests N --live N]   (N = the true count of tests, and live cards, from window 4's notes)"""
import json
import os
import sys

L = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "trader", "desk", "learn")
B, OUT = os.path.join(L, "board"), os.path.join(L, "board", "out")
STATUS = ("TESTED", "PASSED", "PARKED", "KNOCKED OUT", "WAITING")


def rows(p):
    return [json.loads(x) for x in open(p) if x.strip()] if os.path.exists(p) else []


def arg(n, d):
    return int(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else d


def main():
    ideas, high, nights, nxt = (rows(os.path.join(B, f + ".jsonl")) for f in ("ideas", "highlights", "nights", "next"))
    M, S = rows(os.path.join(L, "w4", "idea_memory.jsonl")), rows(os.path.join(L, "w4", "idea_scorecard.jsonl"))
    Q = rows(os.path.join(L, "coach_log.jsonl"))
    bad = [i for i in ideas if i["status"] not in STATUS or not i["story"] or not i["why"]]
    if bad:
        raise SystemExit("REFUSED: %s" % bad)
    for n in nights:
        k = sum(i["night"] == n["night"] for i in ideas)
        t = sum(i["night"] == n["night"] and i["status"] in ("TESTED", "PASSED") for i in ideas)
        if k != n["ideas"] or t != n["ideas_in_tests"]:
            raise SystemExit("REFUSED: %s says %d ideas, %d in tests; the list has %d and %d" % (n["night"], n["ideas"], n["ideas_in_tests"], k, t))
    tests = [{"n": i + 1, "id": m["id"], "what": m["what"], "strength": m["t"], "result":
              "Passed" if m["result"] == "PASS" else "Made money, failed another check" if m["t"] > 0 else "Lost money"}
             for i, m in enumerate(m for m in M if m["t"] is not None and m.get("why") != "INFO")]
    g = [s for s in S if s.get("guess") is not None and s.get("result")]
    e = lambda f: round(sum((f(s) - (s["result"] == "PASS")) ** 2 for s in g) / len(g), 4) if g else None
    ans = [q for q in Q if q.get("answer")]
    tot = {"key": "now", "tests": arg("--tests", 46), "passed": 5, "live": arg("--live", 4), "ideas": sum(n["ideas"] for n in nights),
           "loop_tests": sum(n["tests"] for n in nights), "loop_passed": sum(n["passed"] for n in nights), "scored": len(g), "need": 10,
           "guess_error": e(lambda s: s["guess"] / 100), "plain_error": e(lambda s: 0.125), "asked": len(Q), "answered": len(ans),
           "changed": sum(q["answer"] == "CHANGED" for q in ans), "changed_a_result": sum(q.get("changed_a_result") is True for q in Q)}
    tot["passed"] += tot["loop_passed"]
    quest = [{"n": i + 1, "question": q["plain"], "answer": {"CHANGED": "Changed", "KEPT": "Kept its view", "DONT_KNOW": "Doesn't know"}.get(
        q["answer"], "Waiting"), "what": q.get("plain_answer", "")} for i, q in enumerate(Q) if q.get("plain")]
    os.makedirs(OUT, exist_ok=True)
    for n, d in (("ideas", ideas), ("highlights", high), ("nights", nights), ("next", nxt), ("tests", tests), ("totals", [tot]), ("questions", quest)):
        json.dump({"rows": d}, open(os.path.join(OUT, n + ".json"), "w"), ensure_ascii=False)
        print(n, len(d))
    print(tot)


if __name__ == "__main__":
    main()
