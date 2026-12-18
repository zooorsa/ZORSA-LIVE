import json
import os
import re
from datetime import datetime, timezone
import feedparser
import requests

GEMINI_KEY = os.getenv("GEMINI_API_KEY", "").strip()
DATA_FILE = "sample_data.json"

RSS_FEEDS = [
    "https://trends.google.com/trending/rss?geo=US",
    "https://feeds.bbci.co.uk/sport/football/rss.xml",
]

FOOTBALL_TERMS = {
    "football", "soccer", "uefa", "fifa", "champions league", "premier league",
    "la liga", "serie a", "ligue 1", "real madrid", "barcelona", "liverpool",
    "arsenal", "chelsea", "manchester", "psg", "inter", "milan", "juventus",
    "bayern", "mbappe", "salah", "haaland", "mahrez", "hakimi", "ronaldo",
    "messi", "yamal", "goal", "match", "transfer", "coach", "manager"
}

def make_slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (s[:55] or "football-trend")

def collect_headlines():
    items = []
    for url in RSS_FEEDS:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:15]:
                title = (entry.get("title") or "").strip()
                summary = (entry.get("summary") or "")[:300].strip()
                text_low = (title + " " + summary).lower()
                if "bbci.co.uk" in url or any(k in text_low for k in FOOTBALL_TERMS):
                    items.append({"title": title, "raw": summary})
        except Exception as e:
            print("RSS error:", url, e)
    seen, unique = set(), []
    for it in items:
        if it["title"] not in seen:
            seen.add(it["title"])
            unique.append(it)
    return unique[:3]

def rewrite_with_gemini(headline, raw_summary):
    if not GEMINI_KEY:
        return {
            "title_ar": f"متابعة رياضية: {headline}",
            "title_en": headline,
            "summary_ar": "خبر رياضي رائج تتم متابعة تفاصيله وتحديثها تلقائياً على Zorsa Live.",
            "summary_en": raw_summary or "Trending football story tracked automatically on Zorsa Live.",
        }
    prompt = f"""You are a football news editor for Zorsa Live.
Rewrite this football headline into a short, original, factual news card in BOTH Arabic and English.
Do NOT invent facts not implied by the headline/snippet.
Return ONLY valid JSON with keys: title_ar, title_en, summary_ar, summary_en.
Headline: {headline}
Snippet: {raw_summary}"""

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_KEY}"
    resp = requests.post(url, json={
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json"}
    }, timeout=25)
    resp.raise_for_status()
    txt = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    return json.loads(txt)

def main():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    headlines = collect_headlines()
    existing = {t.get("slug") for t in data.get("trends", [])}
    added = 0

    for h in headlines:
        slug = f"ai-{make_slug(h['title'])}"
        if slug in existing:
            continue
        try:
            card = rewrite_with_gemini(h["title"], h["raw"])
            data.setdefault("trends", []).insert(0, {
                "slug": slug,
                "title_ar": card["title_ar"],
                "title_en": card["title_en"],
                "summary_ar": card["summary_ar"],
                "summary_en": card["summary_en"],
                "source": "Zorsa Live AI"
            })
            existing.add(slug)
            added += 1
        except Exception as e:
            print("AI rewrite skipped:", e)

    data["trends"] = data.get("trends", [])[:12]
    data["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Done. Added {added} new trending football items.")

if __name__ == "__main__":
    main()
