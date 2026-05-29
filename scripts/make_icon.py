"""Genera el icono .icns de calfifo siguiendo el estilo de la app."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT_ICNS = ROOT / "calfifo" / "assets" / "calfifo.icns"
OUT_ICNS.parent.mkdir(parents=True, exist_ok=True)


# Paleta — alineada con calfifo/ui/style.py
BG_TOP    = (28, 34, 48, 255)   # #1c2230
BG_BOT    = (15, 17, 21, 255)   # #0f1115
ACCENT    = (91, 141, 239, 255) # #5b8def
ACCENT_LO = (52, 92, 184, 255)  # azul más profundo para sombra
POSITIVE  = (40, 199, 111, 255) # verde
TEXT      = (230, 232, 238, 255)


def squircle_mask(size: int, radius_ratio: float = 0.225) -> Image.Image:
    """Máscara squircle estilo iOS/macOS con esquinas suaves."""
    r = int(size * radius_ratio)
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle((0, 0, size, size), radius=r, fill=255)
    return m


def vertical_gradient(size: int, top: tuple, bot: tuple) -> Image.Image:
    img = Image.new("RGB", (1, size))
    for y in range(size):
        t = y / max(1, size - 1)
        img.putpixel((0, y), (
            int(top[0] * (1 - t) + bot[0] * t),
            int(top[1] * (1 - t) + bot[1] * t),
            int(top[2] * (1 - t) + bot[2] * t),
        ))
    return img.resize((size, size))


def find_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    for name in candidates:
        try:
            return ImageFont.truetype(name, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def render_icon(size: int = 1024) -> Image.Image:
    """Icono: squircle dark con gradient + símbolo € grande en accent y
    barritas FIFO debajo (tres bloques de altura creciente)."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    # Fondo squircle con gradient
    bg = vertical_gradient(size, BG_TOP, BG_BOT).convert("RGBA")
    mask = squircle_mask(size)
    img.paste(bg, (0, 0), mask)

    # Borde sutil (highlight superior)
    border = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    bd = ImageDraw.Draw(border)
    r = int(size * 0.225)
    bd.rounded_rectangle(
        (2, 2, size - 2, size - 2),
        radius=r - 2,
        outline=(255, 255, 255, 18),
        width=max(2, size // 256),
    )
    img.alpha_composite(border)

    draw = ImageDraw.Draw(img)

    # Barras FIFO (tres bloques de altura creciente, en accent con
    # transparencia para sensación de profundidad)
    bar_w = int(size * 0.10)
    gap = int(size * 0.045)
    base_y = int(size * 0.78)
    heights = [int(size * h) for h in (0.16, 0.26, 0.36)]
    total_w = bar_w * 3 + gap * 2
    x0 = (size - total_w) // 2
    bar_radius = int(bar_w * 0.22)
    for i, h in enumerate(heights):
        x = x0 + i * (bar_w + gap)
        y_top = base_y - h
        # Color: gradient horizontal de accent a positive en la última
        color = ACCENT if i < 2 else POSITIVE
        draw.rounded_rectangle(
            (x, y_top, x + bar_w, base_y),
            radius=bar_radius,
            fill=color,
        )

    # Símbolo € grande, centrado vertical-superior
    euro_font = find_font(
        [
            "/System/Library/Fonts/Helvetica.ttc",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/Library/Fonts/Arial.ttf",
        ],
        size=int(size * 0.50),
    )
    text = "€"
    bbox = draw.textbbox((0, 0), text, font=euro_font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (size - tw) // 2 - bbox[0]
    ty = int(size * 0.18) - bbox[1]

    # Sombra suave del €
    shadow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.text((tx + size // 200, ty + size // 100), text,
            font=euro_font, fill=(0, 0, 0, 130))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=size // 120))
    img.alpha_composite(shadow)

    draw.text((tx, ty), text, font=euro_font, fill=TEXT)

    # Aplicar máscara squircle final por si algo se salió
    final = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    final.paste(img, (0, 0), mask)
    return final


def build_icns():
    iconset = ROOT / "build" / "calfifo.iconset"
    if iconset.exists():
        shutil.rmtree(iconset)
    iconset.mkdir(parents=True)

    base = render_icon(1024)

    # Tamaños requeridos por iconutil
    specs = [
        (16, "icon_16x16.png"),
        (32, "icon_16x16@2x.png"),
        (32, "icon_32x32.png"),
        (64, "icon_32x32@2x.png"),
        (128, "icon_128x128.png"),
        (256, "icon_128x128@2x.png"),
        (256, "icon_256x256.png"),
        (512, "icon_256x256@2x.png"),
        (512, "icon_512x512.png"),
        (1024, "icon_512x512@2x.png"),
    ]
    for size, name in specs:
        img = base.resize((size, size), Image.LANCZOS)
        img.save(iconset / name, format="PNG")

    subprocess.run(
        ["iconutil", "-c", "icns", str(iconset), "-o", str(OUT_ICNS)],
        check=True,
    )
    print(f"OK → {OUT_ICNS}  ({OUT_ICNS.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    build_icns()
