"""The shuffle test's scramble (research/permutation_test.py): same open, same close, same bar shapes."""
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research"))
import permutation_test as pt  # noqa: E402


def day(n=60):
    rng = random.Random(7)
    out, c = [], 100.0
    for i in range(n):
        o = c * (1 + rng.uniform(-0.0005, 0.0005))
        cl = o * (1 + rng.uniform(-0.002, 0.002))
        out.append({"t": 1000 + 60 * i, "o": o, "h": max(o, cl) * 1.001, "l": min(o, cl) * 0.999, "c": cl, "v": i})
        c = cl
    return out


class TestShuffle(unittest.TestCase):
    def test_keeps_open_close_and_shapes(self):
        bars = day()
        s = pt.shuffle_bars(bars, pt.order_keys(random.Random(1), [b["t"] for b in bars]))
        self.assertEqual(s[0], bars[0])
        self.assertAlmostEqual(s[-1]["c"], bars[-1]["c"], places=9)
        self.assertEqual([b["t"] for b in s], [b["t"] for b in bars])
        self.assertEqual(sorted(b["v"] for b in s), sorted(b["v"] for b in bars))
        self.assertNotEqual([b["v"] for b in s], [b["v"] for b in bars])
        for b in s:
            self.assertLessEqual(b["l"], min(b["o"], b["c"]) + 1e-9)
            self.assertGreaterEqual(b["h"], max(b["o"], b["c"]) - 1e-9)

    def test_same_order_for_every_symbol(self):
        a, b = day(), day()
        keys = pt.order_keys(random.Random(3), [x["t"] for x in a])
        self.assertEqual([x["v"] for x in pt.shuffle_bars(a, keys)], [x["v"] for x in pt.shuffle_bars(b, keys)])

    def test_p_value(self):
        self.assertAlmostEqual(pt.p_value(1.0, [0.0] * 99), 0.01)
        self.assertAlmostEqual(pt.p_value(0.0, [1.0] * 99), 1.0)


if __name__ == "__main__":
    unittest.main()
