"""trader-desk account lock: one window = one paper account. Offline: the network call is replaced; every trade,
price and order here is SYNTHETIC."""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from _load import ROOT

os.environ["TRAIL_DESK"] = tempfile.mkdtemp()                    # never the real keeper state
sys.path.insert(0, os.path.join(ROOT, "trader-desk"))
sys.path.insert(0, os.path.join(ROOT, "research"))
import account_lock as al  # noqa: E402
import desk_save as ds  # noqa: E402
import trail_watch as tw  # noqa: E402
import jb1_bb as jb  # noqa: E402

W1, W4 = "PA3Z6NPEH", "PA31UCWGG"
SID = {v[0].split()[0]: "cse_" + k for k, v in al.WINDOWS.items()}


def as_window(name, reaches):
    al._ok_at = 0.0
    return (mock.patch.dict(os.environ, {"CLAUDE_CODE_REMOTE_SESSION_ID": SID[name]}),
            mock.patch.object(al, "read_account", lambda: reaches))


class Lock(unittest.TestCase):
    def ask(self, name, reaches, write=True):
        a, b = as_window(name, reaches)
        with a, b:
            return al.refuse(write)

    def test_accounts_are_all_different(self):
        accts = [v[1] for k, v in al.WINDOWS.items() if k not in al.DESKS and v[0] != al.MANAGER]
        self.assertEqual(len(accts), 6)
        self.assertEqual(len(set(accts)), 6)

    def test_ai4s_manager_shares_its_account_and_never_orders(self):
        self.assertEqual([v[1] for v in al.WINDOWS.values() if v[0] == al.MANAGER], [al.AI4_ACCOUNT])
        self.assertIn("never sends orders", self.ask("AI4's", al.AI4_ACCOUNT))
        self.assertIsNone(self.ask("AI4's", al.AI4_ACCOUNT, write=False))

    def test_each_window_only_on_its_own_account(self):
        own = {v[0].split()[0]: v[1] for k, v in al.WINDOWS.items() if k not in al.DESKS and v[0] != al.MANAGER}
        for w in own:
            for acct in own.values():
                self.assertEqual(self.ask(w, acct) is None, acct == own[w], (w, acct))

    def test_desk_never_orders(self):
        self.assertIn("never sends orders", self.ask("Desk", W1))
        self.assertIsNone(self.ask("Desk", W1, write=False))

    def test_connector_orders_only_from_window_1(self):
        for w in SID:
            a, b = as_window(w, W1)
            with a, b:
                self.assertEqual(al.connector_refuse() is None, w == "W1", w)

    def test_every_connector_order_tool_is_covered(self):
        h = json.load(open(os.path.join(ROOT, ".claude", "settings.json")))["hooks"]["PreToolUse"][0]["matcher"]
        for t in ("place_stock_order", "place_option_order", "place_crypto_order", "replace_order_by_id",
                  "cancel_order_by_id", "cancel_all_orders", "close_position", "close_all_positions",
                  "exercise_options_position", "do_not_exercise_options_position", "update_account_config"):
            self.assertTrue(re.fullmatch(h, "mcp__Alpaca_Paper__" + t), t)
        for t in ("get_orders", "get_account_info", "get_stock_bars"):
            self.assertIsNone(re.fullmatch(h, "mcp__Alpaca_Paper__" + t), t)

    def test_unreadable_account_blocks_orders_not_reads(self):
        self.assertIsNotNone(self.ask("W1", None))
        self.assertIsNone(self.ask("W1", None, write=False))

    def test_order_check_is_never_from_memory(self):
        self.assertIsNone(self.ask("W1", W1))
        a, b = as_window("W1", W4)
        with a, b:
            al._ok_at = 9e18
            self.assertIsNotNone(al.refuse(True))


