# Solana Narrative Rotation Radar (prototype)
Which Solana narrative (memes, AI agents, RWA, tokenized stocks, DePIN, launchpads…) is heating up *before* it trends, and which early leader tokens are driving it. Daily snapshot + breakout alerts + static dashboard.

Run: `python3 radar/radar.py` (stdlib only, Python 3.9+) → `out/latest.json`, `out/snapshot.md`, `docs/index.html` (open in a browser; no backend needed).
Optional: `export COINGECKO_API_KEY=...` (see `.env.example`; never commit keys).

## How Coingecko API is used
- `/coins/list?include_platform=true` → maps CoinGecko coins to Solana mint addresses (Solana-native filter)
- `/coins/categories` → category market cap change & volume
- `/coins/markets?category=…` → constituents with 1h/24h/7d/30d change, volume, mcap
- GeckoTerminal onchain `/networks/solana/trending_pools` and `/new_pools` → onchain heat and new-launch counts per narrative
## How Solana is used
Only Solana-native tokens (by mint) are scored; onchain Solana pool activity is 25% of the heat score.
## Heat score (0-100): percentile-rank blend across narratives
Momentum 25% (median 24h + category mcap Δ), Acceleration 20% (24h move − 7d avg daily move), Volume surge 20% (24h vol/mcap), Breadth 10% (% tokens up), Onchain 25% (trending pools×3 + new pools + volume/liquidity).
Early leaders: Solana tokens $1M–$400M mcap by 0.35·24h rank + 0.30·turnover rank + 0.25·acceleration rank + 0.10 if in a trending Solana pool.
Breakout: heat Δ≥15 or rank jump ≥3 vs previous snapshot in `out/history/`; first run: heat≥70, accelerating, volume rank≥60.
## Known limitations
Categories overlap (a token can sit in several narratives); first run has no history baseline; keyword bucketing of unlisted new pools is heuristic.
Data by CoinGecko API. Not financial advice.
