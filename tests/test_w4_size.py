import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "trader-desk"))
from w4_size import size  # noqa: E402

E = 100000


def n(*a, **k):
    return size(*a, tested=True, **k)[0]


def test_two_limits():
    assert n("QQQ", "buy", 678, 677.3, E) == 73         # risk alone would give 142
    assert n("QQQ", "buy", 500, 495, E) == 20           # wide stop: the $100 decides
    assert n("TQQQ", "buy", 50, 49.9, E) == 333         # counts three times


def test_same_direction_shares_the_limit():
    assert n("QQQ", "buy", 500, 499.9, E, held=[("TQQQ", 200, 50)]) == 40
    assert n("QQQ", "buy", 500, 499.9, E, held=[("QQQ", 100, 500)]) == 0
    assert n("QQQ", "short", 500, 500.1, E, held=[("SQQQ", 200, 50)]) == 40
    assert n("SQQQ", "buy", 50, 49.9, E, held=[("QQQ", -40, 500)]) == 200
    assert n("QQQ", "buy", 500, 499.9, E, held=[("QQQ", -40, 500)]) == 100   # the other way adds no room


def test_one_share_until_tested_and_bad_input():
    assert size("QQQ", "buy", 678, 677.3, E)[0] == 1
    assert size("QQQ", "buy", 678, 677.3, E, held=[("QQQ", 80, 678)])[0] == 0
    assert n("QQQ", "buy", 678, 679, E) == n("QQQ", "buy", 678, 678, E) == n("NVDA", "buy", 100, 99, E) == 0
    assert n("QQQ", "buy", 678, float("nan"), E) == n("QQQ", "buy", 678, 677, E, held=[("NVDA", 1, 100)]) == 0
