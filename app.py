"""KriptoKu — Rupiah Crypto Companion.

A consumer companion for Indonesian users: live Solana-ecosystem token
prices in Rupiah, a "how many tokens for Rp X?" quote calculator, a
plain-language watchlist, and a shareable price card.

Stdlib only (Python 3.10+). No pip installs needed:
    python3 app.py
then open http://localhost:8003

Optional .env (copy .env.example -> .env):
    COINGECKO_API_KEY=...   (never hardcoded, never committed)

Data: CoinGecko API (core) + GeckoTerminal public API for Solana pool
info (CoinGecko's onchain dataset; its pools endpoint 401s without a key).
Read-only public data. No wallet, no signing, no trading.
"""

import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

_env_path = os.path.join(BASE_DIR, ".env")
if os.path.exists(_env_path):
    for line in open(_env_path):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip("\"'"))

CG_BASE = "https://api.coingecko.com/api/v3"
GT_BASE = "https://api.geckoterminal.com/api/v2"

# Solana-ecosystem tokens shown to consumers. CoinGecko ids verified live
# 11 Dec 2026. Mint = Solana token address (SOL shown as wrapped SOL,
# the onchain representation used by Solana DEX pools).
TOKENS = [
    {"id": "solana", "symbol": "SOL", "name": "Solana",
     "mint": "So11111111111111111111111111111111111111112",
     "blurb_id": "Koin utama jaringan Solana — dipakai untuk biaya transaksi.",
     "blurb_en": "The main coin of the Solana network — pays transaction fees."},
    {"id": "jupiter-exchange-solana", "symbol": "JUP", "name": "Jupiter",
     "mint": "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN",
     "blurb_id": "Token Jupiter, agregator tukar token terbesar di Solana.",
     "blurb_en": "Token of Jupiter, Solana's largest swap aggregator."},
    {"id": "bonk", "symbol": "BONK", "name": "Bonk",
     "mint": "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263",
     "blurb_id": "Koin meme komunitas Solana yang paling dikenal.",
     "blurb_en": "Solana's best-known community meme coin."},
    {"id": "dogwifcoin", "symbol": "WIF", "name": "dogwifhat",
     "mint": "EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm",
     "blurb_id": "Koin meme anjing bertopi, lahir di Solana.",
     "blurb_en": "The dog-with-a-hat meme coin, born on Solana."},
    {"id": "pyth-network", "symbol": "PYTH", "name": "Pyth Network",
     "mint": "HZ1JovNiVvGrGNiiYvEozEVgZ58xaU3RKwX8eACQBCt3",
     "blurb_id": "Jaringan data harga (oracle) yang lahir di Solana.",
     "blurb_en": "Price-data network (oracle) that started on Solana."},
    {"id": "raydium", "symbol": "RAY", "name": "Raydium",
     "mint": "4k3Dyjzvzt8eMZWUXbBCjEvwSkkk59S5iCNLY3QrkX6R",
     "blurb_id": "Token Raydium, bursa terdesentralisasi (DEX) di Solana.",
     "blurb_en": "Token of Raydium, a decentralized exchange (DEX) on Solana."},
]
TOKEN_BY_ID = {t["id"]: t for t in TOKENS}

_CACHE = {}
_LOCK = threading.Lock()


def _api_key():
    return os.environ.get("COINGECKO_API_KEY", "").strip()


def _get_json(url, headers=None, timeout=20):
    """GET + parse JSON. Returns None on any failure (never raises)."""
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "kriptoku-crypto/1.0"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            return None
        except Exception:
            return None
    return None


def _cached(key, ttl, fn):
    now = time.time()
    with _LOCK:
        hit = _CACHE.get(key)
        if hit and now - hit[0] < ttl:
            return hit[1]
    val = fn()
    if val is not None:  # never cache failures; next request retries live
        with _LOCK:
            _CACHE[key] = (now, val)
    return val


def cg(path, params=None):
    url = CG_BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    headers = {"User-Agent": "kriptoku-crypto/1.0"}
    if _api_key():
        headers["x-cg-demo-api-key"] = _api_key()
    return _get_json(url, headers=headers)


def gt(path, params=None):
    url = GT_BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    return _get_json(url, headers={"User-Agent": "kriptoku-crypto/1.0"})


# ---------------------------------------------------------------- formatting

