#!/usr/bin/env python3
"""Static site generator for Zorsa Live (Arabic & English).
Uses only Python standard library so it builds anywhere with zero dependencies.
"""
import html
import json
import os
import shutil
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "data", "site_config.json")
LATEST_PATH = os.path.join(BASE_DIR, "data", "latest_data.json")
SAMPLE_PATH = os.path.join(BASE_DIR, "data", "sample_data.json")
LIVE_SCORES_PATH = os.path.join(BASE_DIR, "data", "live-scores.json")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
DIST_DIR = os.path.join(BASE_DIR, "dist")


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def esc(text):
    return html.escape(str(text or ""), quote=True)


def ad_slot_html(cfg, label):
    if cfg.get("adsense_enabled") and cfg.get("adsense_client", "").startswith("ca-pub-"):
        return f"""<div class="ad-slot">
<ins class="adsbygoogle" style="display:block" data-ad-client="{esc(cfg['adsense_client'])}" data-ad-slot="0000000000" data-ad-format="auto" data-full-width-responsive="true"></ins>
</div>"""
    return f'<div class="ad-slot">{esc(label)}</div>'


def status_badge(status, lang):
    s = (status or "SCHEDULED").upper()
    if s in ("LIVE", "IN_PLAY", "PAUSED"):
        return "badge-live", ("مباشر الآن" if lang == "ar" else "LIVE")
    if s == "FINISHED":
        return "badge-finished", ("انتهت" if lang == "ar" else "FT")
    return "badge-scheduled", ("قادمة" if lang == "ar" else "Upcoming")


def render_shell(cfg, lang, title, desc, rel_path, body_html, alt_rel_path, extra_head=""):
    is_ar = lang == "ar"
    dir_attr = "rtl" if is_ar else "ltr"
    alt_lang = "en" if is_ar else "ar"
    domain = cfg["domain"].rstrip("/")
    canonical = f"{domain}/{lang}/{rel_path}"
    alt_url = f"{domain}/{alt_lang}/{alt_rel_path}"

    brand = esc(cfg["brand_name"])
    nav_home = "الرئيسية" if is_ar else "Home"
    nav_matches = "مباريات اليوم" if is_ar else "Matches"
    nav_standings = "الترتيب" if is_ar else "Standings"
    nav_trends = "ترند الرياضة" if is_ar else "Trends"
    switch_label = "EN" if is_ar else "عربي"
    footer_about = "من نحن" if is_ar else "About"
    footer_privacy = "سياسة الخصوصية" if is_ar else "Privacy Policy"
    footer_terms = "الشروط وإخلاء المسؤولية" if is_ar else "Terms & Disclaimer"
    footer_contact = "اتصل بنا" if is_ar else "Contact"
    copyright_txt = (
        f"© {datetime.now(timezone.utc).year} {brand} — موقع رياضي إخباري وإحصائي. لا نستضيف أي بث مباشر مقرصن."
        if is_ar
        else f"© {datetime.now(timezone.utc).year} {brand} — Football schedules, stats & analysis. No pirated streams hosted."
    )

    adsense_script = ""
    if cfg.get("adsense_enabled") and cfg.get("adsense_client", "").startswith("ca-pub-"):
        adsense_script = f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={esc(cfg["adsense_client"])}" crossorigin="anonymous"></script>'

    return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{dir_attr}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)} | {brand}</title>
  <meta name="description" content="{esc(desc)}">
  <link rel="canonical" href="{esc(canonical)}">
  <link rel="alternate" hreflang="{lang}" href="{esc(canonical)}">
  <link rel="alternate" hreflang="{alt_lang}" href="{esc(alt_url)}">
  <link rel="alternate" hreflang="x-default" href="{esc(domain)}/en/{esc(alt_rel_path)}">
  <link rel="stylesheet" href="/assets/style.css">
  {adsense_script}
  {extra_head}
