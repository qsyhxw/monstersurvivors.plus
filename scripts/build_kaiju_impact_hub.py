#!/usr/bin/env python3
"""Data-driven static generator for the Kaiju Impact: Godzilla x Kong Titan Brawler GAME_HUB (stdlib-only)."""
import argparse
import copy
import datetime as dt
import hashlib
import html
import json
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SLUG = "kaiju-impact-godzilla-x-kong-titan-brawler"
SITE_ORIGIN = "https://monstersurvivors.plus"
DATA_DIR = ROOT / "data"
HUB_DIR = ROOT / SLUG

GA_ID = "G-511JG9F2HD"
ADSENSE_CLIENT = "ca-pub-8830315294299920"


def load_json(name: str) -> dict:
    p = DATA_DIR / name
    if not p.exists():
        raise FileNotFoundError(f"Missing required data file: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def asset_ver(web_path: str) -> str:
    rel = web_path.lstrip("/")
    p = ROOT / rel
    if not p.exists():
        raise FileNotFoundError(f"Missing referenced static asset: {p}")
    raw = p.read_bytes()
    if p.suffix.lower() in {".css", ".js", ".json", ".svg", ".txt", ".html"}:
        raw = raw.replace(b"\r\n", b"\n")
    h = hashlib.sha256(raw).hexdigest()[:8]
    return f"{web_path}?v={h}"


def image_dims(web_path: str) -> tuple[int, int]:
    """Read real pixel dimensions for WebP/PNG using stdlib only."""
    rel = web_path.lstrip("/")
    p = ROOT / rel
    if not p.exists():
        raise FileNotFoundError(f"Missing referenced image asset: {p}")
    data = p.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        w, h = struct.unpack(">II", data[16:24])
        return int(w), int(h)
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP" and len(data) >= 30:
        chunk = data[12:16]
        if chunk == b"VP8X" and len(data) >= 30:
            w = 1 + int.from_bytes(data[24:27], "little")
            h = 1 + int.from_bytes(data[27:30], "little")
            return w, h
        if chunk == b"VP8 " and len(data) >= 30:
            w = struct.unpack("<H", data[26:28])[0] & 0x3FFF
            h = struct.unpack("<H", data[28:30])[0] & 0x3FFF
            return int(w), int(h)
        if chunk == b"VP8L" and len(data) >= 25:
            bits = struct.unpack("<I", data[21:25])[0]
            w = (bits & 0x3FFF) + 1
            h = ((bits >> 14) & 0x3FFF) + 1
            return int(w), int(h)
    raise ValueError(f"Unsupported or unreadable image format: {p}")


def img_tag(web_path: str, alt: str, css_class: str = "", eager: bool = False) -> str:
    w, h = image_dims(web_path)
    src = asset_ver(web_path)
    cls = f' class="{html.escape(css_class)}"' if css_class else ""
    loading = "" if eager else ' loading="lazy"'
    return f'<img src="{src}" alt="{html.escape(alt)}" width="{w}" height="{h}"{cls}{loading}>'


def json_ld_script(obj: dict) -> str:
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{s}</script>'


def parse_utc(ts: str) -> dt.datetime:
    if len(ts) == 10 and ts[4] == "-" and ts[7] == "-":
        ts = ts + "T00:00:00+00:00"
    elif ts.endswith("Z"):
        ts = ts[:-1] + "+00:00"
    d = dt.datetime.fromisoformat(ts)
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc)


def fmt_date_human(iso_ymd: str) -> str:
    d = dt.date.fromisoformat(iso_ymd[:10])
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def fmt_month_year(iso_ymd: str) -> str:
    d = dt.date.fromisoformat(iso_ymd[:10])
    return f"{d.strftime('%B')} {d.year}"


def codes_month_label(codes_data: dict) -> str:
    return fmt_month_year(codes_data["updated"])


def filter_active_codes(codes_data: dict, as_of: dt.datetime) -> tuple[list[dict], list[dict], list[str]]:
    active: list[dict] = []
    expired: list[dict] = []
    for item in codes_data.get("expired_codes", []):
        added = item.get("added")
        exp = item.get("expires_at")
        if not added and not exp:
            continue
        if added and parse_utc(str(added)) > as_of:
            continue
        if exp and parse_utc(str(exp)) > as_of:
            continue
        expired.append(item)

    review_due: list[str] = []
    top_rb = codes_data.get("review_by")
    if top_rb and parse_utc(str(top_rb)) < as_of:
        review_due.append(str(top_rb)[:10])

    if not codes_data.get("code_system_live", False):
        return [], expired, sorted(set(review_due))

    for item in codes_data.get("active_codes", []):
        added = item.get("added")
        if added and parse_utc(str(added)) > as_of:
            continue
        exp = item.get("expires_at")
        if exp and parse_utc(str(exp)) <= as_of:
            expired.insert(0, {
                "code": item["code"],
                "reward_summary": item.get("reward_summary", "Promotional reward"),
                "added": item.get("added", "—"),
                "status": "Expired",
            })
        else:
            active.append(item)
            rb = item.get("review_by")
            if rb and parse_utc(str(rb)) < as_of:
                review_due.append(str(rb)[:10])
    return active, expired, sorted(set(review_due))


def active_code_status_short(codes_data: dict, active_codes: list[dict]) -> str:
    is_live = bool(codes_data.get("code_system_live", False))
    n = len(active_codes)
    if is_live and n > 0:
        return f"{n} active code{'s' if n != 1 else ''}"
    if is_live:
        return "0 active codes (menu live)"
    return "0 public codes (Beta)"


def dynamic_updates(pages_data: dict, codes_data: dict, active_codes: list[dict], titan_count: int, map_count: int, orig_count: int) -> list[dict]:
    n = len(active_codes)
    is_live = bool(codes_data.get("code_system_live", False))
    if is_live and n > 0:
        code_title = f"{n} Active Kaiju Impact Promo Code{'s' if n != 1 else ''} Listed (Place 98078100735527)"
    elif is_live:
        code_title = "Kaiju Impact Promo Code Menu Live (0 Active Public Codes)"
    else:
        code_title = "Kaiju Impact Codes Checked (0 Public Beta Codes + U.S.S. Argo Special Code Rules)"
    return [
        {"date": codes_data["updated"], "title": code_title, "url": f"/{SLUG}/codes/"},
        {"date": pages_data["updated"], "title": f"Expanded {titan_count}-Entity Archive (Monsterverse & {orig_count} Originals) + Real HUD Kits", "url": f"/{SLUG}/titans-roster/"},
        {"date": pages_data["updated"], "title": f"New Military Invasion Wave 1/5 HUD & Wild NPC Guide ({map_count} Verified Maps)", "url": f"/{SLUG}/military-invasion-and-npcs/"},
    ]


def breadcrumb_ld(pages_data: dict, page_title: str, page_url: str) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": pages_data["short_name"], "item": f"{SITE_ORIGIN}/{SLUG}/"},
            {"@type": "ListItem", "position": 2, "name": page_title, "item": f"{SITE_ORIGIN}{page_url}"},
        ],
    }


def faq_ld(faqs: list[dict]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": item["q"],
                "acceptedAnswer": {"@type": "Answer", "text": item["a"]},
            }
            for item in faqs
        ],
    }


def render_head(
    pages_data: dict,
    title: str,
    description: str,
    canonical_path: str,
    og_image: str,
    include_hub_css: bool,
    include_ads: bool,
    ld_blocks: list[dict],
) -> str:
    theme_href = asset_ver(f"/assets/{SLUG}/theme.css")
    hub_link = f'\n  <link rel="stylesheet" href="{asset_ver(f"/assets/{SLUG}/hub.css")}">' if include_hub_css else ""
    ads_tag = (
        f'\n  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>'
        if include_ads
        else ""
    )
    ld_html = "\n  ".join(json_ld_script(b) for b in ld_blocks)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}">
  <link rel="canonical" href="{SITE_ORIGIN}{canonical_path}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{html.escape(pages_data['site_name'])}">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(description)}">
  <meta property="og:url" content="{SITE_ORIGIN}{canonical_path}">
  <meta property="og:image" content="{SITE_ORIGIN}{og_image}">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="/favicon.ico" sizes="any">
  <link rel="stylesheet" href="{theme_href}">{hub_link}
  <script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
  <script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{GA_ID}');</script>{ads_tag}
  {ld_html}
</head>"""


def render_header(pages_data: dict, current_url: str) -> str:
    nav_links = []
    for p in pages_data["pages"]:
        if p.get("nav"):
            cur = ' aria-current="page"' if p["url"] == current_url else ""
            nav_links.append(f'<a href="{p["url"]}"{cur}>{html.escape(p["short_title"])}</a>')
    nav_html = "\n        ".join(nav_links)
    icon_src = asset_ver(f"/assets/{SLUG}/promo/icon.webp")
    return f"""  <a class="skip-link" href="#main-content">Skip to main content</a>
  <header class="ki-header">
    <div class="ki-header-inner">
      <a class="ki-brand" href="{pages_data['hub_url']}">
        <img src="{icon_src}" alt="" width="38" height="38">
        <span class="ki-brand-text">
          <span class="ki-brand-title">{html.escape(pages_data['short_name'])}</span>
          <span class="ki-brand-sub">{html.escape(pages_data['brand_subtitle'])}</span>
        </span>
      </a>
      <button type="button" id="ki-nav-toggle" class="ki-nav-toggle" aria-controls="ki-nav" aria-expanded="false">Menu</button>
      <nav id="ki-nav" class="ki-nav" aria-label="Kaiju Impact hub navigation">
        {nav_html}
      </nav>
    </div>
  </header>"""


def render_breadcrumb(pages_data: dict, current_label: str) -> str:
    return (
        f'<nav class="ki-crumb" aria-label="Breadcrumb">'
        f'<a href="{pages_data["hub_url"]}">{html.escape(pages_data["short_name"])}</a>'
        f'<span aria-hidden="true">/</span>'
        f'<span>{html.escape(current_label)}</span>'
        f'</nav>'
    )


def render_faq_section(faqs: list[dict]) -> str:
    items = []
    for item in faqs:
        link_html = ""
        if item.get("link_href") and item.get("link_label"):
            link_html = f' <a href="{html.escape(item["link_href"])}">{html.escape(item["link_label"])}</a>'
        items.append(
            f'<div class="ki-faq-item">\n'
            f'          <h3>{html.escape(item["q"])}</h3>\n'
            f'          <p>{html.escape(item["a"])}{link_html}</p>\n'
            f'        </div>'
        )
    return (
        f'<section id="faq" class="ki-faq">\n'
        f'        <h2>Frequently Asked Questions</h2>\n'
        f'        <div class="ki-faq-list">\n'
        f'          {"".join(items)}\n'
        f'        </div>\n'
        f'      </section>'
    )


def format_titan_preview(titans: list[dict], limit: int = 5) -> str:
    names = [t["name"] for t in titans[:limit]]
    if len(titans) > limit:
        return ", ".join(names) + ", and more"
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + f", and {names[-1]}"


def render_related(pages_data: dict, current_page: dict, titan_count: int, map_count: int, code_status: str, titan_preview: str) -> str:
    cards = []
    for p in pages_data["pages"]:
        if p.get("plain") or p["slug"] == "" or p["url"] == current_page["url"]:
            continue
        ct = p["card_title"].replace("{N}", str(titan_count)).replace("{M}", str(map_count))
        cd = (
            p["card_desc"]
            .replace("{N}", str(titan_count))
            .replace("{M}", str(map_count))
            .replace("{CODE_STATUS}", code_status)
            .replace("{TITAN_PREVIEW}", titan_preview)
        )
        thumb = img_tag(p["thumb"], f"{ct} icon")
        cards.append(
            f'<a class="ki-related-card" href="{p["url"]}">\n'
            f'            {thumb}\n'
            f'            <div><strong>{html.escape(ct)}</strong><span>{html.escape(cd)}</span></div>\n'
            f'          </a>'
        )
    return (
        f'<section class="ki-related" aria-label="Related Kaiju Impact guides">\n'
        f'        <h2>Next Kaiju Impact Guides</h2>\n'
        f'        <div class="ki-related-grid">\n'
        f'          {"".join(cards)}\n'
        f'        </div>\n'
        f'      </section>'
    )


def render_footer(pages_data: dict, updates: list[dict], titan_count: int, map_count: int) -> str:
    tagline = pages_data["footer"]["tagline"].replace("{N}", str(titan_count)).replace("{M}", str(map_count))
    guide_links = [
        f'<a href="{p["url"]}">{html.escape(p["short_title"])}</a>'
        for p in pages_data["pages"]
        if p.get("footer")
    ]
    upd_links = [
        f'<a href="{u["url"]}">{html.escape(u["date"])} — {html.escape(u["title"])}</a>'
        for u in updates[:3]
    ]
    js_src = asset_ver(f"/assets/{SLUG}/hub.js")
    return f"""  <footer class="site-footer" data-reg>
    <div class="footer-inner">
      <div class="footer-grid">
        <div class="footer-brand">
          <strong>{html.escape(pages_data['game'])}</strong>
          <p>{html.escape(tagline)}</p>
          <p>{html.escape(pages_data['footer']['disclaimer'])}</p>
          <span class="footer-version">{html.escape(pages_data['version_label'])} · Snapshot {html.escape(pages_data['updated'])}</span>
        </div>
        <div class="footer-col">
          <h2>Hub Guides</h2>
          <a href="{pages_data['hub_url']}">Hub Overview</a>
          {" ".join(guide_links)}
        </div>
        <div class="footer-col">
          <h2>Latest Updates</h2>
          {" ".join(upd_links)}
        </div>
        <div class="footer-col">
          <h2>Official Links</h2>
          <a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Official Roblox Page</a>
          <a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">Kaiju Impact Roblox Group</a>
        </div>
      </div>
      <div class="footer-info">
        <span>Hosted on MonsterSurvivors.plus · Unofficial Monsterverse Titan Guide Hub</span>
        <div class="footer-info-links">
          <a href="/{SLUG}/about/">About</a>
          <a href="/{SLUG}/contact/">Contact</a>
          <a href="/privacy-policy/#{SLUG}">Privacy Policy</a>
          <a href="/#more-games">More games</a>
        </div>
      </div>
    </div>
  </footer>
  <script src="{js_src}" defer></script>
