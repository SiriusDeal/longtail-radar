#!/usr/bin/env python3
"""Status check for the daily Turnvane snapshot job. Exit 0 = healthy, 1 = needs attention.
   python3 scripts/check-daily.py            # report
   python3 scripts/check-daily.py --fix      # also run the restart guard if the scheduler is down
Never prints the CoinGecko key (only whether one is configured)."""
import datetime as dt, os, subprocess, sys
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/New_York")
ROOT = Path(__file__).resolve().parents[1]
CFG = Path.home() / ".config" / "longtail-radar"
HIST = ROOT / "out" / "history"
START = dt.date(2026, 12, 1)


def alive(pid):
    try:
        os.kill(pid, 0)
        return b"schedule-daily" in Path(f"/proc/{pid}/cmdline").read_bytes()
    except Exception:
        return False


def main():
    problems = []
    pidf = CFG / "scheduler.pid"
    pid = int(pidf.read_text().strip()) if pidf.exists() and pidf.read_text().strip().isdigit() else None
    up = bool(pid and alive(pid))
    print(f"scheduler: {'RUNNING pid ' + str(pid) if up else 'DOWN'}")
    if not up:
        problems.append("scheduler down")
    hb = CFG / "scheduler.heartbeat"
    if hb.exists():
        print("heartbeat:", hb.read_text().strip())
        age = dt.datetime.now().timestamp() - hb.stat().st_mtime
        if up and age > 180:
            problems.append(f"heartbeat stale ({int(age)}s)")
    envf = CFG / "env"
    print("api key configured:", "yes" if envf.exists() or os.environ.get("COINGECKO_API_KEY") else "NO")
    files = sorted(HIST.glob("*.json")) if HIST.is_dir() else []
    have = {f.stem for f in files}
    print(f"snapshots: {len(files)} (latest {files[-1].stem if files else 'none'})")
    today = dt.datetime.now(TZ).date()
    due = today if dt.datetime.now(TZ).hour >= 9 else today - dt.timedelta(days=1)
    missing = [str(START + dt.timedelta(days=i)) for i in range((due - START).days + 1)
               if str(START + dt.timedelta(days=i)) not in have]
    if missing:
        print("missing days:", ", ".join(missing))
        problems.append("missing snapshots: " + ", ".join(missing))
    else:
        print("no missing days since", START)
    log = ROOT / "out" / "daily-run.log"
    if log.exists():
        print("last log lines:")
        for ln in log.read_text().splitlines()[-6:]:
            print("  ", ln)
    if "--fix" in sys.argv and not up:
        print(subprocess.run(["bash", str(ROOT / "scripts" / "ensure-daily.sh")], capture_output=True, text=True).stdout.strip())
    print("STATUS:", "OK" if not problems else "ATTENTION - " + "; ".join(problems))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