class Desk(unittest.TestCase):
    """What a desk window may do is named exactly; everything else is refused (Jose, 29 Dec 2026)."""
    DESK = "cse_0186L4fSVH9BA9tfqTXG6A9J"

    def setUp(self):
        self.box = os.path.realpath(tempfile.mkdtemp())
        os.makedirs(os.path.join(self.box, "desk"))
        os.makedirs(os.path.join(self.box, ".git"))
        for k, v in (("PRIVATE", self.box), ("RECORD", os.path.join(self.box, "desk"))):
            p = mock.patch.object(al, k, v)
            p.start()
            self.addCleanup(p.stop)

    def no(self, tool, cwd=None, **args):
        return al.desk_tool_refuse({"tool_name": tool, "tool_input": args, "cwd": cwd or al.PROJECT})

    def test_may(self):
        for c in al.COMMANDS:
            self.assertIsNone(self.no("Bash", command=c), c)
        self.assertEqual(len(al.COMMANDS), 4)
        for t in ("Read", "Write", "Edit"):
            self.assertIsNone(self.no(t, file_path=self.box + "/desk/2026-12-29.md"), t)
        self.assertIsNone(self.no("Read", file_path=al.PAGE))
        for t in ("ToolSearch", "ReadNotifications", "AskUserQuestion", "WrapUp"):
            self.assertIsNone(self.no(t), t)
        for w in ("W1", "W2", "W3", "W5", "W6", "Desk"):
            for t in ("list_events", "send_message"):
                self.assertIsNone(self.no(al.REMOTE + t, session_id=SID[w].replace("cse_", "session_")), w)

    def test_ai4_only_through_its_manager_and_the_clock_only_looks(self):
        ids = {v[0]: "session_" + k for k, v in al.WINDOWS.items()}
        for x in ("list_events", "send_message"):
            self.assertIsNotNone(self.no(al.REMOTE + x, session_id=ids[al.AI4]))
            self.assertIsNone(self.no(al.REMOTE + x, session_id=ids[al.MANAGER]))
        for c in ("sheet 1", 'mark 1 "easy1.1=right"', ""):
            self.assertIsNotNone(self.no("Bash", command=("python3 ai4/second.py " + c).strip()))

    def test_may_not_run(self):
        for c in al.COMMANDS:
            for x in (c + " ", " " + c, c + "; ls", c + "\nls", c + " && ls", c + " | sh", c + " # x", c.upper(), "X=1 " + c,
                      "(" + c + ")", c + " > x", c + "\r", c + " --x"):
                self.assertIsNotNone(self.no("Bash", command=x), x)
            self.assertIsNotNone(self.no("Bash", cwd="/tmp", command=c))
        for c in ("", "ls", "cat CLAUDE.md", "curl https://a.b", "gh api user", "git push origin desk-record", "git pull",
                  "git pull origin main", "python3 trader-desk/desk.py backtest", "python3 trader-desk/flat_check.py"):
            self.assertIsNotNone(self.no("Bash", command=c), c)

    def test_may_not_touch(self):
        os.symlink(os.path.join(ROOT, "CLAUDE.md"), self.box + "/desk/link.md")
        for f in ("CLAUDE.md", ".claude/settings.json", "trader-desk/DESK_JOB_V3.md", "trader-desk/account_lock.py",
                  "trader-desk/desk_save.py", "trader/desk/idea.md", self.box + "/desk/a.py", self.box + "/a.md",
                  self.box + "/desk/../a.md", self.box + "/desk/link.md", self.box + "/.git/config", "/tmp/a.md", ""):
            for t in ("Read", "Write", "Edit"):
                if t != "Read" or not f.endswith("DESK_JOB_V3.md"):
                    self.assertIsNotNone(self.no(t, file_path=f), (t, f))
        os.rmdir(self.box + "/.git")
        self.assertIsNotNone(self.no("Write", file_path=self.box + "/desk/a.md"))

    def test_no_other_tool(self):
        for t in ("get_and_send_order", "get_orders", "list_x", "read_x", "search_x", "send_message", "list_events",
                  "create_trigger", "send_later", "create_session", "archive_session", "add_repo", "request_credential",
                  "place_stock_order", "cancel_order_by_id", "close_all_positions", "exercise_options_position"):
            self.assertIsNotNone(self.no("mcp__x__" + t, session_id="session_" + al.DESK), t)
        for t in ("create_trigger", "send_later", "create_session", "archive_session", "add_repo", "get_session"):
            self.assertIsNotNone(self.no(al.REMOTE + t, session_id="session_" + al.DESK), t)
        for t in ("Monitor", "Agent", "Workflow", "SendMessage", "CronCreate", "ScheduleWakeup", "RemoteTrigger", "Skill",
                  "TaskCreate", "TaskUpdate", "TaskGet", "TaskList", "TaskOutput", "Glob", "Grep", "NotebookEdit",
                  "WebFetch", "WebSearch", "Artifact", "EnterWorktree", "bash", "Bash ", "", "a_tool_nobody_knows"):
            self.assertIsNotNone(self.no(t), t)
        for to in ("session_0186L4fPvZ5vV4BBVNGvV84N", "session_0186L4fPzjNJFVJdQMACx1sf", "", "Learner", "@parent",
                   "0186L4fUBnjgMngiytDHwyrV", "session_x"):
            for t in ("list_events", "send_message"):
                self.assertIsNotNone(self.no(al.REMOTE + t, session_id=to), to)
        self.assertIsNotNone(self.no(al.REMOTE + "send_message", session_id="session_" + al.DESK, to="thread"))
        for bad in (None, {}, [], {"tool_name": "Bash"}, {"tool_name": "Bash", "tool_input": None, "cwd": "/"}):
            self.assertIsNotNone(al.desk_tool_refuse(bad))

    def hook(self, sid, lock, call='{"tool_name":"WrapUp","tool_input":{},"cwd":"/"}'):
        """Runs the real hook line from settings.json with this lock file. Returns the exit code: 0 passes, 2 blocks."""
        h = json.load(open(os.path.join(ROOT, ".claude", "settings.json")))["hooks"]["PreToolUse"][1]
        self.assertEqual(h["matcher"], "*")
        self.assertLess(5, h["hooks"][0]["timeout"])
        d = tempfile.mkdtemp()
        os.makedirs(d + "/trader-desk")
        if lock is not None:
            with open(d + "/trader-desk/account_lock.py", "w") as f:
                f.write(lock)
        env = dict(os.environ, CLAUDE_PROJECT_DIR=d, CLAUDE_CODE_REMOTE_SESSION_ID=sid)
        return subprocess.run(["sh", "-c", h["hooks"][0]["command"]], input=call, text=True, env=env,
                              capture_output=True).returncode

    def test_a_broken_lock_stops_the_desk_and_nobody_else(self):
        good = open(os.path.join(ROOT, "trader-desk", "account_lock.py")).read()
        self.assertEqual(self.hook(self.DESK, good), 0)
        self.assertEqual(self.hook(self.DESK, good, '{"tool_name":"Monitor","tool_input":{},"cwd":"/"}'), 2)
        for lock in (None, "this is not python", "import sys; sys.exit(1)", good.replace('"python3 trader-desk/desk_check', "("),
                     "import time; time.sleep(9)"):
            self.assertEqual(self.hook(self.DESK, lock), 2, (lock or "missing")[:40])
        self.assertEqual(self.hook(self.DESK, good, "not json"), 2)
        for w in ("W1", "W2", "W3", "W5", "W6"):
            self.assertEqual(self.hook(SID[w], "this is not python"), 0, w)
        self.assertEqual(self.hook("", None), 0)

    def test_every_desk_is_in_the_hook(self):
        c = json.load(open(os.path.join(ROOT, ".claude", "settings.json")))["hooks"]["PreToolUse"][1]["hooks"][0]["command"]
        self.assertEqual(set(re.findall(r"\*(\w+)", c)), al.DESKS)

    def test_the_page_names_the_right_windows(self):
        page = open(al.PAGE).read()
        self.assertEqual(set(re.findall(r"session_(\w+)", page)),
                         {k for k, v in al.WINDOWS.items() if v[0][:2] in ("W1", "W2", "W3", "W5", "W6")})
        for c in al.COMMANDS:
            self.assertIn(c, page)

    def test_orders_check_wakes_for_every_connector_name(self):
        m = json.load(open(os.path.join(ROOT, ".claude", "settings.json")))["hooks"]["PreToolUse"][0]["matcher"]
        for t in ("place_stock_order", "cancel_order_by_id", "close_all_positions", "update_account_config"):
            self.assertTrue(re.fullmatch(m, "mcp__82fba18d-a775-49a3-aa97-129997f359f7__" + t), t)
        for t in ("get_orders", "get_order_by_id", "get_all_positions", "get_open_position"):
            self.assertIsNone(re.fullmatch(m, "mcp__82fba18d-a775-49a3-aa97-129997f359f7__" + t), t)

    def test_windows_without_the_ai4_lock_are_all_in_the_table(self):
        hooks = json.load(open(os.path.join(ROOT, ".claude", "settings.json")))["hooks"]
        for h in (hooks["PreToolUse"][-1], hooks["UserPromptSubmit"][0]):
            ids = set(re.findall(r"\*(0186\w+)", h["hooks"][0]["command"]))
            self.assertEqual(ids, {k for k, v in al.WINDOWS.items() if v[0] not in (al.AI4, al.MANAGER)})

    def test_unknown_window_neither_reads_nor_orders(self):
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_REMOTE_SESSION_ID": "cse_nobody"}), \
                mock.patch.object(al, "read_account", lambda: W1):
            self.assertIsNotNone(al.connector_refuse())
            self.assertIsNotNone(al.refuse(True))
            self.assertIsNotNone(al.refuse(False))
            self.assertIsNone(al.window()[2])

    def test_desk_check_only_reads(self):
        text = open(os.path.join(ROOT, "trader-desk", "desk_check.py")).read()
        self.assertIsNone(re.search(r"method|POST|DELETE|PATCH|PUT|data=|subprocess|open\(", text.replace("urlopen(", "")))


