#!/usr/bin/env bash
# Run one radar snapshot. Loads COINGECKO_API_KEY from the environment, or from
# $LONGTAIL_RADAR_ENV / ~/.config/longtail-radar/env (mode 600, outside the repo).
# Never prints or logs the key.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
ENV_FILE="${LONGTAIL_RADAR_ENV:-$HOME/.config/longtail-radar/env}"
if [ -f "$ENV_FILE" ]; then
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
fi
mkdir -p "$ROOT/out"
LOG="$ROOT/out/daily-run.log"
redact() {
  python3 -c 'import os,sys; k=os.environ.get("COINGECKO_API_KEY","").strip(); d=sys.stdin.read(); sys.stdout.write(d.replace(k,"[redacted]") if k else d)'
}
{
  echo "$(date -Iseconds) starting daily radar (key present: $([ -n "${COINGECKO_API_KEY:-}" ] && echo yes || echo no))"
  python3 "$ROOT/radar/radar.py"
  echo "$(date -Iseconds) finished"
} 2>&1 | redact >> "$LOG"