</body>
</html>"""


def build_hub_page(
    pages_data: dict,
    codes_data: dict,
    roster_data: dict,
    active_codes: list[dict],
    as_of: dt.datetime,
    updates: list[dict],
) -> str:
    page_obj = next(p for p in pages_data["pages"] if p["slug"] == "")
    titans = roster_data["titans"]
    maps = roster_data["maps"]
    n = len(titans)
    m_count = len(maps)
    code_status = active_code_status_short(codes_data, active_codes)
    is_live = bool(codes_data.get("code_system_live", False))
    n_act = len(active_codes)

    title = "Kaiju Impact Guide & Wiki — Roster, Codes & Tier List"
    desc = f"Unofficial Kaiju Impact Roblox hub: {code_status}, {n}-entity skill roster, tier list, Military Invasion boss, KU data & {m_count} maps."

    strip_cards = []
    for t in titans:
        if not t.get("featured_strip"):
            continue
        strip_cards.append(
            f'<a class="ki-strip-card" href="/{SLUG}/titans-roster/#profile-{t["id"]}">\n'
            f'          {img_tag(t["icon"], f"{t["name"]} in-game model", eager=True)}\n'
            f'          <div class="ki-strip-body"><strong>{html.escape(t["name"])}</strong><span>{html.escape(t["fourth_gauge"])}</span></div>\n'
            f'        </a>'
        )

    titan_preview = format_titan_preview(titans)
    featured_cards = []
    secondary_cards = []
    for p in pages_data["pages"]:
        if not p.get("card"):
            continue
        ct = p["card_title"].replace("{N}", str(n)).replace("{M}", str(m_count))
        cd = (
            p["card_desc"]
            .replace("{N}", str(n))
            .replace("{M}", str(m_count))
            .replace("{CODE_STATUS}", code_status)
            .replace("{TITAN_PREVIEW}", titan_preview)
        )
        hot_cls = " ki-task-card-hot" if p["slug"] == "codes" else ""
        card_html = (
            f'<a class="ki-task-card{hot_cls}" href="{p["url"]}">\n'
            f'            {img_tag(p["thumb"], f"{ct} icon")}\n'
            f'            <div><h3>{html.escape(ct)}</h3><p>{html.escape(cd)}</p></div>\n'
            f'          </a>'
        )
        if p.get("card_featured"):
            featured_cards.append(card_html)
        else:
            secondary_cards.append(card_html)

    titan_names_csv = ", ".join(t["name"] for t in titans)
    has_argo = any(t["id"] == "uss-argo" for t in titans)
    argo_note = " for unlocking U.S.S. Argo" if has_argo else " for select special units"
    if is_live and n_act > 0:
        plural_is = "is 1 active public promo code" if n_act == 1 else f"are {n_act} active public promo codes"
        hub_code_faq = f"Yes. There {plural_is} listed on our Codes page (verified {codes_data['updated']}). Player reports also note restricted special giveaway codes{argo_note}."
        hub_code_preview = f"<strong>{n_act} active public code{'s' if n_act != 1 else ''}</strong> {'is' if n_act == 1 else 'are'} currently listed for Kaiju Impact (Place 98078100735527). Visit the Codes page to copy active rewards and review player-reported special code notes."
    elif is_live:
        hub_code_faq = f"The public promo code menu is enabled, with 0 active public promo codes running ({codes_data['updated']}). Player reports note restricted special creator codes{argo_note}."
        hub_code_preview = f"The promo code system is enabled, with <strong>0 active public codes</strong> running ({codes_data['updated']}). Check the Codes page for player-reported special code notes and fast G-Cells farming."
    else:
        hub_code_faq = f"As of {codes_data['updated']}, no verifiable public promo codes were found during the 500 Robux Early Access Beta. Creator footage reports restricted special giveaway codes{argo_note}, and Kaiju Alpha codes such as RETURN do not work here."
        hub_code_preview = f"<strong>0 verifiable public codes</strong> during Early Access Beta. Do not waste time on Kaiju Alpha codes like <code>RETURN</code>—use our Codes page to track public drops and player-reported special code notes."

    has_mz = any(t["id"] == "monster-zero" for t in titans)
    menu_slot_count = n - 1 if has_mz else n
    mz_clause = f"{menu_slot_count} visible slots on the official KAIJUS menu plus Monster Zero verified via combat HUD" if has_mz else f"{n} visible slots on the official KAIJUS menu"
    faqs = [
        {
            "q": "When does Kaiju Impact become free-to-play on Roblox?",
            "a": "According to the official Roblox experience description (Place 98078100735527), Kaiju Impact is currently in Paid Early Access Beta for 500 Robux, with the full free-to-play launch scheduled for mid-January (2027, based on the December 2026 release). Early Access progress carries over to full release.",
        },
        {
            "q": "Does old Kaiju Universe data transfer to Kaiju Impact?",
            "a": "Early Access gameplay commentary and player reports indicate that legacy Kaiju Universe Monsterverse Kaiju ownership and levels carry over (such as a Level 50 Monster Zero), while a creator estimates inherited G-Cells are capped near 1,000,000 (not officially confirmed). Check our Release & Data guide for full migration caveats.",
        },
        {
            "q": "Are there active Kaiju Impact codes right now?",
            "a": hub_code_faq,
        },
        {
            "q": "How many playable Kaiju and Titans are verified in this archive?",
            "a": f"This archive currently tracks {n} verified playable entities ({mz_clause}: {titan_names_csv}) across {m_count} verified arena maps.",
        },
        {
            "q": "How does the Military Invasion Boss event work in Kaiju Impact?",
            "a": "Observed New York coastal HUD footage shows a 5-wave server defense counter (WAVE 1/5 on an ~15-minute timer) where the Aircraft Carrier starts locked behind the notice 'Carrier protected — Destroy the fleet first', requiring players to sink escort ships such as Corvettes first.",
        },
        {
            "q": "How many players fit in a Kaiju Impact server?",
            "a": "Each Kaiju Impact server holds up to 25 players (official Roblox API). For safer early leveling in full lobbies, farm city blocks on Hong Kong or target wild Skull Crawler NPCs on Birth Island.",
        },
        {
            "q": "How is Kaiju Impact different from Kaiju Alpha?",
            "a": "Kaiju Impact (Place 98078100735527, Group 755497094) carries official Legendary and TOHO Monsterverse branding from the Kaiju Universe developer team, whereas Kaiju Alpha (Place 127403135954624) is an independent Roblox arena brawler by SULU OPPA with its own separate codes and progression.",
        },
        {
            "q": "How do you stop lag spikes after getting a kill in Kaiju Impact?",
            "a": "Open the in-game settings menu and toggle Disable Impact Frames to remove full-screen kill flashes that cause frame drops on mobile and lower-end PCs.",
        },
    ]

    upd_cards = "".join(
        f'<a class="ki-update-item" href="{u["url"]}">'
        f'<span class="ki-update-date">{html.escape(u["date"])}</span>'
        f'<strong>{html.escape(u["title"])}</strong>'
        f'</a>'
        for u in updates
    )

    ld_blocks = [
        {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": title,
            "description": desc,
            "url": f"{SITE_ORIGIN}{page_obj['url']}",
        },
        faq_ld(faqs),
    ]
    head = render_head(pages_data, title, desc, page_obj["url"], f"/assets/{SLUG}/promo/hero.webp", True, True, ld_blocks)

    return f"""{head}
<body class="ki-theme ki-hub" data-format="hub">
{render_header(pages_data, page_obj["url"])}
  <main id="main-content">
    <section class="ki-hero-band" aria-label="Kaiju Impact hub overview">
      <div class="ki-hero-inner">
        <div>
          <p class="ki-hero-kicker">MONARCH FILE // PLACE 98078100735527 · UNOFFICIAL GUIDE</p>
          <h1>Kaiju Impact: Godzilla x Kong Titan Brawler Guide &amp; Wiki</h1>
          <p class="ki-hero-lead">Gameplay-verified Monsterverse &amp; Original Kaiju skills, Military Invasion Wave 1/5 HUD tactics, Early Access tier rankings, KU data transfer reports, and live code tracking for Roblox Place 98078100735527.</p>
          <div class="ki-status-bar">
            <span class="ki-status-pill ki-status-pill-hot">Early Access: 500 Robux</span>
            <span class="ki-status-pill ki-status-pill-cyan">Free Launch: Mid-January 2027</span>
            <span class="ki-status-pill">25 Players / Server</span>
            <span class="ki-status-pill">Updated {html.escape(pages_data["updated"])}</span>
          </div>
          <div class="ki-hero-actions">
            <a class="ki-btn ki-btn-primary" href="/{SLUG}/titans-roster/">Browse All {n} Kaiju</a>
            <a class="ki-btn ki-btn-secondary" href="/{SLUG}/codes/">Check Codes ({html.escape(code_status)})</a>
            <a class="ki-btn ki-btn-ghost" href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Official Roblox Page</a>
          </div>
        </div>
        <div class="ki-hero-console">
          {img_tag(f"/assets/{SLUG}/promo/hero.webp", "Kaiju Impact: Godzilla x Kong Titan Brawler official Monsterverse key art featuring Godzilla and Kong", "ki-hero-art", eager=True)}
          <div class="ki-console-grid">
            <div class="ki-console-cell"><span>Code Status</span><strong>{html.escape(code_status)}</strong></div>
            <div class="ki-console-cell"><span>Verified Roster</span><strong>{n} Playable Kaiju &amp; Vehicles</strong></div>
            <div class="ki-console-cell"><span>Verified Maps</span><strong>{m_count} Arenas (Tokyo to Antarctica)</strong></div>
            <div class="ki-console-cell"><span>Events &amp; Carryover</span><strong>5-Wave Boss · Progress Saves</strong></div>
          </div>
        </div>
      </div>
    </section>

    <section class="ki-strip-band" aria-label="Featured Monsterverse Titans" data-hub-entries>
      <div class="ki-strip-inner">
        <div class="ki-section-top">
          <h2>Core Monsterverse Roster Quick-Jump</h2>
          <a href="/{SLUG}/titans-roster/">View full {n}-entity database &rarr;</a>
        </div>
        <div class="ki-titan-strip">
          {"".join(strip_cards)}
        </div>
      </div>
    </section>

    <div class="ki-hub-main">
      <section class="ki-hub-section" data-hub-entries>
        <h2>Start Here: Essential Kaiju Impact Guides</h2>
        <div class="ki-task-featured">
          {"".join(featured_cards)}
        </div>
        <div class="ki-task-secondary">
          {"".join(secondary_cards)}
        </div>
      </section>

      <section class="ki-hub-section">
        <h2>Live Early Access Snapshot &amp; Game Comparison</h2>
        <div class="ki-dual-grid">
          <div class="ki-panel">
            <h3>Codes &amp; U.S.S. Argo Status ({html.escape(codes_data["updated"])})</h3>
            <p>{hub_code_preview}</p>
            <p><strong>Verified Combat Farming:</strong> Landing chained melee hits and destroying urban skyscrapers grants instant <code>+G-Cells</code> and <code>+XP</code> alongside the 3-slot <strong>MISSIONS</strong> tracker.</p>
            <a class="ki-inline-link" href="/{SLUG}/codes/">Open Codes &amp; U.S.S. Argo Tracker &rarr;</a>
          </div>
          <div class="ki-panel">
            <h3>Kaiju Impact vs. Kaiju Alpha &amp; Classic KU</h3>
            <p>Players switching from other Roblox monster brawlers often mix up game codes and progression systems:</p>
            <ul>
              <li><strong>Kaiju Impact (Place 98078100735527):</strong> Carries Legendary and TOHO Monsterverse copyright notices on its Roblox listing from the Kaiju Universe developer team (<code>verret101</code>); 500 Robux Early Access Beta until mid-January 2027; uses <code>G-Cells</code> and <code>Level 100+</code> progression.</li>
              <li><strong>Kaiju Alpha (Place 127403135954624):</strong> Separate free Roblox arena game by SULU OPPA with its own promo codes and 5-stat leveling.</li>
            </ul>
            <a class="ki-inline-link" href="/{SLUG}/release-date-and-data-transfer/">Read Full Free Release &amp; KU Data Transfer Rules &rarr;</a>
          </div>
        </div>
      </section>

      <section class="ki-hub-section">
        <h2>Latest Archive Updates</h2>
        <div class="ki-updates-list">
          {upd_cards}
        </div>
      </section>

      {render_faq_section(faqs)}
    </div>
  </main>
{render_footer(pages_data, updates, n, m_count)}"""


def build_codes_page(
    pages_data: dict,
    codes_data: dict,
    roster_data: dict,
    active_codes: list[dict],
    expired_codes: list[dict],
    review_due: list[str],
    as_of: dt.datetime,
    updates: list[dict],
    titan_count: int,
    map_count: int,
) -> str:
    page_obj = next(p for p in pages_data["pages"] if p["slug"] == "codes")
    as_of_date = as_of.astimezone(dt.timezone.utc).date().isoformat()
    verified_date = codes_data["updated"]
    n_act = len(active_codes)
    is_live = bool(codes_data.get("code_system_live", False))
    code_status = active_code_status_short(codes_data, active_codes)

    if as_of_date != verified_date:
        date_phrase = f"status date: {fmt_date_human(as_of_date)}; verified {fmt_date_human(verified_date)}"
    else:
        date_phrase = f"updated {fmt_date_human(verified_date)}"

    month_tag = dt.date.fromisoformat(verified_date).strftime("%b %Y")
    title = f"Kaiju Impact Codes ({month_tag}) & U.S.S. Argo Status"
    desc = f"Kaiju Impact Roblox codes status ({verified_date}, {code_status}), U.S.S. Argo special code rules, fake Kaiju Alpha warnings & G-Cells routes."

    if is_live and active_codes:
        plural_is = "is 1 active public promo code" if n_act == 1 else f"are {n_act} active public promo codes"
        copy_line = (
            "Copy the active code below and redeem it in-game."
            if n_act == 1
            else f"Copy any of the {n_act} active codes below and redeem them in-game."
        )
        answer_note = f"The public promo code system is active in Kaiju Impact (Place 98078100735527). {copy_line}"
        rows = "".join(
            f'<tr><td><code data-code-text>{html.escape(c["code"])}</code></td>'
            f'<td>{html.escape(c["reward_summary"])}</td>'
            f'<td>{html.escape(str(c["added"])[:10])}</td>'
            f'<td><button type="button" class="ki-copy-btn" data-copy-code="{html.escape(c["code"])}">Copy</button></td></tr>'
            for c in active_codes
        )
        step2_copy = "Open the in-game MENU code prompt, paste an active public code from the table above, and confirm to claim your reward."
        public_faq_a = f"Yes. There {plural_is} listed in the table above ({date_phrase})."
    elif is_live:
        answer_note = f"The public code redemption menu is live in Kaiju Impact (Place 98078100735527), with 0 active public promo codes running ({date_phrase})."
        rows = '<tr><td colspan="4"><strong>0 active public promo codes</strong> are currently running in Kaiju Impact (Place 98078100735527). Check back on the mid-January free-to-play launch or next milestone update.</td></tr>'
        step2_copy = "Open the in-game MENU code box once a public launch or milestone code is posted (0 active public codes are running right now)."
        public_faq_a = f"The public code menu is enabled, though 0 active public promo codes are currently running ({date_phrase})."
    else:
        answer_note = codes_data["status_note"]
        rows = '<tr><td colspan="4"><strong>0 verifiable public promo codes</strong> were found during the 500 Robux Early Access Beta. Creator footage reports restricted special giveaway codes for unlocking the U.S.S. Argo vehicle.</td></tr>'
        step2_copy = "Watch the official Roblox description and Kaiju Impact Group (ID 755497094) for public launch codes—during Early Access Beta, no public G-Cells promo codes were found."
        public_faq_a = f"No verifiable public G-Cells promo codes were found during the 500 Robux Early Access Beta ({date_phrase}). Creator footage reports restricted special giveaway codes for unlocking the U.S.S. Argo."

    review_banner = ""
    if review_due:
        review_banner = (
            f'<div class="ki-callout"><strong>Scheduled re-check notice:</strong> Review date '
            f'({html.escape(", ".join(review_due))}) has passed. Re-verify the official Kaiju Impact Roblox page (Place 98078100735527) for newly released launch codes.</div>'
        )

    exp_rows = (
        "".join(
            f'<tr><td><code>{html.escape(c["code"])}</code></td><td>{html.escape(c["reward_summary"])}</td><td>{html.escape(str(c.get("added", "—"))[:10])}</td></tr>'
            for c in expired_codes
        )
        if expired_codes
        else '<tr><td colspan="3">No public promotional codes have expired yet during the December 2026 Early Access Beta.</td></tr>'
    )

    warn_rows = "".join(
        f'<tr><td><code>{html.escape(w["code"])}</code></td><td>{html.escape(w["actual_game"])}</td><td>{html.escape(w["why_fails"])}</td></tr>'
        for w in codes_data["cross_game_warnings"]
    )

    faqs = [
        {"q": "Are there working public promo codes for Kaiju Impact right now?", "a": public_faq_a},
        {
            "q": "How do you unlock the U.S.S. Argo vehicle in Kaiju Impact?",
            "a": "Gameplay recordings from Early Access report that U.S.S. Argo—the only player-controlled human flying wing—cannot be bought with regular G-Cells and requires a special code distributed via developer or creator giveaways.",
        },
        {
            "q": "Why do RETURN, NOLIMITTOTHELARVA, or 1MILLIONMEMBERS fail in Kaiju Impact?",
            "a": "Those codes belong to Kaiju Alpha (Place 127403135954624), a separate Roblox game by SULU OPPA. Kaiju Impact (Place 98078100735527) is an official Monsterverse game by verret101's team and does not accept Kaiju Alpha codes.",
        },
    ]

    ld_blocks = [breadcrumb_ld(pages_data, "Codes", page_obj["url"]), faq_ld(faqs)]
    head = render_head(pages_data, title, desc, page_obj["url"], f"/assets/{SLUG}/frames/uss-argo-hud.webp", False, True, ld_blocks)

    return f"""{head}
