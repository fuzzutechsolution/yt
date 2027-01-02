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


def _plan_with_gemini(topic_title: str, fmt: str, duration_note: str, channel_report: dict[str, Any], code_filename: str) -> dict[str, Any] | None:
    if not config.GEMINI_API_KEY:
        return None
    try:
        from google import genai

        client = genai.Client(api_key=config.GEMINI_API_KEY)
        scene_guide = (
            "Generate EXACTLY 3 ultra-punchy scenes (25-32 seconds TOTAL for maximum Shorts retention!). "
            "Scene 1 MUST have is_cover=true, a 2-3 word BIG shock-question/curiosity headline + 2-3 word sub_headline (like 'PASSWORD SAFE?' / 'CHECK IN 5 SEC'). "
            "Scene 2 MUST show a REAL, topic-specific 4-6 line code snippet (never generic!). "
            "Scene 3 is a fast CTA ('Comment CODE + Subscribe FuzzuTech!')."
            if fmt == "short"
            else "Generate 6 engaging coding tutorial scenes (Intro hook, Architecture/Concept, Setup, Core Code, Live Terminal Output, Outro + GitHub/Playlist CTA). Each coding scene must have real topic-specific code."
        )
        prompt = f"""
You are a viral YouTube strategist for "FuzzuTech" (@fuzzutech) aiming for 10K+ Shorts views & 4,000 watch hours.
Language: {config.CHANNEL_LANGUAGE} (natural Indian Hinglish — Hindi in Roman script + crisp English tech terms, conversational & energetic).
Channel winners: "Your Password Is Safe?" (773 views), "UPI QR Code ke andar kya likha hota hai?" (425 views), "10 Python Projects" (1,500 views).

Trending topic: "{topic_title}"
Format: {fmt} ({duration_note})
Project filename: {code_filename}

{scene_guide}

Return ONLY valid JSON (no markdown fences) with these exact keys:
{{
  "video_title": "Viral high-CTR title under 85 chars with 1-2 emojis{' and #Shorts #FuzzuTech' if fmt == 'short' else ''}",
  "thumbnail_headline": "2-4 BIG PUNCHY WORDS (unique to this topic)",
  "thumbnail_subtext": "3-5 word hook badge",
  "description": "Engaging Hinglish SEO description with GitHub link {config.GITHUB_REPO_URL} and CTA to @fuzzutech",
  "tags": ["10-12 lowercase SEO tags"],
  "hashtags": ["#FuzzuTech", "#Python", "#Coding", "{'#Shorts' if fmt == 'short' else '#Programming'}"],
  "project_code": "Complete clean runnable {code_filename} starter source code specifically for '{topic_title}' (25-60 lines, no markdown fences)",
  "scenes": [
    {{
      "badge": "SHOCKING TRUTH / PRO SECRET / CODE / OUTPUT / CTA",
      "headline": "Short punchy headline (max 5 words)",
      "sub_headline": "Optional 2-4 words for Scene 1 cover only",
      "filename": "{code_filename}",
      "is_cover": false,
      "bullets": ["Short unique point 1", "Short unique point 2"],
      "code": "Optional 3-6 line REAL topic-specific code or empty string",
      "narration": "Energetic Hinglish voiceover (14-24 words for Shorts, 20-30 words for Long). No emojis, no markdown."
    }}
  ]
}}
"""
        resp = client.models.generate_content(model=config.GEMINI_MODEL, contents=prompt)
        parsed = json.loads(_clean_json_block(resp.text or ""))
        if parsed.get("scenes") and parsed.get("video_title"):
            if fmt == "short" and parsed["scenes"]:
                parsed["scenes"][0]["is_cover"] = True
            print(f"[content_planner] Gemini ({config.GEMINI_MODEL}) generated viral unique plan!")
            return parsed
    except Exception as exc:
        print(f"[content_planner] Gemini fallback to local unique engine: {exc}")
    return None


import hashlib


