"""The closed box: runs one strategy file with no internet, no keys and no files but Python and itself.
It is given one finished minute at a time, so it cannot see ahead. The runner (tests.py) is on the other side."""
import json
import os
import resource
import select
import signal
import subprocess
import sys
import tempfile

WAIT = 10                                                  # seconds for one answer
SHOW = ("/usr", "/lib", "/lib64", "/bin")
CHILD = r'''
import json, os, sys
talk = os.fdopen(os.dup(1), "w", buffering=1); hear = os.fdopen(os.dup(0), "r")
nul = os.open("/null", os.O_RDWR); os.dup2(nul, 0); os.dup2(nul, 1)
space = {"__name__": "strategy"}
exec(compile(open("/strategy.py").read(), "strategy.py", "exec"), space)
decide, bars, before = space["decide"], [], None
for line in hear:
    m = json.loads(line)
    if m[0] == "day":
        bars, before = [], m[1]; talk.write("0\n"); continue
    bars.append(tuple(m[1])); r = decide(bars, m[2], before)
    talk.write(json.dumps(r) + "\n")
'''


class Box:
    def __init__(self, source, seconds=1800):
        self.dir = tempfile.mkdtemp(prefix="box_")
        os.chmod(self.dir, 0o755)
        for p in SHOW:
            if os.path.islink(p):
                os.symlink(os.readlink(p), self.dir + p)
            elif os.path.isdir(p):
                os.mkdir(self.dir + p)
        for name, text in (("strategy.py", source), ("child.py", CHILD), ("null", "")):
            open(os.path.join(self.dir, name), "w").write(text)
        os.chmod(os.path.join(self.dir, "null"), 0o666)
        binds = " && ".join("mount --bind %s %s%s && mount -o remount,ro,bind,nosuid,nodev %s%s" % (p, self.dir, p, self.dir, p)
                            for p in SHOW if os.path.isdir(p) and not os.path.islink(p))
        sh = ("mount --make-rprivate / && %s && mount --bind /dev/null %s/null && exec chroot --userspec=65534:65534 %s "
              "/usr/bin/env -i PATH=/usr/bin %s -I -S /child.py" % (binds, self.dir, self.dir, self.python()))

        def limits():
            resource.setrlimit(resource.RLIMIT_CPU, (seconds, seconds))
            resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
            resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
        self.p = subprocess.Popen(["unshare", "--net", "--mount", "--pid", "--ipc", "--uts", "--fork", "--kill-child", "sh", "-c", sh],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                  bufsize=1, preexec_fn=limits, env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin"})

    @staticmethod
    def python():
        for p in ("/usr/bin/python3", "/usr/local/bin/python3"):
            if os.path.exists(p):
                return os.path.realpath(p)                 # /etc is not in the box, so no links through it
        raise SystemExit("no system Python for the box")

    def ask(self, message):
        try:
            self.p.stdin.write(json.dumps(message) + "\n")
            if not select.select([self.p.stdout], [], [], WAIT)[0]:
                self.stop()
                raise RuntimeError("the strategy stopped: no answer in %d seconds" % WAIT)
            line = self.p.stdout.readline()
        except BrokenPipeError:
            line = ""
        if not line or len(line) > 2000:
            err = self.p.stderr.read()[-600:] if self.p.poll() is not None or not line else "answer too long"
            raise RuntimeError("the strategy stopped: " + err.strip())
        return json.loads(line)

    def stop(self):
        """Kill the first process inside the box: everything in it dies with it. Then the shell around it."""
        try:
            kids = open("/proc/%d/task/%d/children" % (self.p.pid, self.p.pid)).read().split()
        except OSError:
            kids = []
        for k in kids:
            try:
                os.kill(int(k), signal.SIGKILL)
            except ProcessLookupError:
                pass
        self.p.kill()
        self.p.wait()

    def close(self):
        self.stop()
        for n in ("strategy.py", "child.py", "null"):
            os.unlink(os.path.join(self.dir, n))
        for p in SHOW:                                     # only empty folders and links are left: the mounts died with it
            q = self.dir + p
            os.unlink(q) if os.path.islink(q) else os.rmdir(q) if os.path.isdir(q) else None
        os.rmdir(self.dir)


if __name__ == "__main__":
    sys.exit(__doc__)