<body class="ki-theme ki-guide" data-format="codes">
{render_header(pages_data, page_obj["url"])}
  <main id="main-content" class="ki-guide-main">
    <div class="ki-wrap ki-article">
      {render_breadcrumb(pages_data, "Codes")}
      <div class="ki-page-head">
        <span class="ki-dossier-tag">MONARCH CODE LOG // PLACE 98078100735527</span>
        <h1>Kaiju Impact Codes &amp; U.S.S. Argo Special Code Status</h1>
        <p class="ki-byline">{html.escape(pages_data['site_name'])} · {html.escape(date_phrase)} · Early Access Beta</p>
      </div>

      <div class="ki-answer">
        <p><strong>{html.escape(code_status)} · {html.escape(date_phrase)}.</strong> {html.escape(answer_note)}</p>
      </div>

      {review_banner}

      <div class="ki-table-wrap">
        <table class="ki-table">
          <thead>
            <tr>
              <th>Code</th>
              <th>Reward</th>
              <th>Added</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {rows}
          </tbody>
        </table>
      </div>

      <nav class="ki-toc" aria-label="Page sections">
        <a href="#uss-argo-code">U.S.S. Argo Special Code</a>
        <a href="#how-to-check">Where Official Codes Drop</a>
        <a href="#gcells-alternatives">Fast G-Cells Without Codes</a>
        <a href="#fake-codes">Fake &amp; Cross-Game Codes</a>
        <a href="#expired-codes">Expired Log</a>
        <a href="#faq">FAQ</a>
      </nav>

      <h2 id="uss-argo-code">U.S.S. Argo Special Code Rules (Community-Reported)</h2>
      <p>The <strong>U.S.S. Argo</strong> stealth flying wing is a top reason players search for codes during Early Access. Early Access creator commentary reports that U.S.S. Argo is unlocked via <strong>restricted special codes</strong> (such as developer or creator giveaway codes) rather than standard G-Cells purchase—always verify live shop unlock options directly in-game.</p>
      <div class="ki-table-wrap">
        <table class="ki-table">
          <thead>
            <tr>
              <th>HUD Slot</th>
              <th>Move Name (Verified)</th>
              <th>Resource Cost</th>
              <th>Combat Role</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><code>1</code></td><td><strong>Overload Laser</strong></td><td>15 Charge</td><td>Long-range precision beam that finishes fleeing targets across water.</td></tr>
            <tr><td><code>2</code></td><td><strong>Afterburner</strong></td><td>10 Charge</td><td>Speed surge and close-range thruster burn for escaping beams or finishing fliers.</td></tr>
            <tr><td><code>3</code></td><td><strong>Disco Ball</strong></td><td>20 Charge</td><td>Close-area light sphere with heavy burn damage (creator noted blinding effect is unconfirmed in Early Access).</td></tr>
            <tr><td><code>4</code></td><td><strong>Carpet Bombing</strong></td><td>15 Charge</td><td>High-altitude ordnance run against grounded Titans in Tokyo or New York City.</td></tr>
            <tr><td><code>5</code></td><td><strong>Wing Pylon Missiles</strong></td><td>0 Charge (uses green Missiles 0–4 rack)</td><td>Burst homing volley; deadly in multi-Argo squads against Monster Zero and Rodan.</td></tr>
            <tr><td><code>L SHIFT</code></td><td><strong>Fly</strong></td><td>Continuous Flight</td><td>High-mobility aerial flight; observed Lv 100+1 sample HP is 2,800.</td></tr>
          </tbody>
        </table>
      </div>

      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/uss-argo-hud.webp", "U.S.S. Argo Level 100+1 in New York City showing 2,800 HP, Charge bar, green Missiles 0/4 gauge, and 5 vehicle attack slots against Monster Zero", eager=True)}
        <figcaption>U.S.S. Argo in-game HUD over New York City (2,800 HP at Level 100+1 sample) with the green 4-missile ammo rack and 5-slot aerial weapons kit.</figcaption>
      </figure>

      <h2 id="how-to-check">How to Track Official Public Code Releases</h2>
      <ol>
        <li>Check the <a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">official Kaiju Impact Roblox page</a> (Place <code>98078100735527</code>) whenever a major beta update or the mid-January free release goes live.</li>
        <li>{step2_copy}</li>
        <li>Follow the <a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">official Kaiju Impact Roblox Group</a> (ID <code>755497094</code>, owned by <code>verret101</code>) for milestone announcements.</li>
      </ol>

      <h2 id="gcells-alternatives">Fastest Free G-Cells &amp; XP Routes Without Codes</h2>
      <ul>
        <li><strong>Chain Multi-Hit Combat Combos:</strong> Live HUD counters pay out G-Cells and XP continuously as you stack hits—a single 34-hit Kong combo (3,279 damage) yielded <strong>+245 G-Cells and +221 XP</strong> on the spot.</li>
        <li><strong>Complete All 3 MISSIONS Slots:</strong> Click the right-hand <strong>MISSIONS</strong> icon (3 progress dots visible under MENU) before farming so city destruction and combat hits double-dip into mission rewards.</li>
        <li><strong>Join Military Invasion Waves &amp; Farm Wild NPCs:</strong> Defending against the 5-wave naval fleet or hunting low-risk wild Skull Crawler NPCs on Birth Island stacks steady kills and XP—see our <a href="/{SLUG}/military-invasion-and-npcs/">Military Invasion Boss &amp; NPCs Guide</a>.</li>
        <li><strong>Sweep Dense Skyscraper Maps:</strong> Spawn in <strong>New York City</strong> or <strong>Tokyo City</strong> with AoE moves (Burning Godzilla or Monster Zero) to tear down clustered city blocks rapidly—confirmed by the official loading tip: <em>Destroying cities will garner you loads of G-Cells and XP.</em></li>
      </ul>

      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/kong-axe-combo.webp", "Kong (2021) swinging charged Battle Axe against Mechagodzilla in Hong Kong with live 34 HITS, 3,279 DMG, +245 G-CELLS, and +221 XP HUD popup")}
        <figcaption>Chained combat hits convert immediately into G-Cells and XP—here a 34-hit Hong Kong exchange generates +245 G-Cells and +221 XP.</figcaption>
      </figure>

      <h2 id="fake-codes">Cross-Game Code Warnings (Why Copied Codes Fail)</h2>
      <div class="ki-table-wrap">
        <table class="ki-table">
          <thead>
            <tr>
              <th>Circulated Code</th>
              <th>Actual Game</th>
              <th>Why It Fails in Kaiju Impact</th>
            </tr>
          </thead>
          <tbody>
            {warn_rows}
          </tbody>
        </table>
      </div>

      <h2 id="expired-codes">Expired Codes Log</h2>
      <div class="ki-table-wrap">
        <table class="ki-table">
          <thead>
            <tr>
              <th>Code</th>
              <th>Reward</th>
              <th>Added</th>
            </tr>
          </thead>
          <tbody>
            {exp_rows}
          </tbody>
        </table>
      </div>

      {render_faq_section(faqs)}
      {render_related(pages_data, page_obj, titan_count, map_count, code_status, format_titan_preview(roster_data["titans"]))}
    </div>
  </main>
{render_footer(pages_data, updates, titan_count, map_count)}"""


def build_roster_page(
    pages_data: dict,
    roster_data: dict,
    codes_data: dict,
    active_codes: list[dict],
    updates: list[dict],
) -> str:
    page_obj = next(p for p in pages_data["pages"] if p["slug"] == "titans-roster")
    titans = roster_data["titans"]
    upcoming = roster_data["tracked_upcoming_searches"]
    n = len(titans)
    m_count = len(roster_data["maps"])
    code_status = active_code_status_short(codes_data, active_codes)
    titan_preview = format_titan_preview(titans, limit=3)

    title = f"Kaiju Impact All {n} Kaiju & Titans Roster — Skills"
    desc = f"Filter & sort all {n} verified Kaiju Impact entities (Monsterverse Titans & Original Kaiju) with live menu skills, 4th gauges & HUD shots."

    cards_html = []
    for t in titans:
        tier_cls = f"ki-badge-{t['tier'].lower()}"
        skills_li = "".join(
            f'<li><strong>[{html.escape(s["key"])}] {html.escape(s["name"])}</strong> — {html.escape(s["cost"])}</li>'
            for s in t["skills"]
        )
        search_blob = " ".join([
            t["name"], t["faction"], t["mobility"], t["fourth_gauge"], t["best_for"],
            " ".join(s["name"] for s in t["skills"])
        ])
        cards_html.append(
            f'<article id="profile-{t["id"]}" class="ki-titan-card" '
            f'data-slug="{html.escape(t["id"])}" data-name="{html.escape(t["name"])}" data-faction="{html.escape(t["faction"])}" '
            f'data-mobility="{html.escape(t["mobility"])}" data-tier="{html.escape(t["tier"])}" '
            f'data-search="{html.escape(search_blob)}">\n'
            f'          <div class="ki-titan-head">\n'
            f'            {img_tag(t["icon"], f"{t["name"]} in-game model", "ki-titan-icon")}\n'
            f'            <div class="ki-titan-title-wrap">\n'
            f'              <h3>{html.escape(t["name"])}</h3>\n'
            f'              <div class="ki-titan-meta">\n'
            f'                <span class="ki-badge {tier_cls}">Tier {html.escape(t["tier"])}</span>\n'
            f'                <span class="ki-badge ki-badge-soft">{html.escape(t["faction"])}</span>\n'
            f'                <span class="ki-badge ki-badge-soft">{html.escape(t["mobility"])}</span>\n'
            f'              </div>\n'
            f'            </div>\n'
            f'          </div>\n'
            f'          <p>{html.escape(t["summary"])}</p>\n'
            f'          <div class="ki-titan-specs">\n'
            f'            <div><strong>4th Gauge / Resource</strong>{html.escape(t["fourth_gauge"])}</div>\n'
            f'            <div><strong>Sample HP (Single Match)</strong>{html.escape(t["sample_hp"])}</div>\n'
            f'            <div><strong>L SHIFT / V Key</strong>{html.escape(t["shift_move"])} · {html.escape(t["v_move"])}</div>\n'
            f'            <div><strong>Best Role</strong>{html.escape(t["best_for"])}</div>\n'
            f'          </div>\n'
            f'          <ul class="ki-skill-list">{skills_li}</ul>\n'
            f'        </article>'
        )

    upcoming_rows = "".join(
        f'<tr><td><strong>{html.escape(u["name"])}</strong></td><td>{html.escape(u["status"])}</td><td>{html.escape(u["note"])}</td></tr>'
        for u in upcoming
    )

    titan_names_csv = ", ".join(t["name"] for t in titans)
    orig_count = sum(1 for t in titans if t["faction"] == "Original")
    has_argo = any(t["id"] == "uss-argo" for t in titans)
    has_mz = any(t["id"] == "monster-zero" for t in titans)
    menu_slot_count = n - 1 if has_mz else n
    mz_desc = f"{menu_slot_count} visible slots from the official KAIJUS menu plus Monster Zero confirmed via live combat HUD" if has_mz else f"{n} visible slots from the official KAIJUS menu"
    argo_suffix = " and U.S.S. Argo" if has_argo else ""
    faqs = [
        {
            "q": "How many playable Kaiju and Titans are verified in this Kaiju Impact roster?",
            "a": f"This archive documents {n} verified playable entities ({mz_desc}, including {orig_count} non-Monsterverse designs grouped editorially as Original{argo_suffix}): {titan_names_csv}. Check the scrollable in-game menu for any additional Beta entries.",
        },
        {
            "q": "Are Godzilla (2014), Godzilla (2021), Kong (2017), and MUTO Prime in Kaiju Impact?",
            "a": "Yes. All four appear directly in the live Early Access KAIJUS menu with playable move kits—including Godzilla (2021) with Heat Ray & Hollow Quarry, remodeled Kong (2017), and MUTO Prime with its Virulence gauge and Parasite Form.",
        },
        {
            "q": "Is Evolved Godzilla or GxK: Supernova in Kaiju Impact yet?",
            "a": "Not yet in the 2026-12-28 Early Access menu. Developer cologaat remarked on Discord that Kaiju Impact covers eras classic Kaiju Universe never experienced, naming The New Empire and Supernova, though no specific character release date has been confirmed.",
        },
        {
            "q": "Why are exact G-Cells unlock prices not listed for every Titan?",
            "a": "Kaiju Impact is in active Early Access Beta with frequent balance patches before mid-January full release. Rather than copying outdated classic KU numbers, check the live in-game unlock menu for current G-Cells prices and level prerequisites.",
        },
    ]

    ld_blocks = [breadcrumb_ld(pages_data, "Titans Roster", page_obj["url"]), faq_ld(faqs)]
    head = render_head(pages_data, title, desc, page_obj["url"], f"/assets/{SLUG}/frames/kaijus-menu-roster.webp", False, True, ld_blocks)

    return f"""{head}
