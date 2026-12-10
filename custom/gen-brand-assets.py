#!/usr/bin/env python3
"""Generate BUREVII icon/logo assets for every platform from the source PNGs.

Sources:
    custom/brand/burevii-logo.png  - orange wordmark, transparent background
    custom/brand/burevii-mark.png  - orange glitch mark, transparent background

Run from the repository root:
    python3 custom/gen-brand-assets.py

The generated files are committed, so CI does not need PIL/iconutil.
"""

from __future__ import annotations

import base64
import io
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "custom" / "brand"
LOGO = Image.open(BRAND / "burevii-logo.png").convert("RGBA")
MARK = Image.open(BRAND / "burevii-mark.png").convert("RGBA")

BLACK = (11, 11, 12, 255)
ORANGE = (255, 144, 32, 255)

# Trim the transparent padding around the mark once.
_mark_bbox = MARK.getbbox()
if _mark_bbox:
    MARK = MARK.crop(_mark_bbox)

# The wordmark starts with a stylised "B" (0..113 px in the 927x143 source).
B_LETTER = LOGO.crop((0, 0, 118, LOGO.height))


def rounded_tile(size: int, radius_ratio: float = 0.22) -> Image.Image:
    """Black rounded tile with the orange glitch mark."""
    scale = 4
    big = size * scale
    tile = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tile)
    draw.rounded_rectangle(
        (0, 0, big - 1, big - 1),
        radius=int(big * radius_ratio),
        fill=BLACK,
    )
    target_w = int(big * 0.64)
    target_h = max(1, int(target_w * MARK.height / MARK.width))
    mark = MARK.resize((target_w, target_h), Image.LANCZOS)
    tile.alpha_composite(
        mark,
        ((big - target_w) // 2, (big - target_h) // 2),
    )
    return tile.resize((size, size), Image.LANCZOS)


def circle_tile(size: int) -> Image.Image:
    scale = 4
    big = size * scale
    tile = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tile)
    draw.ellipse((0, 0, big - 1, big - 1), fill=BLACK)
    target_w = int(big * 0.58)
    target_h = max(1, int(target_w * MARK.height / MARK.width))
    mark = MARK.resize((target_w, target_h), Image.LANCZOS)
    tile.alpha_composite(mark, ((big - target_w) // 2, (big - target_h) // 2))
    return tile.resize((size, size), Image.LANCZOS)


def mark_only(size: int) -> Image.Image:
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    target_w = int(size * 0.94)
    target_h = max(1, round(target_w * MARK.height / MARK.width))
    m = MARK.resize((target_w, target_h), Image.LANCZOS)
    canvas.alpha_composite(m, ((size - target_w) // 2, (size - target_h) // 2))
    return canvas


def monogram(size: int, color: tuple[int, int, int, int] = ORANGE) -> Image.Image:
    """The "B" from the wordmark, recoloured, square canvas."""
    scale = 4
    big = size * scale
    canvas = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    target_h = int(big * 0.86)
    target_w = max(1, round(target_h * B_LETTER.width / B_LETTER.height))
    letter = B_LETTER.resize((target_w, target_h), Image.LANCZOS)
    if color != ORANGE:
        alpha = letter.getchannel("A")
        letter = Image.new("RGBA", letter.size, color)
        letter.putalpha(alpha)
    canvas.alpha_composite(letter, ((big - target_w) // 2, (big - target_h) // 2))
    return canvas.resize((size, size), Image.LANCZOS)


def silhouette(img: Image.Image, size: int, color=(255, 255, 255)) -> Image.Image:
    canvas = Image.new("RGBA", (size, size), (*color, 0))
    max_w = int(size * 0.94)
    max_h = int(size * 0.94)
    ratio = min(max_w / img.width, max_h / img.height)
    target_w = max(1, round(img.width * ratio))
    target_h = max(1, round(img.height * ratio))
    scaled = img.resize((target_w, target_h), Image.LANCZOS)
    out = Image.new("RGBA", scaled.size, (*color, 0))
    out.putalpha(scaled.getchannel("A"))
    canvas.alpha_composite(out, ((size - target_w) // 2, (size - target_h) // 2))
    return canvas


def save(img: Image.Image, rel: str) -> None:
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    print(f"  {rel} ({img.width}x{img.height})")


def save_ico(sizes: list[int], make, rel: str) -> None:
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    base = make(max(sizes))
    base.save(path, format="ICO", sizes=[(s, s) for s in sizes])
    print(f"  {rel} (ICO {sizes})")


def write_icns(rel: str) -> None:
    sizes = [16, 32, 64, 128, 256, 512, 1024]
    names = {
        16: "icon_16x16.png",
        32: "icon_16x16@2x.png",
        64: "icon_32x32@2x.png",
        128: "icon_128x128.png",
        256: "icon_128x128@2x.png",
        512: "icon_256x256@2x.png",
        1024: "icon_512x512@2x.png",
    }
    with tempfile.TemporaryDirectory() as tmp:
        iconset = Path(tmp) / "AppIcon.iconset"
        iconset.mkdir()
        # iconutil requires the canonical 10 files; the 32/512 1x slots are
        # covered by their @2x copies above (macOS accepts this set).
        (iconset / "icon_32x32.png").write_bytes(
            _png_bytes(rounded_tile(32))
        )
        (iconset / "icon_256x256.png").write_bytes(
            _png_bytes(rounded_tile(256))
        )
        (iconset / "icon_512x512.png").write_bytes(
            _png_bytes(rounded_tile(512))
        )
        for s in sizes:
            (iconset / names[s]).write_bytes(_png_bytes(rounded_tile(s)))
        out = ROOT / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["iconutil", "-c", "icns", str(iconset), "-o", str(out)], check=True
        )
    print(f"  {rel} (ICNS)")


def _png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def write_svg(rel: str, size: str = "256") -> None:
    tile = rounded_tile(int(size))
    b64 = base64.b64encode(_png_bytes(tile)).decode()
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 {size} {size}">'
        f'<image width="{size}" height="{size}" '
        f'href="data:image/png;base64,{b64}"/></svg>\n'
    )
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg, encoding="utf-8")
    print(f"  {rel} (SVG wrapper)")


def write_icon_svg(rel: str, size: int = 128) -> None:
    img = monogram(size)
    b64 = base64.b64encode(_png_bytes(img)).decode()
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 {size} {size}">'
        f'<image width="{size}" height="{size}" '
        f'href="data:image/png;base64,{b64}"/></svg>\n'
    )
    path = ROOT / rel
    path.write_text(svg, encoding="utf-8")
    print(f"  {rel} (SVG wrapper)")


def main() -> None:
    print("In-app logo (wordmark)")
    for name in ("logo.png", "logo_light.png", "logo_dark.png"):
        save(LOGO.copy(), f"flutter/assets/{name}")
    save(monogram(128), "flutter/assets/icon.png")
    write_icon_svg("flutter/assets/icon.svg")

    print("Desktop / packaging PNGs")
    save(rounded_tile(1024), "res/icon.png")
    save(rounded_tile(1024), "res/mac-icon.png")
    for s in (32, 64, 128, 256):
        name = "128x128@2x.png" if s == 256 else f"{s}x{s}.png"
        save(rounded_tile(s), f"res/{name}")
    write_svg("res/scalable.svg")

    print("Windows icons")
    save_ico([16, 24, 32, 48, 64, 128, 256], rounded_tile,
             "res/icon.ico")
    save_ico([16, 24, 32, 48, 64, 128, 256], rounded_tile,
             "flutter/windows/runner/resources/app_icon.ico")
    save_ico([16, 20, 24, 32, 40, 48], mark_only, "res/tray-icon.ico")

    print("macOS tray + app icon")
    save(silhouette(B_LETTER, 60, (0, 0, 0)), "res/mac-tray-dark-x2.png")
    save(silhouette(B_LETTER, 48, (0, 0, 0)), "res/mac-tray-light-x2.png")
    write_icns("flutter/macos/Runner/AppIcon.icns")

    print("Android")
    legacy = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
    foreground = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}
    stat = {"mdpi": 24, "hdpi": 36, "xhdpi": 48, "xxhdpi": 72, "xxxhdpi": 96}
    for d, s in legacy.items():
        save(rounded_tile(s), f"flutter/android/app/src/main/res/mipmap-{d}/ic_launcher.png")
        save(circle_tile(s), f"flutter/android/app/src/main/res/mipmap-{d}/ic_launcher_round.png")
    for d, s in foreground.items():
        canvas = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        target_w = int(s * 0.56)
        target_h = max(1, round(target_w * MARK.height / MARK.width))
        m = MARK.resize((target_w, target_h), Image.LANCZOS)
        canvas.alpha_composite(m, ((s - target_w) // 2, (s - target_h) // 2))
        save(canvas, f"flutter/android/app/src/main/res/mipmap-{d}/ic_launcher_foreground.png")
    for d, s in stat.items():
        save(silhouette(MARK, s), f"flutter/android/app/src/main/res/mipmap-{d}/ic_stat_logo.png")
    bg = ROOT / "flutter/android/app/src/main/res/values/ic_launcher_background.xml"
    bg.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<resources>\n"
        '    <color name="ic_launcher_background">#0B0B0C</color>\n'
        "</resources>\n",
        encoding="utf-8",
    )
    print("  values/ic_launcher_background.xml (#0B0B0C)")

    print("Website assets")
    site = ROOT / "scripts" / "site-assets"
    site.mkdir(parents=True, exist_ok=True)
    save(LOGO.copy(), "scripts/site-assets/burevii-logo.png")
    save(MARK.copy(), "scripts/site-assets/burevii-mark.png")
    save(rounded_tile(64), "scripts/site-assets/favicon.png")


if __name__ == "__main__":
    main()