def format_idr(value):
    """Indonesian Rupiah: Rp1.052.975 / Rp3.511,33 / Rp0,0340 (adaptive)."""
    if value is None:
        return "—"
    v = float(value)
    if v == 0:
        return "Rp0"
    av = abs(v)
    if av >= 10000:
        decimals = 0
    elif av >= 1:
        decimals = 2
    elif av >= 0.01:
        decimals = 4
    else:
        decimals = 8
    s = f"{v:,.{decimals}f}"  # 1,052,975.00 -> convert to id-ID style
    s = s.replace(",", "\0").replace(".", ",").replace("\0", ".")
    return "Rp" + s


def format_pct_id(pct):
    """-4.13114 -> '-4,1%' (Indonesian decimal comma)."""
    if pct is None:
        return "—"
    return f"{pct:+.1f}%".replace(".", ",")


def plain_move_id(pct24h):
    """Plain-language daily move, e.g. 'turun 4,1% hari ini'."""
    if pct24h is None:
        return "data perubahan belum tersedia"
    a = abs(pct24h)
    mag = f"{a:.1f}".replace(".", ",")
    if a < 0.5:
        return f"relatif stabil hari ini ({format_pct_id(pct24h)})"
    arah = "naik" if pct24h > 0 else "turun"
    if a >= 10:
        return f"{arah} besar {mag}% hari ini"
    if a >= 5:
        return f"{arah} cukup besar {mag}% hari ini"
    return f"{arah} {mag}% hari ini"


def quote_math(idr_amount, price_idr):
    """How many tokens Rp X buys at the live price (before any fees)."""
    if price_idr is None or price_idr <= 0:
        raise ValueError("Harga token belum tersedia.")
    if idr_amount is None or idr_amount <= 0:
        raise ValueError("Jumlah rupiah harus lebih dari 0.")
    gross = idr_amount / price_idr
    return {
        "idr_amount": idr_amount,
        "price_idr": price_idr,
        "token_amount_gross": gross,
        # Illustrative only: exchanges/DEXs apply fees & spread on top.
        "token_amount_after_0_5pct": gross * 0.995,
        "token_amount_after_1pct": gross * 0.99,
    }


# ---------------------------------------------------------------- data

def fetch_prices():
    """Live prices in IDR (core) + USD reference, one CoinGecko call each."""
    ids = ",".join(t["id"] for t in TOKENS)

    def fetch():
        idr_rows = cg("/coins/markets", {
            "vs_currency": "idr", "ids": ids,
            "price_change_percentage": "24h,7d",
        })
        if not isinstance(idr_rows, list) or not idr_rows:
            return None
        usd_rows = cg("/coins/markets", {"vs_currency": "usd", "ids": ids})
        usd_by_id = {r["id"]: r.get("current_price") for r in usd_rows} \
            if isinstance(usd_rows, list) else {}
        by_id = {r["id"]: r for r in idr_rows}
        tokens = []
        for meta in TOKENS:
            r = by_id.get(meta["id"])
            if not r:
                tokens.append({**meta, "available": False})
                continue
            pct24 = r.get("price_change_percentage_24h_in_currency",
                            r.get("price_change_percentage_24h"))
            tokens.append({
                **meta,
                "available": True,
                "price_idr": r.get("current_price"),
                "price_idr_fmt": format_idr(r.get("current_price")),
                "price_usd": usd_by_id.get(meta["id"]),
                "change_24h_pct": pct24,
                "change_24h_fmt": format_pct_id(pct24),
                "change_7d_pct": r.get("price_change_percentage_7d_in_currency"),
                "plain_move_id": plain_move_id(pct24),
                "high_24h_idr": r.get("high_24h"),
                "low_24h_idr": r.get("low_24h"),
                "market_cap_idr": r.get("market_cap"),
                "volume_24h_idr": r.get("total_volume"),
                "image": r.get("image"),
                "last_updated": r.get("last_updated"),
            })
        return {
            "tokens": tokens,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "source": "CoinGecko API /coins/markets (vs_currency=idr + usd)",
            "key_configured": bool(_api_key()),
        }

    return _cached("prices", 60, fetch)