<body class="ki-theme ki-guide" data-format="database">
{render_header(pages_data, page_obj["url"])}
  <main id="main-content" class="ki-guide-main">
    <div class="ki-wrap ki-article">
      {render_breadcrumb(pages_data, "Titans Roster")}
      <div class="ki-page-head">
        <span class="ki-dossier-tag">MONARCH TITAN DATABASE // {n} VERIFIED ENTITIES</span>
        <h1>Kaiju Impact All Kaiju &amp; Titans Roster</h1>
        <p class="ki-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(page_obj['updated'])} · Early Access Beta</p>
      </div>

      <div class="ki-answer">
        <p><strong>{n} verified playable entities</strong> are documented below from the official Early Access <strong>KAIJUS</strong> menu (first {menu_slot_count} visible slots) and live combat HUDs—covering Monsterverse Titans{argo_suffix}, plus <strong>{orig_count} non-Monsterverse designs</strong> grouped editorially as <strong>Original</strong>. Sample HP values reflect single-match leveled builds, and the scrollable in-game menu may hold additional Beta updates.</p>
      </div>

      <nav class="ki-toc" aria-label="Page sections">
        <a href="#roster-database">Filterable Roster ({n})</a>
        <a href="#hud-visuals">Official Menu &amp; HUD Snapshots</a>
        <a href="#upcoming-searches">Evolved Godzilla &amp; Future Forms</a>
        <a href="#faq">FAQ</a>
      </nav>

      <h2 id="roster-database">Filter All {n} Verified Kaiju &amp; Vehicles</h2>
      <div class="ki-filter-bar" role="region" aria-label="Filter Titans roster">
        <div class="ki-filter-group">
          <label for="ki-search">Search Name or Move</label>
          <input id="ki-search" type="search" placeholder="Search Kaiju or move...">
        </div>
        <div class="ki-filter-group">
          <label for="ki-faction">Faction</label>
          <select id="ki-faction">
            <option value="all">All Factions</option>
            <option value="Titan">Monsterverse Titan</option>
            <option value="Original">Original Kaiju</option>
            <option value="MUTO">MUTO</option>
            <option value="Apex Mech">Apex Mech</option>
            <option value="Monarch Vehicle">Monarch Vehicle</option>
          </select>
        </div>
        <div class="ki-filter-group">
          <label for="ki-mobility">Mobility</label>
          <select id="ki-mobility">
            <option value="all">Ground &amp; Flier</option>
            <option value="Ground">Ground</option>
            <option value="Flier">Flier</option>
          </select>
        </div>
        <div class="ki-filter-group">
          <label for="ki-sort">Sort By</label>
          <select id="ki-sort" data-sort>
            <option value="tier">Tier (S to B)</option>
            <option value="name-asc">Name (A to Z)</option>
            <option value="fliers-first">Fliers First</option>
          </select>
        </div>
        <button type="button" id="ki-reset" class="ki-btn ki-btn-outline">Reset</button>
      </div>
      <p id="ki-roster-count" class="ki-filter-status" aria-live="polite">Showing {n} of {n} verified playable entities</p>
      <div id="ki-roster-empty" class="ki-empty-state" hidden>No Kaiju match your current search or filters. Click <strong>Reset</strong> to show all {n} verified entities.</div>

      <div class="ki-roster-grid">
        {"".join(cards_html)}
      </div>

      <h2 id="hud-visuals">Official KAIJUS Menu &amp; Verified HUD Move Kits</h2>
      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/kaijus-menu-roster.webp", "Official Kaiju Impact KAIJUS selection menu showing 24 playable icons plus Male MUTO move panel and UPGRADE badge 20 on a Lv 100 account", eager=True)}
        <figcaption>Official in-game KAIJUS menu confirming 24 visible playable slots (with Monster Zero verified via separate HUD footage), plus Male MUTO's 6-move panel and the Lv 100 sample UPGRADE badge (20).</figcaption>
      </figure>
      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/godzilla-2019-hud.webp", "Godzilla (2019) Level 100+4 HUD in Tokyo City showing Atomic Mastery bar and 5 named attacks: Shatter Claw, Regal Sunder, Primal Charge, Lucent Heat Ray, Empyrean Smite")}
        <figcaption>Godzilla (2019) full HUD in Tokyo City: Health, Charge (100/100), Level 100+4, Atomic Mastery (0–100), and all 5 named skills plus Roars, L SHIFT Sprint, and V Everlasting Will.</figcaption>
      </figure>
      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/kong-2021-energy-hud.webp", "Kong (2021) Level 100+5 HUD in New York City showing 5,380 HP, Energy 4th gauge, Defiant Strike through Arcing Strike, R Dome Roar, V Battle Cry, and Q Summon Axe")}
        <figcaption>Kong (2021) Level 100+5 HUD (5,380 HP sample) confirming the blue Energy (0–100) 4th gauge, all 5 named strikes, Battle Cry, and Q Summon Axe.</figcaption>
      </figure>
      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/frostbound-behemoth-hud.webp", "Frostbound Behemoth in New York City showing 5,401 HP at Level 7, Resistance 0/30 bar, Black Ice Swing through Hounding Hailstorm, and R/T utility slots")}
        <figcaption>Frostbound Behemoth HUD in New York City (5,401 HP at Level 7 sample) displaying its Resistance (0–30) bar, 5 cryo attacks, and R/T roar utilities.</figcaption>
      </figure>
      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/mechagodzilla-2021-hud.webp", "Mechagodzilla (2021) Level 100 HUD showing Turbo Strike, Jet-Powered Kick, Surgical Stab, Proton Scream, Creeping Salvo, and V Dash")}
        <figcaption>Mechagodzilla (2021) Level 100 HUD displaying 4,110 HP sample and full Apex Cybernetics move bar (Slots 1–5 plus V Dash).</figcaption>
      </figure>
      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/thermonuclear-battle.webp", "Burning Godzilla (Thermonuclear) glowing molten form in Tokyo City showing Meltdown 250/250 orange meter and Cataclysmic Rend / Atomic Overburn slots")}
        <figcaption>Burning Godzilla (Thermonuclear) active in Tokyo City with its 250-point Meltdown bar and high-AoE fire moves.</figcaption>
      </figure>

      <h2 id="upcoming-searches">Future Forms Pending Release (Evolved Godzilla &amp; Supernova)</h2>
      <p>While Godzilla (2014), Godzilla (2021), Kong (2017), and MUTO Prime are already playable in the 25-entity menu above, several heavily searched future Monsterverse forms have not been added yet:</p>
      <div class="ki-table-wrap">
        <table class="ki-table">
          <thead>
            <tr>
              <th>Searched Titan / Form</th>
              <th>Current Status</th>
              <th>Verified Notes</th>
            </tr>
          </thead>
          <tbody>
            {upcoming_rows}
          </tbody>
        </table>
      </div>

      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/dev-monsterverse-scope.webp", "Developer cologaat Discord message stating Kaiju Impact is a Monsterverse game covering The New Empire and Supernova")}
        <figcaption>Developer cologaat noting Kaiju Impact's current Monsterverse scope (referencing The New Empire and Supernova; no specific character release schedule confirmed).</figcaption>
      </figure>

      {render_faq_section(faqs)}
      {render_related(pages_data, page_obj, n, m_count, code_status, format_titan_preview(titans))}
    </div>
  </main>
{render_footer(pages_data, updates, n, m_count)}"""


def build_tier_list_page(
    pages_data: dict,
    roster_data: dict,
    codes_data: dict,
    active_codes: list[dict],
    updates: list[dict],
) -> str:
    page_obj = next(p for p in pages_data["pages"] if p["slug"] == "tier-list")
    titans = roster_data["titans"]
    n = len(titans)
    m_count = len(roster_data["maps"])
    code_status = active_code_status_short(codes_data, active_codes)

    title = "Kaiju Impact Tier List & Best Kaiju (Early Access)"
    desc = f"Community-reported Kaiju Impact tier list ranking all {n} verified Titans & Originals for 1v1 PvP, airspace, and G-Cells farming."

    tiers = [
        ("S", "Meta Apex", "ki-tier-s"),
        ("A", "Strong Picks", "ki-tier-a"),
        ("B", "Situational / Early", "ki-tier-b"),
    ]
    board_rows = []
    for code, sub, cls in tiers:
        chips = []
        for t in titans:
            if t["tier"] != code:
                continue
            chips.append(
                f'<a class="ki-tier-chip" href="/{SLUG}/titans-roster/#profile-{t["id"]}" data-mobility="{html.escape(t["mobility"])}" data-faction="{html.escape(t["faction"])}">\n'
                f'              {img_tag(t["icon"], f"{t["name"]} icon", eager=(code == "S"))}\n'
                f'              <div><strong>{html.escape(t["name"])}</strong><small>{html.escape(t["best_for"])}</small></div>\n'
                f'            </a>'
            )
        board_rows.append(
            f'<div class="ki-tier-row {cls}">\n'
            f'          <div class="ki-tier-label">{code}<span>{sub}</span></div>\n'
            f'          <div class="ki-tier-items">{"".join(chips)}</div>\n'
            f'        </div>'
        )

    faqs = [
        {
            "q": "What is the best overall Kaiju in Kaiju Impact Early Access?",
            "a": "In Early Access PvP and city brawling, Godzilla (2019), Godzilla (2021), Monster Zero, Burning Godzilla (Thermonuclear), MUTO Prime, and Frostbound Behemoth headline community S-Tier picks thanks to high leveled HP pools (5,150–6,112 observed), 4th gauges, and heavy beam or AoE zoning.",
        },
        {
            "q": "Which Titan is best for aerial combat and escaping ganks?",
            "a": "Monster Zero leads airborne PvP with L SHIFT Fly, Gravity Beams, and Crown Storm. Rodan and special-code U.S.S. Argo squads are the fastest aerial interceptors over Skull Island and New York City.",
        },
        {
            "q": "Where do you spend stat upgrade points in Kaiju Impact?",
            "a": "Select a Kaiju in the KAIJUS menu and open the UPGRADE tab (for example, one Lv 100 Male MUTO menu capture shows a badge of 20 available points; exact point totals depend on your live account and level). Heavy brawlers generally favor Health/Damage, while fragile fliers prioritize Damage and Speed.",
        },
    ]

    ld_blocks = [breadcrumb_ld(pages_data, "Tier List", page_obj["url"]), faq_ld(faqs)]
    head = render_head(pages_data, title, desc, page_obj["url"], f"/assets/{SLUG}/frames/monster-zero-hud.webp", False, True, ld_blocks)

    return f"""{head}
<body class="ki-theme ki-guide" data-format="tier-list">
{render_header(pages_data, page_obj["url"])}
  <main id="main-content" class="ki-guide-main">
    <div class="ki-wrap ki-article">
      {render_breadcrumb(pages_data, "Tier List")}
      <div class="ki-page-head">
        <span class="ki-dossier-tag">COMMUNITY-REPORTED META // ALL {n} PLAYABLE ENTITIES</span>
        <h1>Kaiju Impact Tier List &amp; Best Kaiju</h1>
        <p class="ki-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(page_obj['updated'])} · Early Access Beta</p>
      </div>

      <div class="ki-answer">
        <p><strong>Best Early Access Picks (Community-Reported):</strong> Combining early gameplay showcases, verified 4th-gauge toolkits, and community rankings across our <strong>{n} verified entities</strong>, pick <strong>Godzilla (2019)</strong> or <strong>Godzilla (2021)</strong> for high-HP beam duels, <strong>Monster Zero</strong> for airborne Crown Storm dominance, <strong>Burning Godzilla</strong> or <strong>Frostbound Behemoth</strong> for AoE crowd control, and <strong>MUTO Prime</strong> for anti-Titan disruption. Early Access balance shifts frequently before mid-January.</p>
      </div>

      <h2 id="tier-grid">Community-Reported Early Access Tier Grid</h2>
      <div class="ki-tier-tabs" role="group" aria-label="Filter tier list by mobility or faction">
        <button type="button" class="ki-tier-tab" data-tier-filter="all" aria-pressed="true">All {n} Entities</button>
        <button type="button" class="ki-tier-tab" data-tier-filter="Ground" aria-pressed="false">Ground Brawlers</button>
        <button type="button" class="ki-tier-tab" data-tier-filter="Flier" aria-pressed="false">Fliers &amp; Airspace</button>
        <button type="button" class="ki-tier-tab" data-tier-filter="Original" aria-pressed="false">Original Kaiju</button>
      </div>
      <p id="ki-tier-status" class="ki-filter-status" aria-live="polite">Showing {n} of {n} ranked entities (All {n} Entities)</p>

      <div class="ki-tier-board">
        {"".join(board_rows)}
      </div>

      <nav class="ki-toc" aria-label="Page sections">
        <a href="#best-by-role">Best Titan by Scenario</a>
        <a href="#build-priorities">Level 100+ Stat Build Priorities</a>
        <a href="#aerial-matchups">Aerial Matchups</a>
        <a href="#faq">FAQ</a>
      </nav>

      <h2 id="best-by-role">Best Kaiju by Playstyle &amp; Mode (Community-Reported)</h2>
      <div class="ki-table-wrap">
        <table class="ki-table">
          <thead>
            <tr>
              <th>Goal / Scenario</th>
              <th>Top Recommendation</th>
              <th>Alternative Pick</th>
              <th>Why It Wins</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Balanced 1v1 PvP</strong></td>
              <td><strong>Godzilla (2019)</strong></td>
              <td>Mechagodzilla (2021)</td>
              <td>Atomic Mastery gauge, 5-move melee/beam mix (Lucent Heat Ray), and water healing/fire-clear utility.</td>
            </tr>
            <tr>
              <td><strong>Airspace &amp; Multi-Target</strong></td>
              <td><strong>Monster Zero</strong></td>
              <td>Rodan</td>
              <td>L SHIFT Fly + Gravity Beams + Crown Storm lets you dictate engagement range across islands.</td>
            </tr>
            <tr>
              <td><strong>G-Cells City Farming</strong></td>
              <td><strong>Thermonuclear Godzilla</strong></td>
              <td>Kong (2021)</td>
              <td>Meltdown AoE clears New York &amp; Tokyo blocks fast; Kong chains rapid Battle Axe hits for steady +G-Cells.</td>
            </tr>
            <tr>
              <td><strong>Squad Harass (Special Code)</strong></td>
              <td><strong>U.S.S. Argo</strong></td>
              <td>Male MUTO</td>
              <td>Overload Laser, Disco Ball close-area burn, and Wing Pylon Missiles shred grounded titans when 2+ Argos coordinate.</td>
            </tr>
            <tr>
              <td><strong>Military Invasion Boss</strong></td>
              <td><strong>Godzilla (2021)</strong></td>
              <td>Godzilla (2019)</td>
              <td>High HP (6,112 Lv 100+13 sample) and 60–70 Charge beams sink escort Corvettes and the unlocked Carrier fast; see our <a href="/{SLUG}/military-invasion-and-npcs/">Military Invasion guide</a>.</td>
            </tr>
            <tr>
              <td><strong>Anti-Beam Counter</strong></td>
              <td><strong>MUTO Prime</strong></td>
              <td>Female MUTO</td>
              <td>Virulence gauge + Parasite Form (MUTO Prime) or Slot 5 EMP Shock (Female MUTO) disrupt energy-heavy beam brawlers.</td>
            </tr>
          </tbody>
        </table>
      </div>

      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/monster-zero-hud.webp", "Monster Zero Level 100+4 hovering over New York City with 5,150 HP and Crown Storm 50/50 gauge")}
        <figcaption>Monster Zero (Level 100+4 sample, 5,150 HP) commanding New York City airspace with a full 50/50 Crown Storm bar.</figcaption>
      </figure>

      <h2 id="build-priorities">Level 100+ Progression &amp; UPGRADE Stat Priorities</h2>
      <ul>
        <li><strong>Check MENU &rarr; UPGRADE as You Level:</strong> Selecting a Kaiju in the KAIJUS menu opens its dedicated <strong>UPGRADE</strong> tab (a single Lv 100 Male MUTO menu capture displays a badge of <code>20</code>; exact point caps per Kaiju should be checked in your live menu) alongside <code>100+</code> Plus Levels.</li>
        <li><strong>Heavy Brawlers (Godzilla 2019/2021, Kong 2021, Frostbound Behemoth):</strong> Prioritize <strong>Damage</strong> and <strong>Health / Regen</strong> so you survive beam trades, Meltdown bursts, and coastal Military Invasion fire.</li>
        <li><strong>Glass-Cannon Fliers (U.S.S. Argo, Male MUTO, Mothra):</strong> Invest in <strong>Damage</strong> first to secure kills quickly, then split remaining points between <strong>Speed</strong> and <strong>Regeneration</strong>—avoid trading inside Burning Godzilla's Meltdown pulse.</li>
      </ul>

      <h2 id="aerial-matchups">Skull Island &amp; Open-Sky Matchup Notes</h2>
      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/skull-island-fliers.webp", "Rodan, Mothra, Monster Zero, and U.S.S. Argo fighting in rain over Skull Island")}
        <figcaption>Multi-flier dogfight over Skull Island in Rain weather—Rodan's speed and Monster Zero's Gravity Beams control vertical engagements.</figcaption>
      </figure>

      {render_faq_section(faqs)}
      {render_related(pages_data, page_obj, n, m_count, code_status, format_titan_preview(titans))}
    </div>
  </main>
{render_footer(pages_data, updates, n, m_count)}"""


def build_release_data_page(
    pages_data: dict,
    roster_data: dict,
    codes_data: dict,
    active_codes: list[dict],
    updates: list[dict],
) -> str:
    page_obj = next(p for p in pages_data["pages"] if p["slug"] == "release-date-and-data-transfer")
    n = len(roster_data["titans"])
    m_count = len(roster_data["maps"])
    code_status = active_code_status_short(codes_data, active_codes)
    snap = pages_data["platform_snapshot"]

    is_live = bool(codes_data.get("code_system_live", False))
    n_act = len(active_codes)
    wait_codes_clause = (
        "or prefer starting free in mid-January (check live code availability at launch, as active Early Access codes can expire early)"
        if (is_live and n_act > 0)
        else "or are waiting for potential public launch codes and broader beta polish"
    )
    buy_codes_clause = (
        f" want to claim the {n_act} currently active Early Access promo code{'s' if n_act != 1 else ''} before expiry,"
        if (is_live and n_act > 0)
        else ""
    )

    title = "Kaiju Impact Free Release Date, 500 Robux & KU Data"
    desc = "Official mid-January free launch, 500 Robux carryover & 25-player servers; creator-estimated ~1M G-Cells KU transfer cap & lag fix."

    faqs = [
        {
            "q": "When will Kaiju Impact be free to play?",
            "a": "The official Roblox experience page (Place 98078100735527) states: PAID EARLY ACCESS (BETA) - Free-to-play full release in mid-January! An exact calendar day in mid-January (2027, inferred from the December 2026 launch) has not been announced yet.",
        },
        {
            "q": "Will my 500 Robux Early Access progress reset when the game goes free?",
            "a": "No. The official Roblox game description explicitly confirms: Early Access progress carries over to full release.",
        },
        {
            "q": "Does old Kaiju Universe data transfer to Kaiju Impact?",
            "a": "Community gameplay commentary from Early Access reports that legacy Kaiju Universe Monsterverse Kaiju unlocks and levels transfer (for example, an existing Level 50 Monster Zero), while a creator estimates inherited G-Cells are capped near 1,000,000 (not officially confirmed by a developer changelog).",
        },
        {
            "q": "Can you play Kaiju Impact on mobile or console?",
            "a": "Kaiju Impact runs on Roblox; check the live Roblox experience page on your device to verify current mobile or console compatibility during Early Access Beta. If you experience kill-flash stutter on lower-end hardware, players report toggling Disable Impact Frames in Settings.",
        },
    ]

    ld_blocks = [breadcrumb_ld(pages_data, "Release Date & Data Transfer", page_obj["url"]), faq_ld(faqs)]
    head = render_head(pages_data, title, desc, page_obj["url"], f"/assets/{SLUG}/frames/godzilla-2019-loading-tip.webp", False, True, ld_blocks)

    return f"""{head}
