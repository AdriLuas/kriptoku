# Submission form values — KriptoKu (Consumer Apps)

Listing: https://superteam.fun/earn/listing/long-tail-consumer-apps-with-coingecko-data/
Deadline: 16 Dec 2026, 07:59 WITA. One project, one track (Consumer Apps).
This is a different project from the AI Agents track entry.

## Project name

KriptoKu — Rupiah Crypto Companion

## One-line pitch

Solana crypto prices in Indonesian Rupiah, with a "how many tokens for my
Rp100.000?" calculator and plain-language daily moves — no dollar math, no
wallet, no sign-up.

## Description (longer)

Most Indonesians meet crypto prices in US dollars and have to convert in
their head before the number means anything. KriptoKu is a consumer
companion that shows Solana-ecosystem token prices (SOL, JUP, BONK, WIF,
PYTH, RAY) directly in Indonesian Rupiah using live CoinGecko data.

It answers the everyday question "I have Rp100.000 — how many tokens is
that?" with a quote calculator computed from the live price, including
illustrative after-fee amounts and an honest fee/spread disclaimer. Daily
moves are explained in plain Indonesian ("turun 3,8% hari ini" = down 3.8%
today) instead of raw percentages. Users can star tokens into a watchlist
saved in their browser, open a detail view with a 7-day Rupiah chart and
the busiest Solana DEX pool where the token trades (with its mint address),
and copy a timestamped price card text ready for WhatsApp or X. The UI is
in Indonesian with an English toggle. Every number is live data with a
visible timestamp — nothing is fabricated — and the app is read-only: no
wallet, no signing, no trading, and it is not financial advice.

## How CoinGecko API is used

CoinGecko is the core data source. `GET /coins/markets` with
`vs_currency=idr` (ids: solana, jupiter-exchange-solana, bonk, dogwifcoin,
pyth-network, raydium; 24h/7d changes) powers the live Rupiah price cards,
watchlist, share card, and the quote calculator; the same endpoint with
`vs_currency=usd` provides a small USD reference. `GET
/coins/{id}/market_chart?vs_currency=idr&days=7` powers the 7-day Rupiah
sparkline. Responses are cached server-side (60s prices, 300s chart) to
respect rate limits. The app works without an API key; an optional
COINGECKO_API_KEY can be supplied via a local .env (see .env.example).

## How Solana is used

The catalog is Solana-ecosystem tokens only — SOL plus JUP, BONK, WIF, PYTH
and RAY — each displayed with its Solana mint address (SOL as wrapped SOL).
For the selected token, KriptoKu shows where it actually trades on Solana:
the busiest DEX pool by 24h volume, with DEX name, liquidity and volume
(e.g. SOL/USDC on Orca), from the GeckoTerminal public API (CoinGecko's
onchain dataset; CoinGecko's onchain pools endpoint requires a key and
401s without one, so it is tried first only when a key is configured).
Read-only public data — no private keys, signing, or trading.

## Links / assets to attach

- GitHub repo: <paste public repo URL after pushing>
- Demo video (≤3 min): demo/demo-video.mp4 (84s, silent with captions) —
  upload and paste the link
- Screenshots: demo/01-harga-live.png, demo/02-kalkulator.png,
  demo/03-detail-pantau-bagikan.png
- X handle: @jeonjoeeeee

## Anything else

KriptoKu runs locally from the README with zero installs: stdlib Python
3.10+ only, `./run.sh`, then http://localhost:8003 — no build step, no paid
services, no API key required, no public deployment (local run is the demo
path). Smoke tests: `python3 tests/test_smoke.py` (plus `--live` against
the running server). Built for Indonesian everyday users; UI in Indonesian
with an English toggle.
