"""Guard for big data downloads. 28 Dec 2026, 12:45: a study asked Alpaca for hundreds of quotes while the trader ran, used up the shared limit, and the trader
had no price for about half a minute while it was keeping the stops itself. So: any script that downloads more than a handful of answers calls guard() first."""
import datetime as dt
import subprocess
from zoneinfo import ZoneInfo


def guard():
    n = dt.datetime.now(ZoneInfo("America/New_York"))
    live = subprocess.run(["pgrep", "-f", "^python3 research/learner/trader.py run --live"], capture_output=True).returncode == 0
    if live and n.weekday() < 5 and dt.time(9, 20) <= n.time() < dt.time(15, 56):
        raise SystemExit("REFUSED: the trader is running and needs the price feed; big downloads wait until 15:56")
