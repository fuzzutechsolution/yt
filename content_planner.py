"""Plans 4K-watch-hours coding videos, BGM, SEO, viral time, real code & blog content."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import re
from typing import Any

import config

IST = timezone(timedelta(hours=5, minutes=30))

BGM_PROFILES = {
    "cyber_pulse": {
        "mood": "Energetic Cyber Synth / Tech Trap (No Copyright)",
        "suggested_search": "YouTube Audio Library: Future Tech / Cyberpunk Synth 110 BPM",
        "base_freq": 110.0,
        "chord_freqs": [110.0, 164.81, 220.0],
        "pulse_hz": 2.0,
    },
    "tech_focus": {
        "mood": "Clean Modern Tech Lo-Fi / Coding Beat (No Copyright)",
        "suggested_search": "YouTube Audio Library: Ambient Coding Lo-Fi 90 BPM",
        "base_freq": 130.81,
        "chord_freqs": [130.81, 196.0, 261.63],
        "pulse_hz": 1.25,
    },
    "alert_minimal": {
        "mood": "Suspenseful Security Minimal Pulse (No Copyright)",
        "suggested_search": "YouTube Audio Library: Dark Digital Tension 100 BPM",
        "base_freq": 98.0,
        "chord_freqs": [98.0, 146.83, 196.0],
        "pulse_hz": 1.75,
    },
}


def _choose_format(topic_title: str, forced_format: str | None = None) -> tuple[str, str]:
    if forced_format in ("short", "long"):
        fmt = forced_format
    else:
        # 4K watch-hours goal: default to LONG (16:9) since Shorts do not count toward 4,000 watch hours!
        fmt = config.DEFAULT_FORMAT if config.DEFAULT_FORMAT in ("short", "long") else "long"

    if fmt == "short":
        return "short", "45-55 seconds (Traffic funnel Short → link Long coding video)"
    return "long", "10-12 minutes structure (4K Watch-Hours Priority — counts toward 4,000 hrs!)"


def _choose_bgm(topic_title: str) -> dict[str, Any]:
    lower = topic_title.lower()
    if any(k in lower for k in ("hack", "security", "cyber", "phishing", "scam", "password", "risk", "fake")):
        key = "alert_minimal"
    elif any(k in lower for k in ("flutter", "ui", "tutorial", "dsa", "logic")):
        key = "tech_focus"
    else:
        key = "cyber_pulse"
    profile = dict(BGM_PROFILES[key])
    profile["id"] = key
    return profile


def _compute_viral_publish_time(fmt: str) -> dict[str, str]:
    now_ist = datetime.now(IST)
    window = config.DEFAULT_BEST_WINDOWS_IST[fmt][0]
    target = (now_ist + timedelta(days=window["day_offset"])).replace(
        hour=window["hour"], minute=window["minute"], second=0, microsecond=0
    )
    if target <= now_ist + timedelta(minutes=30):
        target += timedelta(days=1)

    return {
        "publish_ist": target.strftime("%Y-%m-%d %I:%M %p IST"),
        "publish_at_utc": target.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "reason": window["label"],
    }


def _short_slug(text: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9\s]", "", text).strip().lower()
    words = clean.split()[:5]
    return "-".join(words) or "fuzzutech-project"


def _build_runnable_project_code(topic_title: str) -> tuple[str, str]:
    """Generate clean runnable starter source code for GitHub & Blogger (100% free local)."""
    lower = topic_title.lower()
    if "flutter" in lower or "dart" in lower:
        filename = "main.dart"
        code = f"""// FuzzuTech (@fuzzutech) Project: {topic_title}
// Repo: {config.GITHUB_REPO_URL}
import 'package:flutter/material.dart';

void main() => runApp(const FuzzuTechApp());

class FuzzuTechApp extends StatelessWidget {{
  const FuzzuTechApp({{super.key}});

  @override
  Widget build(BuildContext context) {{
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark(useMaterial3: true),
      home: const HomeScreen(),
    );
  }}
}}

class HomeScreen extends StatefulWidget {{
  const HomeScreen({{super.key}});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}}

class _HomeScreenState extends State<HomeScreen> {{
  int _count = 0;

