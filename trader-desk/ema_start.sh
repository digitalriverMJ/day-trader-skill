#!/bin/bash
# Window 6 (EMA cards, paper account PA3WILC1Z): the daily start (Jose's order: every window starts by itself).
# Checks the account first; starts the runner only if the check says OK and no runner is running already.
#   bash trader-desk/ema_start.sh          start EMA cards v4 (take-profit) on PA3WILC1Z
#   bash trader-desk/ema_start.sh v5       start EMA cards v5 (v4 plus the standing look gate)
# Allowed in .claude/settings.json so the start needs no prompt. It places no order itself: the runner does,
# under its own account guard (PA3WILC1Z only).
set -u
VER="${1:-v4}"
case "$VER" in v4|v5) ;; *) echo "version must be v4 or v5"; exit 2;; esac
cd "$(dirname "$0")/.." || exit 1
export EMA_ACCOUNT_NUMBER=PA3WILC1Z APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder
LOG=trader/desk/ema_acct/run.log
mkdir -p trader/desk/ema_acct
if pgrep -f "ema_cards_live.py run --live" >/dev/null; then
  echo "EMA runner already running (pid $(pgrep -f 'ema_cards_live.py run --live' | tr '\n' ' ')): not starting a second one"
  exit 1
fi
if ! python3 research/ema_cards_live.py check; then
  echo "account check failed: nothing started"
  exit 2
fi
echo "# window 6 START $(TZ=America/New_York date '+%F %T ET') via trader-desk/ema_start.sh ($VER)" >> "$LOG"
setsid nohup python3 research/ema_cards_live.py run --live --$VER >> "$LOG" 2>&1 < /dev/null &
disown
sleep 10
pgrep -af "ema_cards_live.py run --live" || { echo "runner did not stay up; see $LOG"; exit 3; }
tail -3 "$LOG"
