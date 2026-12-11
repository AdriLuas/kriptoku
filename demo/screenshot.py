"""Take real UI screenshots with Playwright (headless Chromium).

Usage: PYTHONPATH=~/.local/lib/python3.12/site-packages python3 demo/screenshot.py [BASE_URL]
(server must be running; writes PNGs to demo/)
"""
import os
import sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8003"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "demo")
CHROME = "/home/hatch/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome"


def main():
    from playwright.sync_api import sync_playwright
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        pg.goto(BASE, wait_until="domcontentloaded")
        # Wait for live cards + quote + chart note (CoinGecko can be slow).
        pg.wait_for_selector(".card[data-id='solana'] .price", timeout=120000)
        pg.wait_for_function(
            "document.querySelector('#quoteResult').textContent.includes('SOL')",
            timeout=120000)
        pg.wait_for_function(
            "document.querySelector('#poolInfo').textContent.includes('Solana')",
            timeout=120000)
        pg.wait_for_timeout(800)
        pg.screenshot(path=os.path.join(OUT, "01-harga-live.png"))
        print("01-harga-live.png ok")

        # Quote calculator: Rp100.000 of BONK (fun consumer example).
        pg.click(".card[data-id='bonk']")
        pg.wait_for_function(
            "document.querySelector('#quoteResult').textContent.includes('BONK')",
            timeout=60000)
        pg.wait_for_function(
            "document.querySelector('#sparkNote').textContent.includes('BONK')",
            timeout=120000)
        pg.wait_for_timeout(600)
        pg.evaluate("document.querySelector('#quotePanel').scrollIntoView()")
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT, "02-kalkulator.png"))
        print("02-kalkulator.png ok")

        # Back to SOL: detail chart + Solana pool + watchlist + share card.
        pg.click(".card[data-id='solana']")
        pg.wait_for_function(
            "document.querySelector('#detailName').textContent.includes('SOL')",
            timeout=60000)
        pg.wait_for_timeout(800)
        pg.screenshot(path=os.path.join(OUT, "03-detail-pantau-bagikan.png"),
                      full_page=True)
        print("03-detail-pantau-bagikan.png ok")
        b.close()


if __name__ == "__main__":
    main()
