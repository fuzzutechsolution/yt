# FuzzuTech YouTube Automation Studio 🚀

Automated end-to-end YouTube pipeline built for **`@fuzzutech`** (`https://www.youtube.com/@fuzzutech`).

## What It Does Automatically
1. **Channel Analysis** — Fetches live `@fuzzutech` videos & shorts (`yt-dlp`), finds winning keywords, top views & duration sweet spot.
2. **Trending Topic Finder** — Pulls live trends from Dev.to & Hacker News and ranks them for FuzzuTech (Python, Flutter, AI, Cybersecurity).
3. **Format, Duration & Script Planner** — Decides **Short (9:16)** vs **Long (16:9)**, duration, Hinglish voiceover script, bullet cards & code snippets. (Uses **Gemini API** if `GEMINI_API_KEY` is set; works offline too!)
4. **Trending Royalty-Free BGM** — Recommends mood + synthesizes clean copyright-safe ambient tech BGM via FFmpeg.
5. **SEO Metadata & Viral Publish Time** — Generates Title/Caption, Description, Tags, Hashtags, and best IST publish slot (`publishAt` UTC ready).
6. **High-CTR Thumbnail Generator** — Creates a cyber-dark `1280×720` `thumbnail.jpg`.
7. **Attractive Video Generator** — Neural Hindi/Hinglish voiceover (`edge-tts`), glassmorphic animated slides, code terminal cards, smooth Ken Burns zoom, mixed BGM, and `captions.srt`.
8. **Auto YouTube Upload & Schedule** — Uploads via YouTube Data API v3 OAuth 2.0 (defaults to safe `private` scheduled mode).

## Quick Start
```powershell
python run_pipeline.py
```

Useful options:
```powershell
# Force a YouTube Short (1080x1920)
python run_pipeline.py --format short

# Force a Long Video (1920x1080) with custom topic
python run_pipeline.py --format long --topic "Build a Python Phishing Link Scanner"

# Auto-upload & schedule after placing client_secrets.json
python run_pipeline.py --upload
```

## Optional Setup for Full AI + Auto-Upload
1. Copy `.env.example` to `.env`.
2. Add your **`GEMINI_API_KEY`** from Google AI Studio for smarter custom scripts & SEO.
3. For **YouTube Auto-Upload**:
   - Open Google Cloud Console → create a project → enable **YouTube Data API v3**.
   - Create **OAuth 2.0 Client ID (Desktop App)** → download JSON → save as `c:\D Drive\Automation\client_secrets.json`.
   - First run with `--upload` will open your browser once to authorize `@fuzzutech` and save `youtube_token.json`.

## Output Folder
Every run saves a complete package inside `output/<timestamp>_<slug>/`:
- `video.mp4`
- `thumbnail.jpg`
- `captions.srt`
- `metadata.json`
- `REPORT.md`
