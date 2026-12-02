#!/usr/bin/env python3
"""Solana Narrative Rotation Radar.
Usage: python3 radar/radar.py
Writes out/latest.json, out/snapshot.md, out/history/<date>.json, docs/index.html.
Data by CoinGecko API. The API key (if set) is never printed or written to disk.
"""
import json, os, re, statistics as st, sys, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cg
from narratives import NARRATIVES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out")
os.makedirs(os.path.join(OUT, "history"), exist_ok=True)
MIN_SOL_TOKENS = 4
BASKET_N = 8                 # Solana tokens per narrative used for market_chart baselines
MEGAFILTER_PAGES = 10        # 20 pools/page, last 24h
WEIGHTS = {"momentum": .25, "acceleration": .20, "volume": .20, "breadth": .10, "onchain": .25}
STABLES = {"usdc", "usdt", "usds", "usd1", "pyusd", "usde", "usdg", "fdusd", "dai", "eurc", "usdy", "buidl", "usdtb"}


def pct_rank(vals):
    n = len(vals)
    if n <= 1:
        return [0.5] * n
    return [(sum(1 for y in vals if y < x) + 0.5 * (sum(1 for y in vals if y == x) - 1)) / (n - 1) for x in vals]


def f(x, d=0.0):
    return d if x is None else float(x)


def _series_pairs(chart, key):
    out = []
    for row in (chart or {}).get(key) or []:
        if len(row) >= 2 and row[1] is not None:
            out.append((int(row[0]), float(row[1])))
    return out


def basket_baseline(charts):
    """Align daily market-cap and volume from a list of /coins/{id}/market_chart payloads
    and return 1d/7d mcap change, volume ratio vs the prior week, acceleration and z-score.
    Returns None if there isn't enough history."""
    daily = {}  # date -> {"mcap": s, "vol": s, "n": c}
    for ch in charts:
        seen = set()
        for ts, val in _series_pairs(ch, "market_caps"):
            day = dt.datetime.fromtimestamp(ts / 1000, dt.timezone.utc).date()
            if day in seen:
                continue
            seen.add(day)
            daily.setdefault(day, {"mcap": 0.0, "vol": 0.0, "n": 0})
            daily[day]["mcap"] += val
            daily[day]["n"] += 1
        seen = set()
        for ts, val in _series_pairs(ch, "total_volumes"):
            day = dt.datetime.fromtimestamp(ts / 1000, dt.timezone.utc).date()
            if day in seen:
                continue
            seen.add(day)
            daily.setdefault(day, {"mcap": 0.0, "vol": 0.0, "n": 0})
            daily[day]["vol"] += val
    days = sorted(d for d, v in daily.items() if v["mcap"] > 0)
    if len(days) < 5:
        return None
    mcaps = [daily[d]["mcap"] for d in days]
    vols = [daily[d]["vol"] for d in days]
    def chg(a, b):
        return (b - a) / a * 100 if a else 0.0
    d1 = chg(mcaps[-2], mcaps[-1])
    d7 = chg(mcaps[-8], mcaps[-1]) if len(mcaps) >= 8 else chg(mcaps[0], mcaps[-1])
    daily_chg = [chg(mcaps[i - 1], mcaps[i]) for i in range(1, len(mcaps))]
    prior = daily_chg[:-1]
    mean_prior = st.mean(prior) if prior else 0.0
    accel = daily_chg[-1] - mean_prior
    if len(prior) >= 3 and st.pstdev(prior) > 1e-9:
        z = (daily_chg[-1] - mean_prior) / st.pstdev(prior)
    else:
        z = 0.0
    prior_vol = vols[-8:-1] if len(vols) >= 8 else vols[:-1]
    med_vol = st.median(prior_vol) if prior_vol else 0.0
    vol_ratio = (vols[-1] / med_vol) if med_vol else 0.0
    spark = [{"date": d.isoformat(), "mcap": round(daily[d]["mcap"], 2), "vol": round(daily[d]["vol"], 2)} for d in days]
    return {
        "basket_coins": len(charts),
        "days": len(days),
        "mcap_chg_1d": d1,
        "mcap_chg_7d": d7,
        "accel": accel,
        "z": z,
        "vol_ratio": vol_ratio,
        "last_mcap": mcaps[-1],
        "spark": spark,
    }


