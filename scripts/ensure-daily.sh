#!/usr/bin/env bash
# Restart guard: make sure the 09:00 ET scheduler is running. Safe to run any time, as often as you like.
#   bash scripts/ensure-daily.sh          # start it if it is not running
# The scheduler itself refuses to start twice (pid file), so this is idempotent.
# Never prints the CoinGecko key. Logs to out/daily-run.log.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CFG="$HOME/.config/longtail-radar"
mkdir -p "$CFG" "$ROOT/out"
PIDF="$CFG/scheduler.pid"
alive() { [ -f "$PIDF" ] && p="$(cat "$PIDF" 2>/dev/null)" && [ -n "$p" ] && kill -0 "$p" 2>/dev/null && tr '\0' ' ' < "/proc/$p/cmdline" 2>/dev/null | grep -q schedule-daily; }
if alive; then
  echo "scheduler already running (pid $(cat "$PIDF"))"
  exit 0
fi
echo "$(date -Iseconds) guard: scheduler not running, starting it" >> "$ROOT/out/daily-run.log"
cd "$ROOT"
nohup setsid python3 scripts/schedule-daily.py >> "$CFG/scheduler.stdout" 2>&1 < /dev/null &
sleep 2
if alive; then echo "scheduler started (pid $(cat "$PIDF"))"; else echo "FAILED to start scheduler, see $CFG/scheduler.stdout"; exit 1; fi
