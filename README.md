# KriptoKu — Rupiah Crypto Companion

**Long Tail Hackathon (CoinGecko API × Superteam Solana) — Consumer Apps track**

Most Indonesians meet crypto prices in US dollars and have to do mental
exchange-rate math before the number means anything. **KriptoKu** shows
Solana-ecosystem token prices **directly in Indonesian Rupiah**, answers the
everyday question *"I have Rp100.000 — how many tokens is that?"*, and
explains daily moves in plain Indonesian ("turun 3,8% hari ini" — down 3.8%
today). No sign-up, no wallet, no trading — just live data a normal person
can use, plus a price card ready to share on WhatsApp/X.

Tokens: **SOL, JUP, BONK, WIF, PYTH, RAY** (all Solana-ecosystem).

Features:

- **Live Rupiah prices** for 6 Solana tokens, with plain-language daily
  move, 7-day change, USD reference, and a visible data timestamp.
- **Quote calculator** — "Berapa token untuk uangku?" Enter a rupiah amount
  (quick chips: 10 rb / 50 rb / 100 rb / 500 rb / 1 jt), get the token
  amount at the live price, plus illustrative after-fee amounts (0,5% / 1%)
  and an honest fee/spread disclaimer.
- **Watchlist** ("Pantauanku") saved in the browser (localStorage), each
  token explained in one everyday sentence.
- **Detail view** — 7-day price chart in Rupiah, the busiest Solana DEX
  pool where the token trades, and its Solana mint address.
- **Shareable price card** + copy-ready text for WhatsApp/X, timestamped.
- Indonesian UI with an EN toggle.

> **Not financial advice.** Every number is live CoinGecko/GeckoTerminal
> data with a timestamp — nothing is fabricated.

## How to run

Stdlib Python only (Python 3.10+) — no `pip install`, no build step,
**works without an API key**.

```bash
cp .env.example .env   # optional; add COINGECKO_API_KEY if you have one
./run.sh               # or: python3 app.py
# open http://localhost:8003
```

Tests (offline smoke test + optional live check against the running server):

```bash
python3 tests/test_smoke.py
python3 tests/test_smoke.py --live http://127.0.0.1:8003
```

## How CoinGecko API is used

CoinGecko is the core of the app — remove it and there is no product.

| Endpoint | Used for |
|---|---|
| `GET /coins/markets?vs_currency=idr&ids=solana,jupiter-exchange-solana,bonk,dogwifcoin,pyth-network,raydium&price_change_percentage=24h,7d` | Live Rupiah price, 24h/7d change, 24h high/low, market cap, volume for all 6 tokens — powers the price cards, watchlist, share card, and the quote calculator |
| `GET /coins/markets?vs_currency=usd` (same ids) | Small USD reference price on each card |
| `GET /coins/{id}/market_chart?vs_currency=idr&days=7` | 7-day Rupiah price history for the detail sparkline |

Prices are cached server-side for 60s (chart/pool 300s) to respect rate
limits; failures are never cached and surface as an honest error in the UI.
If `COINGECKO_API_KEY` is set in a local `.env` (never committed), it is
sent as `x-cg-demo-api-key`; without it the public endpoints are used.

## How Solana is used

- The catalog is **Solana-ecosystem tokens only**: SOL (the network's native
  coin) plus JUP (Jupiter), BONK, WIF, PYTH, and RAY (Raydium) — each shown
  with its **Solana mint address** (SOL as wrapped SOL,
  `So11111111111111111111111111111111111111112`, its onchain form in pools).
- For the selected token the app shows **where it actually trades on
  Solana**: the busiest DEX pool (highest 24h volume) with DEX name,
  liquidity, and 24h volume — e.g. SOL/USDC on Orca. Pool data comes from
  the **GeckoTerminal public API** (`api.geckoterminal.com/api/v2/networks/solana/tokens/{mint}/pools`),
  CoinGecko's onchain dataset, because CoinGecko's onchain *pools* endpoint
  returns HTTP 401 without an API key; with a key configured, the CoinGecko
  onchain endpoint is tried first. Pools are ranked by 24h volume, not
  reserve — live checks showed inflated-reserve illiquid pools that would
  mislead consumers.
- Read-only public data. **No private keys, no signing, no trading.**

## Live test evidence (real data, 11 Dec 2026)

Verified end-to-end against the live API (no key configured):

| Check | Result |
|---|---|
| SOL price (IDR) | **Rp1.054.449**, "turun 3,8% hari ini", ≈ $57,26 (fetched 2026-12-11T09:55:45Z) |
| All 6 tokens | SOL Rp1.054.449 • JUP Rp3.509,00 • BONK Rp0,0339 • WIF Rp2.119,54 • PYTH Rp749,75 • RAY Rp21.222 — all `available: true` |
| Quote Rp100.000 → SOL | **0,094903 SOL** at Rp1.053.705 (2026-12-11T09:53:03Z) |
| Quote Rp100.000 → BONK | **2.950.886,62 BONK** at Rp0,0339 (2026-12-11T09:54:38Z) |
| Solana pool (SOL) | SOL / USDC on **orca**, reserve ≈ $14.114.594, 24h volume ≈ $61.862.335 |
| Smoke tests | `format_idr OK`, `plain_move OK`, `quote_math OK`, live check `LIVE OK` |

## Screenshots

![Live Rupiah prices + quote calculator](demo/01-harga-live.png)
![Quote calculator: Rp100.000 of BONK + 7-day chart](demo/02-kalkulator.png)
![Detail, watchlist, and shareable price card](demo/03-detail-pantau-bagikan.png)

Demo video (84s, silent with captions): `demo/demo-video.mp4`
(regenerate: `python3 demo/screenshot.py` with the server running, then
`python3 demo/make_video.py` — needs Playwright/Chromium + ffmpeg + Pillow;
the app itself needs none of these).

## Project structure

```
.
├── app.py               # server + CoinGecko/GeckoTerminal data layer (stdlib only)
├── static/              # UI: index.html, app.js, style.css (ID/EN)
├── tests/test_smoke.py  # IDR formatting / plain-language / quote-math + live check
├── demo/                # screenshots, demo-video.mp4, screenshot.py, make_video.py
├── .env.example         # template (never commit a real .env/key)
├── .gitignore           # ignores .env
└── run.sh               # ./run.sh → http://localhost:8003
```
