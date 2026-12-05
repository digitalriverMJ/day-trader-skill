"""Cost stress gate G6 (Jose's yes, 5 Dec 2026; idea from the Vibe-Trading repo's cost sweep, no code copied).

A line that passes G1-G4 is re-run at harsher costs and its break-even is recorded:
  - 2x commission ($0.007 a share) with 2 cents slippage each side: must still be positive;
  - break-even slippage: the cents per share each side at which the line's total return reaches zero
    (at our $0.0035 commission). Below 2 cents = fragile, said in the report.
Works on the two result shapes our batches use:
  1x sizing   {date: [(entry, exit, size), ...]}           (index_engine.day_return)
  1% risk     {date: [(side, entry, stop, px, how), ...]}   (run_fabio_bootcamp.acct_multi)
Research only. Numbers go to the screen, never into git.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import index_engine as ie  # noqa: E402

COMM = 0.0035


def _is_risk(res):
    for v in res.values():
        return bool(v) and len(v[0]) == 5
    return False


def total(res, comm, slip):
    """Sum of daily account returns (simple sum: enough to find the sign and the break-even)."""
    if _is_risk(res):
        import run_fabio_bootcamp as fb
        return sum(fb.acct_multi(res, comm, slip, False)[0].values())
    return sum(ie.day_return(v, comm, slip) for v in res.values())


def breakeven_slip(res, comm=COMM, hi=0.50):
    """Slippage per share each side (dollars) at which the total reaches zero; None if negative at zero slip."""
    if total(res, comm, 0.0) <= 0:
        return None
    if total(res, comm, hi) > 0:
        return hi
    lo = 0.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if total(res, comm, mid) > 0:
            lo = mid
        else:
            hi = mid
    return lo


def g6(name, res):
    """Print the G6 line and return True when the line survives 2x commission with 2 cents slippage."""
    harsh = total(res, 2 * COMM, 0.02)
    be = breakeven_slip(res)
    ok = harsh > 0
    print("  G6 %-44s 2x commission + 2 c: %+.1f%% (sum of daily returns) | break-even slippage %s | %s"
          % (name, harsh * 100, "none (negative before costs)" if be is None else "%.1f c a share each side" % (be * 100),
             "pass" if ok else "FAIL") + (" (fragile: break-even under 2 c)" if be is not None and be < 0.02 else ""))
    return ok
