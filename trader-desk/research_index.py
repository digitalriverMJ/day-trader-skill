#!/usr/bin/env python3
"""Research index: one place where the learning loop (the learner) finds EVERY test result.

Jose, Thu 17 Dec 2026 ~19:30 ET, about the shadow chop-exit tests on every window: "the learner agent must have
access to this data of course".

What it does (reads only; it never changes a card, a gate, an order or a ledger record):
  build    Reads trader/research/trial_ledger.jsonl (every registered trial, its result if any) and
           trader/desk/learn/research_sources.json (extra output files: summaries, per-trade CSVs, results sent by
           other windows). Writes trader/desk/learn/research_results.jsonl (one line per trial: family, window,
           hypothesis, prereg commit, status OPEN / PASS / FAIL / INFO, t, mean, days, DSR, daily series file,
           the family's output files) and trader/desk/learn/RESEARCH_INDEX.md (the same, for a person).
  source   Adds an output file to research_sources.json:
             research_index.py source --family chop-exit --path trader/research/x.csv --what "W3 daily diffs" \
                 --window W3
  show     Prints the index, optionally one family: research_index.py show [--family chop-exit]
  export   Copies the ledger, the daily series, the day labels, the index and every source file into the private
           repo (default /home/user/day-trader-desk-files, under trader/research/), so the learner in any window
           can read them after a pull. It does not commit; the caller commits and pushes the private repo.

Paths are relative to the repo root. Numbers live only in trader/ (out of git).
"""
import argparse
import datetime
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(ROOT, "trader", "research", "trial_ledger.jsonl")
LABELS = os.path.join(ROOT, "trader", "research", "day_labels.csv")
LEARN = os.path.join(ROOT, "trader", "desk", "learn")
SOURCES = os.path.join(LEARN, "research_sources.json")
INDEX = os.path.join(LEARN, "research_results.jsonl")
INDEX_MD = os.path.join(LEARN, "RESEARCH_INDEX.md")
PRIVATE = "/home/user/day-trader-desk-files"


def _rows(path):
    out = []
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
    return out


def load_sources():
    if os.path.exists(SOURCES):
        with open(SOURCES) as f:
            return json.load(f)
    return []


def build():
    rows = _rows(LEDGER)
    srcs = load_sources()
    trials, order = {}, []
    for r in rows:
        tid = r.get("trial_id")
        if r["kind"] == "register":
            trials[tid] = {"trial_id": tid, "family": r.get("family"), "batch": r.get("batch"),
                           "variant": r.get("variant"), "window": r.get("window"),
                           "hypothesis": r.get("hypothesis"), "origin": r.get("origin"),
                           "prereg_commit": r.get("prereg_commit"), "late": r.get("late"),
                           "registered": r.get("t"), "status": "OPEN"}
            order.append(tid)
        elif r["kind"] == "result" and tid in trials:
            s, d = r.get("stats") or {}, r.get("deflated") or {}
            trials[tid].update({"status": r.get("verdict"), "result_t": r.get("t"), "days": s.get("days"), "total": s.get("total"),
                                "mean": s.get("mean"), "t_stat": s.get("t"), "sharpe_daily": s.get("sr"),
                                "dsr": d.get("dsr"), "n_at_result": d.get("N"),
                                "series_file": r.get("series_file"), "note": r.get("note")})
    out = []
    for tid in order:
        t = trials[tid]
        t["outputs"] = [s for s in srcs if s["family"] in (t["family"], t["batch"])]
        out.append(t)
    os.makedirs(LEARN, exist_ok=True)
    with open(INDEX, "w") as f:
        for t in out:
            f.write(json.dumps(t, sort_keys=True) + "\n")
    write_md(out, srcs)
    return out


def _f(x, fmt="%.2f"):
    return "" if x is None else fmt % x


