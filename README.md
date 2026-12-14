# Turnvane

A Solana narrative rotation radar that flags which narratives are heating up before they trend, and names the early-leader tokens driving them.

**Live app:** https://turnvane.pages.dev/

Built 1–15 Dec 2026 for the [CoinGecko API × Superteam Long Tail](https://superteam.fun/earn/hackathon/long-tail) hackathon (Analytics, Data & Media track). The repo folder is still `longtail-radar`.

**Data by [CoinGecko API](https://www.coingecko.com/en/api).** Not financial advice.

## Setup

Stdlib only, Python 3.9+. No backend.

```bash
git clone https://github.com/SiriusDeal/longtail-radar.git
cd longtail-radar
cp .env.example .env
# optional but recommended: paste an Analyst/Pro key into .env
#   COINGECKO_API_KEY=...
set -a && [ -f .env ] && . ./.env && set +a
python3 radar/radar.py
```

Then open `docs/index.html` in a browser. The runner also writes `out/latest.json`, `out/snapshot.md`, and `out/history/<date>.json`.

When `COINGECKO_API_KEY` is set, requests go to `https://pro-api.coingecko.com/api/v3` with the `x-cg-pro-api-key` header. Otherwise it falls back to public `api.coingecko.com` and `api.geckoterminal.com`. **Never commit the real key.** It is never printed, logged, cached, or written into output. Cache filenames are a hash of path + query only. See `.env.example`.

### Daily history and the “Called it” tracker

A local daily job takes one snapshot per day at 9:00 AM America/New_York and keeps it in `out/history/<date>.json`. The dashboard’s **Called it** section reads those files: for each narrative it shows the first day it was flagged (breakout, or early heat ≥ 55), its heat then vs now, and the Solana-token market-cap change since. It is honest by construction: nothing is back-filled, and with fewer than two daily snapshots it shows a plain “Tracking since …” state instead of results.

```bash
python3 scripts/check-daily.py          # scheduler alive? snapshots present? any missing days? (never prints the key)
python3 scripts/check-daily.py --fix    # ...and restart the scheduler if it is down
bash scripts/ensure-daily.sh            # idempotent restart guard
```

The scheduler (`scripts/schedule-daily.py`) retries a failed run, catches up if it was restarted after 9 AM without a snapshot, writes a heartbeat, and logs every run to `out/daily-run.log` (key redacted).

## Screenshots

All four screenshots are from the live app, snapshot 2026-12-14.

![Today’s front — top narrative, heat gauge, sparkline, early-leader chips, and the breakout ticker](docs/screenshots/02-top-narratives.png)

*Today’s front, circular heat gauges, 14-day basket sparklines, early-leader tokens, and the rotating breakout ticker.*

![The rotation table](docs/screenshots/03-rank-table.png)

*Every tracked narrative in one table: 14-day trend, heat bar, median moves, new and trending Solana pools, and the top early leader.*

![Called it — accountability tracker](docs/screenshots/05-called-it-desktop.png)

*“Called it”: every flagged narrative with its flag date and heat then vs now, plus the Solana-token market-cap change since it was flagged. Nothing is back-filled.*

![Mobile dashboard](docs/screenshots/04-mobile.png)

*The same snapshot on a narrow screen — hero, runners-up, and the breakout ticker.*

## How CoinGecko API is used

- `/coins/list?include_platform=true` — map CoinGecko coins to Solana mint addresses (Solana-native filter).
- `/coins/categories` — live category market cap, 24h change, and volume.
- `/coins/markets?category=…` — category constituents with 1h/24h/7d/30d change, volume, and market cap.
- `/coins/{id}/market_chart?vs_currency=usd&days=14` — 14-day market-cap and volume history for a Solana basket (top 8 tokens) in each narrative. Momentum, acceleration, and volume surge are measured against that history, so a breakout is unusual for *that* narrative, not just a high first-run score.
- `/onchain/pools/megafilter` (Analyst and above) — Solana pools created in the last 24 hours (`networks=solana`, `sort=pool_created_at_desc`, `pool_created_hour_max=24`), counted per narrative.
- `/onchain/networks/solana/trending_pools` — trending Solana pools (Pro). If megafilter is unavailable, or no key is set, the runner falls back to public GeckoTerminal `/networks/solana/trending_pools` and `/new_pools`.

## How Solana is used

Only Solana-native tokens (by mint address on Solana) are scored. Onchain Solana pool activity — new launches in the last 24 hours plus trending pools — is 25% of the heat score, and it flags early leaders that already have a trending Solana pool.

## Heat score (0–100)

Percentile-rank blend across narratives:

- **Momentum 25%** — Solana-basket 1-day market-cap change from `market_chart`, plus the live median 24h move and the category market-cap change.
- **Acceleration 20%** — today’s basket move minus the mean of the prior week’s daily moves.
- **Volume surge 20%** — today’s basket volume ÷ the prior 7-day median (falls back to 24h volume ÷ market cap without history).
- **Breadth 10%** — share of Solana tokens up on the day.
- **Onchain 25%** — trending pools × 3 + new pools + their volume/liquidity.

Early leaders: Solana tokens with $1M–$400M market cap, ranked 0.35 × 24h + 0.30 × turnover + 0.25 × acceleration, plus 0.10 if they have a trending Solana pool.

Breakout: heat Δ ≥ 15 or a rank jump ≥ 3 versus the previous snapshot in `out/history/`; or, against the 14-day basket baseline, a 1-day market-cap move ≥ 1σ above the prior week with positive acceleration, or volume ≥ 1.8× its 7-day median, while heat is at least 55. A large cluster of new Solana pools can also flag a breakout. The old first-run heat ≥ 70 rule is used only when chart history could not be fetched.

## Known limitations

Categories overlap (one token can sit in several narratives). Keyword bucketing of brand-new pools that CoinGecko has not categorised yet is a heuristic. The historical basket uses the top Solana tokens in the category, not the global (multi-chain) category market cap.

Data by CoinGecko API. Not financial advice.
