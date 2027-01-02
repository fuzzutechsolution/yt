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

        _render_slide_frame(scene, idx, len(scenes), width, height, png_path)
        _render_scene_video_only(png_path, clip_dur, width, height, idx, v_path)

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