def fetch_chart(coin_id):
    """7-day IDR price history for the sparkline (CoinGecko market_chart)."""
    def fetch():
        res = cg(f"/coins/{coin_id}/market_chart",
                 {"vs_currency": "idr", "days": 7})
        prices = (res or {}).get("prices") or []
        if len(prices) < 2:
            return None
        # Downsample to <= 84 points for a light sparkline.
        step = max(1, len(prices) // 84)
        pts = prices[::step]
        if pts[-1] != prices[-1]:
            pts.append(prices[-1])
        return {
            "coin_id": coin_id,
            "points": [{"t": int(ms), "idr": p} for ms, p in pts],
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "source": "CoinGecko API /coins/{id}/market_chart (vs_currency=idr, days=7)",
        }
    return _cached(f"chart:{coin_id}", 300, fetch)


def fetch_pool(coin_id):
    """Where the token trades on Solana: top DEX pool (GeckoTerminal,
    CoinGecko's onchain dataset; CoinGecko onchain pools 401 w/o key)."""
    meta = TOKEN_BY_ID[coin_id]

    def fetch():
        res = None
        if _api_key():
            res = cg(f"/onchain/networks/solana/tokens/{meta['mint']}/pools")
        if not (res and isinstance(res.get("data"), list) and res["data"]):
            res = gt(f"/networks/solana/tokens/{meta['mint']}/pools", {"page": 1})
        pools = (res or {}).get("data") or []
        if not pools:
            return None
        # Rank by 24h volume, not reserve: reserve figures include
        # illiquid/fake pools with inflated reserves (seen live 11 Dec 2026).
        best = max(pools, key=lambda p: float(
            ((p.get("attributes") or {}).get("volume_usd") or {}).get("h24") or 0))
        a = best.get("attributes") or {}
        dex = ((best.get("relationships") or {}).get("dex") or {}).get("data") or {}
        return {
            "coin_id": coin_id,
            "mint": meta["mint"],
            "pool_name": a.get("name"),
            "dex": dex.get("id"),
            "pool_address": a.get("address"),
            "reserve_usd": float(a.get("reserve_in_usd") or 0),
            "volume_24h_usd": float((a.get("volume_usd") or {}).get("h24") or 0),
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "source": "GeckoTerminal public API (dataset onchain CoinGecko), jaringan Solana",
        }
    return _cached(f"pool:{coin_id}", 300, fetch)


# ---------------------------------------------------------------- server

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=STATIC_DIR, **kw)

    def log_message(self, *a):
        pass

    def _json(self, obj, status=200):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)

        if parsed.path == "/api/health":
            return self._json({"ok": True, "key_configured": bool(_api_key())})

        if parsed.path == "/api/prices":
            data = fetch_prices()
            if not data:
                return self._json({"error": "Data CoinGecko belum bisa diambil. "
                                            "Coba lagi sebentar (mungkin rate limit)."}, 502)
            return self._json(data)

        if parsed.path == "/api/quote":
            coin_id = qs.get("token", ["solana"])[0]
            meta = TOKEN_BY_ID.get(coin_id)
            if not meta:
                return self._json({"error": f"Token '{coin_id}' tidak dikenal."}, 400)
            try:
                idr_amount = float(qs.get("idr", [""])[0].replace(".", "").replace(",", ".")
                                   if qs.get("idr", [""])[0].count(".") > 0 else qs.get("idr", [""])[0])
            except ValueError:
                return self._json({"error": "Jumlah rupiah tidak valid."}, 400)
            prices = fetch_prices()
            if not prices:
                return self._json({"error": "Harga live belum bisa diambil."}, 502)
            tok = next((t for t in prices["tokens"] if t["id"] == coin_id), None)
            if not tok or not tok.get("available"):
                return self._json({"error": f"Harga {meta['symbol']} belum tersedia."}, 502)
            try:
                q = quote_math(idr_amount, tok["price_idr"])
            except ValueError as e:
                return self._json({"error": str(e)}, 400)
            return self._json({
                **q,
                "token": meta["symbol"], "coin_id": coin_id,
                "price_idr_fmt": tok["price_idr_fmt"],
                "idr_amount_fmt": format_idr(idr_amount),
                "fetched_at": prices["fetched_at"],
                "last_updated": tok.get("last_updated"),
                "disclaimer": "Estimasi di harga pasar CoinGecko saat ini, sebelum "
                              "biaya & selisih harga (spread) bursa/DEX. Bukan saran finansial.",
            })

        if parsed.path in ("/api/chart", "/api/pool"):
            coin_id = qs.get("token", ["solana"])[0]
            if coin_id not in TOKEN_BY_ID:
                return self._json({"error": f"Token '{coin_id}' tidak dikenal."}, 400)
            data = fetch_chart(coin_id) if parsed.path == "/api/chart" else fetch_pool(coin_id)
            if not data:
                return self._json({"error": "Data belum bisa diambil. Coba lagi sebentar."}, 502)
            return self._json(data)

        if parsed.path in ("/", "/index.html"):
            self.path = "/index.html"
        return super().do_GET()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8003"))
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"KriptoKu berjalan di http://localhost:{port}")
    print("API key CoinGecko:", "terpasang" if _api_key() else "tidak ada (mode publik tanpa key)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
