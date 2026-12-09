#!/usr/bin/env bash
# Keep scripts/schedule-daily.py alive. If the scheduler exits, restart it after 20s.
# Started detached (nohup setsid). Logs to ~/.config/longtail-radar/supervisor.log.
# Never prints the CoinGecko key.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CFG="$HOME/.config/longtail-radar"
mkdir -p "$CFG"
SUP_PID="$CFG/supervisor.pid"
LOG="$CFG/supervisor.log"

if [ -f "$SUP_PID" ]; then
  sp="$(cat "$SUP_PID" 2>/dev/null || true)"
  if [ -n "$sp" ] && kill -0 "$sp" 2>/dev/null && tr '\0' ' ' < "/proc/$sp/cmdline" 2>/dev/null | grep -q scheduler-supervisor; then
    echo "supervisor already running (pid $sp)"
    exit 0
  fi
fi
echo $$ > "$SUP_PID"
echo "$(date -Iseconds) supervisor started pid=$$" >> "$LOG"

cleanup() {
  if [ -f "$SUP_PID" ] && [ "$(cat "$SUP_PID" 2>/dev/null)" = "$$" ]; then
    rm -f "$SUP_PID"
  fi
  exit 0
}
trap cleanup TERM INT

cd "$ROOT"
while true; do
  python3 scripts/schedule-daily.py >> "$CFG/scheduler.stdout" 2>&1
  rc=$?
  echo "$(date -Iseconds) scheduler exited rc=$rc; restarting in 20s" >> "$LOG"
  sleep 20
done
