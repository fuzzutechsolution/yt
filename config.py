"""Central configuration for the FuzzuTech YouTube Automation Studio."""

from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# Channel identity
CHANNEL_NAME = os.getenv("CHANNEL_NAME", "FuzzuTech")
CHANNEL_HANDLE = os.getenv("CHANNEL_HANDLE", "@fuzzutech")
CHANNEL_URL = os.getenv("CHANNEL_URL", f"https://www.youtube.com/{CHANNEL_HANDLE}")
CHANNEL_LANGUAGE = os.getenv("CHANNEL_LANGUAGE", "Hinglish")
CHANNEL_NICHE = os.getenv(
    "CHANNEL_NICHE",
    "Python projects, Cybersecurity tools, Flutter app dev, AI tools, and practical coding tutorials",
)

# 4K Watch-Hours Goal Mode: default to 'long' (16:9) because Shorts do not count toward 4,000 watch hours
DEFAULT_FORMAT = os.getenv("DEFAULT_FORMAT", "long").lower()

# Target publishing platforms
BLOGGER_BLOG_ID = os.getenv("BLOGGER_BLOG_ID", "5868977856831527686").strip()
BLOGGER_DASHBOARD_URL = f"https://www.blogger.com/blog/posts/{BLOGGER_BLOG_ID}"

GITHUB_REPO_URL = os.getenv("GITHUB_REPO_URL", "https://github.com/fuzzutechsolution/yt").strip()
GITHUB_BRANCH = os.getenv("GITHUB_BRANCH", "main").strip()
GITHUB_LOCAL_CLONE = BASE_DIR / os.getenv("GITHUB_LOCAL_CLONE", "github_yt_repo")

# Instagram Graph API (for auto-posting Reels)
IG_USER_ID = os.getenv("IG_USER_ID", "").strip()
IG_ACCESS_TOKEN = os.getenv("IG_ACCESS_TOKEN", "").strip()

# Optional API keys & Google OAuth credentials (no paid key required!)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
YOUTUBE_CLIENT_SECRETS = BASE_DIR / os.getenv("YOUTUBE_CLIENT_SECRETS", "client_secrets.json")
YOUTUBE_TOKEN_FILE = BASE_DIR / os.getenv("YOUTUBE_TOKEN_FILE", "youtube_token.json")
BLOGGER_TOKEN_FILE = BASE_DIR / os.getenv("BLOGGER_TOKEN_FILE", "blogger_token.json")

# Upload safety defaults: 'private', 'unlisted', or 'public'
UPLOAD_PRIVACY_STATUS = os.getenv("UPLOAD_PRIVACY_STATUS", "private")
AUTO_UPLOAD_ENABLED = os.getenv("AUTO_UPLOAD_ENABLED", "false").lower() == "true"

# Voiceover defaults (edge-tts neural voices - 100% FREE)
DEFAULT_TTS_VOICE = os.getenv("TTS_VOICE", "hi-IN-MadhurNeural")
DEFAULT_TTS_RATE = os.getenv("TTS_RATE", "+12%")

# Output directories
OUTPUT_DIR = BASE_DIR / "output"
ASSETS_DIR = BASE_DIR / "assets"
BGM_DIR = ASSETS_DIR / "bgm"
FLOW_BG_DIR = ASSETS_DIR / "flow_backgrounds"
DATA_DIR = BASE_DIR / "data"

for directory in (OUTPUT_DIR, ASSETS_DIR, BGM_DIR, FLOW_BG_DIR, DATA_DIR):
    directory.mkdir(parents=True, exist_ok=True)

# Brand color palette extracted directly from @fuzzutech top YouTube videos:
# Deep Midnight Navy + Electric Royal Blue + High-CTR Bright Yellow + Crisp White
THEME = {
    "bg_dark": (2, 11, 31),         # Midnight Navy (from top thumbnails)
    "bg_mid": (7, 26, 64),          # Deep Royal Navy
    "card_bg": (9, 20, 44, 236),    # Crisp dark slate app card
    "accent_cyan": (29, 138, 255),  # Signature FuzzuTech Electric Blue
    "accent_purple": (10, 108, 255),# Royal Blue secondary glow
    "accent_amber": (255, 214, 0),  # Signature High-CTR Yellow (#FFD600)
    "accent_green": (16, 185, 129), # Live terminal success green
    "text_primary": (255, 255, 255),# Crisp White headlines
    "text_muted": (176, 198, 230),  # Soft ice-blue metadata
}

# Preferred default publish windows (IST, UTC+05:30) for Indian tech/coding audience
DEFAULT_BEST_WINDOWS_IST = {
    "short": [
        {"day_offset": 0, "hour": 19, "minute": 30, "label": "Evening Peak (7:30 PM IST)"},
        {"day_offset": 1, "hour": 12, "minute": 30, "label": "Lunch Break Peak (12:30 PM IST)"},
    ],
    "long": [
        {"day_offset": 1, "hour": 18, "minute": 30, "label": "Prime Coding Tutorial Slot (6:30 PM IST)"},
        {"day_offset": 2, "hour": 11, "minute": 0, "label": "Weekend Deep-Dive Slot (11:00 AM IST)"},
    ],
}