<body class="ki-theme ki-guide" data-format="platform">
{render_header(pages_data, page_obj["url"])}
  <main id="main-content" class="ki-guide-main">
    <div class="ki-wrap ki-article">
      {render_breadcrumb(pages_data, "Release Date & Data Transfer")}
      <div class="ki-page-head">
        <span class="ki-dossier-tag">LAUNCH SCHEDULE &amp; KU MIGRATION // PLACE 98078100735527</span>
        <h1>Kaiju Impact Free Release Date, 500 Robux Beta &amp; KU Data Transfer</h1>
        <p class="ki-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(pages_data['updated'])} · Verified via Official Roblox API</p>
      </div>

      <div class="ki-answer">
        <p><strong>Launch Verdict:</strong> <strong>Kaiju Impact: Godzilla x Kong Titan Brawler</strong> is live right now in <strong>Paid Early Access Beta for 500 Robux</strong> (opened December 2026) and transitions to a <strong>free-to-play full release in mid-January 2027</strong>. All Early Access progress officially carries over. Returning <em>Kaiju Universe</em> players report keeping their Monsterverse Kaiju and levels, while a creator estimates inherited G-Cells are capped near <strong>1,000,000</strong> (not officially confirmed).</p>
      </div>

      <div class="ki-table-wrap">
        <table class="ki-table">
          <thead>
            <tr>
              <th>Key Question</th>
              <th>Current Answer ({html.escape(pages_data["updated"])})</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Early Access Price</strong></td><td><strong>{snap["price_robux"]} Robux</strong> (Paid Early Access Private Beta)</td></tr>
            <tr><td><strong>Free-to-Play Window</strong></td><td><strong>Mid-January 2027</strong> (official Roblox listing)</td></tr>
            <tr><td><strong>Early Access Carryover</strong></td><td><strong>Yes</strong> — progress carries over to full release</td></tr>
            <tr><td><strong>Old KU Data Transfer</strong></td><td>Monsterverse Kaiju &amp; levels carry over; G-Cells capped around 1,000,000 (community-reported)</td></tr>
          </tbody>
        </table>
      </div>

      <nav class="ki-toc" aria-label="Page sections">
        <a href="#launch-timeline">Official Launch Facts</a>
        <a href="#ku-data-transfer">Kaiju Universe Data Transfer</a>
        <a href="#buy-or-wait">Should You Pay 500 Robux or Wait?</a>
        <a href="#mobile-console">Mobile, Console &amp; Lag Fix</a>
        <a href="#faq">FAQ</a>
      </nav>

      <h2 id="launch-timeline">Official Release Timeline &amp; Experience Identity</h2>
      <div class="ki-table-wrap">
        <table class="ki-table">
          <thead>
            <tr>
              <th>Detail</th>
              <th>Verified Status (as of {html.escape(pages_data["updated"])})</th>
              <th>Source Level</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Official Experience Name</strong></td><td>Kaiju Impact: Godzilla x Kong Titan Brawler</td><td>Official Roblox API</td></tr>
            <tr><td><strong>Place ID / Universe ID</strong></td><td><code>98078100735527</code> / <code>10792666023</code> (Public, Unrestricted)</td><td>Official Roblox API</td></tr>
            <tr><td><strong>Developer / Group</strong></td><td>Group <strong>Kaiju Impact</strong> (ID <code>755497094</code>, owner <code>verret101</code>)</td><td>Official Roblox API</td></tr>
            <tr><td><strong>Licensing</strong></td><td>&copy;2026 Legendary. All Rights Reserved. TM &amp; &copy;TOHO CO., LTD. MONSTERVERSE TM &amp; &copy;Legendary</td><td>Official Roblox Page &amp; Key Art</td></tr>
            <tr><td><strong>Early Access Entry Cost</strong></td><td><strong>{snap["price_robux"]} Robux</strong> (Paid Early Access Private Beta)</td><td>Official Roblox API</td></tr>
            <tr><td><strong>Free-to-Play Launch</strong></td><td><strong>Mid-January 2027</strong> (exact day TBD)</td><td>Official Description</td></tr>
            <tr><td><strong>Progress Carryover</strong></td><td><strong>Yes</strong> — Early Access progress carries over to full release</td><td>Official Description</td></tr>
            <tr><td><strong>Server Size &amp; Live Scale</strong></td><td>Up to <strong>{snap["max_players"]} players</strong> per server · {snap["visits"]:,} visits · {snap["favorites"]:,} favorites ({snap["approval_pct"]}% approval) · 0 Roblox badges</td><td>Official Roblox API ({html.escape(pages_data["updated"])})</td></tr>
          </tbody>
        </table>
      </div>

      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/godzilla-2019-loading-tip.webp", "Godzilla (2019) Early Access Private Beta loading screen in Kaiju Impact showing Level 100 Spawning in Tokyo and fire-water tip", eager=True)}
        <figcaption>Official Early Access Private Beta loading screen confirming Level 100 Godzilla (2019) spawning in Tokyo City.</figcaption>
      </figure>

      <h2 id="ku-data-transfer">Old Kaiju Universe Data Transfer Rules (Community-Reported)</h2>
      <p>Because Kaiju Impact is built by the original <em>Kaiju Universe</em> development team and carries Legendary / TOHO Monsterverse copyright notices on its Roblox listing, veteran KU accounts see partial data migration upon joining Early Access:</p>
      <div class="ki-table-wrap">
        <table class="ki-table">
          <thead>
            <tr>
              <th>Legacy KU Asset</th>
              <th>Observed Transfer Behavior in Early Access</th>
              <th>Verification Level</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Monsterverse Kaiju &amp; Levels</strong></td><td>Previously owned Monsterverse Titans and levels (e.g., Level 50 Monster Zero or Lv 100+ Godzilla 2019) carry over onto the same Roblox account.</td><td>Community-Reported (Multiple Gameplay HUDs)</td></tr>
            <tr><td><strong>Legacy G-Cells Balance</strong></td><td>Early Access creator commentary estimates accounts with millions of old G-Cells are capped near <strong>1,000,000 G-Cells</strong> (not officially documented; live combat HUDs observed above 1M reflect active match balances).</td><td>Community-Reported (Creator Estimate)</td></tr>
            <tr><td><strong>Original / Returning KU Originals</strong></td><td>7 Original Kaiju (<strong>Kabujin, Calderex, Inkraken, Crystusk, Thornivore, Frostbound Behemoth, Elderok</strong>) are live in the 25-entity menu; verify individual legacy unlocks inside your own menu.</td><td>Verified Official KAIJUS Menu</td></tr>
            <tr><td><strong>Classic Non-Monsterverse Toho Kaiju</strong></td><td>Absent from the current 25-entity Early Access roster; developer <code>cologaat</code> noted Kaiju Impact's current Monsterverse scope focuses on Monsterverse eras (including <em>The New Empire</em> and <em>Supernova</em>).</td><td>Developer Statement + Live Menu</td></tr>
            <tr><td><strong>Legacy Paid Gamepasses (e.g., Skull Island)</strong></td><td>Not yet officially published as a blanket transfer policy; verify inside the live Early Access menu before spending Robux.</td><td>Unconfirmed — Check In-Game</td></tr>
          </tbody>
        </table>
      </div>

      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/ocean-godzilla-hud.webp", "Godzilla (2019) in The Ocean zone showing a live combat HUD balance of 1,006,788 G-Cells")}
        <figcaption>Live Early Access gameplay HUD in The Ocean zone displaying a 1,006,788 G-Cells combat balance (shown as an in-match snapshot; exact inheritance cap is creator-estimated, not officially published).</figcaption>
      </figure>

      <h2 id="buy-or-wait">Should You Buy 500 Robux Early Access or Wait Until Mid-January?</h2>
      <ul>
        <li><strong>Pay 500 Robux now if:</strong> You have a veteran <em>Kaiju Universe</em> Monsterverse account,{html.escape(buy_codes_clause)} want a head start leveling Godzilla (2019) / Monster Zero / Kong past Level 100 before free launch lobbies flood in, and do not mind active Beta balance tweaks.</li>
        <li><strong>Wait ~3 weeks for Mid-January free launch if:</strong> You are short on Robux, starting on a fresh account, {html.escape(wait_codes_clause)}. You lose no confirmed permanent exclusivity by waiting unless a beta-only cosmetic is announced later.</li>
      </ul>
      <div class="ki-info-strip">
        <strong>Can't find Kaiju Impact in Roblox search?</strong> Because the experience is only days old, Roblox search can still bury it under older fan games. Use the direct <a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">official Place 98078100735527 link</a> instead of typing partial names.
      </div>

      <h2 id="mobile-console">Device Compatibility &amp; Performance Settings</h2>
      <p>Kaiju Impact launches through the standard Roblox client, though official Early Access notes do not yet publish a detailed per-device or console controller matrix—verify live device eligibility on the Roblox page before purchasing 500 Robux access. If your device stutters when a Titan dies nearby, players report opening <strong>MENU &rarr; Settings</strong> and enabling <strong>Disable Impact Frames</strong> to reduce kill-flash frame drops.</p>

      {render_faq_section(faqs)}
      {render_related(pages_data, page_obj, n, m_count, code_status, format_titan_preview(roster_data["titans"]))}
    </div>
  </main>
{render_footer(pages_data, updates, n, m_count)}"""


def build_controls_page(
    pages_data: dict,
    roster_data: dict,
    codes_data: dict,
    active_codes: list[dict],
    updates: list[dict],
) -> str:
    page_obj = next(p for p in pages_data["pages"] if p["slug"] == "controls-and-beginner-guide")
    n = len(roster_data["titans"])
    maps = roster_data["maps"]
    m_count = len(maps)
    code_status = active_code_status_short(codes_data, active_codes)
    is_live = bool(codes_data.get("code_system_live", False))
    n_act = len(active_codes)

    title = f"Kaiju Impact Controls, {m_count} Maps & Beginner Guide"
    desc = f"Verified PC controls (1-5, R/T/Q/V/Shift/Space), MOVES/UPGRADE/STYLE menu tabs, all {m_count} verified maps, beam falloff & G-Cells tips."

    map_cards = "".join(
        f'<div class="ki-map-card">'
        f'<h3>{html.escape(mp["name"])}</h3>'
        f'<p class="ki-map-sub">{html.escape(mp["subtitle"])} · {html.escape(mp["weather_seen"])}</p>'
        f'<p>{html.escape(mp["tip"])}</p>'
        f'</div>'
        for mp in maps
    )

    if is_live and n_act > 0:
        ctrl_code_faq = f"Yes—{n_act} active public promo code{'s are' if n_act != 1 else ' is'} currently listed on the Codes page (status date: {codes_data['updated']}). Redeem active rewards first, then stack MISSIONS and urban building destruction."
    else:
        ctrl_code_faq = f"0 public promo codes are active (status date: {codes_data['updated']}). Instead, open MISSIONS on the right sidebar and chain building/combat hits in Tokyo City or New York City."

    faqs = [
        {
            "q": "What does the 4th colored bar next to Level do in Kaiju Impact?",
            "a": "Major Titans and vehicles have a unique 4th mechanic gauge alongside Health (red), Charge (blue), and Level (yellow): Godzilla (2019) builds Atomic Mastery (0–100), Monster Zero builds Crown Storm (0–50), Thermonuclear Godzilla builds Meltdown (0–250), and U.S.S. Argo tracks Missiles (0–4).",
        },
        {
            "q": "How do you put out fire damage in Kaiju Impact?",
            "a": "Run or dive straight into ocean water. The official Godzilla (2019) loading screen explicitly advises: Run to the water if an enemy catches you on fire.",
        },
        {
            "q": "How do you heal fast during Tokyo City brawls?",
            "a": "Besides natural out-of-combat regeneration, community gameplay reports that destroying power plants releases radiation that heals your Titan mid-match.",
        },
        {
            "q": "Are there starter promo codes to speed up early G-Cells farming?",
            "a": ctrl_code_faq,
        },
    ]

    ld_blocks = [breadcrumb_ld(pages_data, "Controls & Beginner Guide", page_obj["url"]), faq_ld(faqs)]
    head = render_head(pages_data, title, desc, page_obj["url"], f"/assets/{SLUG}/frames/maps-selector.webp", False, True, ld_blocks)

    return f"""{head}
