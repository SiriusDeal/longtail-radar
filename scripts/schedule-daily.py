#!/usr/bin/env python3
"""Run radar.py every day at 09:00 America/New_York so snapshots accumulate in out/history.

The CoinGecko API key is read from the process environment, or from a mode-600
file outside the repo (~/.config/longtail-radar/env). It is never printed or logged.
The box has no crontab; this long-running scheduler is the local daily job.
"""
import os, sys, time, datetime as dt, subprocess, signal
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/New_York")
ROOT = Path(__file__).resolve().parents[1]
CFG = Path.home() / ".config" / "longtail-radar"
PID_PATH = CFG / "scheduler.pid"
ENV_FILE = Path(os.environ.get("LONGTAIL_RADAR_ENV", str(CFG / "env")))
LOG = ROOT / "out" / "daily-run.log"
PERSIST_LOG = CFG / "daily-run.log"   # survives if out/ is wiped
HIST = ROOT / "out" / "history"
HEARTBEAT = CFG / "scheduler.heartbeat"
RETRIES = 2            # extra attempts if a run produces no history file
RETRY_WAIT = 600       # seconds between attempts
RUNNER = ROOT / "scripts" / "run-daily.sh"


def _redact(s):
    key = os.environ.get("COINGECKO_API_KEY", "").strip()
    s = str(s)
    return s.replace(key, "[redacted]") if key and key in s else s


def log(msg):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    line = f"{dt.datetime.now(TZ).isoformat(timespec='seconds')} scheduler: {_redact(msg)}\n"
    for path in (LOG, PERSIST_LOG):
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "a") as fh:
                fh.write(line)
        except Exception:
            pass


def load_env():
    if not ENV_FILE.is_file():
        return
    for raw in ENV_FILE.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def today_snapshot_exists():
    """Radar names snapshots by UTC date; 09:00 ET (14:00/15:00 UTC) shares that date."""
    return (HIST / (dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d") + ".json")).is_file()


def run_once(reason):
    """Run the radar; retry a couple of times if no snapshot for today appears."""
    for attempt in range(1, RETRIES + 2):
        log(f"firing daily run ({reason}, attempt {attempt})")
        try:
            r = subprocess.run(["bash", str(RUNNER)], cwd=str(ROOT), check=False, timeout=900)
            log(f"runner exit={r.returncode}")
        except Exception as e:
            log(f"run failed: {e}")
        if today_snapshot_exists():
            log("snapshot present for today")
            return True
        if attempt <= RETRIES:
            log(f"no snapshot yet, retrying in {RETRY_WAIT}s")
            time.sleep(RETRY_WAIT)
    log("GIVING UP for today: no snapshot written")
    return False


def beat(nxt):
    try:
        HEARTBEAT.write_text(f"{dt.datetime.now(TZ).isoformat(timespec='seconds')} pid={os.getpid()} next={nxt.isoformat(timespec='minutes')}\n")
    except Exception:
        pass


def next_0900(now=None):
    now = now or dt.datetime.now(TZ)
    target = now.replace(hour=9, minute=0, second=0, microsecond=0)
    if now >= target:
        target += dt.timedelta(days=1)
    return target


def pid_is_live(pid):
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    try:
        return b"schedule-daily" in Path(f"/proc/{pid}/cmdline").read_bytes()
    except Exception:
        return False


def already_running():
    if not PID_PATH.exists():
        return None
    try:
        pid = int(PID_PATH.read_text().strip())
    except ValueError:
        return None
    if pid != os.getpid() and pid_is_live(pid):
        return pid
    return None


def write_pid():
    CFG.mkdir(parents=True, exist_ok=True)
    PID_PATH.write_text(str(os.getpid()) + "\n")


def cleanup(*_):
    try:
        if PID_PATH.exists() and PID_PATH.read_text().strip() == str(os.getpid()):
            PID_PATH.unlink()
    except Exception:
        pass
    sys.exit(0)


def main():
    load_env()
    live = already_running()
    if live:
        print(f"daily scheduler already running (pid {live})")
        return
    write_pid()
    signal.signal(signal.SIGTERM, cleanup)
    signal.signal(signal.SIGINT, cleanup)
    has_key = bool(os.environ.get("COINGECKO_API_KEY", "").strip())
    log(f"started pid={os.getpid()} has_key={has_key}")
    print(f"daily scheduler started, 09:00 America/New_York, has_key={has_key}")
    # catch-up: if the most recent 09:00 ET slot has passed and that slot's snapshot
    # (named by the UTC date, which matches the ET date at 09:00 ET) is missing, take it now.
    now_et = dt.datetime.now(TZ)
    slot = now_et.replace(hour=9, minute=0, second=0, microsecond=0)
    if now_et < slot:
        slot -= dt.timedelta(days=1)
    expected = slot.strftime("%Y-%m-%d")
    utc_today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    # Skip if the slot's file exists, or if a snapshot was already taken for the current
    # UTC date (e.g. a manual evening run after 19:00 ET, which radar names with the next UTC day).
    if not (HIST / (expected + ".json")).is_file() and not (HIST / (utc_today + ".json")).is_file():
        run_once(f"catch-up after start; missing {expected}")
    else:
        log(f"catch-up not needed (slot {expected}, utc today {utc_today})")
    while True:
        nxt = next_0900()
        log(f"next run at {nxt.isoformat()}")
        while True:
            beat(nxt)
            remaining = (nxt - dt.datetime.now(TZ)).total_seconds()
            if remaining <= 0:
                break
            time.sleep(min(remaining, 60))
        run_once("scheduled 09:00 ET")
        time.sleep(5)


if __name__ == "__main__":
    main()