</head>
<body>
<header>
  <div class="container nav">
    <a class="brand" href="/{lang}/index.html">Zorsa <span>Live</span></a>
    <nav class="nav-links">
      <a href="/{lang}/index.html">{nav_home}</a>
      <a href="/{lang}/index.html#matches">{nav_matches}</a>
      <a href="/{lang}/standings.html">{nav_standings}</a>
      <a href="/{lang}/index.html#trends">{nav_trends}</a>
      <a class="lang-switch" href="/{alt_lang}/{esc(alt_rel_path)}">{switch_label}</a>
    </nav>
  </div>
</header>
<main class="container">
  {body_html}
</main>
<footer>
  <div class="container">
    <div class="footer-links">
      <a href="/{lang}/about.html">{footer_about}</a>
      <a href="/{lang}/privacy.html">{footer_privacy}</a>
      <a href="/{lang}/terms.html">{footer_terms}</a>
      <a href="/{lang}/contact.html">{footer_contact}</a>
    </div>
    <p>{copyright_txt}</p>
  </div>
</footer>
<script src="/assets/app.js"></script>
</body>
</html>"""


def write_file(rel_path, content):
    full = os.path.join(DIST_DIR, rel_path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


def build_home(cfg, data, lang):
    is_ar = lang == "ar"
    matches = data.get("matches", [])
    trends = data.get("trends", [])
    updated_at = data.get("updated_at", "")

    cards = []
    for m in matches:
        b_cls, b_txt = status_badge(m.get("status"), lang)
        home = m["home_ar"] if is_ar else m["home_en"]
        away = m["away_ar"] if is_ar else m["away_en"]
        league = m["league_ar"] if is_ar else m["league_en"]
        sh, sa = m.get("score_home"), m.get("score_away")
        score_txt = f"{sh} - {sa}" if sh is not None and sa is not None else "VS"
        more = "تفاصيل المباراة والقنوات" if is_ar else "Match Details & Channels"
        cards.append(f"""<article class="card">
  <div class="card-top">
    <span>{esc(league)}</span>
    <span class="badge {b_cls}">{b_txt}</span>
  </div>
  <div class="teams">
    <span>{esc(home)}</span>
    <span class="score" data-score-id="{esc(m['id'])}">{esc(score_txt)}</span>
    <span>{esc(away)}</span>
  </div>
  <div class="card-foot">
    <span data-utc="{esc(m['utc_date'])}">{esc(m['utc_date'])}</span>
    <a href="/{lang}/matches/{esc(m['id'])}.html">{more}</a>
  </div>
</article>""")

    trend_cards = []
    for t in trends:
        t_title = t["title_ar"] if is_ar else t["title_en"]
        t_sum = t["summary_ar"] if is_ar else t["summary_en"]
        trend_cards.append(f"""<article class="card">
  <div class="card-top"><span>{esc(t.get('source', 'Trend'))}</span></div>
  <h3>{esc(t_title)}</h3>
  <p style="color:var(--muted);font-size:0.92rem;">{esc(t_sum)}</p>
</article>""")

    ad_label = "مساحة إعلانية جاهزة لـ Google AdSense" if is_ar else "AdSense-ready display ad slot"
    hero_h = "مباريات اليوم، النتائج، وجداول الدوريات العالمية" if is_ar else "Today's Matches, Scores & Global Football Standings"
    hero_p = (
        "منصة Zorsa Live تقدم تغطية رياضية محدثة آلياً لمواعيد المباريات بتوقيتك المحلي، القنوات الناقلة الرسمية، وإحصائيات المواجهات."
        if is_ar
        else "Zorsa Live delivers automated football schedules in your local timezone, official viewing options, and match previews."
    )
    updated_lbl = "آخر تحديث للبيانات" if is_ar else "Last data update"
    sec_matches = "أبرز المباريات" if is_ar else "Featured Matches"
    sec_trends = "مواضيع رياضية صاعدة (Early Trends)" if is_ar else "Rising Football Trends"

    body = f"""<section class="hero">
  <h1>{hero_h}</h1>
  <p>{hero_p}</p>
  <div class="meta-bar">{updated_lbl}: <span data-utc="{esc(updated_at)}">{esc(updated_at)}</span></div>