class Save(unittest.TestCase):
    """desk_save.py against a throwaway repository on this disk. Nothing leaves the machine."""

    def setUp(self):
        d = os.path.realpath(tempfile.mkdtemp())
        self.far, self.near = d + "/far.git", d + "/near"
        self.run_git("init", "-q", "--bare", self.far)
        self.run_git("init", "-q", "-b", "desk-record", d + "/seed")
        os.makedirs(d + "/seed/desk")
        self.note("first.md", d + "/seed")
        self.run_git("-C", d + "/seed", "add", ".")
        self.run_git("-C", d + "/seed", "commit", "-qm", "x")
        self.run_git("-C", d + "/seed", "push", "-q", self.far, "desk-record")
        who = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        for p in (mock.patch.object(al, "PRIVATE", self.near), mock.patch.object(ds, "URL", self.far[:-4]),
                  mock.patch.dict(os.environ, who)):
            p.start()
            self.addCleanup(p.stop)
        self.run_git("clone", "-q", "-b", "desk-record", self.far, self.near)

    def run_git(self, *a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t"] + list(a), check=True,
                              capture_output=True, text=True).stdout

    def note(self, name, where=None):
        with open(os.path.join(where or self.near, "desk", name), "w") as f:
            f.write("synthetic\n")

    def head(self):
        return self.run_git("-C", self.far, "rev-parse", "desk-record")

    def test_saves_a_note(self):
        was = self.head()
        self.note("day.md")
        self.assertIn("SAVED 1", ds.save())
        self.assertNotEqual(self.head(), was)
        self.assertIn("SAVED 0", ds.save())

    def test_stops(self):
        def wrong_push():
            self.run_git("-C", self.near, "remote", "set-url", "--push", "origin", "/tmp/elsewhere")

        def second_push():
            self.run_git("-C", self.near, "remote", "set-url", "--add", "--push", "origin", self.far)
            self.run_git("-C", self.near, "remote", "set-url", "--add", "--push", "origin", "/tmp/elsewhere")

        def rewritten():
            self.run_git("-C", self.near, "config", "url./tmp/elsewhere.insteadOf", self.far)

        def link():
            os.symlink("/etc/hostname", self.near + "/desk/link.md")

        for name, spoil in (("wrong address", lambda: self.run_git("-C", self.near, "remote", "set-url", "origin", "/tmp/x")),
                            ("wrong push address", wrong_push), ("second push address", second_push),
                            ("rewritten address", rewritten),
                            ("other branch", lambda: self.run_git("-C", self.near, "checkout", "-qb", "main")),
                            ("program", lambda: self.note("x.py")), ("link", link),
                            ("outside", lambda: open(self.near + "/outside.md", "w").close()),
                            ("removed", lambda: os.remove(self.near + "/desk/first.md"))):
            with self.subTest(name):
                self.setUp()
                was = self.head()
                self.note("day.md")
                spoil()
                self.assertRaises(ds.Stop, ds.save)
                self.assertEqual(self.head(), was)


