#!/usr/bin/env python3
"""DESK SAVE: saves the desk's record folder to Jose's private repository (Jose, 29 Dec 2026: "Yes to both").

It saves only notes in day-trader-desk-files/desk, only on the branch desk-record, and only after git says that both
the read and the push address are the private repository. Anything unexpected stops it and nothing is sent. It never
forces, never touches another branch and never rewrites a saved note's history.

Usage: desk_save.py     exit code 0 saved (or nothing new), 2 stopped"""
import datetime as dt
import os
import re
import stat
import subprocess
import sys
from zoneinfo import ZoneInfo

import account_lock as lock

URL = "https://github.com/digitalriverMJ/day-trader-desk-files"
BRANCH = "desk-record"
FOLDER = "desk"


class Stop(Exception):
    pass


def git(*args, where=None):
    r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-C", where or lock.PRIVATE] + list(args),
                       capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise Stop("git %s failed: %s" % (args[0], (r.stderr or r.stdout).strip()[-300:]))
    return r.stdout


def check_address():
    for args in (("--all",), ("--push", "--all")):
        seen = git("remote", "get-url", *args, "origin").split()
        if [re.sub(r"\.git$", "", x).lower() for x in seen] != [URL.lower()]:
            raise Stop("the address is not Jose's private repository")
    if git("branch", "--show-current").strip() != BRANCH:
        raise Stop("this is not the branch %s" % BRANCH)


def check_files():
    """Every changed path must be a plain note in the record folder. Returns how many changed."""
    changed = [x for x in git("status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=all").split("\0") if x]
    for x in changed:
        path = x[3:]
        if not path.startswith(FOLDER + "/") or not path.endswith(lock.NOTES):
            raise Stop("%s is not a note in the record folder" % path)
        if "D" in x[:2]:
            raise Stop("%s was removed. The record only grows" % path)
        if not stat.S_ISREG(os.lstat(os.path.join(lock.PRIVATE, path)).st_mode):
            raise Stop("%s is not a plain file" % path)
    return len(changed)


def take_in():
    """Someone else may have saved to the same branch. Take that in first, then push. Never force."""
    git("fetch", "--quiet", "origin", "refs/heads/" + BRANCH)
    new = [x.split("\t") for x in git("diff", "--no-renames", "--name-status", "HEAD...FETCH_HEAD").splitlines()]
    for x in new:
        if not x[-1].strip('"').startswith(FOLDER + "/") or x[0] == "D":
            raise Stop("on the branch %s was %s. Nothing is taken in" % (x[-1], "removed" if x[0] == "D" else "saved outside the record folder"))
    try:
        git("merge", "--quiet", "--no-edit", "FETCH_HEAD")
    except Stop:
        if os.path.exists(os.path.join(lock.PRIVATE, ".git", "MERGE_HEAD")):
            git("merge", "--abort")
        raise Stop("the same note was changed in two places. Nothing is lost, both versions stay. Tell the consultant")


def save():
    if not os.path.exists(lock.PRIVATE):
        git("clone", "--quiet", "--single-branch", "--branch", BRANCH, URL, lock.PRIVATE, where=lock.PROJECT)
    check_address()
    n = check_files()
    if n:
        now = dt.datetime.now(ZoneInfo("America/New_York")).strftime("%d %b %Y %H:%M ET")
        git("add", "--", FOLDER)
        git("commit", "--quiet", "-m", "Desk record, %s" % now)
    take_in()
    git("push", "--quiet", "origin", "refs/heads/%s:refs/heads/%s" % (BRANCH, BRANCH))
    mine, there = git("rev-parse", "HEAD").strip(), git("ls-remote", "origin", "refs/heads/" + BRANCH).split()[0]
    if mine != there:
        raise Stop("the private repository does not show this save")
    return "SAVED %d changed note(s), %s on %s" % (n, mine[:7], BRANCH)


def main():
    try:
        print(save())
        return 0
    except (Stop, OSError, IndexError, subprocess.SubprocessError) as e:
        print("NOT SAVED: %s" % e)
        return 2


if __name__ == "__main__":
    sys.exit(main())