</section>
{ad_slot_html(cfg, ad_label)}
<h2 class="section-title" id="matches">{sec_matches}</h2>
<section class="grid">{''.join(cards)}</section>
{ad_slot_html(cfg, ad_label)}
<h2 class="section-title" id="trends">{sec_trends}</h2>
<section class="grid">{''.join(trend_cards)}</section>"""

    page_title = "مباريات اليوم والنتائج" if is_ar else "Today's Football Matches & Scores"
    page_desc = hero_p
    write_file(f"{lang}/index.html", render_shell(cfg, lang, page_title, page_desc, "index.html", body, "index.html"))
    return f"{lang}/index.html"


def build_match_page(cfg, m, lang):
    is_ar = lang == "ar"
    home = m["home_ar"] if is_ar else m["home_en"]
    away = m["away_ar"] if is_ar else m["away_en"]
    league = m["league_ar"] if is_ar else m["league_en"]
    venue = m["venue_ar"] if is_ar else m["venue_en"]
    h2h = m["h2h_ar"] if is_ar else m["h2h_en"]
    preview = m["preview_ar"] if is_ar else m["preview_en"]
    b_cls, b_txt = status_badge(m.get("status"), lang)
    sh, sa = m.get("score_home"), m.get("score_away")
    score_txt = f"{sh} - {sa}" if sh is not None and sa is not None else "VS"

    broadcasters = cfg.get("official_broadcasters", {}).get(m.get("league_code"), {})
    mena = broadcasters.get("mena", "Official local broadcaster")
    uk = broadcasters.get("uk", "Check local listings")
    us = broadcasters.get("us", "Check local listings")

    schema = json.dumps({
        "@context": "https://schema.org",
        "@type": "SportsEvent",
        "name": f"{home} vs {away}",
        "startDate": m["utc_date"],
        "location": {"@type": "Place", "name": venue},
        "competitor": [
            {"@type": "SportsTeam", "name": home},
            {"@type": "SportsTeam", "name": away}
        ]
    }, ensure_ascii=False)
    extra_head = f'<script type="application/ld+json">{schema}</script>'

    ad_label = "مساحة إعلانية داخل صفحة المباراة (AdSense Ready)" if is_ar else "In-article ad slot (AdSense Ready)"
    body = f"""<section class="hero">
  <div class="card-top"><span>{esc(league)}</span><span class="badge {b_cls}">{b_txt}</span></div>
  <h1>{esc(home)} × {esc(away)}</h1>
  <div class="teams" style="max-width:420px;margin-top:12px;">
    <span>{esc(home)}</span>
    <span class="score" data-score-id="{esc(m['id'])}">{esc(score_txt)}</span>
    <span>{esc(away)}</span>
  </div>
  <div class="meta-bar">{'الموعد بتوقيتك المحلي' if is_ar else 'Local kickoff time'}: <span data-utc="{esc(m['utc_date'])}">{esc(m['utc_date'])}</span> — {esc(venue)}</div>
</section>
{ad_slot_html(cfg, ad_label)}
<section class="detail-box">
  <h2>{'قراءة ما قبل المباراة' if is_ar else 'Match Preview'}</h2>
  <p>{esc(preview)}</p>
</section>
<section class="detail-box">
  <h2>{'تاريخ المواجهات المباشرة (H2H)' if is_ar else 'Head-to-Head (H2H)'}</h2>
  <p>{esc(h2h)}</p>
</section>
<section class="detail-box">
  <h2>{'القنوات الناقلة الرسمية (بدون بث مقرصن)' if is_ar else 'Official Broadcast Channels'}</h2>
  <table>
    <tr><th>{'المنطقة' if is_ar else 'Region'}</th><th>{'الناقل الرسمي' if is_ar else 'Official Broadcaster'}</th></tr>
    <tr><td>{'الشرق الأوسط وشمال أفريقيا' if is_ar else 'MENA'}</td><td>{esc(mena)}</td></tr>
    <tr><td>{'المملكة المتحدة' if is_ar else 'United Kingdom'}</td><td>{esc(uk)}</td></tr>
    <tr><td>{'الولايات المتحدة' if is_ar else 'United States'}</td><td>{esc(us)}</td></tr>
  </table>
