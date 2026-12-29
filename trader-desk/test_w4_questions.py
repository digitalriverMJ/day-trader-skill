import w4_questions as w

T = """| Q | Asked | Question | Weight | State | Answer |
|---|---|---|---|---|---|
| Q1 | d | cap? | WAIT | JOSE | asked |
| Q9 | d | why 2x? | WAIT | OPEN | |
| Q14 | d | which chart? | BLOCKS | OPEN | |
| Q15 | d | done | WAIT | ANSWERED | yes, source |
| Q16 | d | boxes | WAIT | LATER | lesson 6 |
| Q17 | d | typo | WAIT | OPNE | |
"""


def test_report():
    rows, bad = w.parse(T)
    out = w.report(rows, bad)
    assert len(rows) == 5 and len(bad) == 1
    assert "WAITING FOR 2" in out and out.index("Q14") < out.index("Q9")
    assert "Q15" not in out and "Waiting for Jose: Q1" in out and "lesson 6" in out and "Q17" in out
    assert "last copy" in w.report(rows, bad, stale=True)
    assert "none open" in w.report([], [])
