# Solana Narrative Rotation Radar (prototype)

Which Solana narrative (memes, AI agents, RWA, tokenized stocks, DePIN, launchpads…) is heating up *before* it trends, and which early leader tokens are driving it. Daily snapshot + breakout alerts + static dashboard.

**Data by CoinGecko API.** Not financial advice.

## Run

```bash
# optional: Analyst/Pro key (never commit the real value)
export COINGECKO_API_KEY=   # see .env.example
python3 radar/radar.py
```

Stdlib only, Python 3.9+. Writes `out/latest.json`, `out/snapshot.md`, `out/history/<date>.json`, and `docs/index.html` (open in a browser; no backend needed).

When `COINGECKO_API_KEY` is set, requests go to `https://pro-api.coingecko.com/api/v3` with the `x-cg-pro-api-key` header. Otherwise the runner falls back to public `api.coingecko.com` and `api.geckoterminal.com`. The key is never printed, logged, cached, or written into output files. Cache keys are a hash of path + query only.

## How CoinGecko API is used

- `/coins/list?include_platform=true` — map CoinGecko coins to Solana mint addresses (Solana-native filter).
- `/coins/categories` — live category market cap, 24h change, and volume.
- `/coins/markets?category=…` — category constituents with 1h/24h/7d/30d change, volume, and market cap.
- `/coins/{id}/market_chart?vs_currency=usd&days=14` — 14-day market-cap and volume history for a Solana basket (top 8 tokens) in each narrative. This is the momentum, acceleration, and volume-surge baseline, so breakout alerts are measured against each narrative's own recent history rather than a first-run threshold.
- `/onchain/pools/megafilter` (Analyst and above) — Solana pools created in the last 24 hours (`networks=solana`, `sort=pool_created_at_desc`, `pool_created_hour_max=24`), used for new-launch counts per narrative.
- `/onchain/networks/solana/trending_pools` — trending Solana pools (Pro). If megafilter is unavailable, or no key is set, the runner falls back to public GeckoTerminal `/networks/solana/trending_pools` and `/new_pools`.

## How Solana is used

Only Solana-native tokens (by mint address on Solana) are scored. Onchain Solana pool activity (new launches in the last 24h plus trending pools) is 25% of the heat score and is used to flag early leaders that already have a trending Solana pool.

## Heat score (0–100)

Percentile-rank blend across narratives:

- Momentum 25% — Solana-basket 1-day market-cap change from `market_chart`, plus the live median 24h move and the category market-cap change.
- Acceleration 20% — today's basket move minus the mean of the prior week's daily moves.
- Volume surge 20% — today's basket volume ÷ the prior 7-day median (falls back to 24h volume ÷ market cap without history).
- Breadth 10% — share of Solana tokens up on the day.
- Onchain 25% — trending pools × 3 + new pools + their volume/liquidity.

Early leaders: Solana tokens with $1M–$400M market cap, ranked 0.35 × 24h + 0.30 × turnover + 0.25 × acceleration, plus 0.10 if they have a trending Solana pool.

Breakout: heat Δ ≥ 15 or a rank jump ≥ 3 versus the previous snapshot in `out/history/`; or, against the 14-day basket baseline, a 1-day market-cap move ≥ 1σ above the prior week with positive acceleration, or volume ≥ 1.8× its 7-day median, while heat is at least 55. A large cluster of new Solana pools can also flag a breakout. The old first-run heat ≥ 70 rule is used only when chart history could not be fetched.

## Known limitations

Categories overlap (one token can sit in several narratives). Keyword bucketing of brand-new pools that CoinGecko has not categorised yet is a heuristic. The historical basket uses the top Solana tokens in the category, not the global (multi-chain) category market cap.

Data by CoinGecko API. Not financial advice.