  @override
  Widget build(BuildContext context) {{
    return Scaffold(
      appBar: AppBar(title: const Text('FuzzuTech Starter')),
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text('Build Smarter with Flutter + AI', style: TextStyle(fontSize: 20)),
            const SizedBox(height: 16),
            Text('Actions: $_count', style: const TextStyle(fontSize: 28, fontWeight: FontWeight.bold)),
            const SizedBox(height: 16),
            FilledButton(
              onPressed: () => setState(() => _count++),
              child: const Text('Run Action'),
            ),
          ],
        ),
      ),
    );
  }}
}}
"""
        return filename, code

    filename = "main.py"
    code = f'''"""
FuzzuTech (@fuzzutech) Project: {topic_title}
GitHub: {config.GITHUB_REPO_URL}
Blogger: {config.BLOGGER_DASHBOARD_URL}
"""

from datetime import datetime
import re


def analyze_input(value: str) -> dict:
    """Validate and inspect input for safety and structure."""
    suspicious_patterns = [r"login", r"verify", r"free-gift", r"urgent", r"password"]
    hits = [p for p in suspicious_patterns if re.search(p, value, re.IGNORECASE)]
    return {{
        "input": value,
        "risk_score": min(100, len(hits) * 35),
        "flags": hits,
        "status": "REVIEW" if hits else "SAFE",
        "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }}


def main() -> None:
    print("=== FuzzuTech Practical Project ===")
    samples = [
        "https://flutter.dev/docs",
        "http://free-gift-login-verify.example.com",
    ]
    for item in samples:
        result = analyze_input(item)
        print(f"[{{result['status']}}] score={{result['risk_score']}} -> {{result['input']}}")


if __name__ == "__main__":
    main()
'''
    return filename, code


def _clean_json_block(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _plan_with_gemini(topic_title: str, fmt: str, duration_note: str, channel_report: dict[str, Any]) -> dict[str, Any] | None:
    if not config.GEMINI_API_KEY:
        return None
    try:
        from google import genai

        client = genai.Client(api_key=config.GEMINI_API_KEY)
        prompt = f"""
