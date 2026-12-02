# Demo video script (≤ 3 minutes)

Record a screen capture of `docs/index.html` (open it locally in a browser after `python3 radar/radar.py`). Aim for about 2 minutes 45 seconds; do not go past 3:00. Speak to the figures on screen that day — the numbers below are from the 1 Dec 2026 snapshot and are only a guide.

Suggested setup: 1280×720 or 1920×1080, dashboard scrolled to the top, voice-over on, “Data by CoinGecko API” visible in the footer when you show the full page.

---

### 0:00–0:20 — The question

On screen: the dashboard header and breakout alerts.

Say: “Crypto Twitter is always asking where money is rotating next. This is Turnvane, a Solana narrative rotation radar. Each day it answers two questions: which Solana narrative is heating up before it trends, and which early tokens are leading it. Data by CoinGecko API.”

### 0:20–0:55 — Today’s top three

On screen: the three leader cards. Hover or point at heat scores and the BREAKOUT tags.

Say: “Here is today’s snapshot. LetsBonk is first, heat 88.6 — its Solana basket market cap jumped 14% in a day, about two standard deviations above its own prior week. Solana memecoins are second, and the Analyst megafilter counted 39 new Solana pools in that narrative in the last 24 hours. AI memes are third. These are not just tokens that went up — the move is unusual versus each narrative’s own recent history.”

If the ranking has changed when you record, name whatever is actually in slots one to three, and use that snapshot’s breakout reasons.

### 0:55–1:25 — Early leaders

On screen: stay on the top cards; point at USELESS, JOB, FARTCOIN, or whoever leads that day. Mention a “trending pool” tag if one is visible.

Say: “Under each narrative are the early leaders: Solana-native tokens, mid-cap, ranked by 24-hour move, turnover, and acceleration, with a bonus if they already have a trending Solana pool. The point is to show who is driving the heat, not just the sector headline.”

### 1:25–1:55 — The full table

On screen: scroll to “All narratives.” Point at New pools, Med 24h, and Heat.

Say: “The full table ranks every Solana narrative we track — memes, AI agents, RWA, tokenized stocks, DePIN, launchpads, and more. You can see median moves, turnover, new pools, and the top early leader in one view. A sector can be loud on the day and still not break out if the move is normal for its own 14-day history.”

Optional beat, if TikTok memes are mid-table: “That’s why TikTok memes are not at the top today, even though they looked hot on a first pass.”

### 1:55–2:25 — How the score works

On screen: expand “How the heat score works,” or cut to a terminal running `python3 radar/radar.py` for a few seconds, then back.

Say: “Heat is a 0 to 100 blend: momentum, acceleration, volume surge, breadth, and onchain activity. CoinGecko categories and markets give the live picture. Fourteen-day market-chart baskets give the baseline. The Analyst megafilter gives new Solana launches. We only score tokens with a Solana mint, so this is a Solana product, not a global category dump.”

### 2:25–2:45 — Close

On screen: scroll to the footer attribution, or show the README’s “How CoinGecko API is used” section.

Say: “It’s a static page — no backend. A judge can run it from the README with a CoinGecko API key, or on the public endpoints. This was built for the CoinGecko API and Superteam Long Tail hackathon, 1 to 15 December. Data by CoinGecko API. Not financial advice.”

Stop by 2:50 if you can; hard cutoff at 3:00.

---

## Recording notes

- Do not show `.env`, a terminal export of `COINGECKO_API_KEY`, or any network panel that could reveal the key.
- If you include a terminal run, start it with the key already in the environment so you never type it.
- Title the upload something like: “Turnvane — Solana narrative rotation radar, Long Tail demo.”
- Make the video viewable by anyone with the link (YouTube unlisted, Loom, or X are all accepted).

## Draft recording (v1)

A captions-only, music-free draft (about 2:27) was recorded from the live preview site with a headless browser. It is kept outside the repo (`/workspace/longtail-radar-media/turnvane-demo-v1.mp4`) and is not uploaded anywhere. It follows the beats above and adds the “Called it” tracker (“tracking since Dec 1”). Re-record or add a voice-over before submitting if you want the full spoken script.