def _build_unique_short_script(topic_title: str, short_topic: str, code_filename: str) -> dict[str, Any]:
    """Generate a TRULY UNIQUE, curiosity-driven Hinglish Short (zero repetitive templates!)."""
    digest = int(hashlib.md5(topic_title.lower().encode("utf-8")).hexdigest()[:8], 16)
    lower = topic_title.lower()

    # Topic-specific cover headline (3-4 BIG words shown in Shorts grid!)
    if "password" in lower or "login" in lower:
        cover_top, cover_bot = "PASSWORD SAFE?", "CHECK IN 5 SEC"
        code = "import math, re\npwd = input('Password: ')\npool = 94 if re.search(r'[\\W_]', pwd) else 62\nbits = len(pwd) * math.log2(pool)\nprint('CRACKED!' if bits < 50 else 'STRONG!')"
        narration_mid = "Entropy calculate karo: agar password fifty bits se kam hai toh brute force se kuch hi seconds mein toot sakta hai."
    elif "qr" in lower or "upi" in lower:
        cover_top, cover_bot = "QR KE ANDAR", "KYA CHHUPA HAI?"
        code = "from urllib.parse import parse_qs, urlparse\nupi = 'upi://pay?pa=shop@okaxis&am=500'\nprint(parse_qs(urlparse(upi).query))"
        narration_mid = "Har UPI QR ke andar ek normal URL string chhupi hoti hai jismein payee ID, amount aur merchant code likha hota hai."
    elif "phish" in lower or "fake" in lower or "scam" in lower or "url" in lower or "link" in lower:
        cover_top, cover_bot = "FAKE LINK?", "PAKDO INSTANTLY!"
        code = "import tldextract\next = tldextract.extract('login.paytm.evil.xyz')\nprint('REAL DOMAIN:', f'{ext.domain}.{ext.suffix}')"
        narration_mid = "Hackers asli domain ko subdomain mein chhupa dete hain. Real domain hamesha dot se pehle last two words hote hain."
    elif "cyber" in lower or "hack" in lower or "security" in lower:
        cover_top, cover_bot = "CYBER ALERT!", "HIDDEN RISK?"
        code = "import socket\nfor port in (21, 22, 80, 443, 3389):\n    s = socket.socket(); s.settimeout(0.4)\n    if s.connect_ex(('127.0.0.1', port)) == 0:\n        print('OPEN PORT:', port)"
        narration_mid = "Aapke laptop par open ports hackers ke liye khule darwaze jaise hote hain. Python ke sirf paanch lines se scan kar sakte ho."
    elif "flutter" in lower or "dart" in lower or "app" in lower:
        cover_top, cover_bot = "FLUTTER TRICK", "10X FASTER UI!"
        code = "class SmartBtn extends StatelessWidget {\n  const SmartBtn({super.key, required this.label});\n  final String label;\n  @override\n  Widget build(ctx) => FilledButton(\n    onPressed: () {}, child: Text(label));\n}"
        narration_mid = "Repeated widgets ko reusable StatelessWidget mein nikaal do — code half ho jayega aur Flutter rebuilds super fast honge."
    elif "agent" in lower or "ai" in lower or "llm" in lower or "bot" in lower:
        cover_top, cover_bot = "AI AGENT", "KHUD KAAM KAREGA?"
        code = "def agent_loop(goal, tools):\n    step = plan_next(goal)\n    result = tools[step.name](**step.args)\n    return verify(goal, result)"
        narration_mid = "Normal chatbot sirf jawab deta hai, lekin AI agent khud plan banata hai, tools chalata hai, aur kaam verify karke complete karta hai."
    elif "dsa" in lower or "algo" in lower or "sort" in lower:
        cover_top, cover_bot = "BIG-O TRAP!", "CODE SLOW KYUN?"
        code = "# O(n^2) slow vs O(n) fast\nseen = set()\nfor x in nums:\n    if x in seen: return True\n    seen.add(x)"
        narration_mid = "Nested loop lagane par code ten thousand times slow ho sakta hai. Ek simple Python set se wahi kaam O of n mein hota hai."
    else:
        words = [w.upper() for w in short_topic.replace(":", "").split() if len(w) >= 2]
        cover_top = " ".join(words[:2]) or "PYTHON SECRET"
        cover_bot = " ".join(words[2:4]) or "NOBODY TELLS!"
        code = f"# {short_topic[:32]}\nimport time\nt0 = time.perf_counter()\nrun_project()\nprint(f'Done in {{time.perf_counter()-t0:.2f}}s')"
        narration_mid = f"{short_topic} mein sabse bada game-changer hota hai sahi architecture choose karna aur unnecessary manual steps automate karna."

    hooks = [
        f"Ruko! {short_topic} ke baare mein ye shocking truth 99% log nahi jante!",
        f"Kya aap bhi {short_topic} galat tareeke se kar rahe ho? Ye dekho!",
        f"Sirf 30 seconds mein samjho {short_topic} ka real secret!",
        f"Hackers aur pro developers {short_topic} kaise use karte hain? Dekho!",
    ]
    ctas = [
        "Full free code GitHub par hai — comment CODE aur subscribe FuzzuTech!",
        "Aise hi daily real coding hacks ke liye abhi FuzzuTech subscribe karo!",
        "Save kar lo is Short ko — next part miss mat karna, subscribe FuzzuTech!",
    ]
    hook_line = hooks[digest % len(hooks)]
    cta_line = ctas[(digest // 3) % len(ctas)]
    badge_options = ["SHOCKING TRUTH", "PRO SECRET", "MUST KNOW", "DEVELOPER ALERT", "QUICK HACK"]
    top_badge = badge_options[digest % len(badge_options)]

    scenes = [
        {
            "badge": top_badge,
            "headline": cover_top,
            "sub_headline": cover_bot,
            "filename": code_filename,
            "is_cover": True,
            "bullets": [short_topic[:42], "Full Free Code on GitHub"],
            "code": "",
            "narration": hook_line,
        },
        {
            "badge": "EXPLAINED",
            "headline": cover_bot,
            "filename": code_filename,
            "bullets": ["Asli concept in 10 sec", f"Topic: {short_topic[:28]}"],
            "code": code,
            "narration": narration_mid,
        },
        {
            "badge": "NEXT STEP",
            "headline": "Code Chahiye?",
            "filename": "github.com",
            "bullets": ["GitHub: fuzzutechsolution/yt", "Comment 'CODE' below!"],
            "code": "",
            "narration": cta_line,
        },
    ]

    title_styles = [
        f"{cover_top.title()} {cover_bot.title()} | {short_topic[:42]} #Shorts #FuzzuTech",
        f"{short_topic[:55]} 😱 {cover_top.title()} #Python #Shorts",
        f"99% Devs Miss This: {short_topic[:45]} 🔥 #Shorts #Coding",
    ]
    title = title_styles[digest % len(title_styles)][:95]
    return {"title": title, "cover_top": cover_top, "cover_bot": cover_bot, "scenes": scenes}


def _plan_locally(topic_title: str, fmt: str, code_filename: str, project_code: str) -> dict[str, Any]:
    # Clean topic title: remove misleading duration claims & dangling prepositions ('in', 'with', 'for', 'to')
    short_topic = re.sub(r"\[\s*\d+\s*(?:hours?|hrs?|min)\s*\]", "", topic_title, flags=re.I)
    short_topic = short_topic.split(":")[0].split("|")[0].strip()
    if len(short_topic) > 54:
        words = short_topic.split()[:7]
        dangling = {"in", "with", "to", "for", "of", "from", "and", "or", "by", "on", "at", "a", "an", "the"}
        while len(words) > 3 and words[-1].lower().strip("-:,") in dangling:
            words.pop()
        short_topic = " ".join(words).strip(" -:,")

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
        uniq = _build_unique_short_script(topic_title, short_topic, code_filename)
        title = uniq["title"]
        scenes = uniq["scenes"]
        thumb_h = uniq["cover_top"]
        thumb_s = uniq["cover_bot"]
    else:
        thumb_h = "BUILD THIS NOW"
        thumb_s = "FREE CODE • GITHUB • FUZZUTECH"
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
        "thumbnail_headline": thumb_h,
        "thumbnail_subtext": thumb_s,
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

    plan_body = _plan_with_gemini(topic_title, fmt, duration_note, channel_report or {}, code_filename)
    planner_engine = f"gemini:{config.GEMINI_MODEL}" if plan_body else "free_local_unique_engine"
    if not plan_body:
        plan_body = _plan_locally(topic_title, fmt, code_filename, project_code)
    else:
        if plan_body.get("project_code"):
            project_code = str(plan_body.pop("project_code"))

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