<body class="ki-theme ki-guide" data-format="beginner">
{render_header(pages_data, page_obj["url"])}
  <main id="main-content" class="ki-guide-main">
    <div class="ki-wrap ki-article">
      {render_breadcrumb(pages_data, "Controls & Beginner Guide")}
      <div class="ki-page-head">
        <span class="ki-dossier-tag">FIELD OPERATIONS MANUAL // HUD, KEYS &amp; {m_count} MAPS</span>
        <h1>Kaiju Impact Controls, Maps &amp; Beginner Guide</h1>
        <p class="ki-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(page_obj['updated'])} · Early Access Beta</p>
      </div>

      <div class="ki-answer">
        <p><strong>First-Session 6-Step Plan (25-Player Servers):</strong></p>
        <ol>
          <li>Open <strong>MENU &rarr; Settings</strong> and toggle <strong>Disable Impact Frames</strong> if you play on mobile or notice lag spikes on kills.</li>
          <li>Pick <strong>one main Titan</strong> to learn first and check <strong>MENU &rarr; UPGRADE</strong> as you level—focusing early playtime on a single moveset helps you reach high levels faster before switching fighters.</li>
          <li>Click the right-hand <strong>MISSIONS</strong> icon (3 slots) before spawning so city destruction and combat hits count immediately.</li>
          <li>Spawn into <strong>Tokyo City</strong> or <strong>New York City</strong>—smashing city blocks yields rapid <code>+G-Cells</code> and <code>+XP</code>—or try <strong>Birth Island</strong> (where single-match footage shows non-player <a href="/{SLUG}/military-invasion-and-npcs/">Skull Crawler NPCs</a>) to practice combos away from crowded skyscraper PvP.</li>
          <li>Watch your blue <strong>Charge (0–100)</strong> bar and beam distance: official loading tips confirm distant targets take reduced beam damage, so close range before firing 40–70 Charge beams.</li>
          <li>If Rodan or Burning Godzilla ignites you, sprint immediately into <strong>The Ocean</strong> coastline to extinguish fire.</li>
        </ol>
      </div>

      <nav class="ki-toc" aria-label="Page sections">
        <a href="#controls-table">Verified PC &amp; HUD Controls</a>
        <a href="#menu-tabs">KAIJUS Menu Tabs (MOVES / UPGRADE)</a>
        <a href="#four-bars">Understanding the 4 HUD Bars</a>
        <a href="#verified-maps">All {m_count} Verified Maps</a>
        <a href="#survival-tips">5 High-Impact Combat Tricks</a>
        <a href="#faq">FAQ</a>
      </nav>

      <h2 id="controls-table">Verified In-Game Controls &amp; Hotbar Layout</h2>
      <div class="ki-table-wrap">
        <table class="ki-table">
          <thead>
            <tr>
              <th>Input / UI Button</th>
              <th>Function (Verified on Live HUD)</th>
              <th>Practical Combat Rule</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><code>W A S D</code> + Mouse</td><td>Movement &amp; Aim Crosshair</td><td>Aim beams smoothly through collapsing buildings; click <strong>LOCK</strong> on the right rail to toggle Control Lock camera tracking.</td></tr>
            <tr><td><code>1</code> / <code>2</code> / <code>3</code></td><td>Primary Melee &amp; Mobility Strikes (10–20 Charge)</td><td>Weave low-cost melee slots while Charge recovers instead of emptying your bar on one missed beam.</td></tr>
            <tr><td><code>4</code> / <code>5</code></td><td>Signature Beam &amp; Heavy Ultimate (18–70 Charge)</td><td>Save heavy beams (40–70 Charge such as Lucent Heat Ray, Heat Ray, Hollow Quarry, or Hounding Hailstorm) for mid-to-close punishes.</td></tr>
            <tr><td><code>R</code> / <code>T</code> / <strong>Roars</strong></td><td>Dedicated Roars &amp; Buff Utilities</td><td>Titans either group roars in the Roars folder or bind separate slots such as Kong's <strong>R Dome Roar / T Battle Cry</strong> and Frostbound Behemoth's <strong>R/T</strong> abilities.</td></tr>
            <tr><td><code>L SHIFT</code></td><td><strong>Sprint</strong> (Ground) or <strong>Fly</strong> (Fliers)</td><td>Ground brawlers sprint; Fliers (Monster Zero, Rodan, Mothra, Male MUTO, U.S.S. Argo) take flight.</td></tr>
            <tr><td><code>V</code> / <code>Q</code> / <code>X</code></td><td>Unique Mode, Stance or Weapon Toggle</td><td>Triggers Titan-specific tools: Godzilla 2019 <strong>V Everlasting Will</strong>, Mechagodzilla <strong>V Dash</strong>, MUTO Prime <strong>V Parasite Form</strong>, Male MUTO <strong>Counter Stance</strong>, and Kong 2021 <strong>Q/V Summon Axe</strong>.</td></tr>
            <tr><td><code>SPACE</code></td><td>Jump / Skip Event Cutscene (Hold)</td><td>Verified on agile ground brawlers such as Kong (2021); holding Space skips the Military Invasion cutscene.</td></tr>
            <tr><td><strong>MENU / MISSIONS / LOCK</strong></td><td>Right-Side Quick Rail</td><td>Open the 25-entity KAIJUS menu &amp; Settings via MENU, track 3 active missions via MISSIONS, and lock camera focus via LOCK.</td></tr>
          </tbody>
        </table>
      </div>

      <h2 id="menu-tabs">KAIJUS Menu Tabs: MOVES, UPGRADE, STYLE &amp; MISSIONS</h2>
      <p>Selecting any Kaiju inside <strong>MENU</strong> opens four management tabs above the PLAY button:</p>
      <ul>
        <li><strong>MOVES:</strong> Lists every numbered attack, special passive (such as Male MUTO's Counter Stance), and a plain-text <em>How It Fights</em> combat summary.</li>
        <li><strong>UPGRADE:</strong> Opens the stat upgrade panel for that Kaiju (one Lv 100 Male MUTO menu capture shows a badge of <code>20</code>; check your own live menu for exact available points per fighter).</li>
        <li><strong>STYLE:</strong> Customizes cosmetic appearances and skins available for that Kaiju.</li>
        <li><strong>MISSIONS:</strong> Tracks active objectives tied to your selected Titan so you can monitor task progress before spawning.</li>
      </ul>

      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/kaijus-menu-roster.webp", "In-game KAIJUS menu showing MOVES, UPGRADE, STYLE, and MISSIONS tabs next to the 24-slot grid")}
        <figcaption>Official KAIJUS menu showing the four management tabs (MOVES, UPGRADE with a Lv 100 sample badge of 20, STYLE, MISSIONS) alongside Male MUTO's stat bars and How It Fights guide.</figcaption>
      </figure>

      <h2 id="four-bars">How the 4-Bar Combat HUD Works</h2>
      <ul>
        <li><strong>Health (Red):</strong> Varies significantly by entity and level—single-match HUD samples include 2,800 HP on Lv 100+1 U.S.S. Argo, 5,565 HP on Lv 100+4 Godzilla (2019), and 6,112 HP on Lv 100+13 Godzilla (2021).</li>
        <li><strong>Charge (Blue, 0–100):</strong> Shared energy pool spent by attacks <code>1–5</code>. Never initiate a 1v1 below 40 Charge or you lose your beam threat.</li>
        <li><strong>Level (Yellow, 1 to 100+):</strong> Advances via combat damage, kills, city destruction, NPCs, and missions; continues tracking bonus progress past 100 as <code>100+</code> Plus Levels.</li>
        <li><strong>4th Unique Gauge (Titan-Specific):</strong> Tracks special meters including <strong>Atomic Mastery</strong> (Godzilla 2019), <strong>Crown Storm</strong> (Monster Zero), <strong>Meltdown</strong> (Burning Godzilla, 0–250), <strong>Energy</strong> (Kong 2021, 0–100), <strong>Virulence</strong> (MUTO Prime, 0–100), <strong>Resistance</strong> (Frostbound Behemoth, 0–30), and <strong>Missiles</strong> (U.S.S. Argo, 0–4).</li>
      </ul>

      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/muto-pair-hud.webp", "Female MUTO fighting Male MUTO on Tokyo coastline showing 3-bar HUD, EMP Shock slot, and top-right G-Cells and XP boost icons", eager=True)}
        <figcaption>Tokyo coastline duel between Female MUTO and Male MUTO showing Charge costs, right-side MENU/MISSIONS/LOCK buttons, and top-right boost badges.</figcaption>
      </figure>

      <h2 id="verified-maps">All {m_count} Verified Maps &amp; Dynamic Weather</h2>
      <p>Click the top-right minimap to open the spawn selector showing live player counts and weather (Clear, Cloudy, Overcast, Rain) across each arena:</p>
      <div class="ki-map-grid">
        {map_cards}
      </div>

      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/maps-selector.webp", "In-game map spawn selector showing Hong Kong City of Neon, New York City The Big Apple, and Birth Island with weather and player badges")}
        <figcaption>In-game map selector displaying Hong Kong (City of Neon), New York City (The Big Apple), and Birth Island with live weather and player counts.</figcaption>
      </figure>

      <h2 id="survival-tips">5 High-Impact Early Access Survival Tricks</h2>
      <ol>
        <li><strong>Extinguish Fire in Water (Official Tip):</strong> Whenever fire ticks burn down your Health bar, sprint straight into coastal water to clear the burn immediately.</li>
        <li><strong>Respect Beam Distance Falloff (Official Tip):</strong> The Godzilla (2021) loading screen confirms <em>Kaijus who are very far away are not damaged as much by a beam attack</em>—close distance before committing 40–70 Charge beams.</li>
        <li><strong>Destroy Power Plants for Healing (Community-Reported):</strong> During Tokyo City skirmishes, smashing power plant structures releases healing radiation bursts that let brawlers stay in fights longer.</li>
        <li><strong>Farm Cities, Wild NPCs &amp; Military Invasion Waves:</strong> Official loading screens confirm city destruction pays heavy G-Cells and XP; when PvP lobbies get crowded, pivot to <a href="/{SLUG}/military-invasion-and-npcs/">Birth Island wild NPCs or server-wide Military Invasion waves</a>.</li>
        <li><strong>Avoid Antarctica Until Leveled (Official Warning):</strong> Official loading tips specifically warn that Antarctica is dangerous for unprepared players—level your starter in Tokyo, New York City, or Birth Island first.</li>
      </ol>

      {render_faq_section(faqs)}
      {render_related(pages_data, page_obj, n, m_count, code_status, format_titan_preview(roster_data["titans"]))}
    </div>
  </main>
{render_footer(pages_data, updates, n, m_count)}"""


def build_military_invasion_page(
    pages_data: dict,
    roster_data: dict,
    codes_data: dict,
    active_codes: list[dict],
    updates: list[dict],
) -> str:
    page_obj = next(p for p in pages_data["pages"] if p["slug"] == "military-invasion-and-npcs")
    n = len(roster_data["titans"])
    m_count = len(roster_data["maps"])
    code_status = active_code_status_short(codes_data, active_codes)
    is_live = bool(codes_data.get("code_system_live", False))
    n_act = len(active_codes)
    code_context = (
        f"You can also check our Codes page ({n_act} active public promo code{'s' if n_act != 1 else ''} currently listed)."
        if (is_live and n_act > 0)
        else "With 0 active public promo codes running right now, coastal events, wild NPCs, and city destruction remain your primary free XP sources."
    )

    title = "Kaiju Impact Military Invasion Boss & NPC Guide"
    desc = "Read Kaiju Impact's Military Invasion Wave 1/5 HUD (Fleet shield, Corvettes & locked Carrier) and spot wild Birth Island Skull Crawler NPCs."

    faqs = [
        {
            "q": "Why can't I damage the aircraft carrier at the start of Military Invasion?",
            "a": "The Wave 1/5 invasion HUD displays a locked status bar reading: Carrier protected — Destroy the fleet first. Sink surrounding escort warships (such as Corvettes) to deplete the red Fleet bar before targeting the Carrier.",
        },
        {
            "q": "What wave counter and timer appear on the Military Invasion HUD?",
            "a": "Observed New York coastal footage shows a WAVE 1/5 header, a 5-star threat row, an ~15-minute countdown timer (14:57 remaining in the capture), and a server-wide defending count (21 Defending). Exact later-wave behavior should be checked in live matches.",
        },
        {
            "q": "How do you tell wild NPC Kaiju apart from real players?",
            "a": "In Birth Island gameplay footage, a wild Skull Crawler NPC displays only its species name and level above its health bar (Skull Crawler LV 8, 3,250 HP in the observed match) with no Roblox username, whereas player-controlled Titans show a player handle.",
        },
        {
            "q": "Can low-level players participate in Military Invasion or hunt wild NPCs?",
            "a": "Yes. Because Military Invasion groups the defending server together against coastal ships, lower-level Kaiju can help clear escort Corvettes alongside stronger teammates, and wild Birth Island NPCs offer non-player targets to practice attacks.",
        },
    ]

    ld_blocks = [breadcrumb_ld(pages_data, "Military Invasion & NPCs", page_obj["url"]), faq_ld(faqs)]
    head = render_head(pages_data, title, desc, page_obj["url"], f"/assets/{SLUG}/frames/military-invasion-fleet.webp", False, True, ld_blocks)

    return f"""{head}
<body class="ki-theme ki-guide" data-format="location">
{render_header(pages_data, page_obj["url"])}
  <main id="main-content" class="ki-guide-main">
    <div class="ki-wrap ki-article">
      {render_breadcrumb(pages_data, "Military Invasion & NPCs")}
      <div class="ki-page-head">
        <span class="ki-dossier-tag">SERVER EVENT &amp; PVE GUIDE // WAVE 1/5 HUD &amp; WILD NPCS</span>
        <h1>Kaiju Impact Military Invasion Boss &amp; NPC Farming Guide</h1>
        <p class="ki-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(page_obj['updated'])} · Early Access Beta</p>
      </div>

      <div class="ki-answer">
        <p><strong>Direct Route:</strong> In New York's <strong>MILITARY INVASION</strong> (<code>WAVE 1/5</code>), sink escort <strong>Corvettes</strong> first to clear <strong>Fleet</strong> and the locked Carrier notice. On <strong>Birth Island</strong>, spot wild <strong>Skull Crawler</strong> NPCs by health bars with no username.</p>
      </div>

      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/military-invasion-fleet.webp", "Military Invasion Wave 1/5 HUD off New York City showing 21 Defending, 14:57 timer, Fleet 100% bar, Carrier protected Destroy the fleet first lock, Corvette kill notice, and Godzilla 2021 firing Heat Ray", eager=True)}
        <figcaption>Wave 1/5 off New York City: 21 Defending, red Fleet bar, locked Carrier notice, and Godzilla (2021) targeting an escort Corvette.</figcaption>
      </figure>

      <h2 id="invasion-hud">Military Invasion Boss HUD &amp; Observed Mechanics</h2>
      <nav class="ki-toc" aria-label="Page sections">
        <a href="#invasion-hud">Invasion HUD Breakdown</a>
        <a href="#carrier-steps">Coastal Battle Tactics</a>
        <a href="#wild-npcs">Wild NPCs on Birth Island</a>
        <a href="#pve-comparison">PvE Activity Overview</a>
        <a href="#faq">FAQ</a>
      </nav>
      <p>Observed New York City coastal HUD footage documents the opening phase of a server-wide naval defense event (check live matches for exact Waves 2–5 changes and post-unlock Carrier HP):</p>
      <div class="ki-table-wrap">
        <table class="ki-table">
          <thead>
            <tr>
              <th>HUD Element</th>
              <th>Observed In-Game Behavior (Wave 1/5 Capture)</th>
              <th>Practical Action</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>WAVE 1/5 Counter</strong></td><td>Top-right event header tracks 5 total waves (<code>WAVE 1/5</code> observed) above a 5-star threat row.</td><td>Conserve Charge between spawns instead of emptying your bar on lone targets.</td></tr>
            <tr><td><strong>~15-Minute Countdown</strong></td><td>Global amber timer (<code>14:57</code> shown in early Wave 1) shared across the server.</td><td>Move straight to the harbor once the coastal event starts so the lobby stays ahead of the clock.</td></tr>
            <tr><td><strong>Fleet (100%) Red Bar</strong></td><td>Segmented fleet gauge tracking escort ships such as <strong>CORVETTE</strong> vessels.</td><td>Focus escort warships first; sinking a ship shows the <code>HUNTED · CORVETTE · +1 KILL</code> banner.</td></tr>
            <tr><td><strong>Carrier Protected Lock</strong></td><td>Status bar below Fleet reads: <em>Carrier protected — Destroy the fleet first</em>.</td><td>Avoid wasting 40–70 Charge beams on the Carrier while the lock icon remains active.</td></tr>
            <tr><td><strong>Defending Counter</strong></td><td>Shows active server participants (<code>21 DEFENDING</code> in the observed 25-player lobby).</td><td>Stay near high-HP teammates (Godzilla 2019/2021, Frostbound Behemoth) to share incoming fire.</td></tr>
          </tbody>
        </table>
      </div>

      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/military-invasion-carrier.webp", "Military Invasion naval battle off New York City showing the aircraft carrier and smoking escort warships under Kaiju beam fire")}
        <figcaption>Coastal Military Invasion firefight off New York City with burning escort ships and the Aircraft Carrier visible offshore.</figcaption>
      </figure>

      <h2 id="carrier-steps">5-Step Coastal Battle Tactics</h2>
      <ol>
        <li><strong>Bring Ranged Beamers or Fliers:</strong> High-HP beamers like <a href="/{SLUG}/titans-roster/#profile-godzilla-2021">Godzilla (2021)</a> (Heat Ray &amp; Hollow Quarry), <a href="/{SLUG}/titans-roster/#profile-godzilla-2019">Godzilla (2019)</a>, or airborne <a href="/{SLUG}/titans-roster/#profile-monster-zero">Monster Zero</a> can engage offshore ships without getting stuck on the shoreline.</li>
        <li><strong>Close Distance to Reduce Beam Falloff:</strong> Official loading screens confirm <em>Kaijus who are very far away are not damaged as much by a beam attack</em>—wade closer to offshore ships before committing 40–70 Charge beams.</li>
        <li><strong>Prioritize Escort Corvettes First:</strong> Focus down escort warships to deplete the red <strong>Fleet</strong> bar as directed by the on-screen <em>Destroy the fleet first</em> prompt.</li>
        <li><strong>Watch the Carrier Lock Indicator:</strong> Hold your heaviest cooldowns until the grey lock notice clears in your live match before focusing the main Aircraft Carrier.</li>
        <li><strong>Use Coastal Water &amp; Power Plants to Recover:</strong> Diving into water clears enemy fire immediately (official tip), and players report smashing nearby city power plants releases healing radiation.</li>
      </ol>

      <h2 id="wild-npcs">How to Spot Wild NPCs on Birth Island</h2>
      <p>Outside timed Military Invasion waves, open arenas can spawn AI-controlled wild NPCs. In Birth Island footage, a wild <strong>Skull Crawler</strong> appears directly alongside player Titans and is easy to distinguish at a glance:</p>
      <ul>
        <li><strong>No Roblox Username Above HP Bar:</strong> The observed wild NPC shows only its species name and level—<strong>Skull Crawler LV 8</strong> with <strong>3,250 max HP</strong> in that match—whereas player-controlled Kaiju display a Roblox player name above their bar.</li>
        <li><strong>Single-Match Boundary:</strong> Treat LV 8 / 3,250 HP as a verified single-match example rather than a fixed server-wide cap; check the live health bar before engaging with a fresh starter Titan.</li>
        <li><strong>Check MISSIONS Before Fighting:</strong> Open the right-side <strong>MISSIONS</strong> icon before engaging NPCs or fleets to verify whether your current objectives reward combat hits or kills.</li>
      </ul>

      <figure class="ki-figure">
        {img_tag(f"/assets/{SLUG}/frames/birth-island-npc-skullcrawler.webp", "Birth Island gameplay showing a wild Skull Crawler LV 8 NPC (3,250 max HP, no username) beside labeled player Titans and Kong 2021 HUD")}
        <figcaption>Single-match Birth Island capture: wild Skull Crawler LV 8 NPC (3,250 max HP, no Roblox username) beside player-controlled Titans.</figcaption>
      </figure>

      <h2 id="pve-comparison">PvE Activity Overview</h2>
      <p>{html.escape(code_context)}</p>
      <div class="ki-table-wrap">
        <table class="ki-table">
          <thead>
            <tr>
              <th>Activity</th>
              <th>Observed Arena</th>
              <th>Well-Suited Kaiju</th>
              <th>Key Advantage</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Military Invasion Event</strong></td><td>New York City Coast</td><td>Godzilla (2021), Godzilla (2019), Monster Zero</td><td>Server-wide co-op defense (e.g. 21 Defending); escort Corvette kill targets.</td></tr>
            <tr><td><strong>Wild NPC Encounters</strong></td><td>Birth Island</td><td>Kong (2021), Kong (2017), Skull Crawler, Male MUTO</td><td>Non-player target (e.g. wild Skull Crawler LV 8) for practicing moveset combos.</td></tr>
            <tr><td><strong>Skyscraper Destruction</strong></td><td>Tokyo City, New York City</td><td>Burning Godzilla, Frostbound Behemoth, U.S.S. Argo</td><td>Official loading tip confirms destroying cities pays heavy <code>+G-Cells</code> &amp; <code>+XP</code>.</td></tr>
          </tbody>
        </table>
      </div>

      {render_faq_section(faqs)}
      {render_related(pages_data, page_obj, n, m_count, code_status, format_titan_preview(roster_data["titans"]))}
    </div>
  </main>
{render_footer(pages_data, updates, n, m_count)}"""


def build_about_page(pages_data: dict, roster_data: dict, updates: list[dict]) -> str:
    page_obj = next(p for p in pages_data["pages"] if p["slug"] == "about")
    n = len(roster_data["titans"])
    m_count = len(roster_data["maps"])
    title = "About This Kaiju Impact Guide Hub"
    desc = "Editorial scope, verification method, and unofficial disclaimer for the Kaiju Impact: Godzilla x Kong Titan Brawler hub on MonsterSurvivors.plus."
    head = render_head(pages_data, title, desc, page_obj["url"], f"/assets/{SLUG}/promo/icon.webp", False, False, [breadcrumb_ld(pages_data, "About", page_obj["url"])])

    return f"""{head}
<body class="ki-theme ki-guide" data-format="trust">
{render_header(pages_data, page_obj["url"])}
  <main id="main-content" class="ki-guide-main">
    <div class="ki-wrap ki-article">
      {render_breadcrumb(pages_data, "About")}
      <div class="ki-page-head">
        <span class="ki-dossier-tag">HUB METHODOLOGY &amp; DISCLAIMER</span>
        <h1>About This Kaiju Impact Guide Hub</h1>
        <p class="ki-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(page_obj['updated'])}</p>
      </div>

      <h2>Independent Fan Resource</h2>
      <p>This section of <strong>MonsterSurvivors.plus</strong> is an unofficial fan-maintained reference hub dedicated to <strong>Kaiju Impact: Godzilla x Kong Titan Brawler</strong> on Roblox (Place ID <code>98078100735527</code>, Universe ID <code>10792666023</code>). We are not affiliated with, endorsed by, or sponsored by Legendary Entertainment, TOHO CO., LTD., Prometeo Games / <code>verret101</code>, or Roblox Corporation.</p>

      <h2>What This Hub Covers</h2>
      <ul>
        <li><strong>Codes &amp; U.S.S. Argo Status:</strong> Live verification against the official Roblox experience listing and group announcements, separating real status from mislabeled Kaiju Alpha codes.</li>
        <li><strong>Titans &amp; Original Roster ({n} Verified Entities):</strong> Move names, Charge costs, 4th mechanic gauges, and mobility roles transcribed directly from the official Early Access KAIJUS menu and live HUD captures.</li>
        <li><strong>Military Invasion Boss &amp; Wild NPCs:</strong> Verified 5-wave naval defense mechanics (Fleet shield, Corvettes, Carrier) and wild NPC PvE routes on Birth Island.</li>
        <li><strong>Community Tier List &amp; Builds:</strong> Role-based PvP, aerial, and G-Cells farming rankings labeled clearly as community-reported Early Access picks across all {n} verified entities.</li>
        <li><strong>Launch Timeline &amp; Controls:</strong> Official 500 Robux Beta vs. mid-January 2027 free release facts, 25-player server tips, KU data transfer reports, and all {m_count} verified arena maps.</li>
      </ul>

      <h2>How Facts Are Verified &amp; Updated</h2>
      <p>Official facts (Place ID, Robux price, free-to-play launch window, progress carryover, and licensing notices) are checked directly against the public Roblox Games API and official experience description. Combat move names, 4th gauges, and map rosters are transcribed from dated in-game HUD footage. Whenever a community mechanic—such as the 1,000,000 G-Cells inheritance cap or power-plant radiation healing—is not printed in an official changelog, we label it clearly as community-reported.</p>

      <h2>Corrections &amp; Patch Updates</h2>
      <p>Kaiju Impact updates rapidly ahead of its mid-January free release. If a patch adds new Monsterverse Titans, adjusts skill names, or launches public promo codes, reach out through our <a href="/{SLUG}/contact/">Kaiju Impact Contact page</a>.</p>
    </div>
  </main>
{render_footer(pages_data, updates, n, m_count)}"""


def build_contact_page(pages_data: dict, updates: list[dict], titan_count: int, map_count: int) -> str:
    page_obj = next(p for p in pages_data["pages"] if p["slug"] == "contact")
    email = pages_data["contact_email"]
    title = "Contact the Kaiju Impact Guide Team"
    desc = "Report newly released Kaiju Impact codes, Early Access patch balance changes, roster additions, or corrections to MonsterSurvivors.plus."
    head = render_head(pages_data, title, desc, page_obj["url"], f"/assets/{SLUG}/promo/icon.webp", False, False, [breadcrumb_ld(pages_data, "Contact", page_obj["url"])])

    return f"""{head}
<body class="ki-theme ki-guide" data-format="trust">
{render_header(pages_data, page_obj["url"])}
  <main id="main-content" class="ki-guide-main">
    <div class="ki-wrap ki-article">
      {render_breadcrumb(pages_data, "Contact")}
      <div class="ki-page-head">
        <span class="ki-dossier-tag">EDITORIAL CORRECTIONS &amp; TIPS</span>
        <h1>Contact the Kaiju Impact Guide Team</h1>
        <p class="ki-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(page_obj['updated'])}</p>
      </div>

      <div class="ki-answer">
        <p><strong>Direct Editorial Email:</strong> <a href="mailto:{html.escape(email)}">{html.escape(email)}</a></p>
        <p>Include the exact page URL and—if reporting a code or roster update—the patch date or screenshot details so we can verify and update the hub quickly.</p>
      </div>

      <h2>What You Can Report</h2>
      <ul>
        <li><strong>New Public Promo Codes:</strong> Working launch or milestone codes posted by the Kaiju Impact developers, along with expiration alerts.</li>
        <li><strong>Roster &amp; Skill Updates:</strong> Newly released Monsterverse Titans (such as Evolved Godzilla or MUTO Prime), updated G-Cells unlock prices, or changed move names.</li>
        <li><strong>Launch &amp; Data Migration Changes:</strong> Exact mid-January free-to-play release date announcements or official updates on Kaiju Universe data transfer rules.</li>
        <li><strong>Technical or Display Issues:</strong> Broken links, outdated screenshots, or mobile display bugs anywhere inside <code>/{SLUG}/</code>.</li>
      </ul>

      <h2>Account Support Notice</h2>
      <p>We run an independent fan guide and cannot access Roblox accounts, refund Robux purchases, or restore lost <em>Kaiju Universe</em> data. For game bugs or billing help, use the official <a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Kaiju Impact Roblox page</a> or Roblox Support.</p>
    </div>
  </main>
{render_footer(pages_data, updates, titan_count, map_count)}"""


def assert_true(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)


def run_self_tests(pages_data: dict, codes_data: dict, roster_data: dict) -> None:
    def make_code(code: str, added: str = "2026-12-25T00:00:00Z", expires_at: str | None = None, review_by: str | None = None) -> dict:
        d = {"code": code, "reward_summary": "Test Reward", "added": added}
        if expires_at:
            d["expires_at"] = expires_at
        if review_by:
            d["review_by"] = review_by
        return d

    n = len(roster_data["titans"])
    m_count = len(roster_data["maps"])
    orig_n = sum(1 for t in roster_data["titans"] if t["faction"] == "Original")
    t_prod = parse_utc(codes_data["updated"] + "T12:00:00Z")
    t_base = parse_utc("2026-12-25T12:00:00Z")

    # 1. Isolated 0-code fixture baseline check (never breaks when real codes_data updates date or adds live codes!)
    zero_fixture = dict(codes_data, updated="2026-12-25", review_by="2027-01-01", code_system_live=False, active_codes=[])
    act0, exp0, rev0 = filter_active_codes(zero_fixture, t_base)
    assert_true(len(act0) == 0, f"Expected 0 active codes in zero_fixture, got {len(act0)}")
    assert_true(len(rev0) == 0, f"Unexpected overdue review_by on baseline: {rev0}")
    upd0 = dynamic_updates(pages_data, zero_fixture, act0, n, m_count, orig_n)

    # Also verify live production codes_data renders cleanly at t_prod regardless of whether 0 or N codes are live
    live_act, live_exp, live_rev = filter_active_codes(codes_data, t_prod)
    live_upd = dynamic_updates(pages_data, codes_data, live_act, n, m_count, orig_n)
    _ = build_hub_page(pages_data, codes_data, roster_data, live_act, t_prod, live_upd)
    _ = build_codes_page(pages_data, codes_data, roster_data, live_act, live_exp, live_rev, t_prod, live_upd, n, m_count)
    _ = build_release_data_page(pages_data, roster_data, codes_data, live_act, live_upd)
    inv_live = build_military_invasion_page(pages_data, roster_data, codes_data, live_act, live_upd)
    assert_true("Destroy the fleet first" in inv_live and "Skull Crawler" in inv_live, "Military Invasion page missing core boss/NPC content")

    # 2. Cross-TZ UTC & same-day timestamped added/expires_at check
    sim = dict(
        zero_fixture,
        code_system_live=True,
        active_codes=[
            make_code("KI_EARLY", added="2026-12-25T08:00:00+00:00", expires_at="2026-12-26T00:00:00Z"),
            make_code("KI_EXPIRED", added="2026-12-24T00:00:00Z", expires_at="2026-12-25T11:59:59Z"),
            make_code("KI_LATE", added="2026-12-25T18:00:00+00:00"),
            make_code("KI_TZ_OK", added="2026-12-25T19:00:00+08:00"),  # 11:00 UTC <= 12:00 UTC
        ],
    )
    a1, e1, _ = filter_active_codes(sim, t_base)
    a1_names = [x["code"] for x in a1]
    e1_names = [x["code"] for x in e1]
    assert_true("KI_EARLY" in a1_names and "KI_TZ_OK" in a1_names, f"Valid active codes missing: {a1_names}")
    assert_true("KI_LATE" not in a1_names, f"Future same-day code leaked: {a1_names}")
    assert_true("KI_EXPIRED" in e1_names and "KI_EXPIRED" not in a1_names, f"Expired code handling broken: {a1_names} / {e1_names}")

    # 3. Overdue review_by banner check
    t_over = parse_utc("2027-01-05T00:00:00Z")
    a_ov, e_ov, r_ov = filter_active_codes(zero_fixture, t_over)
    assert_true("2027-01-01" in r_ov, f"Overdue review_by not flagged: {r_ov}")
    h_ov = build_codes_page(pages_data, zero_fixture, roster_data, a_ov, e_ov, r_ov, t_over, upd0, n, m_count)
    assert_true("Scheduled re-check notice" in h_ov, "Overdue review banner missing")

    # 4. Archived future & dateless zero-leakage (both live=False and live=True)
    sim_arch = dict(
        zero_fixture,
        expired_codes=[
            make_code("ARCH_PAST", added="2026-12-22T00:00:00Z", expires_at="2026-12-24T00:00:00Z"),
            make_code("ARCH_FUTURE_ADD", added="2026-12-26T00:00:00Z"),
            make_code("ARCH_FUTURE_EXP", added="2026-12-24T00:00:00Z", expires_at="2026-12-27T00:00:00Z"),
            {"code": "ARCH_NO_DATE", "reward_summary": "Undated test"},
        ],
    )
    for live_flag in (False, True):
        sc = dict(sim_arch, code_system_live=live_flag)
        aa, ee, rr = filter_active_codes(sc, t_base)
        hh = build_codes_page(pages_data, sc, roster_data, aa, ee, rr, t_base, upd0, n, m_count)
        assert_true("ARCH_PAST" in hh, f"Past archived code missing (live={live_flag})")
        assert_true("ARCH_FUTURE_ADD" not in hh and "ARCH_FUTURE_EXP" not in hh and "ARCH_NO_DATE" not in hh, f"Future/undated archived code leaked (live={live_flag})")

    # 5. Full 3-state consistency check across Hub, Codes, Controls, Release, Military Invasion
    sim_one = dict(zero_fixture, code_system_live=True, active_codes=[make_code("LAUNCH100", added="2026-12-25T10:00:00Z", expires_at="2026-12-26T00:00:00Z")])
    a_one, e_one, r_one = filter_active_codes(sim_one, t_base)
    u_one = dynamic_updates(pages_data, sim_one, a_one, n, m_count, orig_n)
    hub_one = build_hub_page(pages_data, sim_one, roster_data, a_one, t_base, u_one)
    codes_one = build_codes_page(pages_data, sim_one, roster_data, a_one, e_one, r_one, t_base, u_one, n, m_count)
    ctrl_one = build_controls_page(pages_data, roster_data, sim_one, a_one, u_one)
    rel_one = build_release_data_page(pages_data, roster_data, sim_one, a_one, u_one)
    inv_one = build_military_invasion_page(pages_data, roster_data, sim_one, a_one, u_one)
    assert_true("There is 1 active public promo code listed" in hub_one and "0 verifiable public codes" not in hub_one, "3-state Hub 1-active conflict")
    assert_true("LAUNCH100" in codes_one and "Copy the active code below and redeem it in-game." in codes_one and "Copy any of the 1 active" not in codes_one, "3-state Codes 1-active grammar/content conflict")
    assert_true("Yes—1 active public promo code is" in ctrl_one and "0 public promo codes are active" not in ctrl_one, "3-state Controls 1-active conflict")
    assert_true("active Early Access codes can expire early" in rel_one and "using the 1 active public promo code on a free account" not in rel_one, "3-state Release short-lived code warning conflict")
    assert_true("1 active public promo code currently listed" in inv_one and "0 active public promo codes" not in inv_one, "3-state Invasion 1-active conflict")

    sim_zero = dict(zero_fixture, code_system_live=True, active_codes=[])
    a_z, e_z, r_z = filter_active_codes(sim_zero, t_base)
    u_z = dynamic_updates(pages_data, sim_zero, a_z, n, m_count, orig_n)
    hub_z = build_hub_page(pages_data, sim_zero, roster_data, a_z, t_base, u_z)
    codes_z = build_codes_page(pages_data, sim_zero, roster_data, a_z, e_z, r_z, t_base, u_z, n, m_count)
    ctrl_z = build_controls_page(pages_data, roster_data, sim_zero, a_z, u_z)
    rel_z = build_release_data_page(pages_data, roster_data, sim_zero, a_z, u_z)
    inv_z = build_military_invasion_page(pages_data, roster_data, sim_zero, a_z, u_z)
    assert_true("promo code menu is enabled" in hub_z, "3-state Hub live+0 conflict")
    assert_true("public code redemption menu is live" in codes_z and "paste an active public code from the table above" not in codes_z, "3-state Codes live+0 conflict")
    assert_true("0 public promo codes are active" in ctrl_z and "Yes—1 active" not in ctrl_z, "3-state Controls live+0 conflict")
    assert_true("potential public launch codes" in rel_z and "active Early Access codes can expire early" not in rel_z, "3-state Release live+0 conflict")
    assert_true("0 active public promo codes running right now" in inv_z and "1 active public promo code" not in inv_z, "3-state Invasion live+0 conflict")

    # Beta (live=False) 5-page consistency check
    hub_b = build_hub_page(pages_data, zero_fixture, roster_data, act0, t_base, upd0)
    codes_b = build_codes_page(pages_data, zero_fixture, roster_data, act0, exp0, rev0, t_base, upd0, n, m_count)
    ctrl_b = build_controls_page(pages_data, roster_data, zero_fixture, act0, upd0)
    rel_b = build_release_data_page(pages_data, roster_data, zero_fixture, act0, upd0)
    inv_b = build_military_invasion_page(pages_data, roster_data, zero_fixture, act0, upd0)
    assert_true("0 verifiable public codes" in hub_b and "There is 1 active" not in hub_b, "3-state Hub Beta conflict")
    assert_true("0 verifiable public promo codes" in codes_b and "Copy the active code below" not in codes_b, "3-state Codes Beta conflict")
    assert_true("0 public promo codes are active" in ctrl_b and "Yes—1 active" not in ctrl_b, "3-state Controls Beta conflict")
    assert_true("potential public launch codes" in rel_b and "active Early Access codes can expire early" not in rel_b, "3-state Release Beta conflict")
    assert_true("0 active public promo codes running right now" in inv_b and "1 active public promo code" not in inv_b, "3-state Invasion Beta conflict")

    # 6. Delete-1 Original Titan & Map mutation check (counts AND dynamic named rosters in FAQ + JSON-LD + updates)
    mut_r = copy.deepcopy(roster_data)
    removed_titan = mut_r["titans"].pop()  # Crystusk (Original)
    mut_r["maps"].pop()
    mn = len(mut_r["titans"])
    mm = len(mut_r["maps"])
    m_orig = sum(1 for t in mut_r["titans"] if t["faction"] == "Original")
    assert_true(m_orig == orig_n - 1, f"Expected Original count to drop {orig_n}->{orig_n - 1}, got {m_orig}")
    mut_u = dynamic_updates(pages_data, zero_fixture, act0, mn, mm, m_orig)
    mut_db = build_roster_page(pages_data, mut_r, zero_fixture, act0, mut_u)
    mut_ctrl = build_controls_page(pages_data, mut_r, zero_fixture, act0, mut_u)
    mut_hub = build_hub_page(pages_data, zero_fixture, mut_r, act0, t_base, mut_u)
    assert_true(f"Filter &amp; sort all {mn} verified" in mut_db and f"Showing {mn} of {mn}" in mut_db and f"{m_orig} non-Monsterverse designs" in mut_db, "Delete-1 Original mutation failed in Roster")
    assert_true(f"{mn - 1} visible slots" in mut_db and f"{mn - 1} visible slots" in mut_hub and f"{n - 1} visible slots" not in mut_hub, "Delete-1 menu_slot_count mismatch in FAQ")
    assert_true(f"{m_orig} Originals" in mut_hub and f"{orig_n} Originals" not in mut_hub, "Delete-1 Original count leaked in Hub updates")
    assert_true(f"All {mm} Verified Maps" in mut_ctrl, "Delete-1 Map mutation failed in Controls")
    assert_true(f"Browse All {mn} Kaiju" in mut_hub and f"{mm} Arenas" in mut_hub, "Delete-1 mutation failed in Hub")
    db_faq_m = re.search(r'<section id="faq"[^>]*>(.*?)</section>', mut_db, re.S)
    hub_faq_m = re.search(r'<section id="faq"[^>]*>(.*?)</section>', mut_hub, re.S)
    assert_true(db_faq_m and removed_titan["name"] not in db_faq_m.group(1), "Deleted titan remained in Roster FAQ")
    assert_true(hub_faq_m and removed_titan["name"] not in hub_faq_m.group(1), "Deleted titan remained in Hub FAQ")

    # Also test deleting U.S.S. Argo removes it from dynamic Hub & Roster FAQ lists AND cross-page roster card descriptions
    mut_argo = copy.deepcopy(roster_data)
    mut_argo["titans"] = [t for t in mut_argo["titans"] if t["id"] != "uss-argo"]
    db_no_argo = build_roster_page(pages_data, mut_argo, zero_fixture, act0, mut_u)
    hub_no_argo = build_hub_page(pages_data, zero_fixture, mut_argo, act0, t_base, mut_u)
    codes_no_argo = build_codes_page(pages_data, zero_fixture, mut_argo, act0, exp0, rev0, t_base, mut_u, len(mut_argo["titans"]), m_count)
    tier_no_argo = build_tier_list_page(pages_data, mut_argo, zero_fixture, act0, mut_u)
    rel_no_argo = build_release_data_page(pages_data, mut_argo, zero_fixture, act0, mut_u)
    ctrl_no_argo = build_controls_page(pages_data, mut_argo, zero_fixture, act0, mut_u)
    assert_true("U.S.S. Argo" not in re.search(r'<section id="faq"[^>]*>(.*?)</section>', db_no_argo, re.S).group(1), "Deleted Argo remained in Roster FAQ")
    assert_true("U.S.S. Argo" not in re.search(r'<section id="faq"[^>]*>(.*?)</section>', hub_no_argo, re.S).group(1), "Deleted Argo remained anywhere in Hub FAQ")
    hub_faq_ld = re.search(r'<script type="application/ld\+json">(\{"@context":"https://schema\.org","@type":"FAQPage".*?)</script>', hub_no_argo, re.S)
    assert_true(hub_faq_ld and "U.S.S. Argo" not in hub_faq_ld.group(1), "Deleted Argo remained in Hub FAQPage JSON-LD")
    assert_true(f"tracks {len(mut_argo['titans'])} verified playable entities (" in hub_no_argo, "Hub FAQ entity count did not update on Argo deletion")
    for pname, phtml in (("Hub", hub_no_argo), ("Codes", codes_no_argo), ("Tier", tier_no_argo), ("Release", rel_no_argo), ("Controls", ctrl_no_argo)):
        card_m = re.search(rf'All {len(mut_argo["titans"])} Verified Kaiju &amp; Skills.*?(?:</p>|</span>)', phtml, re.S)
        assert_true(card_m and "U.S.S. Argo" not in card_m.group(0) and "MUTOs" not in card_m.group(0), f"Stale entity leaked into {pname} roster card")

    # 7. Date decoupling check (codes_data.updated vs pages_data.updated)
    dec_p = dict(pages_data, updated="2027-02-18")
    dec_c = dict(zero_fixture, updated="2027-01-20")
    ctrl_dec = build_controls_page(dec_p, roster_data, dec_c, act0, upd0)
    assert_true("status date: 2027-01-20" in ctrl_dec and "status date: 2027-02-18" not in ctrl_dec, "Date decoupling failed")

    print(f"SELF_TEST: PASS (isolated 0-code fixture, live-code safe, cross-TZ UTC, overdue review_by, archived zero-leak, 5-page 3-state sync, delete-1 Original:{orig_n}->{m_orig} & Titan:{n}->{mn} & Argo FAQ sync & Map:{m_count}->{mm}, date decoupling)")


def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cleaned = "\n".join(line.rstrip(" \t") for line in text.replace("\r\n", "\n").split("\n"))
    if not cleaned.endswith("\n"):
        cleaned += "\n"
    path.write_bytes(cleaned.encode("utf-8"))


def write_preserving_eol(path: Path, text: str, orig_crlf: bool) -> None:
    norm = "\n".join(line.rstrip(" \t") for line in text.replace("\r\n", "\n").split("\n"))
    if not norm.endswith("\n"):
        norm += "\n"
    out = norm.replace("\n", "\r\n") if orig_crlf else norm
    path.write_bytes(out.encode("utf-8"))


def upsert_preserving_order(arr: list[str], prefix: str, new_items: list[str]) -> list[str]:
    first_idx = None
    kept = []
    for x in arr:
        if x.startswith(prefix):
            if first_idx is None:
                first_idx = len(kept)
        else:
            kept.append(x)
    if first_idx is None:
        return kept + new_items
    return kept[:first_idx] + new_items + kept[first_idx:]


def sync_media_manifest_used_on(outputs: dict[Path, str]) -> None:
    mpath = DATA_DIR / f"{SLUG}-media-manifest.json"
    if not mpath.is_file():
        return
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    url_by_path: dict[Path, str] = {}
    for out_path in outputs:
        rel = out_path.relative_to(ROOT).as_posix()
        url_by_path[out_path] = "/" + rel[: -len("index.html")] if rel.endswith("/index.html") else "/" + rel

    root_idx = ROOT / "index.html"
    root_html = root_idx.read_text(encoding="utf-8", errors="ignore") if root_idx.is_file() else ""

    for rec in manifest.get("files", []):
        web_f = rec.get("file", "")
        disk_f = ROOT / web_f.lstrip("/")
        if disk_f.is_file():
            raw = disk_f.read_bytes()
            rec["bytes"] = len(raw)
            rec["sha256"] = hashlib.sha256(raw).hexdigest()
            w, h = image_dims(web_f)
            rec["width"] = w
            rec["height"] = h
        used = []
        if web_f and web_f in root_html:
            used.append("/")
        for out_path, html_txt in outputs.items():
            if web_f and web_f in html_txt:
                used.append(url_by_path[out_path])
        rec["used_on"] = sorted(set(used), key=lambda u: (0 if u == "/" else 1, u))

    write_lf(mpath, json.dumps(manifest, ensure_ascii=False, indent=2))


def sync_shared_files(pages_data: dict, roster_data: dict) -> None:
    all_files = sorted(p["file"] for p in pages_data["pages"])
    content_files = sorted(p["file"] for p in pages_data["pages"] if not p.get("plain"))
    trust_files = sorted(p["file"] for p in pages_data["pages"] if p.get("plain"))
    n = len(roster_data["titans"])
    m_count = len(roster_data["maps"])
    prefix = f"{SLUG}/"

    # 1. config/integrations.json
    cfg_path = ROOT / "config" / "integrations.json"
    raw_cfg = cfg_path.read_bytes()
    cfg_crlf = b"\r\n" in raw_cfg
    cfg = json.loads(raw_cfg.decode("utf-8"))
    hub_js_src = asset_ver(f"/assets/{SLUG}/hub.js")

    found_js = False
    for entry in cfg.get("integrations", []):
        eid = entry.get("id")
        if eid == "mvkr-ga-inline":
            entry["include"] = upsert_preserving_order(entry.get("include", []), prefix, all_files)
        elif eid == "adsense-3":
            entry["include"] = upsert_preserving_order(entry.get("include", []), prefix, content_files)
            entry["exclude"] = upsert_preserving_order(entry.get("exclude", []), prefix, trust_files)
        elif eid == "kaiju-impact-hub-js":
            found_js = True
            entry["include"] = all_files
            entry["exclude"] = []
            entry["checks"] = [{
                "attrs": {"src": hub_js_src},
                "boolean_attrs": ["defer"],
                "count": 1,
                "location": "body",
                "tag": "script",
            }]
    if not found_js:
        cfg["integrations"].append({
            "id": "kaiju-impact-hub-js",
            "kind": "existing-ui",
            "enabled": True,
            "authorization": "2026-12-25 Kaiju Impact: Godzilla x Kong Titan Brawler GAME_HUB interactive roster filter, tier tabs, copy & mobile nav script.",
            "include": all_files,
            "exclude": [],
            "checks": [{
                "attrs": {"src": hub_js_src},
                "boolean_attrs": ["defer"],
                "count": 1,
                "location": "body",
                "tag": "script",
            }],
        })
    write_preserving_eol(cfg_path, json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", cfg_crlf)

    # 2. sitemap.xml
    sm_path = ROOT / "sitemap.xml"
    raw_sm = sm_path.read_bytes()
    sm_crlf = b"\r\n" in raw_sm
    sm_text = raw_sm.decode("utf-8").replace("\r\n", "\n")
    sm_text = re.sub(
        r"\n?[ \t]*<url>\s*<loc>https://monstersurvivors\.plus/kaiju-impact-godzilla-x-kong-titan-brawler/(?:[^<]*)</loc>.*?</url>",
        "",
        sm_text,
        flags=re.S,
    )
    ki_blocks = []
    for p in pages_data["pages"]:
        prio = "0.9" if p["slug"] == "" else ("0.4" if p.get("plain") else "0.8")
        freq = "monthly" if p.get("plain") else "weekly"
        ki_blocks.append(
            f"    <url>\n"
            f"        <loc>{SITE_ORIGIN}{p['url']}</loc>\n"
            f"        <lastmod>{p['updated']}</lastmod>\n"
            f"        <changefreq>{freq}</changefreq>\n"
            f"        <priority>{prio}</priority>\n"
            f"    </url>"
        )
    if "</urlset>" not in sm_text:
        raise RuntimeError("Missing </urlset> in sitemap.xml")
    sm_text = sm_text.replace("</urlset>", "\n".join(ki_blocks) + "\n</urlset>", 1)
    write_preserving_eol(sm_path, sm_text, sm_crlf)

    # 3. index.html (#more-games card)
    idx_path = ROOT / "index.html"
    raw_idx = idx_path.read_bytes()
    idx_crlf = b"\r\n" in raw_idx
    idx_text = raw_idx.decode("utf-8").replace("\r\n", "\n")
    idx_text = re.sub(
        r'\n?[ \t]*<a href="/kaiju-impact-godzilla-x-kong-titan-brawler/"[^>]*>.*?</a>',
        "",
        idx_text,
        flags=re.S,
    )
    ki_card = (
        f'                <a href="/{SLUG}/" class="panel guide-card p-5 flex items-start gap-4 no-underline text-inherit">\n'
        f'                    <img src="/assets/{SLUG}/promo/icon.webp" alt="Kaiju Impact: Godzilla x Kong Titan Brawler game hub" width="64" height="64" loading="lazy" class="w-16 h-16 rounded-xl object-cover shrink-0 border border-gray-700">\n'
        '                    <div>\n'
        '                        <h3 class="text-lg font-bold text-white mb-1">Kaiju Impact</h3>\n'
        f'                        <p class="text-sm text-gray-400">Unofficial fan guide for Kaiju Impact (Roblox Place 98078100735527): {n}-entity skill roster, U.S.S. Argo &amp; live codes, tier list, mid-January free launch, and {m_count} arena maps.</p>\n'
        '                    </div>\n'
        '                </a>'
    )
    anchor_pat = r'(<a href="/full-metal-kaiju-hunters/"[^>]*>.*?</a>)'
    idx_text, hits = re.subn(anchor_pat, r"\1\n" + ki_card, idx_text, count=1, flags=re.S)
    if hits != 1:
        raise RuntimeError("Could not locate /full-metal-kaiju-hunters/ card inside index.html #more-games")
    write_preserving_eol(idx_path, idx_text, idx_crlf)

    # 4. privacy-policy/index.html (#kaiju-impact-godzilla-x-kong-titan-brawler section)
    pp_path = ROOT / "privacy-policy" / "index.html"
    raw_pp = pp_path.read_bytes()
    pp_crlf = b"\r\n" in raw_pp
    pp_text = raw_pp.decode("utf-8").replace("\r\n", "\n")
    pp_text = re.sub(
        r'\n?[ \t]*<h3 id="kaiju-impact-godzilla-x-kong-titan-brawler"[^>]*>.*?</h3>\s*<p[^>]*>.*?</p>',
        "",
        pp_text,
        flags=re.S,
    )
    ki_pp = (
        f'\n                <h3 id="{SLUG}" class="text-xl font-bold mb-3 mt-6">3.9 Kaiju Impact: Godzilla x Kong Titan Brawler Hub</h3>\n'
        '                <p class="text-gray-300 leading-relaxed">\n'
        f'                    Pages inside our unofficial Kaiju Impact: Godzilla x Kong Titan Brawler guide hub (<code>/{SLUG}/</code>) follow this site-wide Privacy Policy, including Google Analytics, Google AdSense on content pages (excluded on hub About and Contact pages), and Cloudflare hosting analytics. External links to the official Roblox experience and Kaiju Impact Roblox group open on Roblox under its own privacy policy.\n'
        '                </p>'
    )
    fmkh_pp_pat = r'(<h3 id="full-metal-kaiju-hunters"[^>]*>.*?</h3>\s*<p[^>]*>.*?</p>)'
    pp_text, pp_hits = re.subn(fmkh_pp_pat, r"\1" + ki_pp, pp_text, count=1, flags=re.S)
    if pp_hits != 1:
        raise RuntimeError("Could not locate #full-metal-kaiju-hunters section in privacy-policy/index.html")
    write_preserving_eol(pp_path, pp_text, pp_crlf)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", default=None, help="ISO timestamp for code filtering")
    ap.add_argument("--as-of-updated", action="store_true", help="Anchor clock to data updated date (CI zero-drift)")
    ap.add_argument("--self-test", action="store_true", help="Run memory regression tests before writing")
    ap.add_argument("--self-test-only", action="store_true", help="Run memory regression tests and exit without writing files")
    ap.add_argument("--sync-shared", action="store_true", help="Sync integrations.json, sitemap.xml, index.html, privacy-policy")
    ap.add_argument("--sync-manifest", action="store_true", help="Calibrate used_on & hashes in media manifest")
    args = ap.parse_args()

    pages_data = load_json(f"{SLUG}-pages.json")
    codes_data = load_json(f"{SLUG}-codes.json")
    roster_data = load_json(f"{SLUG}-roster.json")

    if args.self_test or args.self_test_only:
        run_self_tests(pages_data, codes_data, roster_data)
        if args.self_test_only:
            return

    if args.as_of_updated:
        as_of = parse_utc(codes_data["updated"] + "T12:00:00Z")
    elif args.as_of:
        as_of = parse_utc(args.as_of)
    else:
        as_of = dt.datetime.now(dt.timezone.utc)

    n = len(roster_data["titans"])
    m_count = len(roster_data["maps"])
    orig_count = sum(1 for t in roster_data["titans"] if t["faction"] == "Original")
    active_codes, expired_codes, review_due = filter_active_codes(codes_data, as_of)
    updates = dynamic_updates(pages_data, codes_data, active_codes, n, m_count, orig_count)

    outputs = {
        HUB_DIR / "index.html": build_hub_page(pages_data, codes_data, roster_data, active_codes, as_of, updates),
        HUB_DIR / "codes" / "index.html": build_codes_page(pages_data, codes_data, roster_data, active_codes, expired_codes, review_due, as_of, updates, n, m_count),
        HUB_DIR / "titans-roster" / "index.html": build_roster_page(pages_data, roster_data, codes_data, active_codes, updates),
        HUB_DIR / "tier-list" / "index.html": build_tier_list_page(pages_data, roster_data, codes_data, active_codes, updates),
        HUB_DIR / "military-invasion-and-npcs" / "index.html": build_military_invasion_page(pages_data, roster_data, codes_data, active_codes, updates),
        HUB_DIR / "release-date-and-data-transfer" / "index.html": build_release_data_page(pages_data, roster_data, codes_data, active_codes, updates),
        HUB_DIR / "controls-and-beginner-guide" / "index.html": build_controls_page(pages_data, roster_data, codes_data, active_codes, updates),
        HUB_DIR / "about" / "index.html": build_about_page(pages_data, roster_data, updates),
        HUB_DIR / "contact" / "index.html": build_contact_page(pages_data, updates, n, m_count),
    }

    for out_path, content in outputs.items():
        write_lf(out_path, content)
        print(f"WROTE {out_path.relative_to(ROOT).as_posix()} ({len(content)} chars)")

    if args.sync_shared:
        sync_shared_files(pages_data, roster_data)
        print("SYNCED shared host files (integrations.json, sitemap.xml, index.html, privacy-policy/index.html)")

    if args.sync_manifest:
        sync_media_manifest_used_on(outputs)
        print(f"SYNCED media manifest used_on (data/{SLUG}-media-manifest.json)")


if __name__ == "__main__":
    main()
