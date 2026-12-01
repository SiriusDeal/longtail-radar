#!/usr/bin/env python3
"""Solana Narrative Rotation Radar.
Usage: python3 radar/radar.py   -> writes out/latest.json, out/snapshot.md, out/history/<date>.json, docs/index.html
Data by CoinGecko API (categories, markets, coin list) and GeckoTerminal onchain pools (Solana)."""
import json, os, re, statistics as st, sys, time, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cg
from narratives import NARRATIVES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out"); os.makedirs(os.path.join(OUT, "history"), exist_ok=True)
MIN_SOL_TOKENS = 4          # a narrative needs >=4 Solana-native tokens to be ranked
WEIGHTS = {"momentum": .25, "acceleration": .20, "volume": .20, "breadth": .10, "onchain": .25}
STABLES = {"usdc","usdt","usds","usd1","pyusd","usde","usdg","fdusd","dai","eurc","usdy","buidl","usdtb"}

def pct_rank(vals):
    """Percentile rank 0..1 of each value among vals (ties averaged)."""
    n = len(vals)
    if n <= 1: return [0.5] * n
    return [(sum(1 for y in vals if y < x) + 0.5 * (sum(1 for y in vals if y == x) - 1)) / (n - 1) for x in vals]

def f(x, d=0.0): return d if x is None else float(x)

