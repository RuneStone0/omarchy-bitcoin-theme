#!/usr/bin/env python3
"""The live bitcoin wallpaper: price, block height and epoch progress on the theme's graphite wall.

The theme ships a still background. This draws the same wall with today's numbers painted on it:
the price as a magnitude ($0.05M reads as "a twentieth of a million", which is the point), the
block height as blocks across the current halving epoch, the 21M motto, and the references from
block zero.

Data is fetched, never invented. Two sources, both public, both keyless:

    price   Kraken, last trade on XBTUSD
    chain   mempool.space, tip height and the difficulty retarget

    python3 render.py                             # 3840x2160 -> ./bitcoin-live.png
    python3 render.py --size 16:10                 # 2560x1600, padded, no crop
    python3 render.py --offline --height 979604 --price 47381
    python3 render.py --out ~/wall.png --apply    # point the shell at it afterwards

Needs Pillow and the DejaVu fonts. The mark is assets/btc-mark.png next to this file.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import urllib.request

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
MARK = os.path.join(HERE, "assets", "btc-mark.png")

ORANGE = (247, 147, 26)
X = 240                      # left margin shared by every text block
PAL = {"top": (9, 10, 12), "bot": (18, 20, 24), "grid": (34, 37, 42), "glow": (66, 36, 8)}
TEXT = {"fg": (176, 181, 189), "num": (132, 138, 147), "muted": (92, 98, 107), "faint": (72, 75, 81)}
EPOCH_START, EPOCH_END = 840_000, 1_050_000

GENESIS_HASH = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"
GENESIS_MERKLE = "4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b"
GENESIS_TIMES = "THE TIMES 03/JAN/2009 CHANCELLOR ON BRINK OF SECOND BAILOUT FOR BANKS"


def font_path(bold: bool) -> str:
    """DejaVu Sans Mono when it exists, because that is what the published wall is drawn in.

    Falling back to fontconfig's monospace keeps the script working on a machine without DejaVu
    (Omarchy ships JetBrains Mono), at the cost of slightly different glyph metrics.
    """
    names = ["DejaVuSansMono-Bold.ttf", "DejaVuSansMono.ttf"] if bold else ["DejaVuSansMono.ttf"]
    roots = ["/usr/share/fonts", "/usr/local/share/fonts", os.path.expanduser("~/.fonts"),
             os.path.expanduser("~/.local/share/fonts"), "/System/Library/Fonts", "C:/Windows/Fonts"]
    for name in names:
        for root in roots:
            if not os.path.isdir(root):
                continue
            for dirpath, _, files in os.walk(root):
                if name in files:
                    return os.path.join(dirpath, name)
    try:
        import subprocess
        out = subprocess.run(["fc-match", "-f", "%{file}",
                              "monospace:bold" if bold else "monospace"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
        if out and os.path.exists(out):
            print(f"DejaVu Sans Mono not found, using {out} (install ttf-dejavu for the exact look)",
                  file=sys.stderr)
            return out
    except Exception:
        pass
    raise SystemExit("no monospace font found; install ttf-dejavu (or add a font to ~/.fonts)")


F_MONO = font_path(False)
F_MONOB = font_path(True)


def font(size: int, bold: bool = False):
    return ImageFont.truetype(F_MONOB if bold else F_MONO, size)


def fmt(n: int) -> str:
    return f"{n:,}"


# --- the wall -----------------------------------------------------------------------------------

def base(w: int, h: int) -> Image.Image:
    """Vertical gradient, dithered warm dust, a grid of blocks, a glow behind the mark, a vignette."""
    strip = Image.new("RGB", (1, h))
    px = strip.load()
    for y in range(h):
        t = y / (h - 1)
        px[0, y] = tuple(round(a + (b - a) * t) for a, b in zip(PAL["top"], PAL["bot"]))
    im = strip.resize((w, h), Image.BILINEAR)

    dither = Image.new("L", (w // 8, h // 8), 0)
    dd = ImageDraw.Draw(dither)
    random.seed(7)
    for y in range(h // 8):
        for x in range(w // 8):
            if random.random() < 0.05:
                dd.point((x, y), fill=20)
    im.paste(Image.new("RGB", (w, h), (52, 34, 16)), (0, 0), dither.resize((w, h), Image.NEAREST))

    grid = Image.new("RGB", (w, h), (0, 0, 0))
    d = ImageDraw.Draw(grid)
    step = 160
    for x in range(0, w, step):
        d.line([(x, 0), (x, h)], fill=PAL["grid"], width=2)
    for y in range(0, h, step):
        d.line([(0, y), (w, y)], fill=PAL["grid"], width=2)
    random.seed(21)
    for _ in range(16):
        x = random.randrange(0, w // step) * step
        y = random.randrange(0, h // step) * step
        d.rectangle([x + 6, y + 6, x + step - 6, y + step - 6],
                    outline=tuple(min(255, c + 26) for c in PAL["grid"]), width=3)
    im = Image.blend(im, grid, 0.92)

    glowm = Image.new("L", (w, h), 0)
    ImageDraw.Draw(glowm).ellipse([w * 0.48, h * 0.02, w * 1.00, h * 0.98], fill=88)
    glowm = glowm.filter(ImageFilter.GaussianBlur(250))
    im = Image.composite(Image.new("RGB", (w, h), PAL["glow"]), im, glowm)

    vig = Image.new("L", (w, h), 0)
    ImageDraw.Draw(vig).ellipse([-w * 0.18, -h * 0.28, w * 1.18, h * 1.28], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(280))
    return Image.composite(im, Image.new("RGB", (w, h), (0, 0, 0)), vig)


def glyph(coin: Image.Image) -> Image.Image:
    """The mark with the ring and the disc removed: a mask of the strokes only."""
    w, h = coin.size
    cx, cy, r = w / 2, h / 2, 0.97 * min(w, h) / 2
    m = Image.new("L", (w, h), 0)
    px, out = coin.load(), m.load()
    for y in range(h):
        dy = y - cy
        yy = dy * dy
        for x in range(w):
            dx = x - cx
            if dx * dx + yy > r * r:
                continue
            rr, gg, bb, aa = px[x, y]
            if aa > 200 and rr > 210 and gg > 210 and bb > 210:
                out[x, y] = 255
    return m.crop(m.getbbox())


def vfade(size, top: float, bottom: float) -> Image.Image:
    g = Image.linear_gradient("L").resize(size)
    span = top - bottom
    return g.point(lambda v: int(255 * (top - span * (v / 255))))


def draw_mark(im: Image.Image, w: int, h: int) -> None:
    """The mark rebuilt as a wall of squares, fading downward. Blocks, literally."""
    m = glyph(Image.open(MARK).convert("RGBA"))
    gh = int(h * 0.54)
    gw = int(m.width * gh / m.height)
    art = m.resize((gw, gh), Image.LANCZOS)
    x = w - int(w * 0.07) - gw
    y = (h - gh) // 2

    mask = Image.new("L", (gw, gh), 0)
    md = ImageDraw.Draw(mask)
    step = 34
    for cy in range(0, gh, step):
        for cx in range(0, gw, step):
            box = art.crop((cx, cy, min(cx + step, gw), min(cy + step, gh)))
            xp = list(box.get_flattened_data()) if hasattr(box, "get_flattened_data") else list(box.getdata())
            cov = sum(xp) / 255.0 / max(1, len(xp))
            if cov > 0.28:
                md.rectangle([cx + 3, cy + 3, min(cx + step, gw) - 4, min(cy + step, gh) - 4],
                             fill=int(min(1.0, cov) * 200))
    mask = ImageChops.multiply(mask, vfade((gw, gh), 0.92, 0.10))
    im.paste(Image.new("RGB", (gw, gh), ORANGE), (x, y), mask)


def gems(im: Image.Image, w: int, h: int) -> None:
    """References from block zero, at 5 percent contrast. The point is that you have to look."""
    d = ImageDraw.Draw(im)
    faint, dim = (46, 48, 52), (58, 61, 65)
    y = h - 232
    d.text((X, y), "2,100,000,000,000,000 sats", font=font(24), fill=faint)
    d.text((X, y + 32), GENESIS_HASH, font=font(20), fill=faint)
    d.text((X, y + 64), GENESIS_MERKLE, font=font(20), fill=faint)
    d.line([(X, h - 110), (X + 2280, h - 110)], fill=(38, 40, 44), width=2)
    d.text((X, h - 56), GENESIS_TIMES, font=font(20), fill=dim)
    zero = "block 0  \u00b7  50 BTC  \u00b7  difficulty 1  \u00b7  18:15:05 UTC, 3 Jan 2009"
    f0 = font(18)
    d.text((w - X - d.textlength(zero, font=f0), h - 54), zero, font=f0, fill=faint)


def block_chain(d, height: int, y: int) -> None:
    """Forty blocks across the current epoch: orange for mined, outline for the rest."""
    frac = 0.0
    if height:
        frac = min(max((height - EPOCH_START) / (EPOCH_END - EPOCH_START), 0.0), 1.0)
    size, step = 30, 36
    filled = int(round(frac * 40))
    for i in range(40):
        x = X + i * step
        if i < filled:
            d.rectangle([x, y, x + size, y + size], fill=ORANGE)
        else:
            d.rectangle([x, y, x + size, y + size], outline=(74, 78, 86), width=2)
    f = font(24)
    d.text((X, y + 46), f"epoch {fmt(EPOCH_START)} \u2192 {fmt(EPOCH_END)}", font=f, fill=TEXT["muted"])
    d.text((X + 582, y + 46), f"{int(round(frac * 100))}% mined", font=f, fill=TEXT["muted"])


def render(w: int, h: int, price: float | None, height: int | None, diff: dict) -> Image.Image:
    im = base(w, h)
    draw_mark(im, w, h)
    d = ImageDraw.Draw(im)

    def draw_price(y):
        if price:
            d.text((X, y), f"${price / 1e6:.2f}M", font=font(96, True), fill=TEXT["num"])
        return y + 96

    def draw_height(y):
        d.text((X, y), "BLOCK HEIGHT", font=font(30), fill=TEXT["muted"])
        d.text((X - 6, y + 28), fmt(height) if height else "----", font=font(150, True), fill=TEXT["num"])
        block_chain(d, height or 0, y + 216)
        if diff.get("next_height"):
            hrs = int((diff.get("remaining_ms") or 0) // 3_600_000)
            d.text((X, y + 300),
                   f"retarget {fmt(diff['next_height'])}  {diff.get('change_pct', 0):+.2f}%  {hrs // 24}d {hrs % 24}h",
                   font=font(22), fill=TEXT["faint"])
        return y + 322

    def draw_motto(y):
        fm = font(88, True)
        d.text((X, y), "21M", font=fm, fill=ORANGE)
        tw = d.textlength("21M", font=fm)
        d.text((X + tw + 26, y), "\u00b7", font=fm, fill=ORANGE)
        d.text((X + tw + 84, y), "NOT ONE MORE", font=fm, fill=TEXT["fg"])
        d.text((X, y + 114), "and every one of them is already spoken for", font=font(24), fill=TEXT["muted"])
        return y + 140

    y = 880      # low enough that a launcher's tiles never cover the price
    for i, key in enumerate(("price", "height", "motto")):
        if i:
            y += 64
        y = {"price": draw_price, "height": draw_height, "motto": draw_motto}[key](y)

    gems(im, w, h)
    return im


# --- data ---------------------------------------------------------------------------------------

def get_json(url: str, timeout: int = 15):
    req = urllib.request.Request(url, headers={"User-Agent": "omarchy-bitcoin-theme/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def fetch(offline_price: float | None, offline_height: int | None) -> tuple[float | None, int | None, dict]:
    price, height, diff = offline_price, offline_height, {}
    if price is None:
        try:
            t = get_json("https://api.kraken.com/0/public/Ticker?pair=XBTUSD")
            price = float(next(iter(t["result"].values()))["c"][0])
        except Exception as exc:
            print(f"price fetch failed: {exc}", file=sys.stderr)
    if height is None:
        try:
            with urllib.request.urlopen("https://mempool.space/api/blocks/tip/height", timeout=15) as r:
                height = int(r.read().decode().strip())
        except Exception as exc:
            print(f"height fetch failed: {exc}", file=sys.stderr)
    try:
        a = get_json("https://mempool.space/api/v1/difficulty-adjustment")
        diff = {"next_height": a.get("nextRetargetHeight"),
                "remaining_ms": a.get("remainingTime"),
                "change_pct": a.get("difficultyChange")}
    except Exception as exc:
        print(f"retarget fetch failed: {exc}", file=sys.stderr)
    return price, height, diff


def fit_1610(im: Image.Image) -> Image.Image:
    """2560x1600 from a 16:9 render by extending the edge rows, so no grid line is cut or doubled."""
    w, h, band = 2560, 1600, 80
    body = im.resize((w, h - 2 * band), Image.LANCZOS)
    top = body.crop((0, band, w, band + 1)).resize((w, band), Image.NEAREST)
    bottom = body.crop((0, body.height - band - 1, w, body.height - band)).resize((w, band), Image.NEAREST)
    out = Image.new("RGB", (w, h))
    out.paste(top, (0, 0))
    out.paste(body, (0, band))
    out.paste(bottom, (0, h - band))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="draw the live bitcoin wallpaper")
    ap.add_argument("--out", default="bitcoin-live.png")
    ap.add_argument("--size", choices=["16:9", "16:10"], default="16:9")
    ap.add_argument("--offline", action="store_true", help="draw without fetching (needs --price/--height)")
    ap.add_argument("--price", type=float)
    ap.add_argument("--height", type=int)
    ap.add_argument("--apply", action="store_true", help="also set it as the desktop background")
    args = ap.parse_args()

    price, height, diff = fetch(args.price, args.height)
    im = render(3840, 2160, price, height, diff)
    if args.size == "16:10":
        im = fit_1610(im)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    im.save(args.out, "PNG", optimize=True)
    print(f"{args.out} {os.path.getsize(args.out) // 1024} KB {im.size} "
          f"price ${price / 1e6:.2f}M height {height}")

    if args.apply:
        path = os.path.abspath(args.out)
        rc = os.system(f"omarchy-theme-bg-set {path}")
        if rc != 0:
            print("omarchy-theme-bg-set failed; set the image with your own tool", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