class Monday(unittest.TestCase):
    """The case of 26 Dec: window 1 runs, but its key reaches window 4's empty account."""

    def lines(self):
        base = {"symbol": "QQQ", "side": 1, "qty": 100, "entry": 500.0, "stop": 499.0, "mode": "major", "armed": False,
                "best": 500.0, "arm": 502.0, "lock": 501.0, "trail_pct": 0.5, "sim": False, "status": "open",
                "target": None, "parent_id": "p", "opened": "x"}
        return {"lines": [dict(base, card="book", local=True, stop_order_id=None), dict(base, card="oto",
                                                                                      stop_order_id="leg")]}

    def run_pass(self, reaches):
        json.dump(self.lines(), open(tw.STATE, "w"))
        sent = []

        class Resp(object):
            status = 200

            def __init__(self, x):
                self.x = x

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return json.dumps(self.x).encode()

        def net(req, timeout=0):
            sent.append((req.get_method(), req.full_url))
            if "/positions/" in req.full_url:
                return Resp({"qty": "200" if reaches == W1 else "0"})
            if "/trades/latest" in req.full_url:
                return Resp({"trades": {"QQQ": {"p": 501.5}}})                # both lines are up $150: time to bank
            return Resp({"id": "o1", "status": "filled", "filled_avg_price": "501.5", "filled_qty": "100"})
        a, b = as_window("W1", reaches)
        with a, b, mock.patch.object(tw.urllib.request, "urlopen", net), mock.patch.object(tw.time, "sleep",
                                                                                          lambda s: None):
            left = tw.one_pass()
        return left, sent, json.load(open(tw.STATE))

    def test_wrong_account_touches_nothing(self):
        left, sent, st = self.run_pass(W4)
        self.assertEqual(sent, [])
        self.assertEqual(st, self.lines())
        self.assertTrue(left)                                      # the keeper stays alive and tries again

    def test_right_account_still_banks(self):
        _, sent, st = self.run_pass(W1)
        self.assertIn("POST", [m for m, _ in sent])
        self.assertIn("closed", [x["status"] for x in st["lines"]])

    def test_jb1_sends_nothing(self):
        a, b = as_window("W1", W4)
        with a, b, mock.patch.object(jb.urllib.request, "urlopen", side_effect=AssertionError("a call was made")):
            for m in ("GET", "POST", "DELETE"):
                with self.assertRaises(RuntimeError):
                    jb.http(m, jb.PAPER + "/orders", {} if m == "POST" else None)


if __name__ == "__main__":
    unittest.main()
