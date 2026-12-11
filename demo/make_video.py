"""Assemble the demo video (<=3 min) from real app screenshots.

Usage: python3 demo/make_video.py
Output: demo/demo-video.mp4 (1280x720, H.264, silent slideshow with captions).
Captions describe features only — prices visible in frames are the real
live CoinGecko numbers captured in the screenshots.
"""
import glob
import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1280, 720
FONT_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def font(size, bold=True):
    for p in FONT_PATHS:
        if os.path.exists(p) and (bold or "Bold" not in p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= max_w:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def card(title_lines, sub_lines, accent=(20, 241, 149)):
    img = Image.new("RGB", (W, H), (11, 14, 20))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 10], fill=accent)
    d.rectangle([0, H - 10, W, H], fill=accent)
    y = 210
    for line in title_lines:
        f = font(54)
        d.text(((W - d.textlength(line, font=f)) / 2, y), line, font=f,
               fill=(232, 236, 243))
        y += 70
    y += 20
    for line in sub_lines:
        f = font(28)
        d.text(((W - d.textlength(line, font=f)) / 2, y), line, font=f,
               fill=(147, 160, 181))
        y += 44
    return img


def caption(img, text):
    d = ImageDraw.Draw(img, "RGBA")
    f = font(30)
    lines = wrap(d, text, f, W - 80)
    bar_h = len(lines) * 42 + 28
    d.rectangle([0, H - bar_h, W, H], fill=(0, 0, 0, 185))
    y = H - bar_h + 14
    for line in lines:
        d.text((40, y), line, font=f, fill=(255, 255, 255))
        y += 42
    return img


def crop_frame(src, y0, out, cap):
    img = Image.open(src).convert("RGB")
    img = img.crop((0, y0, W, min(y0 + H, img.height)))
    if img.height < H:
        pad = Image.new("RGB", (W, H), (11, 14, 20))
        pad.paste(img, (0, 0))
        img = pad
    caption(img, cap)
    img.save(out)


def main():
    tmp = os.path.join(HERE, "frames")
    os.makedirs(tmp, exist_ok=True)
    for f in glob.glob(os.path.join(tmp, "*.png")):
        os.remove(f)
    shots = []

    def add(img, secs, name):
        p = os.path.join(tmp, name)
        img.save(p)
        shots.append((p, secs))

    add(card(["KriptoKu", "Rupiah Crypto Companion"],
             ["Long Tail Hackathon (CoinGecko API x Superteam) — Consumer Apps",
              "Harga kripto Solana dalam Rupiah — tanpa hitung kurs dolar"]),
        6, "00-title.png")

    frames = [
        ("01-harga-live.png", 0,
         "Harga live SOL, JUP, BONK, WIF, PYTH, RAY langsung dalam Rupiah (CoinGecko vs_currency=idr)."),
        ("01-harga-live.png", 180,
         "Bahasa sederhana: 'turun 3,8% hari ini' — bukan cuma angka persen mentah."),
        ("02-kalkulator.png", 0,
         "Kalkulator: Rp100.000 dapat berapa token? Dihitung dari harga live saat itu juga."),
        ("02-kalkulator.png", 330,
         "Grafik 7 hari dalam Rupiah + pool Solana teramai tempat token ini diperdagangkan."),
        ("03-detail-pantau-bagikan.png", 900,
         "Detail token: grafik Rupiah, pool DEX Solana (Orca), dan alamat mint."),
        ("03-detail-pantau-bagikan.png", 1420,
         "Pantauanku: token favorit tersimpan di browser, dijelaskan dengan bahasa sehari-hari."),
        ("03-detail-pantau-bagikan.png", 1680,
         "Kartu harga siap dibagikan ke WhatsApp / X — lengkap dengan cap waktu data."),
    ]
    for i, (src, y, cap) in enumerate(frames):
        p = os.path.join(tmp, f"{i + 1:02d}-shot.png")
        crop_frame(os.path.join(HERE, src), y, p, cap)
        shots.append((p, 9))

    add(card(["Coba sendiri: python3 app.py", "http://localhost:8003"],
             ["Tanpa daftar, tanpa dompet, tanpa API key",
              "Data CoinGecko live — bukan saran finansial"]),
        6, "99-end.png")

    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as f:
        for p, secs in shots:
            f.write(f"file '{p}'\nduration {secs}\n")
        f.write(f"file '{shots[-1][0]}'\n")
    out = os.path.join(HERE, "demo-video.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst,
        "-vf", "scale=1280:720,format=yuv420p", "-c:v", "libx264",
        "-r", "30", "-pix_fmt", "yuv420p", out,
    ], check=True, capture_output=True)
    print(f"demo-video.mp4 written ({sum(s for _, s in shots)}s, {len(shots)} shots)")


if __name__ == "__main__":
    main()