def main():
    now = dt.datetime.now(dt.timezone.utc)
    print("1/5 CoinGecko coin list (Solana address map)…")
    coinlist = cg.get("cg", "/coins/list", {"include_platform": "true"}, ttl=86400) or []
    addr2id, id2addr = {}, {}
    for c in coinlist:
        a = (c.get("platforms") or {}).get("solana")
        if a: addr2id[a] = c["id"]; id2addr[c["id"]] = a
    print(f"   {len(id2addr)} Solana-native coins mapped")

    print("2/5 CoinGecko categories…")
    cats = {c["id"]: c for c in (cg.get("cg", "/coins/categories", ttl=900) or [])}

    print("3/5 Category constituents (/coins/markets)…")
    narr, tok2narr = {}, {}
    for cid, name, kws in NARRATIVES:
        mk = cg.get("cg", "/coins/markets", {"vs_currency": "usd", "category": cid, "order": "market_cap_desc",
                    "per_page": 250, "page": 1, "price_change_percentage": "1h,24h,7d,30d"}, ttl=900) or []
        sol = [m for m in mk if m["id"] in id2addr and m["symbol"].lower() not in STABLES and f(m.get("market_cap")) > 0]
        if len(sol) < MIN_SOL_TOKENS:
            print(f"   - {name}: only {len(sol)} Solana tokens → skipped"); continue
        narr[cid] = {"id": cid, "name": name, "kws": kws, "all": mk, "sol": sol, "cat": cats.get(cid, {})}
        for m in sol: tok2narr.setdefault(id2addr[m["id"]], []).append(cid)
        print(f"   + {name}: {len(mk)} coins, {len(sol)} on Solana")

    print("4/5 GeckoTerminal Solana trending + new pools…")
    trending, newp = [], []
    for pg in (1, 2):
        d = cg.get("gt", "/networks/solana/trending_pools", {"page": pg, "duration": "24h"}, ttl=600)
        trending += (d or {}).get("data", [])
    for pg in range(1, 6):
        d = cg.get("gt", "/networks/solana/new_pools", {"page": pg}, ttl=600)
        newp += (d or {}).get("data", [])

    def classify(pool):
        """Narrative ids a pool belongs to: CoinGecko category membership of the base token,
        else keyword match on the pool name (flagged as heuristic)."""
        base = pool["relationships"]["base_token"]["data"]["id"].replace("solana_", "")
        if base in tok2narr: return tok2narr[base], "category"
        nm = pool["attributes"]["name"].lower()
        hits = [cid for cid, n in narr.items() if any(re.search(r"\b" + re.escape(k) + r"|" + re.escape(k) + r"\b", nm) for k in n["kws"] if len(k) > 2)]
        return hits[:1], "keyword"

    onchain = {cid: {"trend_pools": 0, "trend_vol": 0.0, "new_pools": 0, "new_liq": 0.0, "new_vol": 0.0, "examples": []} for cid in narr}
    for rank, p in enumerate(trending):
        a = p["attributes"]; ids, how = classify(p)
        for cid in ids:
            o = onchain[cid]; o["trend_pools"] += 1; o["trend_vol"] += f(a["volume_usd"]["h24"])
            o["examples"].append({"pool": a["name"], "trend_rank": rank + 1, "h24_pct": f(a["price_change_percentage"]["h24"]), "via": how})
    for p in newp:
        a = p["attributes"]; ids, how = classify(p)
        for cid in ids:
            o = onchain[cid]; o["new_pools"] += 1; o["new_liq"] += f(a["reserve_in_usd"]); o["new_vol"] += f(a["volume_usd"]["h24"])
    trending_addrs = {p["relationships"]["base_token"]["data"]["id"].replace("solana_", "") for p in trending}

    print("5/5 Scoring…")
    rows = []
    for cid, n in narr.items():
        S = n["sol"]
        ch24 = [float(m["price_change_percentage_24h_in_currency"]) for m in S if m.get("price_change_percentage_24h_in_currency") is not None] or [0.0]
        ch7 = [float(m["price_change_percentage_7d_in_currency"]) for m in S if m.get("price_change_percentage_7d_in_currency") is not None] or [0.0]
        mcap = sum(f(m["market_cap"]) for m in S); vol = sum(f(m["total_volume"]) for m in S)
        med24, med7 = st.median(ch24), st.median(ch7)
        cat_mc_chg = f(n["cat"].get("market_cap_change_24h"))
        rows.append({
            "id": cid, "name": n["name"], "sol_tokens": len(S), "all_tokens": len(n["all"]),
            "sol_mcap": mcap, "sol_volume": vol, "turnover": vol / mcap if mcap else 0,
            "med_24h": med24, "med_7d": med7, "accel": med24 - med7 / 7.0,       # today's move vs average daily move over the last week
            "breadth": sum(1 for x in ch24 if x > 0) / len(ch24),
            "cat_mcap_chg_24h": cat_mc_chg, "cat_mcap": f(n["cat"].get("market_cap")),
            "onchain_raw": onchain[cid]["trend_pools"] * 3 + onchain[cid]["new_pools"] * 1.0 + (onchain[cid]["new_vol"] + onchain[cid]["trend_vol"]) / 5e6,
            "onchain": onchain[cid],
        })
    mom_in = [(r["med_24h"] + r["cat_mcap_chg_24h"]) / 2 for r in rows]
    comps = {"momentum": pct_rank(mom_in), "acceleration": pct_rank([r["accel"] for r in rows]),
             "volume": pct_rank([r["turnover"] for r in rows]), "breadth": pct_rank([r["breadth"] for r in rows]),
             "onchain": pct_rank([r["onchain_raw"] for r in rows])}
    for i, r in enumerate(rows):
        r["components"] = {k: round(100 * v[i]) for k, v in comps.items()}
        r["heat"] = round(100 * sum(WEIGHTS[k] * comps[k][i] for k in WEIGHTS), 1)
    rows.sort(key=lambda r: -r["heat"])

    # --- early leaders per narrative ---
    for r in rows:
        S = narr[r["id"]]["sol"]
        cand = [m for m in S if 1e6 <= f(m["market_cap"]) <= 400e6 and f(m["total_volume"]) >= 1e5]
        if len(cand) < 3: cand = [m for m in S if f(m["market_cap"]) >= 5e5 and f(m["total_volume"]) >= 2e4]
        a24 = pct_rank([f(m.get("price_change_percentage_24h_in_currency")) for m in cand])
        tv = pct_rank([f(m["total_volume"]) / f(m["market_cap"]) for m in cand])
        ac = pct_rank([f(m.get("price_change_percentage_24h_in_currency")) - f(m.get("price_change_percentage_7d_in_currency")) / 7 for m in cand])
        leaders = []
        for i, m in enumerate(cand):
            addr = id2addr[m["id"]]; trend = addr in trending_addrs
            sc = 100 * (0.35 * a24[i] + 0.30 * tv[i] + 0.25 * ac[i] + (0.10 if trend else 0))
            leaders.append({"id": m["id"], "symbol": m["symbol"].upper(), "name": m["name"], "address": addr, "mcap": f(m["market_cap"]),
                            "volume": f(m["total_volume"]), "turnover": round(f(m["total_volume"]) / f(m["market_cap"]), 3),
                            "ch_1h": f(m.get("price_change_percentage_1h_in_currency")), "ch_24h": f(m.get("price_change_percentage_24h_in_currency")),
                            "ch_7d": f(m.get("price_change_percentage_7d_in_currency")), "ch_30d": f(m.get("price_change_percentage_30d_in_currency")),
                            "onchain_trending": trend, "leader_score": round(sc, 1)})
        leaders.sort(key=lambda x: -x["leader_score"]); r["leaders"] = leaders[:5]

    # --- history + breakout alerts ---
    prev = None
    hist = sorted(x for x in os.listdir(os.path.join(OUT, "history")) if x.endswith(".json"))
    hist = [h for h in hist if h[:-5] != now.strftime("%Y-%m-%d")]
    if hist: prev = json.load(open(os.path.join(OUT, "history", hist[-1])))
    prev_map = {x["id"]: x for x in prev["narratives"]} if prev else {}
    for i, r in enumerate(rows):
        r["rank"] = i + 1; p = prev_map.get(r["id"])
        r["prev_heat"] = p["heat"] if p else None; r["heat_delta"] = round(r["heat"] - p["heat"], 1) if p else None
        r["prev_rank"] = p["rank"] if p else None
        why = []
        if p:
            if r["heat_delta"] >= 15: why.append(f"heat +{r['heat_delta']} vs {prev['date']}")
            if p["rank"] - r["rank"] >= 3: why.append(f"jumped {p['rank']-r['rank']} ranks")
        else:
            c = r["components"]
            if r["heat"] >= 70 and r["accel"] > 0 and c["volume"] >= 60: why.append("first run: high heat + accelerating + volume surge")
        if r["onchain"]["new_pools"] >= 8 and r["components"]["onchain"] >= 80: why.append(f"{r['onchain']['new_pools']} new Solana pools in this narrative")
        r["breakout"] = bool(why); r["breakout_reasons"] = why

    result = {"generated_at": now.isoformat(timespec="seconds"), "date": now.strftime("%Y-%m-%d"),
              "weights": WEIGHTS, "attribution": "Data by CoinGecko API (CoinGecko + GeckoTerminal onchain)",
              "solana_trending_pools_seen": len(trending), "solana_new_pools_seen": len(newp), "narratives": rows}
    json.dump(result, open(os.path.join(OUT, "latest.json"), "w"), indent=1)
    json.dump(result, open(os.path.join(OUT, "history", result["date"] + ".json"), "w"))
    write_md(result); write_html(result)
    print("done →", os.path.join(OUT, "latest.json"))

