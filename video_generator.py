"""Upgraded Attractive Automated Video Generator for FuzzuTech.

Features:
- Neural Hindi/Hinglish voiceover per scene with retry + Indian voice fallback (edge-tts, FREE)
- Cyber-dark glassmorphic slides with syntax-colored VS Code terminal window
- Smooth FFmpeg xfade transitions between scenes (slideleft, smoothup, wipeleft, fadeblack, circleopen)
- Dynamic alternating Ken Burns zoom-in / zoom-out motion + vignette + color punch
- Phrase-by-phrase DYNAMIC changing burned-in subtitles (styled ASS captions!)
- Royalty-free synthesized ambient tech BGM mixed cleanly under voiceover
"""

from __future__ import annotations

import asyncio
from pathlib import Path
import re
import subprocess
from typing import Any

import edge_tts
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

import config

XFADE_TRANSITIONS = ["slideleft", "circleopen", "smoothup", "wipeleft", "radial", "pixelize", "fadeblack", "slideright"]
CODE_KEYWORDS = {
    "def", "class", "import", "from", "return", "if", "else", "elif", "for", "in",
    "while", "try", "except", "async", "await", "final", "const", "void", "bool",
    "true", "false", "True", "False", "None", "Widget", "override", "with", "as",
}


def _load_font(size: int, bold: bool = True, mono: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if mono:
        candidates = [
            r"C:\Windows\Fonts\consolab.ttf",
            r"C:\Windows\Fonts\consola.ttf",
            r"C:\Windows\Fonts\courbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        ]
    else:
        candidates = [
            r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\calibrib.ttf" if bold else r"C:\Windows\Fonts\calibri.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    for p in candidates:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in text.split("\n"):
        if not paragraph.strip():
            lines.append("")
            continue
        words = paragraph.split()
        current = ""
        for word in words:
            trial = f"{current} {word}".strip()
            bbox = draw.textbbox((0, 0), trial, font=font)
            if bbox[2] - bbox[0] <= max_width or not current:
                current = trial
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
    return lines


def _format_srt_time(seconds: float) -> str:
    ms = int(round((seconds - int(seconds)) * 1000))
    total = int(seconds)
    return f"{total // 3600:02d}:{(total // 60) % 60:02d}:{total % 60:02d},{ms:03d}"


def _format_ass_time(seconds: float) -> str:
    cs = int(round((seconds - int(seconds)) * 100))
    total = int(seconds)
    if cs >= 100:
        cs -= 100
        total += 1
    return f"{total // 3600}:{(total // 60) % 60:02d}:{total % 60:02d}.{cs:02d}"


def _chunk_narration(text: str, words_per_chunk: int = 5) -> list[str]:
    """Break narration into punchy changing subtitle phrases."""
    words = text.split()
    if not words:
        return []
    chunks = []
    for i in range(0, len(words), words_per_chunk):
        chunks.append(" ".join(words[i : i + words_per_chunk]))
    return chunks


def _escape_ass_path(path: Path) -> str:
    """Escape Windows path for FFmpeg libass subtitles filter."""
    posix = path.resolve().as_posix()
    return posix.replace(":", r"\:").replace("'", r"\'")


def _probe_duration(media_path: Path) -> float:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(media_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return max(2.0, float(proc.stdout.strip()))


async def _synthesize_tts(text: str, out_mp3: Path, voice: str, rate: str) -> None:
    voices_to_try = [voice]
    for fallback in ("en-IN-PrabhatNeural", "hi-IN-SwaraNeural", "en-US-AndrewNeural"):
        if fallback not in voices_to_try:
            voices_to_try.append(fallback)

    last_err: Exception | None = None
    for candidate in voices_to_try:
        for attempt in range(3):
            try:
                if out_mp3.exists():
                    out_mp3.unlink()
                communicate = edge_tts.Communicate(text=text, voice=candidate, rate=rate)
                await communicate.save(str(out_mp3))
                if out_mp3.exists() and out_mp3.stat().st_size > 1000:
                    return
            except Exception as exc:
                last_err = exc
                await asyncio.sleep(1.2 * (attempt + 1))
    raise RuntimeError(f"TTS failed after retries for voices {voices_to_try}: {last_err}")


def _draw_syntax_line(draw: ImageDraw.ImageDraw, x: int, y: int, line: str, font: ImageFont.ImageFont) -> None:
    """Draw a single code line with clean VS Code style syntax colors."""
    stripped = line.lstrip()
    if stripped.startswith("#") or stripped.startswith("//"):
        draw.text((x, y), line, font=font, fill=(130, 150, 180, 255))
        return

    # Tokenize keeping whitespace & quoted strings
    tokens = re.findall(r"'[^']*'|\"[^\"]*\"|\s+|[A-Za-z_][A-Za-z0-9_]*|.", line)
    cx = x
    for tok in tokens:
        if (tok.startswith("'") and tok.endswith("'")) or (tok.startswith('"') and tok.endswith('"')):
            color = config.THEME["accent_amber"]
        elif tok in CODE_KEYWORDS:
            color = config.THEME["accent_cyan"]
        elif tok in ("(", ")", "{", "}", "[", "]", ":", "=", "+", "-", "*", "/"):
            color = (220, 232, 255)
        elif re.match(r"^[0-9]+$", tok):
            color = (255, 145, 100)
        elif stripped.startswith(">") or stripped.startswith("$") or stripped.startswith("pip ") or stripped.startswith("python "):
            color = config.THEME["accent_green"]
        else:
            color = config.THEME["text_primary"]

        draw.text((cx, y), tok, font=font, fill=color + (255,))
        bbox = draw.textbbox((0, 0), tok, font=font)
        cx += max(0, bbox[2] - bbox[0])


def _render_slide_frame(
    scene: dict[str, Any],
    scene_idx: int,
    total_scenes: int,
    width: int,
    height: int,
    out_png: Path,
) -> Path:
    """Render vibrant multi-theme slide matching FuzzuTech's real top YouTube videos."""
    is_vertical = height > width

    # Rotating scene palettes sampled directly from @fuzzutech's real top thumbnails:
    # 0: Signature Navy + Electric Blue + Bright Yellow (10 Python Projects / Password Manager)
    # 1: Royal Blue -> Vibrant Purple/Magenta gradient (Flutter + MySQL Auth App)
    # 2: Clean Light Contrast Card on Royal Blue BG (breaks dark monotony like Login UI mockup!)
    # 3: Deep Midnight Blue + Electric Cyan + Terminal Green
    scene_themes = [
        {
            "bg_top": (3, 16, 42),
            "bg_bot": (11, 52, 120),
            "glow_1": (29, 138, 255),
            "glow_2": (255, 214, 0),
            "card_bg": (9, 22, 52, 240),
            "accent": (255, 214, 0),
            "secondary": (29, 138, 255),
            "title_color": (255, 255, 255),
            "bullet_bg": (18, 42, 92, 255),
            "bullet_outline": (56, 130, 246, 255),
            "bullet_text": (255, 255, 255),
            "grid_col": (30, 58, 110, 255),
            "is_light_card": False,
        },
        {
            "bg_top": (12, 34, 152),
            "bg_bot": (106, 18, 146),
            "glow_1": (0, 174, 255),
            "glow_2": (214, 48, 255),
            "card_bg": (18, 26, 72, 232),
            "accent": (0, 212, 255),
            "secondary": (255, 214, 0),
            "title_color": (255, 255, 255),
            "bullet_bg": (34, 44, 112, 255),
            "bullet_outline": (104, 146, 255, 255),
            "bullet_text": (255, 255, 255),
            "grid_col": (66, 76, 150, 255),
            "is_light_card": False,
        },
        {
            "bg_top": (10, 58, 168),
            "bg_bot": (54, 18, 138),
            "glow_1": (0, 212, 255),
            "glow_2": (255, 214, 0),
            "card_bg": (246, 249, 255, 252),  # Crisp clean WHITE card (not dark!)
            "accent": (10, 108, 255),
            "secondary": (255, 196, 0),
            "title_color": (10, 24, 58),
            "bullet_bg": (228, 238, 255, 255),
            "bullet_outline": (122, 164, 242, 255),
            "bullet_text": (12, 28, 64),
            "grid_col": (42, 86, 178, 255),
            "is_light_card": True,
        },
        {
            "bg_top": (4, 18, 46),
            "bg_bot": (8, 56, 98),
            "glow_1": (16, 185, 129),
            "glow_2": (29, 138, 255),
            "card_bg": (8, 24, 48, 242),
            "accent": (16, 185, 129),
            "secondary": (255, 214, 0),
            "title_color": (255, 255, 255),
            "bullet_bg": (16, 44, 76, 255),
            "bullet_outline": (45, 160, 145, 255),
            "bullet_text": (255, 255, 255),
            "grid_col": (24, 62, 98, 255),
            "is_light_card": False,
        },
    ]
    # Hash headline so EVERY video starts with a DIFFERENT vibrant theme & background on the channel grid!
    import hashlib
    theme_seed = int(hashlib.md5(str(scene.get("headline", "")).encode("utf-8")).hexdigest()[:6], 16)
    th = scene_themes[(theme_seed + scene_idx) % len(scene_themes)]
    primary = th["accent"]
    secondary = th["secondary"]

    # Auto-use universal Google Flow masterpiece backgrounds if dropped in assets/flow_backgrounds/
    flow_imgs = sorted(
        p for p in config.FLOW_BG_DIR.glob("*") if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
    )
    if flow_imgs:
        chosen = flow_imgs[(theme_seed + scene_idx) % len(flow_imgs)]
        bg_raw = Image.open(chosen).convert("RGBA")
        img = ImageOps.fit(bg_raw, (width, height), method=Image.Resampling.LANCZOS)
        # Subtle tint overlay for crystal-clear readability
        tint_alpha = 90 if th["is_light_card"] else 120
        tint = Image.new("RGBA", (width, height), th["bg_top"] + (tint_alpha,))
        img = Image.alpha_composite(img, tint)
        draw = ImageDraw.Draw(img, "RGBA")
    else:
        img = Image.new("RGBA", (width, height), th["bg_top"] + (255,))
        draw = ImageDraw.Draw(img, "RGBA")

        # Smooth vibrant gradient background
        top = th["bg_top"]
        bottom = th["bg_bot"]
        for y in range(height):
            t = y / max(1, height - 1)
            col = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)) + (255,)
            draw.line([(0, y), (width, y)], fill=col)

        glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        gdraw = ImageDraw.Draw(glow)
        gdraw.ellipse((-width // 4, -height // 8, width // 2, height // 2), fill=th["glow_1"] + (96,))
        gdraw.ellipse((width // 2, height // 2, width + width // 3, height + height // 4), fill=th["glow_2"] + (86,))
        glow = glow.filter(ImageFilter.GaussianBlur(120 if is_vertical else 140))
        img = Image.alpha_composite(img, glow)
        draw = ImageDraw.Draw(img, "RGBA")

    # Subtle branded grid
    step = 72
    grid_col = th["grid_col"]
    for x in range(0, width, step):
        draw.line([(x, 0), (x, height)], fill=grid_col, width=1)
    for y in range(0, height, step):
        draw.line([(0, y), (width, y)], fill=grid_col, width=1)

    pad_x = 70 if is_vertical else 96
    top_bar_y = 62 if is_vertical else 44

    # Story progress bar
    gap = 10
    bar_total_w = width - 2 * pad_x
    seg_w = (bar_total_w - gap * (total_scenes - 1)) // total_scenes
    for i in range(total_scenes):
        x0 = pad_x + i * (seg_w + gap)
        fill = primary + (255,) if i <= scene_idx else (255, 255, 255, 80)
        draw.rounded_rectangle((x0, top_bar_y, x0 + seg_w, top_bar_y + 10), radius=5, fill=fill)

    # Header brand + badge
    brand_font = _load_font(28 if is_vertical else 24, bold=True)
    header_y = top_bar_y + 34
    draw.text(
        (pad_x, header_y),
        f"{config.CHANNEL_NAME.upper()}  •  {config.CHANNEL_HANDLE}",
        font=brand_font,
        fill=(235, 245, 255, 255),
    )

    badge_text = str(scene.get("badge") or f"STEP {scene_idx + 1}").upper()
    badge_font = _load_font(26 if is_vertical else 22, bold=True)
    bb = draw.textbbox((0, 0), badge_text, font=badge_font)
    bw = (bb[2] - bb[0]) + 46
    bh = 48 if is_vertical else 42
    bx0 = width - pad_x - bw
    badge_text_col = (255, 255, 255, 255) if th["is_light_card"] else (8, 13, 28, 255)
    draw.rounded_rectangle((bx0, header_y - 6, bx0 + bw, header_y - 6 + bh), radius=bh // 2, fill=primary + (255,))
    draw.text((bx0 + 23, header_y + (2 if is_vertical else 1)), badge_text, font=badge_font, fill=badge_text_col)

    # Special VIRAL FULL-BLEED COVER SLIDE for Shorts (makes every Short thumbnail on the grid 100% unique & clickable!)
    if is_vertical and scene.get("is_cover"):
        overlay_top = Image.new("RGBA", (width, height), (2, 10, 28, 120))
        img = Image.alpha_composite(img, overlay_top)
        draw = ImageDraw.Draw(img, "RGBA")

        # Giant red/amber top badge
        badge_text = str(scene.get("badge") or "MUST KNOW").upper()
        bf = _load_font(44, bold=True)
        bb = draw.textbbox((0, 0), badge_text, font=bf)
        bw = (bb[2] - bb[0]) + 72
        bx = (width - bw) // 2
        draw.rounded_rectangle((bx, 310, bx + bw, 398), radius=24, fill=(220, 38, 38, 255), outline=(255, 255, 255, 240), width=4)
        draw.text((bx + 36, 326), badge_text, font=bf, fill=(255, 255, 255, 255))

        # MASSIVE 2-tone stacked cover headline (WHITE + BRIGHT YELLOW #FFD600) — auto-fit so text NEVER clips!
        cover_top = str(scene.get("headline") or "PYTHON HACK").upper()
        cover_bot = str(scene.get("sub_headline") or "WATCH NOW").upper()
        max_text_w = width - 150
        def _fit_cover_font(text_str: str, start_size: int = 112) -> ImageFont.ImageFont:
            sz = start_size
            while sz >= 56:
                f = _load_font(sz, bold=True)
                lines_try = _wrap_text(draw, text_str, f, max_text_w)
                if len(lines_try) <= 2 and all((draw.textbbox((0, 0), ln, font=f)[2] - draw.textbbox((0, 0), ln, font=f)[0]) <= max_text_w for ln in lines_try):
                    return f
                sz -= 8
            return _load_font(56, bold=True)

        f_top = _fit_cover_font(cover_top, 110)
        f_bot = _fit_cover_font(cover_bot, 102)
        cy = 480
        for txt, col, fnt in ((cover_top, (255, 255, 255), f_top), (cover_bot, (255, 214, 0), f_bot)):
            line_h = int((fnt.size if hasattr(fnt, "size") else 96) * 1.2)
            for line in _wrap_text(draw, txt, fnt, max_text_w)[:2]:
                lb = draw.textbbox((0, 0), line, font=fnt)
                lx = (width - (lb[2] - lb[0])) // 2
                draw.text((lx + 6, cy + 8), line, font=fnt, fill=(0, 0, 0, 220))
                draw.text((lx, cy), line, font=fnt, fill=col + (255,), stroke_width=7, stroke_fill=(2, 11, 31, 255))
                cy += line_h
            cy += 24

        # Glowing bottom pill matching FuzzuTech brand
        pill_txt = "FREE CODE • GITHUB • @FUZZUTECH"
        pf = _load_font(36, bold=True)
        pb = draw.textbbox((0, 0), pill_txt, font=pf)
        pw = (pb[2] - pb[0]) + 72
        px = (width - pw) // 2
        draw.rounded_rectangle((px, cy + 80, px + pw, cy + 168), radius=44, fill=(10, 108, 255, 255), outline=(255, 255, 255, 220), width=4)
        draw.text((px + 36, cy + 102), pill_txt, font=pf, fill=(255, 255, 255, 255))

        out_png.parent.mkdir(parents=True, exist_ok=True)
        img.convert("RGB").save(out_png, format="PNG")
        return out_png

    # Main content card (alternates rich dark navy & crisp WHITE card!)
    card_top = 220 if is_vertical else 142
    card_bottom = height - 360 if is_vertical else height - 185
    draw.rounded_rectangle(
        (pad_x, card_top, width - pad_x, card_bottom),
        radius=32,
        fill=th["card_bg"],
        outline=primary + (220,),
        width=4,
    )

    code = str(scene.get("code") or "").strip()
    inner_x = pad_x + (54 if is_vertical else 58)
    inner_w = (width - pad_x) - inner_x - (54 if is_vertical else 58)
    cursor_y = card_top + (58 if is_vertical else 44)

    # Headline (high-CTR white/dark-navy)
    headline = str(scene.get("headline") or "").strip()
    h_font = _load_font(66 if is_vertical else 54, bold=True)
    h_lines = _wrap_text(draw, headline, h_font, inner_w)[:2]
    for line in h_lines:
        if not th["is_light_card"]:
            draw.text((inner_x + 3, cursor_y + 4), line, font=h_font, fill=(0, 0, 0, 175))
        draw.text((inner_x, cursor_y), line, font=h_font, fill=th["title_color"] + (255,))
        cursor_y += 80 if is_vertical else 66

    cursor_y += 14
    draw.rounded_rectangle((inner_x, cursor_y, inner_x + 170, cursor_y + 8), radius=4, fill=primary + (255,))
    cursor_y += 38

    bullets = [str(b).strip() for b in (scene.get("bullets") or []) if str(b).strip()]

    # Horizontal 16:9 split layout when scene has code (looks like a pro coding tutorial!)
    if not is_vertical and code:
        left_w = int(inner_w * 0.41)
        right_x = inner_x + left_w + 42
        right_w = inner_w - left_w - 42

        by = cursor_y
        b_font = _load_font(28, bold=True)
        for bi, bullet in enumerate(bullets[:4]):
            b_lines = _wrap_text(draw, bullet, b_font, left_w - 72)[:2]
            bh_box = len(b_lines) * 38 + 30
            draw.rounded_rectangle(
                (inner_x, by, inner_x + left_w, by + bh_box),
                radius=16, fill=th["bullet_bg"], outline=th["bullet_outline"], width=2
            )
            # Signature FuzzuTech circular numbered badge
            num_cx = inner_x + 30
            num_cy = by + bh_box // 2
            draw.ellipse((num_cx - 18, num_cy - 18, num_cx + 18, num_cy + 18), fill=primary + (255,))
            nf = _load_font(20, bold=True)
            draw.text((num_cx - 6, num_cy - 12), str(bi + 1), font=nf, fill=badge_text_col)

            ty = by + 14
            for bl in b_lines:
                draw.text((inner_x + 62, ty), bl, font=b_font, fill=th["bullet_text"] + (255,))
                ty += 38
            by += bh_box + 18

        # VS Code Terminal Card on right (always crisp dark editor contrast)
        term_y = cursor_y
        term_h = max(320, card_bottom - term_y - 42)
        draw.rounded_rectangle(
            (right_x, term_y, right_x + right_w, term_y + term_h),
            radius=20, fill=(7, 13, 28, 255), outline=secondary + (220,), width=3
        )
        draw.rounded_rectangle((right_x, term_y, right_x + right_w, term_y + 44), radius=20, fill=(18, 32, 66, 255))
        draw.rectangle((right_x, term_y + 22, right_x + right_w, term_y + 44), fill=(18, 32, 66, 255))
        for idx, dc in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
            cx = right_x + 28 + idx * 24
            draw.ellipse((cx - 6, term_y + 16, cx + 6, term_y + 28), fill=dc + (255,))

        file_label = str(scene.get("filename") or "main.py")
        fl_font = _load_font(18, mono=True)
        draw.text((right_x + 110, term_y + 13), file_label, font=fl_font, fill=(186, 208, 240, 255))

        c_font = _load_font(22, mono=True)
        cy = term_y + 62
        for cline in code.splitlines()[:11]:
            if cy > term_y + term_h - 32:
                break
            _draw_syntax_line(draw, right_x + 24, cy, cline[:52], c_font)
            cy += 31
    else:
        b_font = _load_font(38 if is_vertical else 34, bold=True)
        for bi, bullet in enumerate(bullets[:4]):
            b_lines = _wrap_text(draw, bullet, b_font, inner_w - 86)[:2]
            box_h = len(b_lines) * (50 if is_vertical else 44) + 34
            draw.rounded_rectangle(
                (inner_x, cursor_y, inner_x + inner_w, cursor_y + box_h),
                radius=18, fill=th["bullet_bg"], outline=th["bullet_outline"], width=2
            )
            num_cx = inner_x + 36
            num_cy = cursor_y + box_h // 2
            draw.ellipse((num_cx - 20, num_cy - 20, num_cx + 20, num_cy + 20), fill=primary + (255,))
            nf = _load_font(24, bold=True)
            draw.text((num_cx - 7, num_cy - 14), str(bi + 1), font=nf, fill=badge_text_col)

            ty = cursor_y + 16
            for bl in b_lines:
                draw.text((inner_x + 74, ty), bl, font=b_font, fill=th["bullet_text"] + (255,))
                ty += 50 if is_vertical else 44
            cursor_y += box_h + (22 if is_vertical else 20)

        if code and cursor_y < card_bottom - 200:
            cursor_y += 14
            term_h = min(card_bottom - cursor_y - 36, 380)
            draw.rounded_rectangle(
                (inner_x, cursor_y, inner_x + inner_w, cursor_y + term_h),
                radius=20, fill=(7, 13, 28, 255), outline=secondary + (220,), width=3
            )
            draw.rounded_rectangle((inner_x, cursor_y, inner_x + inner_w, cursor_y + 44), radius=20, fill=(18, 32, 66, 255))
            draw.rectangle((inner_x, cursor_y + 22, inner_x + inner_w, cursor_y + 44), fill=(18, 32, 66, 255))
            for idx, dc in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
                cx = inner_x + 28 + idx * 24
                draw.ellipse((cx - 7, cursor_y + 15, cx + 7, cursor_y + 29), fill=dc + (255,))

            c_font = _load_font(27, mono=True)
            cy = cursor_y + 62
            for cline in code.splitlines()[:7]:
                if cy > cursor_y + term_h - 32:
                    break
                _draw_syntax_line(draw, inner_x + 24, cy, cline[:44], c_font)
                cy += 40

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out_png, format="PNG")
    return out_png


def _generate_ambient_bgm(out_wav: Path, duration_sec: float, bgm_profile: dict[str, Any]) -> Path:
    f1, f2, f3 = bgm_profile.get("chord_freqs", [110.0, 164.81, 220.0])
    pulse = bgm_profile.get("pulse_hz", 1.5)
    expr = (
        f"0.045*sin(2*PI*{f1}*t)*(0.65+0.35*sin(2*PI*{pulse}*t))"
        f"+0.030*sin(2*PI*{f2}*t)*(0.6+0.4*cos(2*PI*{pulse/2}*t))"
        f"+0.022*sin(2*PI*{f3}*t)*(0.7+0.3*sin(2*PI*{pulse*2}*t))"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", f"aevalsrc='{expr}':s=44100:d={duration_sec:.2f}",
            "-af", f"lowpass=f=900,afade=t=in:st=0:d=1.2,afade=t=out:st={max(0.5, duration_sec - 2.0):.2f}:d=2.0",
            str(out_wav),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return out_wav


def _ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _draw_traced_rounded_border(
    draw: ImageDraw.ImageDraw,
    rect: tuple[int, int, int, int],
    progress: float,
    color: tuple[int, int, int, int],
    width: int = 8,
) -> None:
    """Draw/trace a yellow border progressively around all 4 sides of the card."""
    x0, y0, x1, y1 = rect
    w = max(1, x1 - x0)
    h = max(1, y1 - y0)
    perim = 2 * (w + h)
    rem = perim * max(0.0, min(1.0, progress))
    # Top edge (L -> R)
    seg = min(rem, w)
    if seg > 0:
        draw.line([(x0, y0), (x0 + seg, y0)], fill=color, width=width)
    rem -= seg
    # Right edge (T -> B)
    seg = min(rem, h)
    if seg > 0:
        draw.line([(x1, y0), (x1, y0 + seg)], fill=color, width=width)
    rem -= seg
    # Bottom edge (R -> L)
    seg = min(rem, w)
    if seg > 0:
        draw.line([(x1, y1), (x1 - seg, y1)], fill=color, width=width)
    rem -= seg
    # Left edge (B -> T)
    seg = min(rem, h)
    if seg > 0:
        draw.line([(x0, y1), (x0, y1 - seg)], fill=color, width=width)


def _draw_pointer_cursor(draw: ImageDraw.ImageDraw, x: int, y: int, clicked: bool = False) -> None:
    """Draw a crisp white arrow cursor with dark outline + optional click ripple."""
    if clicked:
        draw.ellipse((x - 36, y - 36, x + 36, y + 36), outline=(255, 214, 0, 220), width=5)
        draw.ellipse((x - 56, y - 56, x + 56, y + 56), outline=(0, 229, 255, 160), width=3)
    pts = [
        (x, y),
        (x, y + 54),
        (x + 15, y + 40),
        (x + 28, y + 62),
        (x + 39, y + 56),
        (x + 26, y + 34),
        (x + 44, y + 32),
    ]
    draw.polygon(pts, fill=(255, 255, 255, 255), outline=(2, 11, 31, 255))


def _render_animated_cta_scene(
    scene: dict[str, Any],
    scene_idx: int,
    total_scenes: int,
    duration_sec: float,
    width: int,
    height: int,
    out_mp4: Path,
    fps: int = 30,
) -> Path:
    """Motion-graphics 30fps CTA scene:
    - Card zoom-in + clockwise traced yellow border (0.0s - 0.8s)
    - 'Comment CODE!' pop-up + wiggle/shake (0.3s - 1.2s)
    - 2 action boxes slide-up one by one + pulsing yellow number circles (1, 2)
    - Animated bottom comment box typing 'CODE' + gliding cursor clicking Send!
    """
    import math

    total_frames = max(1, int(round(duration_sec * fps)))
    bg_base = Image.new("RGBA", (width, height), (3, 14, 38, 255))
    bdraw = ImageDraw.Draw(bg_base, "RGBA")
    flow_imgs = sorted(
        p for p in config.FLOW_BG_DIR.glob("*") if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
    )
    if flow_imgs:
        raw = Image.open(flow_imgs[scene_idx % len(flow_imgs)]).convert("RGBA")
        bg_base = ImageOps.fit(raw, (width, height), method=Image.Resampling.LANCZOS)
        tint = Image.new("RGBA", (width, height), (3, 14, 38, 145))
        bg_base = Image.alpha_composite(bg_base, tint)
        bdraw = ImageDraw.Draw(bg_base, "RGBA")

    # Subtle grid & story progress bar
    for gx in range(0, width, 72):
        bdraw.line([(gx, 0), (gx, height)], fill=(28, 52, 98, 160), width=1)
    for gy in range(0, height, 72):
        bdraw.line([(0, gy), (width, gy)], fill=(28, 52, 98, 160), width=1)

    pad_x = 70
    top_bar_y = 62
    gap = 10
    seg_w = (width - 2 * pad_x - gap * (total_scenes - 1)) // total_scenes
    for i in range(total_scenes):
        x0 = pad_x + i * (seg_w + gap)
        bdraw.rounded_rectangle((x0, top_bar_y, x0 + seg_w, top_bar_y + 10), radius=5, fill=(255, 214, 0, 255))

    brand_font = _load_font(28, bold=True)
    bdraw.text((pad_x, top_bar_y + 34), f"{config.CHANNEL_NAME.upper()}  •  {config.CHANNEL_HANDLE}", font=brand_font, fill=(230, 242, 255, 255))
    cta_badge_f = _load_font(26, bold=True)
    bdraw.rounded_rectangle((width - pad_x - 160, top_bar_y + 28, width - pad_x, top_bar_y + 76), radius=24, fill=(255, 214, 0, 255))
    bdraw.text((width - pad_x - 108, top_bar_y + 36), "CTA", font=cta_badge_f, fill=(2, 11, 31, 255))

    heading_text = str(scene.get("headline") or "Comment CODE!").strip()
    bullets = [str(b).strip() for b in (scene.get("bullets") or []) if str(b).strip()]
    box_labels = [
        bullets[0] if len(bullets) > 0 else "GitHub: fuzzutechsolution/yt",
        bullets[1] if len(bullets) > 1 else "Subscribe @fuzzutech Daily!",
    ]

    # Target geometry for final card
    cx, cy = width // 2, 760
    card_w, card_h = width - 140, 1080
    base_heading_font = _load_font(78, bold=True)
    box_font = _load_font(38, bold=True)
    num_font = _load_font(34, bold=True)
    comment_font = _load_font(42, bold=True)
    small_font = _load_font(26, bold=True)
    send_font = _load_font(34, bold=True)

    proc = subprocess.Popen(
        [
            "ffmpeg", "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{width}x{height}", "-pix_fmt", "rgb24", "-r", str(fps),
            "-i", "-",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-pix_fmt", "yuv420p",
            str(out_mp4),
        ],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    try:
        for f_idx in range(total_frames):
            t = f_idx / fps
            frame = bg_base.copy()
            draw = ImageDraw.Draw(frame, "RGBA")

            # 1) Dark card ZOOM-IN (0.0s -> 0.55s) + clockwise YELLOW BORDER TRACE (0.0s -> 0.9s)
            z_prog = _ease_out_cubic(t / 0.55)
            scale = 0.72 + 0.28 * z_prog
            cur_w, cur_h = int(card_w * scale), int(card_h * scale)
            x0, y0 = cx - cur_w // 2, cy - cur_h // 2
            x1, y1 = x0 + cur_w, y0 + cur_h
            draw.rounded_rectangle((x0, y0, x1, y1), radius=34, fill=(8, 18, 42, 240))

            border_prog = _ease_out_cubic(t / 0.95)
            _draw_traced_rounded_border(draw, (x0, y0, x1, y1), border_prog, (255, 214, 0, 255), width=8)

            # 2) 'Comment CODE!' POP-UP + WIGGLE/SHAKE (starts at 0.30s)
            if t >= 0.30:
                ht = t - 0.30
                pop = _ease_out_cubic(ht / 0.30)
                wiggle_x = int(math.sin(ht * 28.0) * 14 * math.exp(-ht * 2.4))
                wiggle_y = int((1.0 - pop) * 55)
                hx = x0 + 60 + wiggle_x
                hy = y0 + 78 + wiggle_y
                draw.text((hx + 4, hy + 5), heading_text, font=base_heading_font, fill=(0, 0, 0, 200))
                draw.text((hx, hy), heading_text, font=base_heading_font, fill=(255, 255, 255, 255))
                draw.rounded_rectangle((hx, hy + 96, hx + int(220 * pop), hy + 106), radius=5, fill=(255, 214, 0, 255))

            # 3) Two Action Boxes SLIDE-UP one by one + PULSING yellow circles (1, 2)
            box_starts = [0.65, 1.15]
            for bi, label in enumerate(box_labels):
                if t < box_starts[bi]:
                    continue
                bt = t - box_starts[bi]
                slide = _ease_out_cubic(bt / 0.45)
                slide_off = int((1.0 - slide) * 120)
                bx0, bx1 = x0 + 54, x1 - 54
                by0 = y0 + 250 + bi * 170 + slide_off
                by1 = by0 + 132
                draw.rounded_rectangle((bx0, by0, bx1, by1), radius=22, fill=(18, 40, 88, 255), outline=(66, 134, 246, 255), width=3)

                # Pulsing yellow number circle
                pulse = 1.0 + 0.14 * math.sin(t * 7.5 + bi * 1.5)
                pr = int(32 * pulse)
                pcx, pcy = bx0 + 56, (by0 + by1) // 2
                draw.ellipse((pcx - pr, pcy - pr, pcx + pr, pcy + pr), fill=(255, 214, 0, 255))
                draw.text((pcx - 10, pcy - 20), str(bi + 1), font=num_font, fill=(2, 11, 31, 255))

                b_lines = _wrap_text(draw, label, box_font, (bx1 - bx0) - 135)[:2]
                ty = by0 + (40 if len(b_lines) == 1 else 22)
                for bl in b_lines:
                    draw.text((bx0 + 114, ty), bl, font=box_font, fill=(255, 255, 255, 255))
                    ty += 46

            # 4) Animated BOTTOM Comment Box typing "CODE" + Gliding Cursor clicking Send! (fills empty space!)
            if t >= 1.25:
                ct = t - 1.25
                c_slide = _ease_out_cubic(ct / 0.45)
                c_off = int((1.0 - c_slide) * 90)
                cb_x0, cb_x1 = x0 + 54, x1 - 54
                cb_y0 = y0 + 660 + c_off
                cb_y1 = cb_y0 + 310

                draw.rounded_rectangle((cb_x0, cb_y0, cb_x1, cb_y1), radius=26, fill=(12, 24, 54, 255), outline=(29, 138, 255, 220), width=3)
                draw.text((cb_x0 + 34, cb_y0 + 28), "DROP A COMMENT TO GET FREE CODE", font=small_font, fill=(156, 186, 232, 255))

                # Input field
                in_x0, in_y0, in_x1, in_y1 = cb_x0 + 32, cb_y0 + 88, cb_x1 - 220, cb_y0 + 190
                draw.rounded_rectangle((in_x0, in_y0, in_x1, in_y1), radius=18, fill=(5, 11, 26, 255), outline=(92, 132, 200, 255), width=2)

                # Typing "CODE" letter by letter
                target_word = "CODE"
                typed_len = min(len(target_word), int(max(0.0, ct - 0.55) / 0.32))
                typed_str = target_word[:typed_len]
                caret = "|" if int(t * 3.5) % 2 == 0 and typed_len < len(target_word) else ""
                draw.text((in_x0 + 28, in_y0 + 26), typed_str + caret, font=comment_font, fill=(255, 214, 0, 255))

                # Send Button
                snd_x0, snd_y0, snd_x1, snd_y1 = in_x1 + 20, in_y0, cb_x1 - 32, in_y1
                click_t = 3.05
                is_sent = ct >= click_t
                is_clicking = click_t <= ct <= click_t + 0.35
                btn_fill = (16, 185, 129, 255) if is_sent else (255, 214, 0, 255)
                btn_txt = "SENT!" if is_sent else "SEND"
                btn_tcol = (255, 255, 255, 255) if is_sent else (2, 11, 31, 255)
                draw.rounded_rectangle((snd_x0, snd_y0, snd_x1, snd_y1), radius=18, fill=btn_fill)
                sb = draw.textbbox((0, 0), btn_txt, font=send_font)
                stx = snd_x0 + ((snd_x1 - snd_x0) - (sb[2] - sb[0])) // 2
                draw.text((stx, snd_y0 + 30), btn_txt, font=send_font, fill=btn_tcol)

                # Confirmation pill after click
                if is_sent:
                    draw.text((cb_x0 + 36, cb_y0 + 226), "GitHub Link Sent to Comments!", font=small_font, fill=(16, 185, 129, 255))
                else:
                    draw.text((cb_x0 + 36, cb_y0 + 226), "Typing reply...", font=small_font, fill=(150, 175, 215, 255))

                # Animated gliding pointer cursor arriving at Send button & clicking!
                cur_start_x, cur_start_y = in_x0 + 180, cb_y1 + 40
                cur_end_x, cur_end_y = (snd_x0 + snd_x1) // 2, (snd_y0 + snd_y1) // 2
                move_prog = _ease_out_cubic(max(0.0, ct - 1.9) / 1.05)
                cur_x = int(cur_start_x + (cur_end_x - cur_start_x) * move_prog)
                cur_y = int(cur_start_y + (cur_end_y - cur_start_y) * move_prog)
                if ct >= 1.9:
                    _draw_pointer_cursor(draw, cur_x, cur_y, clicked=is_clicking)

            assert proc.stdin is not None
            proc.stdin.write(frame.convert("RGB").tobytes())
    finally:
        if proc.stdin:
            proc.stdin.close()
        proc.wait(timeout=120)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg animated CTA render failed with code {proc.returncode}")
    return out_mp4


def _render_animated_intro_scene(
    scene: dict[str, Any],
    scene_idx: int,
    total_scenes: int,
    duration_sec: float,
    width: int,
    height: int,
    out_mp4: Path,
    fps: int = 30,
) -> Path:
    """Suspenseful 30fps animated Intro scene (Shorts & Long):
    - Subtle pulsing suspense vignette & slow zoom on Flow Pro background
    - Top red badge drops in with shake
    - Giant 2-tone headline impacts in line-by-line
    - Bottom glowing pill slides up with light sweep
    """
    import hashlib
    import math

    is_vertical = height > width
    total_frames = max(1, int(round(duration_sec * fps)))
    seed = int(hashlib.md5(str(scene.get("headline", "")).encode("utf-8")).hexdigest()[:6], 16)

    flow_imgs = sorted(
        p for p in config.FLOW_BG_DIR.glob("*") if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
    )
    if flow_imgs:
        raw = Image.open(flow_imgs[seed % len(flow_imgs)]).convert("RGBA")
        bg_base = ImageOps.fit(raw, (width, height), method=Image.Resampling.LANCZOS)
    else:
        bg_base = Image.new("RGBA", (width, height), (3, 14, 38, 255))

    dark_tint = Image.new("RGBA", (width, height), (2, 10, 28, 138))
    bg_base = Image.alpha_composite(bg_base, dark_tint)
    bdraw = ImageDraw.Draw(bg_base, "RGBA")
    for gx in range(0, width, 72):
        bdraw.line([(gx, 0), (gx, height)], fill=(28, 52, 98, 130), width=1)
    for gy in range(0, height, 72):
        bdraw.line([(0, gy), (width, gy)], fill=(28, 52, 98, 130), width=1)

    badge_text = str(scene.get("badge") or "SHOCKING TRUTH").upper()
    cover_top = str(scene.get("headline") or "PYTHON SECRET").upper()
    cover_bot = str(scene.get("sub_headline") or "WATCH NOW").upper()
    max_w = width - (150 if is_vertical else 280)

    probe_draw = ImageDraw.Draw(bg_base)
    def _fit_font(txt: str, start_sz: int) -> ImageFont.ImageFont:
        sz = start_sz
        while sz >= 48:
            f = _load_font(sz, bold=True)
            lines = _wrap_text(probe_draw, txt, f, max_w)
            if len(lines) <= 2 and all((probe_draw.textbbox((0, 0), ln, font=f)[2] - probe_draw.textbbox((0, 0), ln, font=f)[0]) <= max_w for ln in lines):
                return f
            sz -= 8
        return _load_font(48, bold=True)

    f_top = _fit_font(cover_top, 112 if is_vertical else 96)
    f_bot = _fit_font(cover_bot, 102 if is_vertical else 82)
    bf = _load_font(42 if is_vertical else 34, bold=True)
    pf = _load_font(34 if is_vertical else 28, bold=True)
    brand_f = _load_font(28 if is_vertical else 24, bold=True)

    top_lines = _wrap_text(probe_draw, cover_top, f_top, max_w)[:2]
    bot_lines = _wrap_text(probe_draw, cover_bot, f_bot, max_w)[:2]

    proc = subprocess.Popen(
        [
            "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{width}x{height}", "-pix_fmt", "rgb24", "-r", str(fps),
            "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-pix_fmt", "yuv420p", str(out_mp4),
        ],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for fi in range(total_frames):
            t = fi / fps
            frame = bg_base.copy()
            draw = ImageDraw.Draw(frame, "RGBA")

            # Suspense pulsing red/amber top aura
            pulse_a = int(38 + 26 * math.sin(t * 5.2))
            draw.ellipse((-width // 4, -height // 3, width + width // 4, height // 2), fill=(220, 38, 38, pulse_a))

            # Animated top progress bar & brand header
            pad_x = 70 if is_vertical else 96
            top_bar_y = 62 if is_vertical else 44
            seg_w = (width - 2 * pad_x - 10 * (total_scenes - 1)) // total_scenes
            prog_fill = int(seg_w * min(1.0, t / max(0.5, duration_sec)))
            for i in range(total_scenes):
                x0 = pad_x + i * (seg_w + 10)
                draw.rounded_rectangle((x0, top_bar_y, x0 + seg_w, top_bar_y + 10), radius=5, fill=(60, 78, 118, 255))
                if i == 0:
                    draw.rounded_rectangle((x0, top_bar_y, x0 + max(8, prog_fill), top_bar_y + 10), radius=5, fill=(255, 214, 0, 255))
            draw.text((pad_x, top_bar_y + 34), f"{config.CHANNEL_NAME.upper()}  •  {config.CHANNEL_HANDLE}", font=brand_f, fill=(230, 242, 255, 255))

            # Moving cinematic scanline sweep (0.0s -> 1.4s)
            if t < 1.8:
                sweep_y = int(((t / 1.4) % 1.0) * height)
                draw.rectangle((0, sweep_y, width, sweep_y + 10), fill=(0, 229, 255, 70))

            # Red suspense badge drops in with shake (0.0s -> 0.5s)
            bp = _ease_out_cubic(t / 0.35)
            b_shake = int(math.sin(t * 32.0) * 10 * math.exp(-t * 3.0))
            bb = draw.textbbox((0, 0), badge_text, font=bf)
            bw = (bb[2] - bb[0]) + 72
            bx = (width - bw) // 2 + b_shake
            by = int((310 if is_vertical else 185) - (1.0 - bp) * 90)
            draw.rounded_rectangle((bx, by, bx + bw, by + (84 if is_vertical else 68)), radius=22, fill=(220, 38, 38, 255), outline=(255, 255, 255, 240), width=4)
            draw.text((bx + 36, by + (14 if is_vertical else 12)), badge_text, font=bf, fill=(255, 255, 255, 255))

            # Headline line 1 impact (0.18s) & line 2 yellow punch (0.48s)
            cy = 500 if is_vertical else 320
            if t >= 0.15:
                p1 = _ease_out_cubic((t - 0.15) / 0.35)
                off1 = int((1.0 - p1) * 75)
                lh1 = int((f_top.size if hasattr(f_top, "size") else 96) * 1.2)
                for line in top_lines:
                    lb = draw.textbbox((0, 0), line, font=f_top)
                    lx = (width - (lb[2] - lb[0])) // 2
                    draw.text((lx + 6, cy + off1 + 8), line, font=f_top, fill=(0, 0, 0, 220))
                    draw.text((lx, cy + off1), line, font=f_top, fill=(255, 255, 255, 255), stroke_width=7, stroke_fill=(2, 11, 31, 255))
                    cy += lh1
            cy += 22
            if t >= 0.45:
                p2 = _ease_out_cubic((t - 0.45) / 0.35)
                shake2 = int(math.sin((t - 0.45) * 26.0) * 10 * math.exp(-(t - 0.45) * 2.8))
                lh2 = int((f_bot.size if hasattr(f_bot, "size") else 86) * 1.2)
                for line in bot_lines:
                    lb = draw.textbbox((0, 0), line, font=f_bot)
                    lx = (width - (lb[2] - lb[0])) // 2 + shake2
                    draw.text((lx + 6, cy + 8), line, font=f_bot, fill=(0, 0, 0, 220))
                    draw.text((lx, cy), line, font=f_bot, fill=(255, 214, 0, 255), stroke_width=7, stroke_fill=(2, 11, 31, 255))
                    cy += lh2

            # Bottom glowing pill slides up (0.85s)
            if t >= 0.80:
                pp = _ease_out_cubic((t - 0.80) / 0.40)
                py_off = int((1.0 - pp) * 100)
                pill_txt = "FREE CODE • GITHUB • @FUZZUTECH"
                pb = draw.textbbox((0, 0), pill_txt, font=pf)
                pw = (pb[2] - pb[0]) + 72
                px = (width - pw) // 2
                py = (cy + 75 if is_vertical else 780) + py_off
                draw.rounded_rectangle((px, py, px + pw, py + 78), radius=39, fill=(10, 108, 255, 255), outline=(255, 255, 255, 230), width=4)
                draw.text((px + 36, py + 18), pill_txt, font=pf, fill=(255, 255, 255, 255))

            assert proc.stdin is not None
            proc.stdin.write(frame.convert("RGB").tobytes())
    finally:
        if proc.stdin:
            proc.stdin.close()
        proc.wait(timeout=120)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg animated Intro render failed with code {proc.returncode}")
    return out_mp4


def _render_animated_content_scene(
    scene: dict[str, Any],
    scene_idx: int,
    total_scenes: int,
    duration_sec: float,
    width: int,
    height: int,
    out_mp4: Path,
    fps: int = 30,
) -> Path:
    """Animate EVERY object inside middle coding/content scenes at 30fps:
    - Card zooms in + clockwise traced accent border
    - Headline slides in + animated underline bar
    - Bullet cards slide in one-by-one + pulsing numbered circles
    - VS Code terminal pops in & code LINES TYPE/REVEAL progressively with blinking cursor!
    """
    import hashlib
    import math

    is_vertical = height > width
    total_frames = max(1, int(round(duration_sec * fps)))
    seed = int(hashlib.md5(str(scene.get("headline", "")).encode("utf-8")).hexdigest()[:6], 16)
    is_light = (seed + scene_idx) % 4 == 2

    if is_light:
        bg_top, card_bg, primary, secondary = (10, 58, 168), (246, 249, 255, 250), (10, 108, 255, 255), (255, 196, 0, 255)
        title_col, bullet_bg, bullet_outline, bullet_txt, num_tcol = (10, 24, 58, 255), (228, 238, 255, 255), (122, 164, 242, 255), (12, 28, 64, 255), (255, 255, 255, 255)
    else:
        bg_top, card_bg, primary, secondary = (3, 16, 42), (9, 22, 52, 242), (255, 214, 0, 255), (29, 138, 255, 255)
        title_col, bullet_bg, bullet_outline, bullet_txt, num_tcol = (255, 255, 255, 255), (18, 42, 92, 255), (56, 130, 246, 255), (255, 255, 255, 255), (2, 11, 31, 255)

    flow_imgs = sorted(
        p for p in config.FLOW_BG_DIR.glob("*") if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
    )
    if flow_imgs:
        raw = Image.open(flow_imgs[(seed + scene_idx) % len(flow_imgs)]).convert("RGBA")
        bg_base = ImageOps.fit(raw, (width, height), method=Image.Resampling.LANCZOS)
        bg_base = Image.alpha_composite(bg_base, Image.new("RGBA", (width, height), bg_top + (125,)))
    else:
        bg_base = Image.new("RGBA", (width, height), bg_top + (255,))
    bdraw = ImageDraw.Draw(bg_base, "RGBA")
    for gx in range(0, width, 72):
        bdraw.line([(gx, 0), (gx, height)], fill=(32, 60, 112, 130), width=1)
    for gy in range(0, height, 72):
        bdraw.line([(0, gy), (width, gy)], fill=(32, 60, 112, 130), width=1)

    pad_x = 70 if is_vertical else 96
    top_bar_y = 62 if is_vertical else 44
    seg_w = (width - 2 * pad_x - 10 * (total_scenes - 1)) // total_scenes
    for i in range(total_scenes):
        x0 = pad_x + i * (seg_w + 10)
        bdraw.rounded_rectangle((x0, top_bar_y, x0 + seg_w, top_bar_y + 10), radius=5, fill=primary if i <= scene_idx else (255, 255, 255, 75))
    brand_f = _load_font(28 if is_vertical else 24, bold=True)
    bdraw.text((pad_x, top_bar_y + 34), f"{config.CHANNEL_NAME.upper()}  •  {config.CHANNEL_HANDLE}", font=brand_f, fill=(235, 245, 255, 255))
    badge_txt = str(scene.get("badge") or f"STEP {scene_idx + 1}").upper()
    bf = _load_font(26 if is_vertical else 22, bold=True)
    bb = bdraw.textbbox((0, 0), badge_txt, font=bf)
    bw = (bb[2] - bb[0]) + 46
    bdraw.rounded_rectangle((width - pad_x - bw, top_bar_y + 28, width - pad_x, top_bar_y + 74), radius=23, fill=primary)
    bdraw.text((width - pad_x - bw + 23, top_bar_y + 36), badge_txt, font=bf, fill=num_tcol)

    card_top = 220 if is_vertical else 142
    card_bot = height - 360 if is_vertical else height - 185
    cx, cy = width // 2, (card_top + card_bot) // 2
    card_w, card_h = width - 2 * pad_x, card_bot - card_top

    headline = str(scene.get("headline") or "").strip()
    bullets = [str(b).strip() for b in (scene.get("bullets") or []) if str(b).strip()]
    code_lines = [ln for ln in str(scene.get("code") or "").strip().splitlines()][: (7 if is_vertical else 11)]
    file_label = str(scene.get("filename") or "main.py")

    h_font = _load_font(62 if is_vertical else 52, bold=True)
    b_font = _load_font(36 if is_vertical else 28, bold=True)
    num_font = _load_font(26 if is_vertical else 22, bold=True)
    c_font = _load_font(26 if is_vertical else 22, mono=True)
    fl_font = _load_font(18, mono=True)

    proc = subprocess.Popen(
        [
            "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{width}x{height}", "-pix_fmt", "rgb24", "-r", str(fps),
            "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-pix_fmt", "yuv420p", str(out_mp4),
        ],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for fi in range(total_frames):
            t = fi / fps
            frame = bg_base.copy()
            draw = ImageDraw.Draw(frame, "RGBA")

            # Card zoom-in + traced accent border
            zp = _ease_out_cubic(t / 0.45)
            sc = 0.80 + 0.20 * zp
            cw, ch = int(card_w * sc), int(card_h * sc)
            x0, y0, x1, y1 = cx - cw // 2, cy - ch // 2, cx + cw // 2, cy + ch // 2
            draw.rounded_rectangle((x0, y0, x1, y1), radius=30, fill=card_bg)
            _draw_traced_rounded_border(draw, (x0, y0, x1, y1), _ease_out_cubic(t / 0.85), primary, width=6)

            inner_x = x0 + (50 if is_vertical else 54)
            inner_w = (x1 - inner_x) - (50 if is_vertical else 54)
            cur_y = y0 + (54 if is_vertical else 42)

            # Headline slide-in + animated underline
            if t >= 0.15:
                hp = _ease_out_cubic((t - 0.15) / 0.35)
                hx = inner_x + int((1.0 - hp) * -60)
                for ln in _wrap_text(draw, headline, h_font, inner_w)[:2]:
                    draw.text((hx, cur_y), ln, font=h_font, fill=title_col)
                    cur_y += 74 if is_vertical else 62
                cur_y += 10
                draw.rounded_rectangle((inner_x, cur_y, inner_x + int(190 * hp), cur_y + 8), radius=4, fill=primary)
                cur_y += 38

            # Layout: horizontal 16:9 split when code present, vertical stack otherwise
            has_code = len(code_lines) > 0
            if not is_vertical and has_code:
                left_w = int(inner_w * 0.41)
                right_x = inner_x + left_w + 40
                right_w = inner_w - left_w - 40
                by = cur_y
                for bi, bullet in enumerate(bullets[:4]):
                    bstart = 0.45 + bi * 0.35
                    if t < bstart:
                        continue
                    bp = _ease_out_cubic((t - bstart) / 0.35)
                    b_off = int((1.0 - bp) * 65)
                    b_lines = _wrap_text(draw, bullet, b_font, left_w - 72)[:2]
                    bh = len(b_lines) * 38 + 30
                    draw.rounded_rectangle((inner_x, by + b_off, inner_x + left_w, by + b_off + bh), radius=16, fill=bullet_bg, outline=bullet_outline, width=2)
                    pr = int(19 * (1.0 + 0.12 * math.sin(t * 7.0 + bi)))
                    pcx, pcy = inner_x + 30, by + b_off + bh // 2
                    draw.ellipse((pcx - pr, pcy - pr, pcx + pr, pcy + pr), fill=primary)
                    draw.text((pcx - 6, pcy - 12), str(bi + 1), font=num_font, fill=num_tcol)
                    ty = by + b_off + 14
                    for bl in b_lines:
                        draw.text((inner_x + 62, ty), bl, font=b_font, fill=bullet_txt)
                        ty += 38
                    by += bh + 18

                # Terminal pops up & code lines TYPE progressively!
                if t >= 0.70:
                    tp = _ease_out_cubic((t - 0.70) / 0.40)
                    term_y = cur_y + int((1.0 - tp) * 70)
                    term_h = max(300, y1 - term_y - 42)
                    draw.rounded_rectangle((right_x, term_y, right_x + right_w, term_y + term_h), radius=20, fill=(7, 13, 28, 255), outline=secondary, width=3)
                    draw.rounded_rectangle((right_x, term_y, right_x + right_w, term_y + 44), radius=20, fill=(18, 32, 66, 255))
                    draw.rectangle((right_x, term_y + 22, right_x + right_w, term_y + 44), fill=(18, 32, 66, 255))
                    for idx, dc in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
                        draw.ellipse((right_x + 28 + idx * 24 - 6, term_y + 16, right_x + 28 + idx * 24 + 6, term_y + 28), fill=dc + (255,))
                    draw.text((right_x + 110, term_y + 13), file_label, font=fl_font, fill=(186, 208, 240, 255))

                    code_t = max(0.0, t - 1.0)
                    total_chars = sum(len(ln) + 1 for ln in code_lines)
                    chars_show = int(total_chars * min(1.0, code_t / max(2.2, duration_sec * 0.52)))
                    cy_code = term_y + 62
                    left = chars_show
                    for ln in code_lines:
                        if left <= 0 or cy_code > term_y + term_h - 30:
                            break
                        part = ln[:left][:52]
                        _draw_syntax_line(draw, right_x + 24, cy_code, part, c_font)
                        left -= len(ln) + 1
                        cy_code += 31
            else:
                for bi, bullet in enumerate(bullets[:3]):
                    bstart = 0.45 + bi * 0.35
                    if t < bstart:
                        continue
                    bp = _ease_out_cubic((t - bstart) / 0.35)
                    b_off = int((1.0 - bp) * 65)
                    b_lines = _wrap_text(draw, bullet, b_font, inner_w - 86)[:2]
                    bh = len(b_lines) * 48 + 30
                    draw.rounded_rectangle((inner_x, cur_y + b_off, inner_x + inner_w, cur_y + b_off + bh), radius=18, fill=bullet_bg, outline=bullet_outline, width=2)
                    pr = int(20 * (1.0 + 0.12 * math.sin(t * 7.0 + bi)))
                    pcx, pcy = inner_x + 36, cur_y + b_off + bh // 2
                    draw.ellipse((pcx - pr, pcy - pr, pcx + pr, pcy + pr), fill=primary)
                    draw.text((pcx - 7, pcy - 13), str(bi + 1), font=num_font, fill=num_tcol)
                    ty = cur_y + b_off + 14
                    for bl in b_lines:
                        draw.text((inner_x + 74, ty), bl, font=b_font, fill=bullet_txt)
                        ty += 48
                    cur_y += bh + 20

                if has_code and t >= 0.85 and cur_y < y1 - 210:
                    tp = _ease_out_cubic((t - 0.85) / 0.40)
                    term_y = cur_y + 12 + int((1.0 - tp) * 70)
                    term_h = min(y1 - term_y - 34, 420)
                    draw.rounded_rectangle((inner_x, term_y, inner_x + inner_w, term_y + term_h), radius=20, fill=(7, 13, 28, 255), outline=secondary, width=3)
                    draw.rounded_rectangle((inner_x, term_y, inner_x + inner_w, term_y + 44), radius=20, fill=(18, 32, 66, 255))
                    draw.rectangle((inner_x, term_y + 22, inner_x + inner_w, term_y + 44), fill=(18, 32, 66, 255))
                    for idx, dc in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
                        draw.ellipse((inner_x + 28 + idx * 24 - 6, term_y + 16, inner_x + 28 + idx * 24 + 6, term_y + 28), fill=dc + (255,))
                    draw.text((inner_x + 110, term_y + 13), file_label, font=fl_font, fill=(186, 208, 240, 255))

                    code_t = max(0.0, t - 1.15)
                    total_chars = sum(len(ln) + 1 for ln in code_lines)
                    chars_show = int(total_chars * min(1.0, code_t / max(2.0, duration_sec * 0.55)))
                    cy_code = term_y + 62
                    left = chars_show
                    for ln in code_lines:
                        if left <= 0 or cy_code > term_y + term_h - 32:
                            break
                        part = ln[:left][:44]
                        _draw_syntax_line(draw, inner_x + 24, cy_code, part, c_font)
                        left -= len(ln) + 1
                        cy_code += 40

            assert proc.stdin is not None
            proc.stdin.write(frame.convert("RGB").tobytes())
    finally:
        if proc.stdin:
            proc.stdin.close()
        proc.wait(timeout=120)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg animated content render failed with code {proc.returncode}")
    return out_mp4


def _render_scene_video_only(
    slide_png: Path,
    duration_sec: float,
    width: int,
    height: int,
    scene_idx: int,
    out_mp4: Path,
    fps: int = 30,
) -> Path:
    """Render animated scene with alternating Ken Burns zoom-in / zoom-out + vignette + color pop."""
    frames = max(1, int(round(duration_sec * fps)))
    if scene_idx % 2 == 0:
        # Smooth zoom IN + subtle right pan
        z_expr = "min(zoom+0.00075,1.09)"
        x_expr = "iw/2-(iw/zoom/2)+on*0.18"
    else:
        # Smooth zoom OUT + subtle left pan
        z_expr = "if(eq(on,1),1.09,max(1.0,zoom-0.00075))"
        x_expr = "iw/2-(iw/zoom/2)-on*0.18"

    vf = (
        f"zoompan=z='{z_expr}':d={frames}:x='{x_expr}':y='ih/2-(ih/zoom/2)':s={width}x{height}:fps={fps},"
        f"eq=contrast=1.04:saturation=1.10,"
        f"vignette=angle=PI/7,"
        f"format=yuv420p"
    )
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(slide_png),
            "-vf", vf,
            "-frames:v", str(frames),
            "-r", str(fps),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-an",
            str(out_mp4),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return out_mp4


def _build_ass_file(ass_path: Path, cues: list[tuple[float, float, str]], width: int, height: int) -> None:
    """Create punchy creator-style dynamic ASS subtitles (Hormozi-inspired pop colors)."""
    is_vertical = height > width
    font_size = 62 if is_vertical else 46
    margin_v = 210 if is_vertical else 56
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Segoe UI,{font_size},&H0000D7FF,&H00FFFFFF,&H00020B1F,&HCC020B1F,-1,0,0,0,100,100,0,0,3,4,1,2,50,50,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    pop_colors = [r"{\c&H0000D6FF&}", r"{\c&H00FFFFFF&}", r"{\c&H00FFE04D&}"]
    lines = [header]
    for idx, (s, e, text) in enumerate(cues):
        clean = text.replace("{", "").replace("}", "").replace("\n", " ").upper() if is_vertical else text.replace("{", "").replace("}", "").replace("\n", " ")
        color_tag = pop_colors[idx % len(pop_colors)]
        lines.append(f"Dialogue: 0,{_format_ass_time(s)},{_format_ass_time(e)},Default,,0,0,0,,{color_tag}{clean}\n")
    ass_path.write_text("".join(lines), encoding="utf-8")


def generate_video(plan: dict[str, Any], run_dir: Path) -> dict[str, Any]:
    """Build attractive MP4 with xfade transitions, alternating motion, effects, BGM, and dynamic subtitles."""
    run_dir.mkdir(parents=True, exist_ok=True)
    work_dir = run_dir / "_build"
    work_dir.mkdir(parents=True, exist_ok=True)

    width, height = plan.get("resolution", [1920, 1080])
    scenes = plan.get("scenes", [])
    if not scenes:
        raise ValueError("Content plan has no scenes to render.")

    voice = config.DEFAULT_TTS_VOICE
    rate = config.DEFAULT_TTS_RATE
    trans_dur = 0.45

    scene_videos: list[Path] = []
    scene_audios: list[Path] = []
    scene_durations: list[float] = []
    srt_entries: list[str] = []
    ass_cues: list[tuple[float, float, str]] = []

    cursor_time = 0.0
    for idx, scene in enumerate(scenes):
        narration = str(scene.get("narration") or "").strip()
        if not narration:
            continue
        mp3_path = work_dir / f"scene_{idx:02d}.mp3"
        png_path = work_dir / f"scene_{idx:02d}.png"
        v_path = work_dir / f"scene_{idx:02d}_v.mp4"

        print(f"[video_generator] Scene {idx + 1}/{len(scenes)}: voice + slide + motion FX...")
        asyncio.run(_synthesize_tts(narration, mp3_path, voice=voice, rate=rate))
        audio_dur = _probe_duration(mp3_path)
        # Pad video slightly so xfade overlap never cuts speech
        clip_dur = audio_dur + (trans_dur if idx < len(scenes) - 1 else 0.35)

        is_cta_vertical = (
            height > width
            and idx == len(scenes) - 1
            and any(k in str(scene.get("badge", "")).upper() for k in ("CTA", "NEXT", "OUTRO"))
        )
        if idx == 0 and (scene.get("is_cover") or height > width):
            print(f"[video_generator] Scene {idx + 1}/{len(scenes)}: 30fps SUSPENSE ANIMATED INTRO...")
            _render_animated_intro_scene(scene, idx, len(scenes), clip_dur, width, height, v_path)
        elif is_cta_vertical:
            print(f"[video_generator] Scene {idx + 1}/{len(scenes)}: 30fps MOTION-GRAPHICS CTA (border trace + wiggle + slide-up + typing CODE + cursor click)...")
            _render_animated_cta_scene(scene, idx, len(scenes), clip_dur, width, height, v_path)
        else:
            print(f"[video_generator] Scene {idx + 1}/{len(scenes)}: 30fps FULL-OBJECT ANIMATED CONTENT (border trace + slide-in bullets + pulsing badges + typing code)...")
            _render_animated_content_scene(scene, idx, len(scenes), clip_dur, width, height, v_path)

        scene_videos.append(v_path)
        scene_audios.append(mp3_path)
        scene_durations.append(clip_dur)

        # Phrase-by-phrase dynamic subtitles timed to exact speech window
        chunks = _chunk_narration(narration, words_per_chunk=5)
        total_words = max(1, len(narration.split()))
        sub_t = cursor_time
        for chunk in chunks:
            share = len(chunk.split()) / total_words
            chunk_dur = max(0.75, audio_dur * share)
            end_t = min(cursor_time + audio_dur, sub_t + chunk_dur)
            ass_cues.append((sub_t, end_t, chunk))
            srt_entries.append(
                f"{len(srt_entries) + 1}\n{_format_srt_time(sub_t)} --> {_format_srt_time(end_t)}\n{chunk}\n"
            )
            sub_t = end_t

        cursor_time += audio_dur

    # Chain video clips with rotating FFmpeg xfade transitions!
    merged_v = work_dir / "merged_xfade.mp4"
    if len(scene_videos) == 1:
        merged_v = scene_videos[0]
    else:
        inputs = []
        for sv in scene_videos:
            inputs.extend(["-i", str(sv)])

        filter_parts = []
        prev_label = "[0:v]"
        offset = scene_durations[0] - trans_dur
        for i in range(1, len(scene_videos)):
            tr = XFADE_TRANSITIONS[(i - 1) % len(XFADE_TRANSITIONS)]
            out_label = f"[v{i}]" if i < len(scene_videos) - 1 else "[vout]"
            filter_parts.append(
                f"{prev_label}[{i}:v]xfade=transition={tr}:duration={trans_dur:.2f}:offset={max(0.1, offset):.3f}{out_label}"
            )
            prev_label = out_label
            offset += scene_durations[i] - trans_dur

        subprocess.run(
            [
                "ffmpeg", "-y", *inputs,
                "-filter_complex", ";".join(filter_parts),
                "-map", "[vout]",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                "-pix_fmt", "yuv420p",
                str(merged_v),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

    # Concatenate voiceover audio cleanly
    audio_list = work_dir / "audio_concat.txt"
    audio_list.write_text("\n".join(f"file '{a.resolve().as_posix()}'" for a in scene_audios), encoding="utf-8")
    merged_vo = work_dir / "voiceover.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(audio_list), "-c", "copy", str(merged_vo)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    total_duration = _probe_duration(merged_v)
    bgm_wav = work_dir / "bgm.wav"
    _generate_ambient_bgm(bgm_wav, total_duration, plan.get("bgm", {}))

    # Write dynamic ASS + SRT subtitles
    srt_path = run_dir / "captions.srt"
    srt_path.write_text("\n".join(srt_entries), encoding="utf-8")
    ass_path = work_dir / "captions.ass"
    _build_ass_file(ass_path, ass_cues, width, height)

    # Final pass: burn-in dynamic subtitles + 4K Lanczos upscale + high-bitrate audio/video (unlocks YouTube VP9 4K!)
    final_mp4 = run_dir / "video.mp4"
    ass_escaped = _escape_ass_path(ass_path)
    out_w, out_h = (2160, 3840) if height > width else (3840, 2160)
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(merged_v),
            "-i", str(merged_vo),
            "-i", str(bgm_wav),
            "-filter_complex",
            f"[0:v]subtitles='{ass_escaped}',scale={out_w}:{out_h}:flags=lanczos,unsharp=5:5:0.6:3:3:0.3[vout];"
            "[1:a]volume=1.0[vo];[2:a]volume=0.30[bg];"
            "[vo][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
            "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "superfast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "256k",
            "-shortest", "-movflags", "+faststart",
            str(final_mp4),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    return {
        "video_path": str(final_mp4),
        "captions_path": str(srt_path),
        "duration_sec": round(_probe_duration(final_mp4), 2),
        "resolution": f"{out_w}x{out_h} (4K)",
        "voice": voice,
        "effects": "4K VP9-ready Lanczos + xfade transitions + alternating Ken Burns motion + vignette + dynamic ASS subtitles",
    }
