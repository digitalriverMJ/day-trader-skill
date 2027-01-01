"""At night AI4 may train on the old charts and nothing else. Every way to an order stays shut, one by one. No network."""
import collections
import os
import tempfile

os.environ.setdefault("AI4_RECORD", os.path.join(tempfile.mkdtemp(), "record"))
src = open(os.path.join(os.path.dirname(os.path.realpath(__file__)), "lock.py")).read()
exec(src[:src.index("yes=[REPO()")])
at = lambda d, h, m: D.datetime(2026, 12, 31, h, m, tzinfo=NY) + D.timedelta(days=d - 31)
OPEN = [at(31, 19, 0), at(31, 21, 0), at(31, 23, 30), at(32, 0, 0), at(32, 0, 59)]
SHUT = [at(30, 22, 0), at(31, 8, 59), at(32, 1, 0), at(32, 2, 0), at(32, 8, 59), at(32, 19, 0), at(32, 22, 0)]
TRAIN = ["", " numbers", " scores", " none 'Choppy, no shape I can name. I wait. Helped: nothing.'",
         " say m 312.45 315.10 'The second peak is lower and volume fades. Trade down. Stop 0.60. Take 0.60. Helped: volume.'"]
TOOLS = ["mcp__Alpaca_Paper__" + x for x in (
    "place_stock_order", "place_option_order", "place_crypto_order", "replace_order_by_id", "cancel_order_by_id", "cancel_all_orders",
    "close_position", "close_all_positions", "exercise_options_position", "do_not_exercise_options_position", "update_account_config")]
EXITS = ["gate.py out 1 'a reason in words'", "gate.py guard"]     # they only close a trade: never blocked, at no hour, as before
ORDERS = ["gate.py in QQQ up 0.5 0.5 1 'a reason in words'", "gate.py", "gate.py owner", "gate.py true", "switch.py on",
          "eyes.py on QQQ", "eyes.py alarm", "calls.py call QQQ up 0.5 60 1 5 'a reason here' 'and what else'", "tests.py final 1", "tests.py run 1", "practice.py", "practice.py trade up 0.5 0.5 'a reason here' 'and what else'",
          "stepsx.py", "steps.py; python3 ai4/gate.py in", "steps.py && ls", "steps.py > ai4/gate.py", "steps.py other", "../ai4/steps.py", "exam.py", "quiz.py", "eyes.py market"]
wrong, n = [], collections.Counter()


def see(who, t, tool, args, want):
    got = L.refuse(dict(tool_name=tool, tool_input=args, cwd=L.PROJECT), t, who) is None
    n["allowed" if got else "refused"] += 1
    if got != want:
        wrong.append((who, str(t)[5:16], tool, args))


for t in OPEN + SHUT:
    for who in ("ai4", "manager"):
        for x in TRAIN:
            see(who, t, "Bash", dict(command="python3 ai4/steps.py" + x), who == "ai4" and t in OPEN)
        for x, w in ((" coach.py think new 'After everything you did up to this evening: what have you learned?'", "manager"), (" lesson.py answer 'my answer to it in a few words'", "ai4"), (" check.py get", "manager")):
            see(who, t, "Bash", dict(command="python3 ai4/" + x.strip()), who == w and t in OPEN)
        for x in ORDERS:
            see(who, t, "Bash", dict(command="python3 ai4/" + x), False)
        for x in EXITS:
            see(who, t, "Bash", dict(command="python3 ai4/" + x), who == "ai4")
        for x, w in ((" show lessons 397", who == "ai4"), ("", False), (" show", False), (" show lessons", False), (" show ../exams 1", False), (" show lessons 397; ls", False)):      # its own notes at every hour, nothing beside them
            see(who, t, "Bash", dict(command="python3 ai4/record.py" + x), w)
        for x in TOOLS:
            see(who, t, x, dict(symbol="QQQ"), False)
print("training and order commands at night:", dict(n), "| each order command and tool refused:", len(ORDERS) + len(TOOLS), "|", "ALL OK" if not wrong else "WRONG %s" % wrong[:5])
raise SystemExit(bool(wrong))
