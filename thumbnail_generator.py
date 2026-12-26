"""High-CTR 1280x720 YouTube thumbnail generator for FuzzuTech."""

from __future__ import annotations

from pathlib import Path
import random
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

import config


def _pick_flow_background(w: int, h: int) -> Image.Image | None:
    """Pick a universal royalty-free image from assets/flow_backgrounds/ if available."""
    imgs = [p for p in config.FLOW_BG_DIR.glob("*") if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}]
    if not imgs:
        return None
    chosen = random.choice(imgs)
    bg = Image.open(chosen).convert("RGBA")
    bg = ImageOps.fit(bg, (w, h), method=Image.Resampling.LANCZOS)
    # Darken slightly so FuzzuTech bold headlines always pop
    dark = Image.new("RGBA", (w, h), (2, 11, 31, 130))
    return Image.alpha_composite(bg, dark)


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibrib.ttf" if bold else r"C:\Windows\Fonts\calibri.ttf",
        r"C:\Windows\Fonts\consolab.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for w in words:
        trial = f"{current} {w}".strip()
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = w
    if current:
        lines.append(current)
    return lines


def _smart_thumbnail_headline(plan: dict[str, Any]) -> str:
    """Create a punchy, unique, high-CTR 2-4 word headline tailored to the topic."""
    title = str((plan.get("source_topic") or {}).get("title") or plan.get("video_title") or "").lower()
    if "agent" in title:
        return "BUILD AI AGENT"
    if "flutter" in title and "ai" in title:
        return "FLUTTER + AI APP"
    if "flutter" in title:
        return "FLUTTER PRO APP"
    if any(k in title for k in ("hack", "cyber", "security", "phishing", "scam", "password")):
        return "CYBER HACK LAB"
    if "automation" in title or "automate" in title:
        return "AUTO BOT 2026"
    if "python" in title:
        return "PYTHON PROJECT"
    return str(plan.get("thumbnail_headline") or "BUILD THIS NOW").upper()


def generate_thumbnail(plan: dict[str, Any], out_path: Path) -> Path:
    """Create a polished, high-CTR 1280x720 clickable YouTube thumbnail."""
    w, h = 1280, 720
    # Use universal Google Flow background from assets/flow_backgrounds/ if present, else FuzzuTech gradient
    flow_bg = _pick_flow_background(w, h)
    if flow_bg is not None:
        img = flow_bg
        draw = ImageDraw.Draw(img, "RGBA")
    else:
        img = Image.new("RGBA", (w, h), config.THEME["bg_dark"] + (255,))
        draw = ImageDraw.Draw(img, "RGBA")

        # Smooth vertical gradient base
        top = config.THEME["bg_dark"]
        bottom = config.THEME["bg_mid"]
        for y in range(h):
            t = y / (h - 1)
            color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)) + (255,)
            draw.line([(0, y), (w, y)], fill=color)

        # Ambient neon glow blobs
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gdraw = ImageDraw.Draw(glow)
        gdraw.ellipse((-120, -140, 560, 520), fill=config.THEME["accent_purple"] + (95,))
        gdraw.ellipse((780, 180, 1460, 860), fill=config.THEME["accent_cyan"] + (105,))
        glow = glow.filter(ImageFilter.GaussianBlur(110))
        img = Image.alpha_composite(img, glow)
        draw = ImageDraw.Draw(img, "RGBA")

    # Subtle cyber grid
    for x in range(0, w, 64):
        draw.line([(x, 0), (x, h)], fill=(255, 255, 255, 14), width=1)
    for y in range(0, h, 64):
        draw.line([(0, y), (w, y)], fill=(255, 255, 255, 14), width=1)

    # Decorative right-side floating code terminal card
    card = (740, 145, 1215, 575)
    draw.rounded_rectangle(card, radius=24, fill=(11, 18, 36, 230), outline=config.THEME["accent_cyan"] + (180,), width=3)
    draw.rounded_rectangle((740, 145, 1215, 200), radius=24, fill=(22, 34, 64, 240))
    draw.rectangle((740, 175, 1215, 200), fill=(22, 34, 64, 240))
    # Window dots
    for idx, dot_color in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        cx = 776 + idx * 28
        draw.ellipse((cx - 8, 165, cx + 8, 181), fill=dot_color + (255,))

    mono = _load_font(24, bold=True)
    code_lines = [
        ("fuzzutech.py", config.THEME["text_muted"]),
        ("", config.THEME["text_muted"]),
        (">>> analyze_channel()", config.THEME["accent_cyan"]),
        (">>> find_trends()", config.THEME["accent_green"]),
        (">>> generate_video()", config.THEME["accent_amber"]),
        (">>> upload_viral()", config.THEME["accent_purple"]),
        ("", config.THEME["text_muted"]),
        ("STATUS: READY [OK]", config.THEME["accent_green"]),
    ]
    cy = 225
    for line, col in code_lines:
        draw.text((774, cy), line, font=mono, fill=col + (255,))
        cy += 42

    # Brand badge (top-left)
    badge_font = _load_font(28, bold=True)
    draw.rounded_rectangle((62, 62, 370, 122), radius=30, fill=config.THEME["accent_cyan"] + (255,))
    draw.text((92, 74), f"{config.CHANNEL_NAME.upper()}  •  PRO", font=badge_font, fill=(8, 13, 28, 255))

    # Main giant headline (unique, high-CTR 2-tone WHITE + YELLOW with dark outline stroke)
    headline = _smart_thumbnail_headline(plan)
    headline_font = _load_font(94, bold=True)
    lines = _wrap_text(draw, headline, headline_font, max_width=660)[:3]

    y = 185
    for idx, line in enumerate(lines):
        # Crisp dark stroke + shadow for max mobile CTR
        draw.text((66, y + 8), line, font=headline_font, fill=(0, 0, 0, 210))
        color = config.THEME["accent_amber"] if idx == len(lines) - 1 else config.THEME["text_primary"]
        draw.text((60, y), line, font=headline_font, fill=color + (255,), stroke_width=4, stroke_fill=(2, 11, 31, 255))
        y += 108

    # High-CTR corner "4K • FREE CODE" sticker badge
    stk_font = _load_font(26, bold=True)
    draw.rounded_rectangle((1010, 48, 1236, 102), radius=14, fill=(220, 38, 38, 255), outline=(255, 255, 255, 220), width=2)
    draw.text((1034, 60), "4K • FREE CODE", font=stk_font, fill=(255, 255, 255, 255))

    # Subtext pill
    subtext = str(plan.get("thumbnail_subtext") or "PYTHON • AI • CODING").upper()
    sub_font = _load_font(30, bold=True)
    bbox = draw.textbbox((0, 0), subtext, font=sub_font)
    pill_w = (bbox[2] - bbox[0]) + 56
    pill_y = max(y + 30, 520)
    draw.rounded_rectangle(
        (60, pill_y, 60 + pill_w, pill_y + 66),
        radius=16,
        fill=config.THEME["accent_purple"] + (235,),
        outline=(255, 255, 255, 90),
        width=2,
    )
    draw.text((88, pill_y + 15), subtext, font=sub_font, fill=(255, 255, 255, 255))

    # Bottom accent bar
    draw.rectangle((0, h - 14, w, h), fill=config.THEME["accent_cyan"] + (255,))
    draw.rectangle((w // 2, h - 14, w, h), fill=config.THEME["accent_purple"] + (255,))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out_path, format="JPEG", quality=94)
    return out_path
