"""The 1, 3 and 5 minute candles at a look hold only the minutes that have happened. Prints ALL OK."""
import sys
sys.path[:0] = ["ai4", "trader-desk"]
import chart, ground as G, shape as H
bad, D = [], [H.made_up(700 + i) for i in range(6)]
def ok(n, x): print("%-100s %s" % (n, "ok" if x else "WRONG")); x or bad.append(n)
def own(M, size):
    """The candles counted by hand from the minutes alone, not with the program that draws."""
    return [(x[0][0], x[0][1], max(b[2] for b in x), min(b[3] for b in x), x[-1][4], sum(b[5] for b in x)) for x in (M[i:i + size] for i in range(0, len(M), size))]
def future(shown, M, n, size): return [tuple(x) for x in shown] != own(M[:n], size)
looks = [30 + k * G.EVERY for k in range(67)]
ok("all three, at every look of six days, hold only what has happened", not any(future(chart.measures(M[:n], s)["B"], M, n, s) for M in D for n in looks for s in (1, 3, 5)))
inside = [n for n in looks if n % 3]; ok("%d of 67 looks fall inside a 3 minute candle, none inside a 5 minute one" % len(inside), inside and not any(n % 5 for n in looks))
closed = lambda M, n, s: chart.measures(M, s)["B"][:-(-n // s)]                    # THE FAULT: the candle as it closed, a minute or two later
ok("the candle that closes later is caught, at every such look", all(future(closed(M, n, 3), M, n, 3) for M in D for n in inside)); ok("and nowhere else", not any(future(closed(M, n, 3), M, n, 3) for M in D for n in looks if n % 3 == 0))
def same(M, n):
    N = M[:n] + [(b[0], *(x * 1.01 for x in b[1:5]), b[5] * 2) for b in M[n:]]
    return all(chart.measures(M[:n], s) == chart.measures(N[:n], s) for s in (1, 3, 5))
ok("averages, bands, VWAP and RSI too: another ending changes nothing", all(same(M, n) for M in D[:2] for n in looks[::6]))
print("ALL OK" if not bad else "WRONG: %s" % bad)
