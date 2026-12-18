#!/usr/bin/env python3
"""Optional Telegram status notifier for GitHub Actions."""
import os
import sys

def main():
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    message = " ".join(sys.argv[1:]).strip() or "Zorsa Live: build completed."
    if not token or not chat_id:
        print("[telegram] secrets not configured, skipping notification.")
        return
    try:
        import requests
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        resp = requests.post(url, json={"chat_id": chat_id, "text": message}, timeout=15)
        resp.raise_for_status()
        print("[telegram] notification sent.")
    except Exception as exc:
        print(f"[telegram] failed: {exc}")

if __name__ == "__main__":
    main()