</section>
<section class="detail-box">
  <h2>{'أسئلة شائعة' if is_ar else 'FAQ'}</h2>
  <div class="faq-item">
    <strong>{f'متى موعد مباراة {home} و{away}؟' if is_ar else f'When is {home} vs {away}?'}</strong>
    <p>{'تبدأ المباراة في التوقيت المعروض أعلاه تلقائياً حسب منطقتك الزمنية.' if is_ar else 'Kickoff is displayed above automatically in your local timezone.'}</p>
  </div>
  <div class="faq-item">
    <strong>{'هل يوفر Zorsa Live بثاً مباشراً؟' if is_ar else 'Does Zorsa Live host live streams?'}</strong>
    <p>{'لا، نلتزم بحقوق النشر ونعرض فقط معلومات القنوات الناقلة الرسمية.' if is_ar else 'No, we respect copyright and only list official broadcast options.'}</p>
  </div>
</section>"""

    rel = f"matches/{m['id']}.html"
    title = f"{home} vs {away} - {'الموعد والقنوات الناقلة' if is_ar else 'Time, Stats & Channels'}"
    desc = preview
    write_file(f"{lang}/{rel}", render_shell(cfg, lang, title, desc, rel, body, rel, extra_head))
    return f"{lang}/{rel}"


def build_standings_page(cfg, data, lang):
    is_ar = lang == "ar"
    rows = data.get("standings", [])
    by_league = {}
    for r in rows:
        by_league.setdefault(r["league_code"], []).append(r)

    league_names = {l["code"]: (l["name_ar"] if is_ar else l["name_en"]) for l in cfg.get("leagues", [])}
    blocks = []
    for code, items in by_league.items():
        title = league_names.get(code, code)
        trs = []
        for it in sorted(items, key=lambda x: x["pos"]):
            team = it["team_ar"] if is_ar else it["team_en"]
            trs.append(f"<tr><td>{it['pos']}</td><td>{esc(team)}</td><td>{it['played']}</td><td>{it['won']}</td><td>{it['draw']}</td><td>{it['lost']}</td><td><strong>{it['pts']}</strong></td></tr>")
        blocks.append(f"""<section class="detail-box">
  <h2>{esc(title)}</h2>
  <table>
    <tr><th>#</th><th>{'الفريق' if is_ar else 'Team'}</th><th>{'لعب' if is_ar else 'P'}</th><th>{'فاز' if is_ar else 'W'}</th><th>{'تعادل' if is_ar else 'D'}</th><th>{'خسر' if is_ar else 'L'}</th><th>{'النقاط' if is_ar else 'Pts'}</th></tr>
    {''.join(trs)}
  </table>
</section>""")

    body = f"""<section class="hero">
  <h1>{'جداول ترتيب الدوريات العالمية' if is_ar else 'Global Football League Standings'}</h1>
  <p>{'تحديثات الترتيب والنقاط للدوريات الكبرى بشكل منظم وسريع.' if is_ar else 'Structured league tables and points updated automatically.'}</p>