def usd(x):
    for d, s in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(x) >= d: return f"${x/d:.1f}{s}"
    return f"${x:.0f}"

def write_md(res):
    L = [f"# Solana Narrative Rotation Radar — {res['date']}", f"_Generated {res['generated_at']} · {res['attribution']}_", "",
         "| # | Narrative | Heat | Δ | Median 24h | 7d | Turnover | New pools | Breakout |", "|---|---|---|---|---|---|---|---|---|"]
    for r in res["narratives"]:
        dl = "" if r["heat_delta"] is None else "%+.1f" % r["heat_delta"]
        L.append(f"| {r['rank']} | {r['name']} | **{r['heat']}** | {dl} | {r['med_24h']:+.1f}% | {r['med_7d']:+.1f}% | {r['turnover']*100:.0f}% | {r['onchain']['new_pools']} | {'🚨' if r['breakout'] else ''} |")
    L += ["", "## Top narratives and early leaders"]
    for r in res["narratives"][:5]:
        L += ["", f"### {r['rank']}. {r['name']} — heat {r['heat']}" + ("  🚨 BREAKOUT" if r["breakout"] else ""),
              f"Solana tokens tracked: {r['sol_tokens']} · Solana mcap {usd(r['sol_mcap'])} · 24h vol {usd(r['sol_volume'])} · category mcap Δ24h {r['cat_mcap_chg_24h']:+.1f}%",
              f"Components (0-100): " + ", ".join(f"{k} {v}" for k, v in r["components"].items())]
        if r["breakout"]: L.append("Why: " + "; ".join(r["breakout_reasons"]))
        for x in r["leaders"]:
            L.append(f"- **{x['symbol']}** ({x['name']}) mcap {usd(x['mcap'])} · vol {usd(x['volume'])} · 24h {x['ch_24h']:+.1f}% · 7d {x['ch_7d']:+.1f}%" + (" · 🔥 trending pool" if x["onchain_trending"] else ""))
    L += ["", "> Not financial advice. Heuristic ranking from public market data."]
    open(os.path.join(OUT, "snapshot.md"), "w").write("\n".join(L))

def write_html(res):
    tpl = open(os.path.join(ROOT, "docs", "template.html")).read()
    open(os.path.join(ROOT, "docs", "index.html"), "w").write(tpl.replace("/*__DATA__*/null", json.dumps(res)))

if __name__ == "__main__": main()
