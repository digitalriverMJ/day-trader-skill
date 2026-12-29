"""trader-desk account lock: one window = one paper account. Offline: the network call is replaced; every trade,
price and order here is SYNTHETIC."""

import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

from _load import ROOT

os.environ["TRAIL_DESK"] = tempfile.mkdtemp()                    # never the real keeper state
sys.path.insert(0, os.path.join(ROOT, "trader-desk"))
sys.path.insert(0, os.path.join(ROOT, "research"))
import account_lock as al  # noqa: E402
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
        accts = [v[1] for k, v in al.WINDOWS.items() if k not in al.DESKS]
        self.assertEqual(len(accts), 6)
        self.assertEqual(len(set(accts)), 6)

    def test_each_window_only_on_its_own_account(self):
        own = {v[0].split()[0]: v[1] for k, v in al.WINDOWS.items() if k not in al.DESKS}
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
    """What a desk window may do. Everything not listed is refused (Jose, 29 Dec 2026)."""
    DESK, REC = "cse_0186L4fQRNCDMwiKnDbBJGnL", al.RECORD

    def no(self, tool, **args):
        return al.desk_tool_refuse({"tool_name": tool, "tool_input": args, "cwd": al.PROJECT})

    def test_may(self):
        for c in ("ls trader-desk | head -5", "cat trader-desk/DESK_JOB_V3.md", "git status && git log --oneline -3",
                  "git pull origin claude/tender-ride-ld9ud0 2>&1 | tail -3", "python3 trader-desk/desk_check.py",
                  "python3 trader-desk/account_lock.py", "gh api repos/a/b/commits/x --jq .sha",
                  "curl -s -H 'A: b' https://paper-api.alpaca.markets/v2/positions",
                  "mkdir -p %s" % self.REC, "cat >> %s/2026-12-29.md <<'END'\nwindow 2 $(is) flat; it's > ok\nEND" % self.REC,
                  "git -C %s add desk/a.md" % al.PRIVATE, "git -C %s commit -m 'record'" % al.PRIVATE,
                  "cd %s && git add desk/a.md &&\ngit commit -m 'day' && git push -u origin desk-record" % al.PRIVATE):
            self.assertIsNone(self.no("Bash", command=c), c)
        self.assertIsNone(self.no("Write", file_path=self.REC + "/day.md", content="x"))
        for to in ("session_0186L4fU75iLVbnSYzxxWzpf", "session_" + al.DESK, "@parent"):
            self.assertIsNone(self.no("mcp__claude-code-remote__send_message", session_id=to, message="x"), to)

    def test_may_not(self):
        for c in ("python3 trader-desk/desk.py backtest", "python3 trader-desk/flat_check.py", "python3 -c 'print(1)'",
                  "python3 - <<'E'\nprint(1)\nE", "bash -c ls", "sh x.sh", "node x.js", "sed -i s/a/b/ CLAUDE.md", "awk 1 x",
                  "env python3 x.py", "xargs rm", "echo x > trader-desk/DESK_JOB_V3.md", "echo x > CLAUDE.md",
                  "echo x > trader/desk/idea.md", "echo x > %s/test.py" % self.REC, "echo x > %s/../data/a.md" % self.REC,
                  "echo x > /tmp/a.md", "cp %s/a.md trader-desk/a.md" % self.REC, "cp x.py %s" % self.REC,
                  "rm trader-desk/DESK_JOB_V3.md", "rm -rf %s" % self.REC, "find . -name x -delete", "find . -exec rm {} +",
                  "git push origin main", "git push --force origin desk-record", "git commit -am x", "git reset --hard",
                  "git checkout main", "git add trader-desk/a.md", "git -C %s add ." % al.PRIVATE, "git config a b",
                  "git remote add x y", "git pull", "git pull origin main", "git fetch origin main:main", "git pull https://a.b/c main",
                  "git diff --outpu=x", "git -C %s pull origin claude/window4-course" % al.PRIVATE, "date -s 2020-01-01",
                  "curl --reques POST https://a.b", "curl -H @x https://a.b", "find . -{delete,name}", "sort --outpu=x y",
                  "rm ';' cat CLAUDE.md", "rm \\; cat CLAUDE.md", "echo '<<E'\npython3 x.py\nE", "cat <<'E F'\nE F\npython3 x.py",
                  "echo a\\\\\npython3 x.py", "echo \"a\n# \"; python3 x.py; echo \"\n\"", "ls # '\npython3 x.py\n'", "python3 x.py # <", "python3 x.py <", "ls\rpython3 x.py", "git -C %s push origin desk-record:main" % al.PRIVATE, "git -C %s commit --amend" % al.PRIVATE,
                  "git -c core.pager=x log", "git diff --output=CLAUDE.md", "gh api -X PUT repos/a/b/contents/x",
                  "gh api repos/a/b/issues -f title=x", "gh api repos/a/b --input x", "gh pr create", "gh api -XDELETE repos/a/b",
                  "curl -X POST https://paper-api.alpaca.markets/v2/orders", "curl -sXDELETE https://paper-api.alpaca.markets/v2/x",
                  "curl -d x https://a.b", "curl https://api.alpaca.markets/v2/account", "curl -o trader-desk/a.py https://a.b",
                  "curl -O https://a.b/x.py", "wget https://a.b", "echo $(python3 x.py)", "echo `rm x`", "cat <(python3 x.py)",
                  "cat <<E\n$(rm x)\nE", "rm '<' CLAUDE.md", "ls & python3 x.py", "ls; python3 x.py", "ls\npython3 x.py",
                  "ls | python3 x.py", "$X", "x() { python3 x.py; }", "ls 'unclosed", "sort -o CLAUDE.md x", "pip install x",
                  "PATH=. ls", "( python3 x.py )", "ls ||python3 x.py", "cd /tmp && echo x > a.md"):
            self.assertIn("refused", self.no("Bash", command=c) or "", c)
        for f in ("CLAUDE.md", ".claude/settings.json", "trader-desk/DESK_JOB.md", "trader-desk/DESK_JOB_V3.md",
                  "trader-desk/DESK_JOB_V9.md", "trader-desk/account_lock.py", "trader-desk/new_test.py",
                  "research/idea.py", "trader/desk/strategy.md"):
            for t in ("Write", "Edit"):
                self.assertIn("refused", self.no(t, file_path=os.path.join(al.PROJECT, f)) or "", f)
        for t in ("mcp__claude-code-remote__create_trigger", "mcp__x__send_later", "mcp__x__create_session",
                  "mcp__x__archive_session", "mcp__x__update_environment", "CronCreate", "ScheduleWakeup", "Monitor", "Agent",
                  "Workflow", "SendMessage", "RemoteTrigger", "EnterWorktree", "Skill", "mcp__Google_Drive__create_file",
                  "mcp__x__add_repo", "mcp__x__request_credential", "mcp__x__place_stock_order", "a_tool_nobody_knows"):
            self.assertIn("refused", self.no(t) or "", t)
        for to in ("session_0186L4fPvZ5vV4BBVNGvV84N", "session_0186L4fPzjNJFVJdQMACx1sf", "", "Learner"):
            self.assertIn("refused", self.no("mcp__claude-code-remote__send_message", session_id=to) or "", to)
        self.assertIn("refused", al.desk_tool_refuse(None))

    def test_hooks_wake_for_every_name(self):
        h = [x["matcher"] for x in json.load(open(os.path.join(ROOT, ".claude", "settings.json")))["hooks"]["PreToolUse"]]
        for t in ("place_stock_order", "cancel_order_by_id", "close_all_positions", "update_account_config"):
            self.assertTrue(re.fullmatch(h[0], "mcp__82fba18d-a775-49a3-aa97-129997f359f7__" + t), t)
        for t in ("get_orders", "get_order_by_id", "get_all_positions", "get_open_position"):
            self.assertIsNone(re.fullmatch(h[0], "mcp__82fba18d-a775-49a3-aa97-129997f359f7__" + t), t)
        self.assertEqual(h[1], "*")                          # the desk's list sees every tool
        for t in ("Read", "Grep", "ReadNotifications", "WrapUp", "mcp__a__get_orders", "mcp__a__list_events"):
            self.assertIsNone(self.no(t), t)

    def test_unknown_window_reads_but_never_orders(self):
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_REMOTE_SESSION_ID": "cse_nobody"}), \
                mock.patch.object(al, "read_account", lambda: W1):
            self.assertIsNotNone(al.connector_refuse())
            self.assertIsNotNone(al.refuse(True))
            self.assertIsNone(al.refuse(False))

    def test_desk_check_only_reads(self):
        text = open(os.path.join(ROOT, "trader-desk", "desk_check.py")).read()
        self.assertIsNone(re.search(r"method|POST|DELETE|PATCH|PUT|data=|subprocess|open\(", text.replace("urlopen(", "")))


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
