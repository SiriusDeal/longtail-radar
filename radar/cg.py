"""Rate-limit-friendly, disk-cached HTTP client for CoinGecko and GeckoTerminal.

When COINGECKO_API_KEY is set, CoinGecko and onchain (GeckoTerminal-via-CoinGecko)
calls go to https://pro-api.coingecko.com/api/v3 with header x-cg-pro-api-key.
Otherwise keyless public endpoints are used (api.coingecko.com and
api.geckoterminal.com). The key is never printed, logged, or written to cache.
"""
import hashlib, json, os, sys, time, urllib.request, urllib.error, urllib.parse

CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cache")
os.makedirs(CACHE, exist_ok=True)

_KEY = os.environ.get("COINGECKO_API_KEY", "").strip()
HAS_KEY = bool(_KEY)
CG = "https://pro-api.coingecko.com/api/v3" if HAS_KEY else "https://api.coingecko.com/api/v3"
GT = "https://api.geckoterminal.com/api/v2"
_HDR = {"x-cg-pro-api-key": _KEY} if HAS_KEY else {}
UA = {"User-Agent": "longtail-radar/0.2 (hackathon prototype)", "Accept": "application/json"}
_last = {"cg": 0.0, "gt": 0.0}
# Analyst allows 500 RPM; stay well under. Public demo is much tighter.
MIN_GAP = {"cg": 0.25 if HAS_KEY else 2.5, "gt": 2.2}


def has_pro():
    return HAS_KEY


def _redact(s):
    s = str(s)
    return s.replace(_KEY, "[redacted]") if _KEY and _KEY in s else s


def _cache_name(kind, path, params):
    """Hash only host kind + path + query. Never include the API key."""
    items = "&".join(f"{k}={params[k]}" for k in sorted(params or {}))
    blob = f"{kind}|{path}|{items}"
    return os.path.join(CACHE, hashlib.sha1(blob.encode()).hexdigest() + ".json")


def _safe_write(fn, data):
    text = json.dumps(data)
    if _KEY and _KEY in text:
        print("  cache write skipped: payload would have contained a secret", file=sys.stderr)
        return
    with open(fn, "w") as fh:
        fh.write(text)


def get(kind, path, params=None, ttl=900, retries=5):
    """kind is 'cg' (CoinGecko, Pro when a key is set) or 'gt' (public GeckoTerminal)."""
    base = CG if kind == "cg" else GT
    query = urllib.parse.urlencode(params) if params else ""
    url = base + path + (("?" + query) if query else "")
    fn = _cache_name(kind, path, params)
    if os.path.exists(fn) and time.time() - os.path.getmtime(fn) < ttl:
        try:
            return json.load(open(fn))
        except Exception:
            pass
    headers = dict(UA)
    if kind == "cg":
        headers.update(_HDR)
    for a in range(retries):
        wait = MIN_GAP[kind] - (time.time() - _last[kind])
        if wait > 0:
            time.sleep(wait)
        _last[kind] = time.time()
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.load(r)
            _safe_write(fn, data)
            return data
        except urllib.error.HTTPError as e:
            msg = _redact(f"HTTP {e.code} {path}")
            if e.code in (429, 502, 503):
                back = 15 * (a + 1)
                print(f"  [{e.code}] backing off {back}s: {path}", file=sys.stderr)
                time.sleep(back)
            else:
                print(f"  [{msg}]", file=sys.stderr)
                break
        except Exception as e:
            print(f"  [err {_redact(e)}] {path}", file=sys.stderr)
            time.sleep(5)
    if os.path.exists(fn):
        print(f"  using stale cache for {path}", file=sys.stderr)
        try:
            return json.load(open(fn))
        except Exception:
            return None
    return None