def classify_pool(pool, included, tok2narr, id2narr, narr):
    rel = ((pool.get("relationships") or {}).get("base_token") or {}).get("data") or {}
    base_id = rel.get("id") or ""
    inc = included.get(base_id) or {}
    attrs = inc.get("attributes") or {}
    addr = attrs.get("address") or base_id.replace("solana_", "")
    cg_id = attrs.get("coingecko_coin_id")
    if addr in tok2narr:
        return tok2narr[addr], "category"
    if cg_id and cg_id in id2narr:
        return id2narr[cg_id], "category"
    nm = (pool.get("attributes") or {}).get("name") or ""
    extra = " ".join(filter(None, [attrs.get("name"), attrs.get("symbol")]))
    hay = (nm + " " + extra).lower()
    hits = [cid for cid, n in narr.items()
            if any(len(k) > 2 and k in hay for k in n["kws"])]
    return hits[:1], "keyword"


def fetch_onchain(tok2narr, id2narr, narr):
    """Prefer Analyst megafilter + Pro trending; fall back to public GeckoTerminal."""
    trending, newp, included, source = [], [], {}, "geckoterminal"
    if cg.has_pro():
        print("4/6 Pro API onchain megafilter (Solana new pools, last 24h) + trending…")
        new_ok = True
        for pg in range(1, MEGAFILTER_PAGES + 1):
            d = cg.get("cg", "/onchain/pools/megafilter", {
                "networks": "solana",
                "sort": "pool_created_at_desc",
                "pool_created_hour_max": 24,
                "include": "base_token",
                "page": pg,
            }, ttl=600)
            if not d or "data" not in d:
                if pg == 1:
                    new_ok = False
                break
            newp.extend(d.get("data") or [])
            for item in d.get("included") or []:
                included[item.get("id")] = item
            if len(d.get("data") or []) < 20:
                break
        for pg in (1, 2):
            d = cg.get("cg", "/onchain/networks/solana/trending_pools", {
                "page": pg, "duration": "24h", "include": "base_token",
            }, ttl=600)
            if not d or "data" not in d:
                break
            trending.extend(d.get("data") or [])
            for item in d.get("included") or []:
                included[item.get("id")] = item
        if new_ok and newp:
            source = "megafilter"
        else:
            print("   megafilter unavailable, falling back to public GeckoTerminal")
    if source == "geckoterminal":
        if not cg.has_pro():
            print("4/6 Public GeckoTerminal Solana trending + new pools…")
        trending, newp, included = [], [], {}
        for pg in (1, 2):
            d = cg.get("gt", "/networks/solana/trending_pools", {"page": pg, "duration": "24h"}, ttl=600)
            trending += (d or {}).get("data", [])
        for pg in range(1, 6):
            d = cg.get("gt", "/networks/solana/new_pools", {"page": pg}, ttl=600)
            newp += (d or {}).get("data", [])

    onchain = {cid: {"trend_pools": 0, "trend_vol": 0.0, "new_pools": 0,
                     "new_liq": 0.0, "new_vol": 0.0, "examples": []} for cid in narr}
    trending_addrs = set()
    for rank, p in enumerate(trending):
        a = p.get("attributes") or {}
        ids, how = classify_pool(p, included, tok2narr, id2narr, narr)
        rel = ((p.get("relationships") or {}).get("base_token") or {}).get("data") or {}
        trending_addrs.add((rel.get("id") or "").replace("solana_", ""))
        inc = included.get(rel.get("id") or "", {})
        addr = (inc.get("attributes") or {}).get("address")
        if addr:
            trending_addrs.add(addr)
        vol = f((a.get("volume_usd") or {}).get("h24"))
        chg = f((a.get("price_change_percentage") or {}).get("h24"))
        for cid in ids:
            o = onchain[cid]
            o["trend_pools"] += 1
            o["trend_vol"] += vol
            if len(o["examples"]) < 6:
                o["examples"].append({"pool": a.get("name"), "trend_rank": rank + 1,
                                      "h24_pct": chg, "via": how})
    for p in newp:
        a = p.get("attributes") or {}
        ids, how = classify_pool(p, included, tok2narr, id2narr, narr)
        vol = f((a.get("volume_usd") or {}).get("h24"))
        liq = f(a.get("reserve_in_usd"))
        for cid in ids:
            o = onchain[cid]
            o["new_pools"] += 1
            o["new_liq"] += liq
            o["new_vol"] += vol
    return onchain, trending, newp, trending_addrs, source