You are the strategist for YouTube channel "FuzzuTech" (@fuzzutech). Goal: reach 4,000 watch hours!
Language: {config.CHANNEL_LANGUAGE} (natural Hinglish).
Topic: "{topic_title}"
Format: {fmt} ({duration_note})
Return ONLY valid JSON with: video_title, thumbnail_headline, thumbnail_subtext, description, tags, hashtags, scenes (list of {{badge, headline, filename, bullets, code, narration}}).
"""
        resp = client.models.generate_content(model=config.GEMINI_MODEL, contents=prompt)
        parsed = json.loads(_clean_json_block(resp.text or ""))
        if parsed.get("scenes") and parsed.get("video_title"):
            return parsed
    except Exception as exc:
        print(f"[content_planner] Gemini skipped (using FREE built-in engine): {exc}")
    return None


def _plan_locally(topic_title: str, fmt: str, code_filename: str, project_code: str) -> dict[str, Any]:
    short_topic = topic_title.split(":")[0].strip()
    if len(short_topic) > 54:
        short_topic = " ".join(short_topic.split()[:7])

    lower = topic_title.lower()
    is_flutter = "flutter" in lower or "dart" in lower
    is_security = any(k in lower for k in ("hack", "security", "cyber", "phishing", "scam", "password", "fake", "upi"))

    snippet_setup = (
        "flutter create fuzzutech_app\ncd fuzzutech_app\nflutter run"
        if is_flutter
        else "mkdir fuzzutech_project\ncd fuzzutech_project\npython main.py"
    )
    snippet_core = (
        "class HomeScreen extends StatefulWidget {\n"
        "  const HomeScreen({super.key});\n"
        "  @override\n"
        "  State<HomeScreen> createState() =>\n"
        "    _HomeScreenState();\n"
        "}"
        if is_flutter
        else "def analyze_input(value: str) -> dict:\n"
             "    hits = [p for p in patterns\n"
             "            if re.search(p, value)]\n"
             "    return {'risk': len(hits) * 35,\n"
             "            'status': 'REVIEW' if hits else 'SAFE'}"
    )
    snippet_run = (
        "$ flutter run\nLaunching lib/main.dart...\n[OK] App ready on emulator!"
        if is_flutter
        else "$ python main.py\n[SAFE]   score=0  -> flutter.dev/docs\n[REVIEW] score=70 -> free-gift-login..."
    )

    if fmt == "short":
        title = f"{short_topic}! Must Watch #Shorts #FuzzuTech"
        if len(title) > 95:
            title = f"{short_topic[:55]} #Shorts #FuzzuTech"
        scenes = [
            {
                "badge": "HOOK",
                "headline": "Ye Coding Trick Miss Mat Karo!",
                "filename": code_filename,
                "bullets": [short_topic, "Code Blogger & GitHub par milega"],
                "code": "",
                "narration": f"Ruko! {short_topic} ke baare mein ye practical trick aapko zaroor pata honi chahiye, aur iska complete code description aur GitHub par bilkul free hai.",
            },
            {
                "badge": "CODE",
                "headline": "Clean Core Logic Dekho",
                "filename": code_filename,
                "bullets": ["Reusable modular logic", "Zero paid API required"],
                "code": snippet_core,
                "narration": "Dekho kitna clean code hai. Step one input lo, step two smart rules se analyze karo, aur step three crisp result return karo.",
            },
            {
                "badge": "OUTPUT",
                "headline": "Live Terminal Result",
                "filename": "terminal",
                "bullets": ["Fast local execution", "Full tutorial on @fuzzutech"],
                "code": snippet_run,
                "narration": "Jaise hi script run hoti hai, turant accurate output mil jata hai. Poora project samajhne ke liye full video zaroor dekho!",
            },
            {
                "badge": "CTA",
                "headline": "Code + Subscribe!",
                "filename": "README.md",
                "bullets": ["GitHub: fuzzutechsolution/yt", "Follow @fuzzutech daily"],
                "code": "",
                "narration": "Source code GitHub aur Blogger par daal diya hai. Video like karo aur daily smart coding videos ke liye FuzzuTech ko subscribe karo!",
            },
        ]
    else:
        title = f"{short_topic} | Complete Coding Project & Source Code | FuzzuTech"
        if len(title) > 95:
            title = f"{short_topic[:52]} | Full Code | FuzzuTech"
        scenes = [
            {
                "badge": "INTRO",
                "headline": short_topic,
                "filename": code_filename,
                "bullets": [
                    "Step-by-step Hinglish coding guide",
                    "Real runnable code on GitHub",
                    "Blog post with copy-paste guide",
                ],
                "code": "",
                "narration": f"Hello developers! Aaj ke FuzzuTech coding video mein hum step by step banayenge {short_topic}. Video ke end mein aapko complete source code GitHub aur Blogger par mil jayega.",
            },
            {
                "badge": "SETUP",
                "headline": "Step 1: Project Setup",
                "filename": "terminal",
                "bullets": [
                    "Clean project folder structure",
                    "100% Free tools — zero paid API",
                    "Ready for Windows & VS Code",
                ],
                "code": snippet_setup,
                "narration": "Sabse pehle terminal open karo aur project folder ready karo. Is project mein hum koi paid API use nahi kar rahe, saare tools bilkul free hain.",
            },
            {
                "badge": "CORE CODE",
                "headline": "Step 2: Write Core Logic",
                "filename": code_filename,
                "bullets": [
                    "Clean, readable, modular functions",
                    "Easy to customize & extend",
                    "Best practices for beginners",
                ],
                "code": snippet_core,
                "narration": f"Ab {code_filename} file mein core logic likhte hain. Humne code ko chhote modular functions mein rakha hai taaki debugging aur scaling bilkul easy rahe.",
            },
            {
                "badge": "LIVE OUTPUT",
                "headline": "Step 3: Run & Verify Output",
                "filename": "terminal",
                "bullets": [
                    "Test with real sample inputs",
                    "Verify edge cases cleanly",
                    "Check logs & status output",
                ],
                "code": snippet_run,
                "narration": "Ab terminal mein code run karke result check karte hain. Dekho har input par kitna crisp, clear aur instant output aa raha hai.",
            },
            {
                "badge": "PRO TIPS",
                "headline": "Best Practices & Next Level",
                "filename": "checklist.md",
                "bullets": [
                    "Push clean code to GitHub",
                    "Document usage in README.md",
                    "Add End Screen & Playlist link",
                ],
                "code": "",
                "narration": "Pro tip yaad rakhna: har project ke baad code ko GitHub par push karo, README update karo, aur YouTube par related playlist zaroor link karo.",
            },
            {
                "badge": "OUTRO",
                "headline": "Get Source Code & Subscribe!",
                "filename": "github.com",
                "bullets": [
                    "GitHub: fuzzutechsolution/yt",
                    "Full article on FuzzuTech Blogger",
                    "Comment your next coding project!",
                ],
                "code": "",
                "narration": "Complete source code GitHub aur Blogger par publish kar diya hai, link description mein hai. Video pasand aayi toh like karo, next project comment mein batao, aur FuzzuTech ko subscribe zaroor karo!",
            },
        ]

    playlist = "Flutter Complete Projects (Zero to Pro)" if is_flutter else "Python Practical & Cybersecurity Projects"
    tags = [
        "fuzzutech", "coding in hinglish", "python projects", "flutter tutorial",
        "cybersecurity", "source code", "github project", "learn coding",
        "software developer india", "programming tutorial",
    ]
    if is_security:
        tags.extend(["ethical hacking", "cyber safety"])
    if is_flutter:
        tags.extend(["flutter", "dart", "mobile app development"])

    hashtags = ["#FuzzuTech", "#Flutter" if is_flutter else "#Python", "#Coding", "#Programming"]
    description = (
        f"{title}\n\n"
        f"📂 Complete Source Code (GitHub):\n{config.GITHUB_REPO_URL}\n\n"
        f"📝 Full Written Guide (Blogger):\nhttps://www.blogger.com/blog/posts/{config.BLOGGER_BLOG_ID}\n\n"
        f"🎯 Topic Covered: {topic_title}\n"
        f"📺 Recommended Playlist (End Screen): {playlist}\n\n"
        "📌 Timestamps:\n"
        "00:00 Intro & Project Goal\n"
        "00:15 Project Setup\n"
        "00:30 Core Coding Logic\n"
        "00:45 Live Output & Pro Tips\n\n"
        "🔔 Subscribe to @fuzzutech for Python, Flutter, AI & Cybersecurity projects!\n\n"
        f"{' '.join(hashtags)}\n"
    )

    return {
        "video_title": title,
        "thumbnail_headline": "BUILD THIS NOW" if fmt == "long" else "CODE HACK 2026",
        "thumbnail_subtext": "FREE CODE • GITHUB • FUZZUTECH",
        "playlist_suggestion": playlist,
        "description": description,
        "tags": tags,
        "hashtags": hashtags,
        "scenes": scenes,
    }


def create_content_plan(
    topic_item: dict[str, Any],
    channel_report: dict[str, Any] | None = None,
    forced_format: str | None = None,
) -> dict[str, Any]:
    topic_title = topic_item["title"]
    fmt, duration_note = _choose_format(topic_title, forced_format)
    bgm = _choose_bgm(topic_title)
    publish_window = _compute_viral_publish_time(fmt)
    code_filename, project_code = _build_runnable_project_code(topic_title)

    plan_body = _plan_with_gemini(topic_title, fmt, duration_note, channel_report or {})
    planner_engine = "gemini_free" if plan_body else "free_local_coding_engine"
    if not plan_body:
        plan_body = _plan_locally(topic_title, fmt, code_filename, project_code)

    plan = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "slug": _short_slug(topic_title),
        "source_topic": topic_item,
        "format": fmt,
        "resolution": [1080, 1920] if fmt == "short" else [1920, 1080],
        "recommended_duration": duration_note,
        "planner_engine": planner_engine,
        "bgm": bgm,
        "publish_schedule": publish_window,
        "code_filename": code_filename,
        "project_code": project_code,
        "github_repo_url": config.GITHUB_REPO_URL,
        "blogger_blog_id": config.BLOGGER_BLOG_ID,
        **plan_body,
    }

    out_path = config.DATA_DIR / "latest_content_plan.json"
    out_path.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
    return plan
