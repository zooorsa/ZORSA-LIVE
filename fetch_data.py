#!/usr/bin/env python3
"""Fetch football fixtures/standings from football-data.org (optional)
and watch early sports trends via Google Trends RSS.
Falls back cleanly to data/sample_data.json if API keys are not configured.
"""
import json
import os
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE_PATH = os.path.join(BASE_DIR, "data", "sample_data.json")
LATEST_PATH = os.path.join(BASE_DIR, "data", "latest_data.json")
LIVE_SCORES_PATH = os.path.join(BASE_DIR, "data", "live-scores.json")

FOOTBALL_DATA_KEY = os.getenv("FOOTBALL_DATA_API_KEY", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
TRENDS_RSS_URL = "https://trends.google.com/trending/rss?geo=US"

SPORTS_KEYWORDS = {
    "football", "soccer", "uefa", "fifa", "champions league", "premier league",
    "la liga", "serie a", "ligue 1", "real madrid", "barcelona", "liverpool",
    "arsenal", "psg", "inter", "mbappe", "salah", "haaland", "mahrez", "hakimi",
    "ronaldo", "messi", "match", "score", "goal", "transfer"
}


def load_base_data():
    if os.path.exists(LATEST_PATH):
        with open(LATEST_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def fetch_football_data_org(api_key):
    import requests
    headers = {"X-Auth-Token": api_key}
    url = "https://api.football-data.org/v4/matches"
    resp = requests.get(url, headers=headers, timeout=20)
    resp.raise_for_status()
    payload = resp.json()
    matches = []
    for m in payload.get("matches", [])[:25]:
        comp = m.get("competition", {})
        home = m.get("homeTeam", {})
        away = m.get("awayTeam", {})
        score = m.get("score", {}).get("fullTime", {})
        home_name = home.get("shortName") or home.get("name", "Home")
        away_name = away.get("shortName") or away.get("name", "Away")
        comp_name = comp.get("name", "Football")
        matches.append({
            "id": f"match-{m.get('id')}",
            "league_code": comp.get("code", "GEN"),
            "league_ar": comp_name,
            "league_en": comp_name,
            "home_ar": home_name,
            "home_en": home_name,
            "away_ar": away_name,
            "away_en": away_name,
            "utc_date": m.get("utcDate", datetime.now(timezone.utc).isoformat()),
            "status": m.get("status", "SCHEDULED"),
            "score_home": score.get("home"),
            "score_away": score.get("away"),
            "venue_ar": m.get("venue") or "يُحدد لاحقاً",
            "venue_en": m.get("venue") or "TBD",
            "h2h_ar": "يتم تحديث إحصائيات المواجهات المباشرة تلقائياً عند توفر البيانات.",
            "h2h_en": "Head-to-head statistics update automatically when available.",
            "preview_ar": f"تغطية بيانات مباراة {home_name} ضد {away_name} ضمن {comp_name}.",
            "preview_en": f"Match data coverage for {home_name} vs {away_name} in {comp_name}."
        })
    return matches


def fetch_early_sports_trends():
    try:
        import feedparser
        feed = feedparser.parse(TRENDS_RSS_URL)
        found = []
        for entry in feed.entries[:25]:
            title = (entry.get("title") or "").strip()
            lower = title.lower()
            if any(k in lower for k in SPORTS_KEYWORDS):
                slug = "".join(c if c.isalnum() else "-" for c in lower).strip("-")[:60]
                found.append({
                    "slug": f"trend-{slug}",
                    "title_ar": f"آخر المستجدات الرياضية حول: {title}",
                    "title_en": f"Latest Football Trend: {title}",
                    "summary_ar": f"متابعة أولية لارتفاع البحث عن {title} ضمن أخبار كرة القدم العالمية.",
                    "summary_en": f"Early-signal update on rising search interest around {title} in world football.",
                    "source": "Google Trends RSS"
                })
        return found[:5]
    except Exception as exc:
        print(f"[trends] skipped: {exc}")
        return []


def main():
    data = load_base_data()
    data["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    if FOOTBALL_DATA_KEY:
        try:
            matches = fetch_football_data_org(FOOTBALL_DATA_KEY)
            if matches:
                data["matches"] = matches
                data["source"] = "football-data.org"
                print(f"[api] fetched {len(matches)} matches from football-data.org")
        except Exception as exc:
            print(f"[api] fallback to existing data: {exc}")
    else:
        print("[api] FOOTBALL_DATA_API_KEY not set, using sample/cached data.")

    trends = fetch_early_sports_trends()
    if trends:
        existing_slugs = {t["slug"] for t in data.get("trends", [])}
        for t in trends:
            if t["slug"] not in existing_slugs:
                data.setdefault("trends", []).insert(0, t)
        data["trends"] = data["trends"][:10]
        print(f"[trends] detected {len(trends)} early sports trends.")

    with open(LATEST_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    live_payload = {
        "updated_at": data["updated_at"],
        "matches": [
            {
                "id": m["id"],
                "status": m["status"],
                "score_home": m["score_home"],
                "score_away": m["score_away"],
            }
            for m in data.get("matches", [])
        ]
    }
    with open(LIVE_SCORES_PATH, "w", encoding="utf-8") as f:
        json.dump(live_payload, f, ensure_ascii=False, indent=2)

    print("[done] wrote data/latest_data.json and data/live-scores.json")


if __name__ == "__main__":
    main()
