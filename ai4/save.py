"""Saves this window's own folder to its own branch of the owner's private repository. It adds; it never forces, never
touches another branch, and stops when a saved line or note was removed.
  python3 ai4/save.py        run it once before anything else, and after each piece of work"""
import datetime as D
import fcntl
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "trader-desk"))
import account_lock  # noqa: E402

PRIVATE = os.path.join(os.path.dirname(os.path.dirname(HERE)), "day-trader-desk-files")
URL = "https://github.com/digitalriverMJ/day-trader-desk-files"
OWN = {"ai4": ("ai4-record", "ai4"), "manager": ("ai4-manager", "manager")}     # who: (branch, folder)
KINDS = (".jsonl", ".md", ".py", ".png", ".json")


class Stop(Exception):
    pass


def role():
    """"ai4", "manager" or None: which of the two this window is, by the id the platform gave it."""
    return {account_lock.AI4: "ai4", account_lock.MANAGER: "manager"}.get(account_lock.window()[1])


def windows():
    """{"ai4": session id, "manager": session id}, from the one table in account_lock.py."""
    names = {account_lock.AI4: "ai4", account_lock.MANAGER: "manager"}
    return {names[name]: "session_" + sid for sid, (name, _) in account_lock.WINDOWS.items() if name in names}


def git(where, *args):
    r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "core.quotePath=off", "-C", where] + list(args),
                       capture_output=True, text=True, timeout=120)
    if r.returncode:
        raise Stop("git %s: %s" % (args[0], (r.stderr or r.stdout).strip()[-300:]))
    return r.stdout


def get(where, branch):
    """A copy of one branch at `where`, checked to be the private repository."""
    if not os.path.exists(where):
        git("/", "clone", "--quiet", "--single-branch", "--branch", branch, URL, where)
    for args in (("--all",), ("--push", "--all")):
        if [re.sub(r"\.git$", "", x).lower() for x in git(where, "remote", "get-url", *args, "origin").split()] != [URL.lower()]:
            raise Stop("the address is not the private repository")
    if git(where, "branch", "--show-current").strip() != branch:
        raise Stop("this is not the branch " + branch)


def shrunk(where, old, new=None):
    """Files that lost a line, a note or a picture between two saves. Notes may be edited; the record may only grow."""
    bad = []
    for line in git(where, "diff", "--no-renames", "--numstat", old, *([new] if new else [])).splitlines():
        added, gone, path = line.split("\t")
        dead = not git(where, "ls-tree", new, "--", path) if new else not os.path.exists(os.path.join(where, path))
        if dead or "/record/" in "/" + path and gone != "0":        # git shows "-" for a changed picture
            if gone != "-" or dead or git(where, "ls-tree", old, "--", path):
                bad.append(path)
    return bad


def newest(branch):
    """First takes in what the consultant put on this branch, such as the next tests. Without it the save would be refused as too old."""
    git(PRIVATE, "fetch", "--quiet", "origin", "refs/heads/" + branch)
    try:
        git(PRIVATE, "merge", "--quiet", "--no-edit", "FETCH_HEAD")
    except Stop as e:
        subprocess.run(["git", "-C", PRIVATE, "merge", "--abort"], capture_output=True)
        raise Stop("the newest copy doesn't fit with mine. Nothing is lost. Tell the consultant. (%s)" % e)


def save(who):
    """One save at a time: my eyes save when they go on, too. The second one waits for its turn, two minutes at most."""
    with open(os.path.join(tempfile.gettempdir(), "ai4-save-" + hashlib.sha256(PRIVATE.encode()).hexdigest()[:12]), "w") as turn:
        for i in range(240):
            try:
                fcntl.flock(turn, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                time.sleep(.5)
        else:
            raise Stop("another save has been running for two minutes. Try again in a moment")
        return one(who)


def one(who):
    branch, folder = OWN[who]
    get(PRIVATE, branch)
    newest(branch)
    git(PRIVATE, "add", "--", folder)
    changed = git(PRIVATE, "status", "--porcelain", "--untracked-files=all").splitlines()
    for x in changed:
        path = x[3:].strip('"')
        if not path.startswith(folder + "/") or not path.endswith(KINDS) or os.path.islink(os.path.join(PRIVATE, path)):
            git(PRIVATE, "reset", "--quiet")
            raise Stop("%s does not belong in the record" % path)
    if shrunk(PRIVATE, "HEAD"):
        git(PRIVATE, "reset", "--quiet")
        raise Stop("something saved was removed or changed: %s" % shrunk(PRIVATE, "HEAD"))
    if changed:
        git(PRIVATE, "commit", "--quiet", "-m", "%s, %s" % (folder, D.datetime.now(D.timezone.utc).isoformat(timespec="minutes")))
    git(PRIVATE, "push", "--quiet", "origin", "refs/heads/%s:refs/heads/%s" % (branch, branch))
    if git(PRIVATE, "rev-parse", "HEAD").strip() != git(PRIVATE, "ls-remote", "origin", "refs/heads/" + branch).split()[0]:
        raise Stop("the private repository does not show this save")
    return "SAVED: %d files" % len(changed)


if __name__ == "__main__":
    try:
        if not role():
            raise Stop("this window is not AI4 or its manager")
        print(save(role()))
    except (Stop, OSError, ValueError, KeyError, IndexError, subprocess.SubprocessError) as e:
        sys.exit("NOT SAVED: %s" % e)
