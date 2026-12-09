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
PERSIST_DIR="$HOME/.config/longtail-radar"
mkdir -p "$PERSIST_DIR" "$ROOT/sample-output/history" "$ROOT/out/history"
# Restore committed history if out/ was wiped, so "Called it" keeps tracking since Dec 1.
for f in "$ROOT"/sample-output/history/*.json; do
  [ -e "$f" ] || continue
  base="$(basename "$f")"
  [ -e "$ROOT/out/history/$base" ] || cp "$f" "$ROOT/out/history/$base"
done
redact() {
  python3 -c 'import os,sys; k=os.environ.get("COINGECKO_API_KEY","").strip(); d=sys.stdin.read(); sys.stdout.write(d.replace(k,"[redacted]") if k else d)'
}
set +e
{
  echo "$(date -Iseconds) starting daily radar (key present: $([ -n "${COINGECKO_API_KEY:-}" ] && echo yes || echo no))"
  python3 "$ROOT/radar/radar.py"
  rc=$?
  if [ $rc -eq 0 ]; then
    TODAY="$(date -u +%F)"
    if [ -s "$ROOT/out/history/$TODAY.json" ]; then echo "$(date -Iseconds) finished ok, snapshot out/history/$TODAY.json"; else echo "$(date -Iseconds) finished but NO snapshot for $TODAY"; rc=3; fi
  else
    echo "$(date -Iseconds) radar FAILED exit=$rc"
  fi
  exit $rc
} 2>&1 | redact | tee -a "$LOG" >> "$PERSIST_DIR/daily-run.log"
rc="${PIPESTATUS[0]}"
# Keep a tracked copy of snapshots so history survives out/ being cleared.
if [ -f "$ROOT/out/latest.json" ]; then cp "$ROOT/out/latest.json" "$ROOT/sample-output/latest.json"; fi
if [ -f "$ROOT/out/snapshot.md" ]; then cp "$ROOT/out/snapshot.md" "$ROOT/sample-output/snapshot.md"; fi
if [ -f "$ROOT/docs/index.html" ]; then cp "$ROOT/docs/index.html" "$ROOT/sample-output/dashboard.html"; fi
cp -n "$ROOT"/out/history/*.json "$ROOT/sample-output/history/" 2>/dev/null || true
# refresh copies of today's file even if it already existed
for f in "$ROOT"/out/history/*.json; do
  [ -e "$f" ] || continue
  cp "$f" "$ROOT/sample-output/history/$(basename "$f")"
done
exit "$rc"
