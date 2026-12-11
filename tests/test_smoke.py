"""Smoke tests: IDR formatting, plain-language moves, quote math.

Offline unit tests (no network, no server needed):
    python3 tests/test_smoke.py

Optional live check against a running server:
    python3 tests/test_smoke.py --live http://127.0.0.1:8003
"""
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app  # noqa: E402


def test_format_idr():
    assert app.format_idr(1052975) == "Rp1.052.975", app.format_idr(1052975)
    assert app.format_idr(3511.33) == "Rp3.511,33", app.format_idr(3511.33)
    assert app.format_idr(0.03396505) == "Rp0,0340", app.format_idr(0.03396505)
    assert app.format_idr(100000) == "Rp100.000"
    assert app.format_idr(0) == "Rp0"
    assert app.format_idr(None) == "—"


def test_plain_move():
    assert app.plain_move_id(5.2) == "naik cukup besar 5,2% hari ini"
    assert app.plain_move_id(-1.3) == "turun 1,3% hari ini"
    assert app.plain_move_id(-4.13114) == "turun 4,1% hari ini"
    assert "stabil" in app.plain_move_id(0.2)
    assert app.plain_move_id(12.0) == "naik besar 12,0% hari ini"
    assert app.format_pct_id(-4.13114) == "-4,1%"


def test_quote_math():
    q = app.quote_math(100000, 1000000)  # Rp100.000 at Rp1.000.000/SOL
    assert abs(q["token_amount_gross"] - 0.1) < 1e-12
    assert abs(q["token_amount_after_1pct"] - 0.099) < 1e-12
    assert q["token_amount_after_0_5pct"] < q["token_amount_gross"]
    for bad in [(0, 1000), (100000, 0), (100000, None), (-5, 1000)]:
        try:
            app.quote_math(*bad)
            raise AssertionError(f"quote_math{bad} should have raised")
        except ValueError:
            pass


def live(base):
    def get(path):
        with urllib.request.urlopen(base + path, timeout=30) as r:
            return json.loads(r.read().decode())
    prices = get("/api/prices")
    sol = next(t for t in prices["tokens"] if t["id"] == "solana")
    assert sol["available"] and sol["price_idr"] > 0, sol
    print(f"LIVE SOL: {sol['price_idr_fmt']} ({sol['plain_move_id']}), "
          f"fetched_at={prices['fetched_at']}")
    q = get("/api/quote?token=solana&idr=100000")
    print(f"LIVE quote: {q['idr_amount_fmt']} = {q['token_amount_gross']:.6f} SOL "
          f"at {q['price_idr_fmt']}")
    assert abs(q["token_amount_gross"] - 100000 / sol["price_idr"]) < 1e-9
    pool = get("/api/pool?token=solana")
    print(f"LIVE pool: {pool['pool_name']} on {pool['dex']}, "
          f"reserve ${pool['reserve_usd']:,.0f}")
    print("LIVE OK")


if __name__ == "__main__":
    test_format_idr(); print("format_idr OK")
    test_plain_move(); print("plain_move OK")
    test_quote_math(); print("quote_math OK")
    if "--live" in sys.argv:
        live(sys.argv[sys.argv.index("--live") + 1])
    print("ALL TESTS PASSED")
