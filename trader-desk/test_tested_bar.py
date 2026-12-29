from tested_bar import judge


def mk(rs, days=14):
    return [dict(R=r, day=f"d{i % days:02d}", closed=f"{i:04d}") for i, r in enumerate(rs)]


def test_bar():
    good = [1.2, -1.0] * 25
    assert judge(mk(good))[0]
    assert not judge(mk(good, days=13))[0]
    assert not judge(mk(good[:49]))[0]
    assert not judge(mk([1.1, -1.0] * 25))[0]
    assert not judge(mk([-1.0] * 200 + [2.0] * 200))[0]      # 20% fall first, then a big win
    assert not judge(mk(good[:-1] + [None]))[0]
    assert not judge([])[0]