def write_md(out, srcs):
    fams = {}
    for t in out:
        fams.setdefault(t["family"] or "?", []).append(t)
    L = ["# Research index (built %s UTC by trader-desk/research_index.py)" %
         datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"), "",
         "Every registered test and its result, for the learning loop. Research only: nothing here changes a card.",
         "Day labels (CHOP / TREND) for every session: trader/research/day_labels.csv.", ""]
    for fam in sorted(fams):
        ts = fams[fam]
        n = {k: sum(t["status"] == k for t in ts) for k in ("PASS", "FAIL", "INFO", "OPEN")}
        L.append("## %s (%d trials: %s)" % (fam, len(ts), ", ".join("%s %d" % kv for kv in n.items() if kv[1])))
        L.append("")
        L.append("| trial | window | status | days | t | DSR | prereg | series |")
        L.append("|---|---|---|---|---|---|---|---|")
        for t in ts:
            L.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
                t["trial_id"], t.get("window") or "", t["status"], t.get("days") or "", _f(t.get("t_stat")),
                _f(t.get("dsr"), "%.3f"), t.get("prereg_commit") or "", t.get("series_file") or ""))
        fs = [s for s in srcs if s["family"] == fam]
        if fs:
            L.append("")
            L.append("Outputs:")
            for s in fs:
                L.append("- %s: %s (%s)" % (s["path"], s["what"], s.get("window") or ""))
        L.append("")
    other = [s for s in srcs if s["family"] not in fams]
    if other:
        L.append("## Outputs with no registered trial")
        L.append("")
        for s in other:
            L.append("- [%s] %s: %s (%s)" % (s["family"], s["path"], s["what"], s.get("window") or ""))
    with open(INDEX_MD, "w") as f:
        f.write("\n".join(L) + "\n")


def add_source(family, path, what, window):
    rel = os.path.relpath(os.path.abspath(path), ROOT) if os.path.isabs(path) else path
    if not os.path.exists(os.path.join(ROOT, rel)):
        raise SystemExit("refused: %s does not exist" % rel)
    srcs = load_sources()
    if any(s["path"] == rel for s in srcs):
        raise SystemExit("already listed: %s" % rel)
    srcs.append({"family": family, "path": rel, "what": what, "window": window,
                 "added": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
    os.makedirs(LEARN, exist_ok=True)
    with open(SOURCES, "w") as f:
        json.dump(srcs, f, indent=1)
    print("added %s" % rel)


def export(dest):
    if not os.path.isdir(dest):
        raise SystemExit("refused: %s is not a directory" % dest)
    build()
    base = os.path.join(dest, "trader", "research")
    os.makedirs(base, exist_ok=True)
    copied = []

    def cp(src_abs, rel_dest):
        dst = os.path.join(base, rel_dest)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.isdir(src_abs):
            shutil.copytree(src_abs, dst, dirs_exist_ok=True)
        else:
            shutil.copy2(src_abs, dst)
        copied.append(rel_dest)

    for p, rel in ((LEDGER, "trial_ledger.jsonl"), (LABELS, "day_labels.csv"), (INDEX, "research_results.jsonl"),
                   (INDEX_MD, "RESEARCH_INDEX.md"), (SOURCES, "research_sources.json"),
                   (os.path.join(ROOT, "trader", "research", "trial_series"), "trial_series")):
        if os.path.exists(p):
            cp(p, rel)
    for s in load_sources():
        p = os.path.join(ROOT, s["path"])
        if os.path.exists(p):
            cp(p, os.path.join("outputs", s["path"].replace("trader/research/", "").replace("trader/", "")))
    print("exported %d items to %s" % (len(copied), base))


def show(family=None):
    if not os.path.exists(INDEX):
        build()
    for t in _rows(INDEX):
        if family and t["family"] != family:
            continue
        print("%-28s %-6s %-5s days=%-5s t=%-7s dsr=%-6s %s" % (
            t["trial_id"], t.get("window") or "", t["status"], t.get("days") or "", _f(t.get("t_stat")),
            _f(t.get("dsr"), "%.3f"), t.get("series_file") or ""))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    s = sub.add_parser("source")
    s.add_argument("--family", required=True)
    s.add_argument("--path", required=True)
    s.add_argument("--what", required=True)
    s.add_argument("--window", default=None)
    s = sub.add_parser("show")
    s.add_argument("--family")
    s = sub.add_parser("export")
    s.add_argument("--to", default=PRIVATE)
    a = p.parse_args(argv)
    if a.cmd == "build":
        out = build()
        print("index: %d trials -> %s and %s" % (len(out), os.path.relpath(INDEX, ROOT), os.path.relpath(INDEX_MD, ROOT)))
    elif a.cmd == "source":
        add_source(a.family, a.path, a.what, a.window)
    elif a.cmd == "show":
        show(a.family)
    elif a.cmd == "export":
        export(a.to)
    return 0


if __name__ == "__main__":
    sys.exit(main())
