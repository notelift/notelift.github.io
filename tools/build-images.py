#!/usr/bin/env python3
"""Bilder der Website aus den Markenquellen erzeugen.

Liest Leitbild, Kopfbilder, Einführungsbilder, Lockups, Favicons und
Vorschaubilder aus dem App-Repository und legt weboptimierte Fassungen unter
docs/assets/img/ ab:

- Leitbild 16:9 (1920 x 1080) in 960 und 1920 Breite, dazu die quadratische
  Fassung für schmale Bildschirme in 540 und 1080, je hell und dunkel.
- Kopfbilder der Unterseiten „Funktionen“ und „Datenschutz in der App“: 5:4
  (2000 x 1600) in 600 und 1200 Breite, je hell und dunkel. Die Quelle hält den
  Rand schon selbst, sie wird nur verkleinert, nicht zugeschnitten. WebP hier
  verlustfrei: Die flachen Flächen bleiben exakt, der Grund trifft den
  Seitengrund ohne Kante, und feine Formen wie die Punktlinie franst nicht aus.
- Einführungsbilder als Web-Zuschnitt: Das Motiv hält wie im Original rund 8 %
  Abstand zu den Kanten, der leere Grund drumherum entfällt. Hell und dunkel
  bekommen denselben Ausschnitt (Vereinigung beider Motivflächen), damit beim
  Wechsel nichts springt. Fehlt am Rand Grund, wird er in der Grundfarbe
  ergänzt; der Grund ist einfarbig, es geht nichts verloren.
- Alles als WebP und als PNG-Rückfall, ohne Alphakanal.
- Lockups und Favicon als SVG unverändert, Favicon-PNGs, apple-touch-icon,
  favicon.ico (16/32) und die Vorschaubilder für soziale Netze.

Aufruf (Pillow nötig):

    python3 tools/build-images.py <pfad-zum-app-repo>

Fehlt eine Quelle, meldet das Skript sie und lässt die vorhandene Datei stehen.
Die Website selbst braucht keinen Build; das Skript läuft nur, wenn sich eine
Bildquelle ändert. Die Ausgabemaße sind fest, damit width/height im HTML
stimmen, auch wenn eine Quelle neu entsteht.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "docs"
OUT = SITE / "assets" / "img"

# Rand um das Motiv im Zuschnitt (BILDSPRACHE.md, Abschnitt 4: rund 8 %)
MARGIN = 0.08
# Ab dieser Abweichung vom Grund (je Kanal, 0–255) zählt ein Pixel zum Motiv;
# weiche Schatten gehören damit dazu.
THRESHOLD = 4

# Einführungsbilder: Name im Katalog, Ausgabemaße (2x und 1x)
CROPS = {
    "Example": ((800, 1000), (400, 500)),   # 4:5, das Motiv steht hochkant
    "Capture": ((1200, 960), (600, 480)),   # 5:4
    "Suggest": ((1200, 960), (600, 480)),
    "Review": ((1200, 960), (600, 480)),
    "Save": ((1200, 960), (600, 480)),
}

# Leitbild: Quelle, Zielname, Breiten
KEY_VISUALS = [
    ("Brand/brand-key-visual.png", "key-visual", (960, 1920)),
    ("Brand/brand-key-visual-dark.png", "key-visual-dark", (960, 1920)),
    ("Brand/brand-key-visual-square.png", "key-visual-square", (540, 1080)),
    ("Brand/brand-key-visual-square-dark.png", "key-visual-square-dark", (540, 1080)),
]

# Kopfbilder der Unterseiten: Quelle, Zielname; Ausgabemaße (1x und 2x), 5:4
HEADS = [
    ("Brand/brand-web-features.png", "head-features"),
    ("Brand/brand-web-features-dark.png", "head-features-dark"),
    ("Brand/brand-web-privacy.png", "head-privacy"),
    ("Brand/brand-web-privacy-dark.png", "head-privacy-dark"),
]
HEAD_SIZES = ((600, 480), (1200, 960))

# Dateien, die unverändert übernommen werden
COPY = [
    ("Brand/brand-lockup-horizontal-light.svg", "lockup-horizontal-light.svg"),
    ("Brand/brand-lockup-horizontal-dark.svg", "lockup-horizontal-dark.svg"),
    ("Brand/brand-lockup-stacked-light.svg", "lockup-stacked-light.svg"),
    ("Brand/brand-lockup-stacked-dark.svg", "lockup-stacked-dark.svg"),
    ("Brand/brand-favicon.svg", "favicon.svg"),
    ("Brand/brand-favicon-16.png", "favicon-16.png"),
    ("Brand/brand-favicon-32.png", "favicon-32.png"),
    ("Brand/brand-apple-touch-icon.png", "apple-touch-icon.png"),
    ("Brand/brand-preview-de.png", "preview-de.png"),
    ("Brand/brand-preview-en.png", "preview-en.png"),
]


def flatten(img: Image.Image) -> Image.Image:
    """Ohne Alphakanal; der Grund der Bilder ist deckend (BILDSPRACHE.md, Abschnitt 4)."""
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        ground = Image.new("RGB", img.size, img.getpixel((0, 0))[:3])
        ground.paste(img, mask=img.getchannel("A"))
        return ground
    return img.convert("RGB")


def save_pair(img: Image.Image, stem: str, lossless: bool = False) -> list[str]:
    png = OUT / f"{stem}.png"
    webp = OUT / f"{stem}.webp"
    img.save(png, optimize=True)
    if lossless:
        img.save(webp, lossless=True, quality=100, method=6)
    else:
        img.save(webp, quality=90, method=6)
    return [png.name, webp.name]


def build_scaled(src: Path, stem: str, widths: tuple[int, ...]) -> list[str]:
    img = flatten(Image.open(src))
    written = []
    for width in widths:
        width = min(width, img.width)
        height = round(img.height * width / img.width)
        scaled = img if width == img.width else img.resize((width, height), Image.LANCZOS)
        written += save_pair(scaled, f"{stem}-{width}")
    return written


def build_heads(app: Path, missing: list[str]) -> None:
    """Kopfbilder: fest auf HEAD_SIZES verkleinert; eine Quelle, die nicht 5:4 ist, bleibt liegen."""
    aspect = HEAD_SIZES[0][0] / HEAD_SIZES[0][1]
    for rel, stem in HEADS:
        src = app / rel
        if not src.exists():
            missing.append(rel)
            continue
        img = flatten(Image.open(src))
        if abs(img.width / img.height - aspect) > 0.005:
            missing.append(f"{rel} ({img.width} x {img.height}, nicht 5:4)")
            continue
        written = []
        for width, height in HEAD_SIZES:
            scaled = img.resize((width, height), Image.LANCZOS)
            written += save_pair(scaled, f"{stem}-{width}", lossless=True)
        print(f"{rel} -> {', '.join(written)}")


def motif_box(img: Image.Image) -> tuple[int, int, int, int]:
    ground = Image.new("RGB", img.size, img.getpixel((0, 0)))
    mask = ImageChops.difference(img, ground).convert("L").point(
        lambda v: 255 if v > THRESHOLD else 0
    )
    box = mask.getbbox()
    if box is None:
        return (0, 0, img.width, img.height)
    return box


def crop_window(box: tuple[int, int, int, int], aspect: float) -> tuple[float, float, float, float]:
    """Ausschnitt mit MARGIN Rand um das Motiv im gewünschten Seitenverhältnis."""
    x0, y0, x1, y1 = box
    width = (x1 - x0) / (1 - 2 * MARGIN)
    height = (y1 - y0) / (1 - 2 * MARGIN)
    if width / height < aspect:
        width = height * aspect
    else:
        height = width / aspect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return (cx - width / 2, cy - height / 2, cx + width / 2, cy + height / 2)


def cut(img: Image.Image, window: tuple[float, float, float, float]) -> Image.Image:
    """Ausschnitt; was über das Bild hinausragt, wird in der Grundfarbe ergänzt."""
    left, top, right, bottom = (round(v) for v in window)
    canvas = Image.new("RGB", (right - left, bottom - top), img.getpixel((0, 0)))
    canvas.paste(img, (-left, -top))
    return canvas


def build_crops(app: Path, app_dir: str, missing: list[str]) -> None:
    for name, sizes in CROPS.items():
        base = f"{app_dir}/Assets.xcassets/Onboarding{name}.imageset/Onboarding{name}"
        sources = {"": app / f"{base}.png", "-dark": app / f"{base}-dark.png"}
        absent = [str(p.relative_to(app)) for p in sources.values() if not p.exists()]
        if absent:
            missing.extend(absent)
            continue
        images = {key: flatten(Image.open(path)) for key, path in sources.items()}
        boxes = [motif_box(img) for img in images.values()]
        union = (
            min(b[0] for b in boxes),
            min(b[1] for b in boxes),
            max(b[2] for b in boxes),
            max(b[3] for b in boxes),
        )
        aspect = sizes[0][0] / sizes[0][1]
        window = crop_window(union, aspect)
        for key, img in images.items():
            cropped = cut(img, window)
            written = []
            for width, height in sizes:
                scaled = cropped.resize((width, height), Image.LANCZOS)
                written += save_pair(scaled, f"step-{name.lower()}{key}-{width}")
            fill_w = (union[2] - union[0]) / cropped.width
            fill_h = (union[3] - union[1]) / cropped.height
            print(
                f"Onboarding{name}{key}: Ausschnitt {cropped.width} x {cropped.height}, "
                f"Motiv {fill_w:.0%} x {fill_h:.0%} -> {', '.join(written)}"
            )


def build_ico(src16: Path, src32: Path) -> None:
    big = Image.open(src32).convert("RGBA")
    small = Image.open(src16).convert("RGBA")
    big.save(SITE / "favicon.ico", sizes=[(32, 32), (16, 16)], append_images=[small])


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    app = Path(sys.argv[1]).expanduser().resolve()
    config = json.loads((app / "Tools" / "brand-name.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    missing: list[str] = []
    for rel, stem, widths in KEY_VISUALS:
        src = app / rel
        if not src.exists():
            missing.append(rel)
            continue
        print(f"{rel} -> {', '.join(build_scaled(src, stem, widths))}")
    build_heads(app, missing)
    build_crops(app, config["app_dir"], missing)
    for rel, name in COPY:
        src = app / rel
        if not src.exists():
            missing.append(rel)
            continue
        shutil.copyfile(src, OUT / name)
        print(f"{rel} -> {name}")
    fav16, fav32 = app / "Brand/brand-favicon-16.png", app / "Brand/brand-favicon-32.png"
    if fav16.exists() and fav32.exists():
        build_ico(fav16, fav32)
        print("favicon.ico (16/32) aus den Favicon-PNGs")
    if missing:
        print("\nNicht gefunden oder nicht im Sollmaß (vorhandene Dateien bleiben):")
        for rel in missing:
            print(f"  {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
