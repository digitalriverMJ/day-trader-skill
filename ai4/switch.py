"""One switch for the programs that run beside me (the owner, 30 Dec 2026: one command on, one command off).
  python3 ai4/switch.py on       in the background, with the longest time limit. AI4: guard and alarm. Its manager: the bell
  python3 ai4/switch.py off      after the close
A window wakes only when a program ends that it started itself in the background. So the switch IS the alarm, or the bell: it rings by ending.
After each ring: on again. Nobody can switch off the guard. It ends by itself after the close."""
import fcntl
import os
import signal
import sys
import time

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import gate  # noqa: E402
import record  # noqa: E402

NAME = {"ai4": "alarm", "manager": "bell"}


def me():
    who = gate.save.role()
    if who not in NAME:
        raise SystemExit("REFUSED: this window is neither AI4 nor its manager.")
    return who


def held():
    """The lock that lives as long as the switch is on, or None when somebody has it."""
    f = open(record.hold_path("switch"), "a+")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except BlockingIOError:
        f.close()


def pid():
    try:
        n = int(open(record.hold_path("switch")).read() or 0)
        return n if n and b"switch.py" in open("/proc/%d/cmdline" % n, "rb").read() else None
    except (OSError, ValueError):
        return None


def on():
    who = me()
    record.hold("ready").close()                           # makes the folder
    guard = "guard: running" if who == "ai4" and gate.watched() else "guard: NOT RUNNING. Tell my manager now" if who == "ai4" else "guard: it runs in AI4's window, not here"
    f = held()
    if not f:
        return print("already on, nothing started twice. %s | %s: running" % (guard, NAME[who]), flush=True)
    f.truncate(0)
    f.write(str(os.getpid()))
    f.flush()
    signal.signal(signal.SIGTERM, lambda *a: (print("switched off", flush=True), os._exit(0)))
    print("SWITCH ON. %s | %s: this program, it rings by ending" % (guard, NAME[who]), flush=True)
    if who == "ai4":
        import eyes
        eyes.alarm()
    else:
        import coach
        coach.bell()


def off():
    who = me()
    try:
        left = gate.minutes_left()
    except (RuntimeError, OSError, ValueError, KeyError) as e:
        raise SystemExit("REFUSED: the broker doesn't say whether the market is shut (%s). Everything stays on." % type(e).__name__)
    if left is not None:
        raise SystemExit("REFUSED: the market is open. The switch goes off after the close.")
    p, said = pid(), []
    if p:
        os.kill(p, signal.SIGTERM)
        for _ in range(20):
            if not pid():
                break
            time.sleep(.25)
    said.append("%s: %s" % (NAME[who], "STILL RUNNING. Tell the consultant" if pid() else "stopped" if p else "was not on"))
    if who == "ai4":
        t = time.time()
        was = gate.guarding()
        while gate.guarding() and time.time() - t < WAIT:
            time.sleep(1)
        said.append("guard: %s" % ("STILL RUNNING after the close. Tell my manager now" if gate.guarding() else "ended by itself" if was else "was not on"))
    print("SWITCH OFF. " + " | ".join(said))


WAIT = 60


if __name__ == "__main__":
    {"on": on, "off": off}.get(" ".join(sys.argv[1:]), lambda: sys.exit(__doc__))()