def fetch_baselines(narr):
    """Historical Solana-basket mcap/volume via /coins/{id}/market_chart (14d)."""
    print("5/6 Historical market_chart baselines (14d basket per narrative)…")
    baselines = {}
    used = failed = 0
    for cid, n in narr.items():
        top = sorted(n["sol"], key=lambda m: f(m.get("market_cap")), reverse=True)[:BASKET_N]
        charts = []
        for m in top:
            ch = cg.get("cg", f"/coins/{m['id']}/market_chart",
                        {"vs_currency": "usd", "days": "14"}, ttl=21600)
            if ch and ch.get("market_caps"):
                charts.append(ch)
                used += 1
            else:
                failed += 1
        baselines[cid] = basket_baseline(charts)
    print(f"   charts used={used} failed={failed}  narratives with baseline="
          f"{sum(1 for v in baselines.values() if v)}")
    return baselines


def main():
    now = dt.datetime.now(dt.timezone.utc)
    mode = "pro" if cg.has_pro() else "public"
    print(f"API mode: {mode} (key present: {cg.has_pro()})")

    print("1/6 CoinGecko coin list (Solana address map)…")
    coinlist = cg.get("cg", "/coins/list", {"include_platform": "true"}, ttl=86400) or []
    addr2id, id2addr = {}, {}
    for c in coinlist:
        a = (c.get("platforms") or {}).get("solana")
        if a:
            addr2id[a] = c["id"]
            id2addr[c["id"]] = a
    print(f"   {len(id2addr)} Solana-native coins mapped")

    print("2/6 CoinGecko categories…")
    cats = {c["id"]: c for c in (cg.get("cg", "/coins/categories", ttl=900) or [])}

    print("3/6 Category constituents (/coins/markets)…")
    narr, tok2narr, id2narr = {}, {}, {}
    for cid, name, kws in NARRATIVES:
        mk = cg.get("cg", "/coins/markets", {
            "vs_currency": "usd", "category": cid, "order": "market_cap_desc",
            "per_page": 250, "page": 1, "price_change_percentage": "1h,24h,7d,30d",
        }, ttl=900) or []
        if not isinstance(mk, list):
            mk = []
        sol = [m for m in mk if m.get("id") in id2addr and m.get("symbol", "").lower() not in STABLES
               and f(m.get("market_cap")) > 0]
        if len(sol) < MIN_SOL_TOKENS:
            print(f"   - {name}: only {len(sol)} Solana tokens → skipped")
            continue
        narr[cid] = {"id": cid, "name": name, "kws": kws, "all": mk, "sol": sol, "cat": cats.get(cid, {})}
        for m in sol:
            tok2narr.setdefault(id2addr[m["id"]], []).append(cid)
            id2narr.setdefault(m["id"], []).append(cid)
        print(f"   + {name}: {len(mk)} coins, {len(sol)} on Solana")

    onchain, trending, newp, trending_addrs, onchain_source = fetch_onchain(tok2narr, id2narr, narr)
    baselines = fetch_baselines(narr)

    print("6/6 Scoring…")
    rows = []
    for cid, n in narr.items():
        S = n["sol"]
        ch24 = [float(m["price_change_percentage_24h_in_currency"]) for m in S
                if m.get("price_change_percentage_24h_in_currency") is not None] or [0.0]
        ch7 = [float(m["price_change_percentage_7d_in_currency"]) for m in S
               if m.get("price_change_percentage_7d_in_currency") is not None] or [0.0]
        mcap = sum(f(m["market_cap"]) for m in S)
        vol = sum(f(m["total_volume"]) for m in S)
        med24, med7 = st.median(ch24), st.median(ch7)
        cat_mc_chg = f(n["cat"].get("market_cap_change_24h"))
        snap_accel = med24 - med7 / 7.0
        bl = baselines.get(cid)
        mom = (bl["mcap_chg_1d"] + med24 + cat_mc_chg) / 3 if bl else (med24 + cat_mc_chg) / 2
        accel = bl["accel"] if bl else snap_accel
        turnover = vol / mcap if mcap else 0
        vol_signal = bl["vol_ratio"] if bl else turnover
        rows.append({
            "id": cid, "name": n["name"], "sol_tokens": len(S), "all_tokens": len(n["all"]),
            "sol_mcap": mcap, "sol_volume": vol, "turnover": turnover,
            "med_24h": med24, "med_7d": med7, "accel": accel, "snap_accel": snap_accel,
            "breadth": sum(1 for x in ch24 if x > 0) / len(ch24),
            "cat_mcap_chg_24h": cat_mc_chg, "cat_mcap": f(n["cat"].get("market_cap")),
            "onchain_raw": (onchain[cid]["trend_pools"] * 3 + onchain[cid]["new_pools"] * 1.0
                            + (onchain[cid]["new_vol"] + onchain[cid]["trend_vol"]) / 5e6),
            "onchain": onchain[cid],
            "baseline": bl,
            "mom_in": mom,
            "vol_signal": vol_signal,
        })
    comps = {
        "momentum": pct_rank([r["mom_in"] for r in rows]),
        "acceleration": pct_rank([r["accel"] for r in rows]),
        "volume": pct_rank([r["vol_signal"] for r in rows]),
        "breadth": pct_rank([r["breadth"] for r in rows]),
        "onchain": pct_rank([r["onchain_raw"] for r in rows]),
    }
    for i, r in enumerate(rows):
        r["components"] = {k: round(100 * v[i]) for k, v in comps.items()}
        r["heat"] = round(100 * sum(WEIGHTS[k] * comps[k][i] for k in WEIGHTS), 1)
    rows.sort(key=lambda r: -r["heat"])

    for r in rows:
        S = narr[r["id"]]["sol"]
        cand = [m for m in S if 1e6 <= f(m["market_cap"]) <= 400e6 and f(m["total_volume"]) >= 1e5]
        if len(cand) < 3:
            cand = [m for m in S if f(m["market_cap"]) >= 5e5 and f(m["total_volume"]) >= 2e4]
        a24 = pct_rank([f(m.get("price_change_percentage_24h_in_currency")) for m in cand])
        tv = pct_rank([f(m["total_volume"]) / f(m["market_cap"]) for m in cand])
        ac = pct_rank([f(m.get("price_change_percentage_24h_in_currency"))
                       - f(m.get("price_change_percentage_7d_in_currency")) / 7 for m in cand])
        leaders = []
        for i, m in enumerate(cand):
            addr = id2addr[m["id"]]
            trend = addr in trending_addrs
            sc = 100 * (0.35 * a24[i] + 0.30 * tv[i] + 0.25 * ac[i] + (0.10 if trend else 0))
            leaders.append({
                "id": m["id"], "symbol": m["symbol"].upper(), "name": m["name"], "address": addr,
                "mcap": f(m["market_cap"]), "volume": f(m["total_volume"]),
                "turnover": round(f(m["total_volume"]) / f(m["market_cap"]), 3),
                "ch_1h": f(m.get("price_change_percentage_1h_in_currency")),
                "ch_24h": f(m.get("price_change_percentage_24h_in_currency")),
                "ch_7d": f(m.get("price_change_percentage_7d_in_currency")),
                "ch_30d": f(m.get("price_change_percentage_30d_in_currency")),
                "onchain_trending": trend, "leader_score": round(sc, 1),
            })
        leaders.sort(key=lambda x: -x["leader_score"])
        r["leaders"] = leaders[:5]

    prev = None
    hist = sorted(x for x in os.listdir(os.path.join(OUT, "history")) if x.endswith(".json"))
    hist = [h for h in hist if h[:-5] != now.strftime("%Y-%m-%d")]
    if hist:
        prev = json.load(open(os.path.join(OUT, "history", hist[-1])))
    prev_map = {x["id"]: x for x in prev["narratives"]} if prev else {}
    for i, r in enumerate(rows):
        r["rank"] = i + 1
        p = prev_map.get(r["id"])
        r["prev_heat"] = p["heat"] if p else None
        r["heat_delta"] = round(r["heat"] - p["heat"], 1) if p else None
        r["prev_rank"] = p["rank"] if p else None
        why = []
        if p:
            if r["heat_delta"] >= 15:
                why.append(f"heat +{r['heat_delta']} vs {prev['date']}")
            if p["rank"] - r["rank"] >= 3:
                why.append(f"jumped {p['rank'] - r['rank']} ranks")
        bl = r.get("baseline")
        if bl:
            if bl["z"] >= 1.0 and r["heat"] >= 55 and bl["accel"] > 0:
                why.append(f"basket 1d mcap move is {bl['z']:.1f}σ above its prior 7d days (accel {bl['accel']:+.1f} pp)")
            if bl["vol_ratio"] >= 1.8 and r["heat"] >= 55:
                why.append(f"basket volume {bl['vol_ratio']:.1f}× its prior 7d median")
        elif not p:
            c = r["components"]
            if r["heat"] >= 70 and r["accel"] > 0 and c["volume"] >= 60:
                why.append("no chart baseline: high heat + accelerating + volume surge")
        if r["onchain"]["new_pools"] >= 8 and r["components"]["onchain"] >= 80:
            why.append(f"{r['onchain']['new_pools']} new Solana pools in this narrative")
        # unique, stable order
        seen = set()
        uniq = []
        for w in why:
            if w not in seen:
                seen.add(w)
                uniq.append(w)
        r["breakout"] = bool(uniq)
        r["breakout_reasons"] = uniq
        # drop internal scoring inputs from the published snapshot
        r.pop("mom_in", None)
        r.pop("vol_signal", None)
        r.pop("onchain_raw", None)

    result = {
        "generated_at": now.isoformat(timespec="seconds"),
        "date": now.strftime("%Y-%m-%d"),
        "api_mode": mode,
        "onchain_source": onchain_source,
        "weights": WEIGHTS,
        "attribution": "Data by CoinGecko API",
        "solana_trending_pools_seen": len(trending),
        "solana_new_pools_seen": len(newp),
        "narratives": rows,
    }
    json.dump(result, open(os.path.join(OUT, "latest.json"), "w"), indent=1)
    json.dump(result, open(os.path.join(OUT, "history", result["date"] + ".json"), "w"))
    write_md(result)
    write_html(result)
    print("done →", os.path.join(OUT, "latest.json"))


