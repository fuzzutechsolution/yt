"""
FuzzuTech (@fuzzutech) Project: Python for Cybersecurity (Intermediate) Building your own Automated Vulnerability Scanner (Tutorial)
GitHub: https://github.com/fuzzutechsolution/yt
Blogger: https://www.blogger.com/blog/posts/5868977856831527686
"""

from datetime import datetime
import re


def analyze_input(value: str) -> dict:
    """Validate and inspect input for safety and structure."""
    suspicious_patterns = [r"login", r"verify", r"free-gift", r"urgent", r"password"]
    hits = [p for p in suspicious_patterns if re.search(p, value, re.IGNORECASE)]
    return {
        "input": value,
        "risk_score": min(100, len(hits) * 35),
        "flags": hits,
        "status": "REVIEW" if hits else "SAFE",
        "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def main() -> None:
    print("=== FuzzuTech Practical Project ===")
    samples = [
        "https://flutter.dev/docs",
        "http://free-gift-login-verify.example.com",
    ]
    for item in samples:
        result = analyze_input(item)
        print(f"[{result['status']}] score={result['risk_score']} -> {result['input']}")


if __name__ == "__main__":
    main()
