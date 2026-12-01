"""Tiny rate-limit-friendly, disk-cached HTTP client for CoinGecko public API and
GeckoTerminal (CoinGecko's onchain DEX data). Stdlib only.

If COINGECKO_API_KEY is set (Demo or Pro/Analyst) it is sent as a header and the pro
host is used for CoinGecko calls; otherwise keyless public endpoints are used.
The key is never printed or written to disk."""
import hashlib, json, os, sys, time, urllib.request, urllib.error, urllib.parse

CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cache")
os.makedirs(CACHE, exist_ok=True)
KEY = os.environ.get("COINGECKO_API_KEY", "").strip()
PRO = os.environ.get("COINGECKO_PLAN", "demo").lower() in ("pro", "analyst", "lite", "paid")
if KEY:
    CG = "https://pro-api.coingecko.com/api/v3" if PRO else "https://api.coingecko.com/api/v3"
    HDR = {"x-cg-pro-api-key": KEY} if PRO else {"x-cg-demo-api-key": KEY}
else:
    CG, HDR = "https://api.coingecko.com/api/v3", {}
GT = "https://api.geckoterminal.com/api/v2"
UA = {"User-Agent": "longtail-radar/0.1 (hackathon prototype)", "Accept": "application/json"}
_last = {"cg": 0.0, "gt": 0.0}
MIN_GAP = {"cg": 2.5 if not KEY else 0.3, "gt": 2.2}   # seconds between calls per host

def get(kind, path, params=None, ttl=900, retries=5):
    base = CG if kind == "cg" else GT
    url = base + path + (("?" + urllib.parse.urlencode(params)) if params else "")
    fn = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest() + ".json")
    if os.path.exists(fn) and time.time() - os.path.getmtime(fn) < ttl:
        return json.load(open(fn))
    headers = dict(UA); headers.update(HDR if kind == "cg" else {})
    for a in range(retries):
        wait = MIN_GAP[kind] - (time.time() - _last[kind])
        if wait > 0: time.sleep(wait)
        _last[kind] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
                data = json.load(r)
            json.dump(data, open(fn, "w"))
            return data
        except urllib.error.HTTPError as e:
            if e.code in (429, 502, 503):
                back = 15 * (a + 1); print(f"  [{e.code}] backing off {back}s: {path}", file=sys.stderr); time.sleep(back)
            else:
                print(f"  [HTTP {e.code}] {path}", file=sys.stderr); break
        except Exception as e:
            print(f"  [err {e}] {path}", file=sys.stderr); time.sleep(5)
    if os.path.exists(fn):          # stale cache beats nothing
        print(f"  using stale cache for {path}", file=sys.stderr); return json.load(open(fn))
    return None
