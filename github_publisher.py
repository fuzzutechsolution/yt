"""Exports runnable project code & auto-pushes to https://github.com/fuzzutechsolution/yt."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import shutil
import subprocess
from typing import Any

import config


def export_code_bundle(plan: dict[str, Any], run_dir: Path) -> dict[str, Any]:
    """Save clean runnable code + README.md inside run_dir/code/<slug>/."""
    slug = plan["slug"]
    filename = plan.get("code_filename", "main.py")
    code = plan.get("project_code", "")

    bundle_dir = run_dir / "code" / slug
    bundle_dir.mkdir(parents=True, exist_ok=True)
    code_path = bundle_dir / filename
    code_path.write_text(code, encoding="utf-8")

    readme = f"""# {plan.get('video_title', slug)}

> Generated for **FuzzuTech** (`{config.CHANNEL_HANDLE}`)  
> Blog Guide: https://www.blogger.com/blog/posts/{config.BLOGGER_BLOG_ID}  
> YouTube: {config.CHANNEL_URL}

## How to Run
```bash
{"flutter run" if filename.endswith(".dart") else f"python {filename}"}
```

## Topic Covered
{plan['source_topic']['title']}

## Files
- `{filename}` — Complete runnable starter code
- `README.md` — Setup & overview

---
*Auto-generated on {datetime.now().strftime('%Y-%m-%d %H:%M IST')}*
"""
    readme_path = bundle_dir / "README.md"
    readme_path.write_text(readme, encoding="utf-8")

    github_folder_url = f"{config.GITHUB_REPO_URL}/tree/{config.GITHUB_BRANCH}/{slug}"
    return {
        "bundle_dir": str(bundle_dir),
        "code_path": str(code_path),
        "readme_path": str(readme_path),
        "expected_github_url": github_folder_url,
    }


def push_to_github(plan: dict[str, Any], bundle_dir: Path) -> dict[str, Any]:
    """Copy project code into local clone of fuzzutechsolution/yt and git push."""
    slug = plan["slug"]
    repo_dir = config.GITHUB_LOCAL_CLONE

    if not repo_dir.exists():
        print(f"[github_publisher] Cloning {config.GITHUB_REPO_URL} into {repo_dir}...")
        proc = subprocess.run(
            ["git", "clone", f"{config.GITHUB_REPO_URL}.git", str(repo_dir)],
            capture_output=True, text=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"git clone failed (check GitHub login/access): {proc.stderr.strip()}")

    target_dir = repo_dir / slug
    if target_dir.exists():
        shutil.rmtree(target_dir)
    shutil.copytree(bundle_dir, target_dir)

    subprocess.run(["git", "-C", str(repo_dir), "add", slug], check=True)
    status = subprocess.run(
        ["git", "-C", str(repo_dir), "status", "--porcelain"], capture_output=True, text=True, check=True
    )
    if not status.stdout.strip():
        return {"pushed": False, "message": "No new changes to commit.", "url": f"{config.GITHUB_REPO_URL}/tree/{config.GITHUB_BRANCH}/{slug}"}

    msg = f"Add {plan.get('video_title', slug)[:72]}"
    subprocess.run(["git", "-C", str(repo_dir), "commit", "-m", msg], check=True)
    push = subprocess.run(
        ["git", "-C", str(repo_dir), "push", "origin", config.GITHUB_BRANCH],
        capture_output=True, text=True,
    )
    if push.returncode != 0:
        raise RuntimeError(f"git push failed (sign in to GitHub / gh auth login): {push.stderr.strip()}")

    return {
        "pushed": True,
        "message": f"Pushed {slug} to {config.GITHUB_REPO_URL}",
        "url": f"{config.GITHUB_REPO_URL}/tree/{config.GITHUB_BRANCH}/{slug}",
    }