def usd(x):
    for d, s in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(x) >= d:
            return f"${x / d:.1f}{s}"
    return f"${x:.0f}"


def write_md(res):
    L = [f"# Solana Narrative Rotation Radar — {res['date']}",
         f"_Generated {res['generated_at']} · {res['attribution']} · API mode {res.get('api_mode')} · onchain {res.get('onchain_source')}_",
         "",
         "| # | Narrative | Heat | Δ | Median 24h | 7d | Turnover | New pools | Breakout |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in res["narratives"]:
        dl = "" if r["heat_delta"] is None else "%+.1f" % r["heat_delta"]
        flag = "🚨" if r["breakout"] else ""
        L.append(f"| {r['rank']} | {r['name']} | **{r['heat']}** | {dl} | {r['med_24h']:+.1f}% | {r['med_7d']:+.1f}% | {r['turnover']*100:.0f}% | {r['onchain']['new_pools']} | {flag} |")
    L += ["", "## Top narratives and early leaders"]
    for r in res["narratives"][:5]:
        L += ["", f"### {r['rank']}. {r['name']} — heat {r['heat']}" + ("  🚨 BREAKOUT" if r["breakout"] else ""),
              f"Solana tokens tracked: {r['sol_tokens']} · Solana mcap {usd(r['sol_mcap'])} · 24h vol {usd(r['sol_volume'])} · category mcap Δ24h {r['cat_mcap_chg_24h']:+.1f}%"]
        bl = r.get("baseline")
        if bl:
            L.append(f"Basket ({bl['basket_coins']} coins, {bl['days']}d history): mcap 1d {bl['mcap_chg_1d']:+.1f}% · 7d {bl['mcap_chg_7d']:+.1f}% · vol {bl['vol_ratio']:.2f}× 7d median · z {bl['z']:+.2f}")
        L.append("Components (0-100): " + ", ".join(f"{k} {v}" for k, v in r["components"].items()))
        if r["breakout"]:
            L.append("Why: " + "; ".join(r["breakout_reasons"]))
        for x in r["leaders"]:
            tr = " · 🔥 trending pool" if x["onchain_trending"] else ""
            L.append(f"- **{x['symbol']}** ({x['name']}) mcap {usd(x['mcap'])} · vol {usd(x['volume'])} · 24h {x['ch_24h']:+.1f}% · 7d {x['ch_7d']:+.1f}%{tr}")
    L += ["", "> Not financial advice. Heuristic ranking from CoinGecko market and onchain data."]
    open(os.path.join(OUT, "snapshot.md"), "w").write("\n".join(L))


EARLY_HEAT_MIN = 55.0   # not a breakout, but already running hot


def _load_history(current=None):
    """All daily snapshots in out/history (oldest first); `current` fills in today if missing."""
    hdir = os.path.join(OUT, "history")
    snaps = {}
    for name in sorted(os.listdir(hdir)) if os.path.isdir(hdir) else []:
        if name.endswith(".json"):
            try:
                d = json.load(open(os.path.join(hdir, name)))
                snaps[d.get("date") or name[:-5]] = d
            except Exception:
                continue
    if current and current.get("date") and current["date"] not in snaps:
        snaps[current["date"]] = current
    return [snaps[k] for k in sorted(snaps)]


def build_calledit(current=None):
    """'Called it' tracker: for each narrative, the first day it was flagged (breakout or
    early heat), its heat then vs now, and the Solana market-cap change since. Built only from
    real snapshots; with <2 daily snapshots no outcome is shown (state = 'tracking')."""
    snaps = _load_history(current)
    if not snaps:
        return None
    latest = snaps[-1]
    today = {n["id"]: n for n in latest["narratives"]}
    first = {}
    for sn in snaps:
        for n in sn["narratives"]:
            kind = "breakout" if n.get("breakout") else ("early heat" if n.get("heat", 0) >= EARLY_HEAT_MIN else None)
            if kind and n["id"] not in first:
                first[n["id"]] = (sn, n, kind)
    d0 = dt.date.fromisoformat(snaps[0]["date"])
    d1 = dt.date.fromisoformat(latest["date"])
    entries = []
    for nid, (sn, n, kind) in first.items():
        now = today.get(nid)
        days = (d1 - dt.date.fromisoformat(sn["date"])).days
        e = {"id": nid, "name": n["name"], "kind": kind, "flagged": sn["date"],
             "flagged_at": sn.get("generated_at"), "days": days,
             "heat_then": n["heat"], "rank_then": n.get("rank"),
             "mcap_then": n.get("sol_mcap"),
             "leaders_then": [l["symbol"] for l in (n.get("leaders") or [])[:3]],
             "heat_now": None, "rank_now": None, "mcap_now": None, "mcap_chg": None}
        if now:
            e["heat_now"], e["rank_now"], e["mcap_now"] = now["heat"], now.get("rank"), now.get("sol_mcap")
            if days > 0 and n.get("sol_mcap") and now.get("sol_mcap"):
                e["mcap_chg"] = round((now["sol_mcap"] / n["sol_mcap"] - 1) * 100, 1)
            # early leaders: price/mcap move for tokens named at flag time that are still listed
            then_l = {l["id"]: l for l in (n.get("leaders") or [])}
            mv = []
            if days > 0:
                for l in (now.get("leaders") or []):
                    t = then_l.get(l["id"])
                    if t and t.get("mcap") and l.get("mcap"):
                        mv.append({"symbol": l["symbol"], "chg": round((l["mcap"] / t["mcap"] - 1) * 100, 1)})
            e["leader_moves"] = mv[:3]
        entries.append(e)
    entries.sort(key=lambda e: (-e["days"], -(e["heat_then"] or 0)))
    measured = [e for e in entries if e["mcap_chg"] is not None]
    return {
        "since": snaps[0]["date"], "latest": latest["date"], "snapshots": len(snaps),
        "span_days": (d1 - d0).days,
        "state": "results" if len(snaps) >= 2 and measured else "tracking",
        "flagged": len(entries), "measured": len(measured),
        "up": sum(1 for e in measured if e["mcap_chg"] > 0),
        "rules": {"breakout": "see how the heat score works", "early_heat_min": EARLY_HEAT_MIN},
        "entries": entries,
    }


def write_html(res):
    tpl = open(os.path.join(ROOT, "docs", "template.html")).read()
    data = dict(res)
    try:
        data["calledit"] = build_calledit(res)
    except Exception as e:  # never break the dashboard over the tracker
        print("calledit skipped:", type(e).__name__, e)
    open(os.path.join(ROOT, "docs", "index.html"), "w").write(tpl.replace("/*__DATA__*/null", json.dumps(data)))


if __name__ == "__main__":
    main()
