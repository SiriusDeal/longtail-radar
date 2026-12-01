# Superteam Earn — Analytics, Data & Media — form answers

Draft copy-paste answers for the Long Tail Analytics track submission on Superteam Earn. Nothing here has been submitted. Do not register or submit until Josue approves the final paste.

Track listing: https://superteam.fun/earn/listing/long-tail-analytics-data-and-media-with-coingecko-data

Deadline: 15 Dec 2026, 23:59 UTC (6:59 PM ET).

---

## Public GitHub repository

*(link)*

Paste the public repo URL once the private `SiriusDeal/longtail-radar` repo exists and Josue has approved making it public (or opening a public fork) for submission. Do not make the repo public without that approval.

---

## Demo video, up to 3 minutes (YouTube, Loom or X), viewable by anyone with the link

*(link)*

Record from `submission/demo-script.md`. Upload, then paste the public link here.

---

## Project name and one-line pitch

Solana Narrative Rotation Radar — a daily Solana radar that flags which narratives are heating up before they trend, and names the early-leader tokens driving them.

---

## What role does Coingecko API play in your project?

CoinGecko API is the data layer of the product, not an add-on. Every heat score, breakout alert, and early-leader list is computed from it.

- `/coins/list?include_platform=true` maps coins to Solana mint addresses so only Solana-native tokens are scored.
- `/coins/categories` and `/coins/markets?category=…` supply live category market cap, volume, and 1h/24h/7d/30d moves for narratives such as Solana memes, AI agents, RWA, tokenized stocks, DePIN, and launchpads.
- `/coins/{id}/market_chart?vs_currency=usd&days=14` builds a 14-day Solana basket (top 8 tokens) in each narrative. Momentum, acceleration, and volume surge are measured against that history, so a breakout is a move that is unusual for *that* narrative, not just a high number on the first run.
- `/onchain/pools/megafilter` (Analyst) lists Solana pools created in the last 24 hours, which we count per narrative. `/onchain/networks/solana/trending_pools` supplies trending Solana pools and the early-leader bonus. If those onchain endpoints are unavailable, the runner falls back to public GeckoTerminal.

The dashboard and daily snapshot are generated from these calls. Attribution on every view is “Data by CoinGecko API.”

---

## How does your project use Solana?

The radar is Solana-native end to end. A token is scored only if CoinGecko lists a mint on Solana. Onchain Solana activity is 25% of the heat score: new pools in the last 24 hours (Analyst megafilter, `networks=solana`) plus trending Solana pools. Early leaders get an extra boost when they already have a trending Solana pool. The result is a daily picture of which Solana narratives are heating up, not a global multi-chain category dump.

---

## Team members' X handles

@SiriusACrypto

---

## Any feedback on building with Coingecko API? (optional)

The Analyst megafilter and 14-day `market_chart` history are what made the product defensible: new Solana launches can be counted per narrative, and breakouts can be judged against each narrative’s own recent baseline. Public endpoints were enough to stand up a prototype on day one, and switching to `pro-api.coingecko.com` with the `x-cg-pro-api-key` header was straightforward. One gap: there is no first-class historical market-cap series for a category, so we had to assemble a Solana token basket and sum `market_chart` ourselves. A category `market_chart` (or historical market-share) endpoint would make narrative-rotation work much cleaner.