</section>
{ad_slot_html(cfg, 'مساحة إعلانية (AdSense Ready)' if is_ar else 'AdSense-ready display ad slot')}
{''.join(blocks)}"""
    write_file(f"{lang}/standings.html", render_shell(cfg, lang, "ترتيب الدوريات" if is_ar else "League Standings", "Standings", "standings.html", body, "standings.html"))
    return f"{lang}/standings.html"


def build_legal_pages(cfg, lang):
    is_ar = lang == "ar"
    email = cfg.get("contact_email", "contact@zorsalive.com")
    pages = {
        "about.html": (
            "من نحن" if is_ar else "About Us",
            "Zorsa Live منصة رياضية ذكية متخصصة في كرة القدم العالمية، تعرض مواعيد المباريات والنتائج وجداول الترتيب والقنوات الناقلة الرسمية باللغتين العربية والإنجليزية."
            if is_ar
            else "Zorsa Live is a football information platform providing automated schedules, scores, league tables, and official broadcast information in Arabic and English."
        ),
        "privacy.html": (
            "سياسة الخصوصية" if is_ar else "Privacy Policy",
            "يحترم Zorsa Live خصوصية الزوار. قد نستخدم مستقبلاً خدمات تحليل وإعلانات مثل Google AdSense التي تعتمد على ملفات تعريف الارتباط لعرض إعلانات ملائمة حسب موافقتك."
            if is_ar
            else "Zorsa Live respects visitor privacy. We may use analytics and advertising partners such as Google AdSense which use cookies in accordance with consent rules."
        ),
        "terms.html": (
            "الشروط وإخلاء المسؤولية" if is_ar else "Terms & Disclaimer",
            "الموقع مخصص للمعلومات والإحصائيات الرياضية فقط. لا يستضيف Zorsa Live أي بث مباشر مقرصن، وجميع حقوق العلامات التجارية والشعارات محفوظة لأصحابها."
            if is_ar
            else "This website provides football information and statistics only. Zorsa Live does not host any pirated live streams; all trademarks belong to their respective owners."
        ),
        "contact.html": (
            "اتصل بنا" if is_ar else "Contact",
            f"للاستفسارات أو ملاحظات حقوق النشر والتصحيح، تواصل معنا عبر البريد الإلكتروني: {email}"
            if is_ar
            else f"For inquiries, corrections, or copyright notices, contact us at: {email}"
        )
    }
    paths = []
    for filename, (title, text) in pages.items():
        body = f'<section class="detail-box"><h1>{esc(title)}</h1><p style="margin-top:12px;">{esc(text)}</p></section>'
        write_file(f"{lang}/{filename}", render_shell(cfg, lang, title, text[:150], filename, body, filename))
        paths.append(f"{lang}/{filename}")
    return paths


def main():
    if os.path.exists(DIST_DIR):
        shutil.rmtree(DIST_DIR)
    os.makedirs(DIST_DIR, exist_ok=True)

    cfg = load_json(CONFIG_PATH)
    data = load_json(LATEST_PATH if os.path.exists(LATEST_PATH) else SAMPLE_PATH)

    # Copy static assets & live scores JSON
    shutil.copytree(ASSETS_DIR, os.path.join(DIST_DIR, "assets"))
    if os.path.exists(LIVE_SCORES_PATH):
        shutil.copy(LIVE_SCORES_PATH, os.path.join(DIST_DIR, "live-scores.json"))
    else:
        write_file("live-scores.json", json.dumps({"updated_at": data.get("updated_at"), "matches": []}, indent=2))

    # Root redirect to default language
    default_lang = cfg.get("default_lang", "ar")
    write_file("index.html", f'<!DOCTYPE html><html><head><meta http-equiv="refresh" content="0; url=/{default_lang}/index.html"></head><body><a href="/{default_lang}/index.html">Zorsa Live</a></body></html>')

    all_urls = []
    for lang in ("ar", "en"):
        all_urls.append(build_home(cfg, data, lang))
        all_urls.append(build_standings_page(cfg, data, lang))
        all_urls.extend(build_legal_pages(cfg, lang))
        for m in data.get("matches", []):
            all_urls.append(build_match_page(cfg, m, lang))

    domain = cfg["domain"].rstrip("/")
    sitemap_entries = "\n".join(f"  <url><loc>{esc(domain)}/{esc(u)}</loc></url>" for u in all_urls)
    write_file("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_entries}\n</urlset>\n')
    write_file("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {domain}/sitemap.xml\n")
    write_file("ads.txt", "# Add your Google AdSense line after approval:\n# google.com, pub-XXXXXXXXXXXXXXXX, DIRECT, f08c47fec0942fa0\n")

    print(f"[build] generated {len(all_urls)} pages in dist/")


if __name__ == "__main__":
    main()
