#!/usr/bin/env python3
"""Static generator for the Full Metal Kaiju Hunters (FMKH 1, Place 4863916053) GAME_HUB.

Zero third-party dependencies (Python stdlib only).
Produces 8 HTML pages under full-metal-kaiju-hunters/:
  - /full-metal-kaiju-hunters/ (F9 hub)
  - /full-metal-kaiju-hunters/tier-list/ (F3 tier)
  - /full-metal-kaiju-hunters/jaegers/ (F4 database)
  - /full-metal-kaiju-hunters/materials-and-research-lab/ (F5 location)
  - /full-metal-kaiju-hunters/codes/ (F1 codes)
  - /full-metal-kaiju-hunters/controls-and-beginner-guide/ (F8 beginner)
  - /full-metal-kaiju-hunters/about/ (plain trust, 0 ads)
  - /full-metal-kaiju-hunters/contact/ (plain trust, 0 ads)
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import html
import json
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLUG = "full-metal-kaiju-hunters"
SITE_ORIGIN = "https://monstersurvivors.plus"
HUB_DIR = ROOT / SLUG
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets" / SLUG
GA_ID = "G-511JG9F2HD"
ADSENSE_CLIENT = "ca-pub-8830315294299920"

_IMAGE_DIM_CACHE: dict[str, tuple[int, int]] = {}
_ASSET_VER_CACHE: dict[str, str] = {}


def load_json(name: str) -> dict:
    p = DATA_DIR / name
    return json.loads(p.read_text(encoding="utf-8"))


def asset_ver(web_path: str) -> str:
    if web_path in _ASSET_VER_CACHE:
        return _ASSET_VER_CACHE[web_path]
    rel = web_path.lstrip("/")
    fpath = ROOT / rel
    if not fpath.is_file():
        raise FileNotFoundError(f"Missing static asset: {fpath}")
    raw = fpath.read_bytes()
    if fpath.suffix.lower() in {".css", ".js", ".json", ".svg", ".txt", ".xml"}:
        raw = raw.replace(b"\r\n", b"\n")
    digest = hashlib.sha256(raw).hexdigest()[:8]
    out = f"{web_path}?v={digest}"
    _ASSET_VER_CACHE[web_path] = out
    return out


def image_dims(web_path: str) -> tuple[int, int]:
    """Read real width/height from PNG or WebP binary headers using stdlib only."""
    if web_path in _IMAGE_DIM_CACHE:
        return _IMAGE_DIM_CACHE[web_path]
    fpath = ROOT / web_path.lstrip("/")
    if not fpath.is_file():
        raise FileNotFoundError(f"Missing image asset: {fpath}")
    data = fpath.read_bytes()
    w = h = 0
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        w, h = struct.unpack(">II", data[16:24])
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        chunk = data[12:16]
        if chunk == b"VP8X" and len(data) >= 30:
            w = 1 + int.from_bytes(data[24:27], "little")
            h = 1 + int.from_bytes(data[27:30], "little")
        elif chunk == b"VP8 " and len(data) >= 30:
            w, h = struct.unpack("<HH", data[26:30])
            w &= 0x3FFF
            h &= 0x3FFF
        elif chunk == b"VP8L" and len(data) >= 25:
            bits = struct.unpack("<I", data[21:25])[0]
            w = (bits & 0x3FFF) + 1
            h = ((bits >> 14) & 0x3FFF) + 1
    if w <= 0 or h <= 0:
        raise ValueError(f"Could not decode image dimensions for {fpath}")
    _IMAGE_DIM_CACHE[web_path] = (w, h)
    return w, h


def img_tag(web_path: str, alt: str, cls: str = "", eager: bool = False) -> str:
    w, h = image_dims(web_path)
    loading = "" if eager else ' loading="lazy"'
    cls_attr = f' class="{html.escape(cls)}"' if cls else ""
    return (
        f'<img src="{html.escape(web_path)}" alt="{html.escape(alt)}" '
        f'width="{w}" height="{h}"{loading}{cls_attr}>'
    )


def json_ld_script(obj: dict) -> str:
    body = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{body}</script>'


def parse_utc(raw: str) -> dt.datetime:
    s = raw.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return dt.datetime.fromisoformat(s + "T00:00:00+00:00")
    s_norm = re.sub(r"^(\d{4}-\d{2}-\d{2})[ tT]", r"\1T", s)
    if s_norm.endswith(("Z", "z")):
        s_norm = s_norm[:-1] + "+00:00"
    parsed = dt.datetime.fromisoformat(s_norm)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc)


def is_date_only(raw: str) -> bool:
    return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw.strip()))


def fmt_date_human(iso_date: str) -> str:
    d = dt.date.fromisoformat(iso_date[:10])
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def filter_active_codes(codes_data: dict, as_of: dt.datetime) -> tuple[list[dict], list[dict], list[str]]:
    """Dual-clock UTC filtering for BOTH active and archived expired_codes (zero future leakage)."""
    as_of_utc = as_of.astimezone(dt.timezone.utc)
    as_of_day = as_of_utc.date()
    review_due: list[str] = []

    top_rev = codes_data.get("review_by")
    if top_rev:
        rev_day = dt.date.fromisoformat(str(top_rev)[:10])
        if as_of_day > rev_day:
            review_due.append(str(top_rev)[:10])

    def _added_after_as_of(item: dict) -> bool:
        added_raw = str(item.get("added", "")).strip()
        if not added_raw:
            return False
        if is_date_only(added_raw):
            return dt.date.fromisoformat(added_raw) > as_of_day
        return parse_utc(added_raw) > as_of_utc

    def _filter_archived_expired(items: list[dict]) -> list[dict]:
        out: list[dict] = []
        for item in items:
            if _added_after_as_of(item):
                continue
            exp_raw = item.get("expires_at")
            if exp_raw and parse_utc(str(exp_raw)) > as_of_utc:
                continue
            out.append(item)
        return out

    archived_expired = _filter_archived_expired(list(codes_data.get("expired_codes", [])))
    if not codes_data.get("code_system_live", False):
        return [], archived_expired, review_due

    active: list[dict] = []
    expired: list[dict] = archived_expired

    for item in codes_data.get("active_codes", []):
        if _added_after_as_of(item):
            continue

        exp_raw = item.get("expires_at")
        if exp_raw:
            exp_dt = parse_utc(str(exp_raw))
            if exp_dt <= as_of_utc:
                expired.append(item)
                continue

        item_rev = item.get("review_by")
        if item_rev:
            item_rev_day = dt.date.fromisoformat(str(item_rev)[:10])
            if as_of_day > item_rev_day and str(item_rev)[:10] not in review_due:
                review_due.append(str(item_rev)[:10])

        active.append(item)

    return active, expired, review_due


def tier_class(tier: str) -> str:
    return {
        "S+": "fmkh-tier-sp",
        "S": "fmkh-tier-s",
        "A": "fmkh-tier-a",
        "B": "fmkh-tier-b",
        "C": "fmkh-tier-c",
        "D": "fmkh-tier-d",
    }.get(tier, "fmkh-tier-c")


def fmt_text(template: str, n: int, m: int = 0, codes_month: str = "") -> str:
    out = template.replace("{N}", str(n)).replace("{M}", str(m))
    if codes_month:
        out = out.replace("{CODES_MONTH}", codes_month)
    return out


def codes_month_label(codes_data: dict) -> str:
    d = dt.date.fromisoformat(str(codes_data["updated"])[:10])
    return d.strftime("%B %Y")


def dynamic_updates(pages_data: dict, active_codes: list[dict], jaeger_count: int, mat_count: int) -> list[dict]:
    u = pages_data["updated"]
    code_word = f"{len(active_codes)} active code(s)" if active_codes else "0 active codes confirmed"
    return [
        {
            "date": u,
            "title": f"All {jaeger_count} Jaegers Tier List & Roster",
            "url": f"/{SLUG}/jaegers/",
            "summary": f"Full filterable database covering all {jaeger_count} verified FMKH 1 Jaegers including Research Lab crafts (Misery Witch, Ragnarok, Aramaki).",
        },
        {
            "date": u,
            "title": f"{mat_count} Research Lab Materials & Ragnarok Recipe",
            "url": f"/{SLUG}/materials-and-research-lab/",
            "summary": "Fastest drop routes for Breach Shards, Fusion Cores, and Neural Relays plus why to skip Dig for Resources.",
        },
        {
            "date": u,
            "title": f"Live Codes Check ({code_word})",
            "url": f"/{SLUG}/codes/",
            "summary": "Verified Roblox Place 4863916053 status with cross-game fake code warnings and fastest Coin/DNA farming alternatives.",
        },
    ]


def breadcrumb_ld(pages_data: dict, page_title: str, page_url: str) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": pages_data["game"], "item": f"{SITE_ORIGIN}/{SLUG}/"},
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
    return f"""  <a class="fmkh-skip-link" href="#main-content">Skip to main content</a>
  <header class="fmkh-header">
    <div class="fmkh-wrap fmkh-header-inner">
      <a class="fmkh-brand" href="/{SLUG}/">
        {img_tag(f"/assets/{SLUG}/promo/icon.webp", "", eager=True)}
        <span class="fmkh-brand-text">
          <span class="fmkh-brand-name">{html.escape(pages_data['game'])}</span>
          <span class="fmkh-brand-sub">{html.escape(pages_data['brand_subtitle'])}</span>
        </span>
      </a>
      <button type="button" class="fmkh-menu-btn" data-fmkh-menu-btn aria-expanded="false" aria-controls="fmkh-primary-nav">Menu</button>
      <nav id="fmkh-primary-nav" class="fmkh-nav" aria-label="{html.escape(pages_data['game'])} navigation">
        {nav_html}
      </nav>
    </div>
  </header>"""


def render_breadcrumb(pages_data: dict, current_label: str) -> str:
    return (
        f'<nav aria-label="Breadcrumb"><ol class="fmkh-breadcrumb">'
        f'<li><a href="/{SLUG}/">{html.escape(pages_data["game"])}</a></li>'
        f'<li aria-hidden="true">/</li>'
        f'<li aria-current="page">{html.escape(current_label)}</li>'
        f'</ol></nav>'
    )


def render_related(pages_data: dict, page_obj: dict, jaeger_count: int, mat_count: int, codes_month: str = "") -> str:
    by_url = {p["url"]: p for p in pages_data["pages"]}
    eff_month = codes_month or dt.date.fromisoformat(str(pages_data["updated"])[:10]).strftime("%B %Y")
    cards = []
    for rel_url in page_obj.get("related", []):
        target = by_url.get(rel_url)
        if not target:
            continue
        label = fmt_text(target.get("card_title") or target["short_title"], jaeger_count, mat_count, eff_month)
        desc = fmt_text(target.get("card_desc") or f"Return to the {pages_data['game']} Hub.", jaeger_count, mat_count, eff_month)
        cards.append(
            f'<a class="fmkh-related-card" href="{target["url"]}">'
            f'{img_tag(target["thumb"], "")}'
            f'<div><span>{html.escape(label)}</span><small>{html.escape(desc)}</small></div></a>'
        )
    return (
        '<section class="fmkh-related" aria-labelledby="related-heading">'
        '<h2 id="related-heading">Related FMKH Guides</h2>'
        f'<div class="fmkh-related-grid">{"".join(cards)}</div>'
        '</section>'
    )


def render_faq_section(faqs: list[dict], heading: str = "Frequently Asked Questions") -> str:
    items = []
    for item in faqs:
        extra = ""
        if item.get("link_href") and item.get("link_label"):
            extra = f'<div class="fmkh-faq-link"><a href="{item["link_href"]}">{html.escape(item["link_label"])}</a></div>'
        items.append(
            f'<div class="fmkh-faq-item">'
            f'<h3>{html.escape(item["q"])}</h3>'
            f'<p>{html.escape(item["a"])}</p>'
            f'{extra}'
            f'</div>'
        )
    return (
        f'<section id="faq" aria-labelledby="faq-heading">'
        f'<h2 id="faq-heading">{html.escape(heading)}</h2>'
        f'<div class="fmkh-faq-list">{"".join(items)}</div>'
        f'</section>'
    )


def render_footer(pages_data: dict, updates: list[dict], jaeger_count: int, mat_count: int) -> str:
    guide_links = [
        f'<a href="{p["url"]}">{html.escape(fmt_text(p.get("card_title") or p["short_title"], jaeger_count, mat_count))}</a>'
        for p in pages_data["pages"]
        if p.get("footer")
    ]
    update_links = [
        f'<a href="{u["url"]}">{html.escape(u["title"])}</a>'
        for u in updates[:3]
    ]
    tagline = fmt_text(pages_data["footer"]["tagline"], jaeger_count, mat_count)
    hub_js = asset_ver(f"/assets/{SLUG}/hub.js")
    return f"""  <footer class="site-footer" data-reg="fmkh1">
    <div class="fmkh-wrap">
      <div class="footer-grid">
        <div class="footer-brand">
          <div class="footer-brand-title">{html.escape(pages_data['game'])} Hub</div>
          <p>{html.escape(tagline)}</p>
          <p>{html.escape(pages_data['footer']['disclaimer'])}</p>
        </div>
        <div class="footer-col">
          <h2>Core Guides</h2>
          {"".join(guide_links)}
        </div>
        <div class="footer-col">
          <h2>Latest Updates</h2>
          {"".join(update_links)}
          <p class="footer-version">{html.escape(pages_data['version_label'])}</p>
        </div>
        <div class="footer-col">
          <h2>Official Links</h2>
          <a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Play FMKH on Roblox</a>
          <a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">Tragic Works Group</a>
          <a href="{pages_data['official_discord_url']}" target="_blank" rel="noopener noreferrer">Official Discord</a>
        </div>
      </div>
      <div class="footer-info">
        <div class="footer-info-links">
          <a href="/{SLUG}/about/">About</a>
          <a href="/{SLUG}/contact/">Contact</a>
          <a href="/privacy-policy/#{SLUG}">Privacy</a>
          <a href="/#more-games">More games</a>
        </div>
        <span>Hosted on {html.escape(pages_data['site_name'])}</span>
      </div>
    </div>
  </footer>
  <script src="{hub_js}" defer></script>
</body>
</html>"""


def build_hub_page(
    pages_data: dict,
    codes_data: dict,
    jaegers_data: dict,
    active_codes: list[dict],
    as_of: dt.datetime,
    updates: list[dict],
) -> str:
    jaegers = jaegers_data["jaegers"]
    n = len(jaegers)
    materials = jaegers_data["materials"]
    m_count = len(materials)
    badges = jaegers_data["badges"]
    boss_badge_count = sum(1 for b in badges if b.get("kind") == "boss")
    lab_count = sum(1 for j in jaegers if j["source"] == "Research Lab")
    nuc_count = sum(1 for j in jaegers if "Nuclear" in j["power"])
    snap = pages_data["platform_snapshot"]
    as_of_date = as_of.astimezone(dt.timezone.utc).date().isoformat()
    codes_month = codes_month_label(codes_data)
    code_status_short = (
        f"{len(active_codes)} active code(s) ({codes_data['updated']})"
        if active_codes
        else f"0 active codes ({codes_data['updated']})"
    )

    title = f"Full Metal Kaiju Hunters Guide & Wiki — {n} Jaegers & Lab"
    desc = (
        f"Full Metal Kaiju Hunters (Roblox v1.2b) guide: {n}-Jaeger tier list & database, "
        f"{m_count} Research Lab materials, Ragnarok recipe, Prestige guide & live codes."
    )

    is_live = bool(codes_data.get("code_system_live", False))
    hub_codes_faq_answer = (
        f"There are currently {len(active_codes)} active promo code(s) listed for Full Metal Kaiju Hunters."
        if is_live and active_codes
        else (
            "The promo code system is enabled in Full Metal Kaiju Hunters (Place 4863916053), though 0 active promo codes are currently running. Use party hunts, Escort missions, Endless Drones, and Black Market DNA Synthesis to farm Coins and DNA."
            if is_live
            else "Full Metal Kaiju Hunters (Place 4863916053, v1.2b) currently has 0 active promo codes and no in-game code redemption box. Progression relies on party hunts, Escort missions, Endless Drones, and Black Market DNA Synthesis."
        )
    )
    faqs = [
        {
            "q": "Are there any working codes in Full Metal Kaiju Hunters right now?",
            "a": hub_codes_faq_answer,
            "link_href": f"/{SLUG}/codes/",
            "link_label": "Check live FMKH Codes status and fastest free Coin/DNA routes",
        },
        {
            "q": "What is the best Jaeger in Full Metal Kaiju Hunters?",
            "a": f"The best Jaeger depends on your Prestige stage: start with Romeo Blue (Lv 6) into Cherno Alpha and Striker Eureka, carry Prestige 10 to 100+ with Atlas Destroyer or Obsidian Fury, and target Misery Witch, Ragnarok (1,400 HP Nuclear tank), or Aramaki from the Research Lab for high Prestige.",
            "link_href": f"/{SLUG}/tier-list/",
            "link_label": f"See the full {n}-Jaeger Tier List",
        },
        {
            "q": "How is Full Metal Kaiju Hunters different from Full Metal Kaiju Hunters 2?",
            "a": f"Full Metal Kaiju Hunters (Place 4863916053, v1.2b) is the original 8-player Roblox release featuring DNA upgrades (100 DNA max), Prestige damage multipliers, Black Market Research Lab crafting, and {len(badges)} official Roblox badges (including {boss_badge_count} Boss badges). Full Metal Kaiju Hunters 2 (Place 822864576) is the newer 12-player Alpha sequel with Garrison Mythic co-pilots, Contracts, and 48-point Mastery.",
            "link_href": pages_data["sequel_hub_url"],
            "link_label": "Open our separate Full Metal Kaiju Hunters 2 Alpha Hub",
        },
        {
            "q": "How do you get Breach Shards, Fusion Cores, and Neural Relays fast?",
            "a": "Run Escort Striker Eureka to the Breach for Breach Shards (plus ~48 DNA and Alpha Kaiju DNA), farm Endless Drones or fast Mega Kaiju clears for Fusion Cores, and defeat Obsidian Fury in Siberia for guaranteed Neural Relays (+12 DNA). Avoid Dig for Resources since a Breach Shard roll is only 1%.",
            "link_href": f"/{SLUG}/materials-and-research-lab/",
            "link_label": f"View all {m_count} Research Lab material routes",
        },
        {
            "q": "Should new players keep using Brawler Yukon?",
            "a": "No. Even though Brawler Yukon starts equipped with 550 base HP, it only has melee fists. Swap immediately to Romeo Blue, invest 34 DNA to reach Level 6 for Chest Miniguns or HCR1, and join party invites until you can buy Cherno Alpha.",
            "link_href": f"/{SLUG}/controls-and-beginner-guide/",
            "link_label": "Follow the step-by-step Beginner & DNA Progression Guide",
        },
        {
            "q": "Is Dig for Resources in the Black Market worth 50,000 Coins?",
            "a": "No. Digging costs 5,000 Coins per roll up to 10 times per day (50,000 Coins daily) with only a 1% chance at a Breach Shard and 5% at a Neural Relay. Direct mission and boss clears yield far more materials without draining your upgrade Coins.",
            "link_href": f"/{SLUG}/materials-and-research-lab/#black-market",
            "link_label": "Compare Black Market Synthesis vs Dig for Resources",
        },
    ]

    ld_blocks = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": f"{pages_data['game']} Guide & Wiki",
            "url": f"{SITE_ORIGIN}/{SLUG}/",
        },
        faq_ld(faqs),
    ]
    head = render_head(pages_data, title, desc, f"/{SLUG}/", f"/assets/{SLUG}/promo/hero.webp", True, True, ld_blocks)

    # Task cards (6 cards from pages + extra_hub_cards)
    card_pages = sorted([p for p in pages_data["pages"] if p.get("card")], key=lambda x: x.get("card_order", 99))
    card_items = []
    for p in card_pages:
        cls = "fmkh-task-card is-featured" if p.get("card_featured") else "fmkh-task-card"
        ctitle = fmt_text(p["card_title"], n, m_count, codes_month)
        cdesc = fmt_text(p["card_desc"], n, m_count, codes_month)
        card_items.append(
            f'<a class="{cls}" href="{p["url"]}">'
            f'<div class="fmkh-task-card-head">{img_tag(p["thumb"], "")}<div><h3>{html.escape(ctitle)}</h3></div></div>'
            f'<p>{html.escape(cdesc)}</p></a>'
        )
    for ex in pages_data.get("extra_hub_cards", []):
        card_items.append(
            f'<a class="fmkh-task-card" href="{ex["url"]}">'
            f'<div class="fmkh-task-card-head">{img_tag(ex["thumb"], "")}<div><h3>{html.escape(fmt_text(ex["title"], n, m_count, codes_month))}</h3></div></div>'
            f'<p>{html.escape(fmt_text(ex["desc"], n, m_count, codes_month))}</p></a>'
        )

    stage_rail = [
        ("Stage 1 · Lv 1–6", "Romeo Blue", "34 DNA -> Miniguns", f"/{SLUG}/jaegers/?jaeger=romeo-blue#profile-romeo-blue", f"/assets/{SLUG}/icons/romeo-blue.webp"),
        ("Stage 2 · Early Tank", "Cherno Alpha", "1,000 Block · Nuclear", f"/{SLUG}/jaegers/?jaeger=cherno-alpha#profile-cherno-alpha", f"/assets/{SLUG}/icons/cherno-alpha.webp"),
        ("Stage 3 · Endless Carry", "Atlas Destroyer", "Meta P10–P100+", f"/{SLUG}/jaegers/?jaeger=atlas-destroyer#profile-atlas-destroyer", f"/assets/{SLUG}/icons/atlas-destroyer.webp"),
        ("Stage 4 · Research Lab", "Misery Witch & Ragnarok", "Endgame Boss Clears", f"/{SLUG}/jaegers/?source=Research+Lab#jaeger-table", f"/assets/{SLUG}/icons/ragnarok.webp"),
    ]
    stage_html = "".join(
        f'<a class="fmkh-stage-step" href="{u}">{img_tag(ic, "", eager=True)}'
        f'<div class="fmkh-stage-meta"><span class="fmkh-stage-tag">{html.escape(tag)}</span>'
        f'<strong>{html.escape(name)}</strong><small>{html.escape(sub)}</small></div></a>'
        for tag, name, sub, u, ic in stage_rail
    )

    updates_html = "".join(
        f'<article class="fmkh-update-item"><span class="fmkh-update-date">Latest</span>'
        f'<h3><a href="{u["url"]}">{html.escape(u["title"])}</a></h3>'
        f'<p>{html.escape(u["summary"])}</p></article>'
        for u in updates
    )

    return f"""{head}
<body class="fmkh1-theme fmkh1-hub" data-format="hub">
{render_header(pages_data, f"/{SLUG}/")}
  <main id="main-content" class="fmkh-hub-main">
    <section class="fmkh-hero">
      <div class="fmkh-wrap fmkh-hero-grid">
        <div>
          <span class="fmkh-hero-eyebrow">Unofficial Archive · Place 4863916053</span>
          <h1>Full Metal Kaiju Hunters Guide &amp; Wiki</h1>
          <p class="fmkh-hero-status">
            <span>Roblox Free-to-Play</span>
            <span>Version 1.2b</span>
            <span>{n} Verified Jaegers</span>
            <span>Updated {html.escape(pages_data['updated'])}</span>
          </p>
          <p class="fmkh-hero-lead">Complete tactical hub for the original Full Metal Kaiju Hunters on Roblox: community-reported Jaeger tier rankings, filterable {n}-mech roster, {m_count} Black Market Research Lab drop routes, DNA/Prestige progression, and live code verification.</p>
          <div class="fmkh-hero-actions">
            <a class="fmkh-btn" href="/{SLUG}/tier-list/">Jaeger Tier List</a>
            <a class="fmkh-btn-ghost" href="/{SLUG}/materials-and-research-lab/">Research Lab &amp; Drops</a>
            <a class="fmkh-btn-ghost" href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Play on Roblox</a>
          </div>
        </div>
        <div class="fmkh-hero-visual">
          <div class="fmkh-hero-frame">
            {img_tag(f"/assets/{SLUG}/promo/hero.webp", "Gipsy Danger standing in storm waters in Full Metal Kaiju Hunters on Roblox", eager=True)}
          </div>
          <div class="fmkh-hero-mini-strip">
            {img_tag(f"/assets/{SLUG}/promo/hero-squad.webp", "Cherno Alpha, Gipsy Danger, and Striker Eureka deployed at sea in Full Metal Kaiju Hunters")}
            {img_tag(f"/assets/{SLUG}/promo/hero-knifehead.webp", "Gipsy Danger blocking Knifehead in Full Metal Kaiju Hunters")}
          </div>
        </div>
      </div>
    </section>

    <div class="fmkh-wrap fmkh-stage-rail-wrap">
      <div class="fmkh-stage-rail fmkh-stage-preview" aria-label="Recommended progression path">
        {stage_html}
      </div>
    </div>

    <div class="fmkh-wrap">
      <nav class="fmkh-quick-jump" aria-label="Quick section jump">
        <a href="/{SLUG}/tier-list/">Tier List</a>
        <a href="/{SLUG}/jaegers/">All {n} Jaegers</a>
        <a href="/{SLUG}/materials-and-research-lab/">Materials &amp; Lab</a>
        <a href="/{SLUG}/codes/">Codes Status</a>
        <a href="/{SLUG}/controls-and-beginner-guide/">Controls &amp; DNA</a>
        <a href="#fmkh1-vs-fmkh2">FMKH 1 vs 2</a>
      </nav>

      <div class="fmkh-deck-layout">
        <section aria-labelledby="hub-entries-heading">
          <h2 id="hub-entries-heading" class="fmkh-section-heading">Core Guides &amp; Databases</h2>
          <div class="fmkh-task-matrix" data-hub-entries>
            {"".join(card_items)}
          </div>
        </section>

        <aside class="fmkh-telemetry-rail" aria-label="Live data preview">
          <div class="fmkh-data-panel">
            <h3>Hangar Telemetry Snapshot</h3>
            <ul class="fmkh-stat-list">
              <li><span>Promo Codes</span><strong>{html.escape(code_status_short)}</strong></li>
              <li><span>Verified Roster</span><strong>{n} Jaegers ({lab_count} Research Lab)</strong></li>
              <li><span>Nuclear EMP-Immune</span><strong>{nuc_count} Jaegers</strong></li>
              <li><span>Crafting Materials</span><strong>{m_count} tracked resources</strong></li>
              <li><span>Official Badges</span><strong>{len(badges)} Roblox badges ({boss_badge_count} Boss)</strong></li>
              <li><span>Total Roblox Visits</span><strong>{snap['visits']:,} ({snap['approval_pct']}% rating)</strong></li>
            </ul>
            <div class="fmkh-panel-links">
              <a class="fmkh-btn" href="/{SLUG}/jaegers/?power=Nuclear#jaeger-table">Filter {nuc_count} Nuclear Mechs</a>
              <a class="fmkh-btn fmkh-btn-secondary" href="/{SLUG}/jaegers/?source=Research+Lab#jaeger-table">Filter {lab_count} Lab Mechs</a>
            </div>
          </div>

          <div class="fmkh-data-panel">
            <h3>Current Top Meta Picks</h3>
            <ul class="fmkh-stat-list">
              <li><span>Endgame DPS</span><strong>Misery Witch (Rockets + Burn)</strong></li>
              <li><span>Prestige 10–100+</span><strong>Atlas Destroyer</strong></li>
              <li><span>Prestige 350+</span><strong>Aramaki (20-Hit Fire M1)</strong></li>
              <li><span>Anti-EMP Tank</span><strong>Ragnarok (1,400 Base HP)</strong></li>
            </ul>
            <div class="fmkh-panel-links">
              <a class="fmkh-btn fmkh-btn-secondary" href="/{SLUG}/tier-list/">Compare All {n} Tiers</a>
            </div>
          </div>
        </aside>
      </div>

      <section id="fmkh1-vs-fmkh2" class="fmkh-compare-box" aria-labelledby="compare-heading">
        <h2 id="compare-heading" class="fmkh-section-heading">Original FMKH (v1.2b) vs Full Metal Kaiju Hunters 2 (Alpha)</h2>
        <p>Both games are built by solo developer <strong>Jordans_Tragedy</strong>, but their progression systems do not overlap. Confirm which Place ID you are playing before grinding:</p>
        <div class="fmkh-table-wrap">
          <table class="fmkh-table">
            <thead>
              <tr>
                <th>Feature</th>
                <th>Full Metal Kaiju Hunters (This Hub)</th>
                <th>Full Metal Kaiju Hunters 2 (Sequel)</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Roblox Place ID</strong></td>
                <td><code>4863916053</code> (v1.2b · 8-player servers)</td>
                <td><code>822864576</code> (Alpha · 12-player servers)</td>
              </tr>
              <tr>
                <td><strong>Upgrade Loop</strong></td>
                <td>100 DNA per Jaeger (Lv 1–10) + Prestige Damage Boost</td>
                <td>48-point Mastery sliders + Garrison Mythic Co-Pilots</td>
              </tr>
              <tr>
                <td><strong>Endgame Unlocks</strong></td>
                <td>Black Market Research Lab ({lab_count} craftable mechs, {m_count} materials)</td>
                <td>Contracts, Supply shop Credits &amp; Recruitment Tickets</td>
              </tr>
              <tr>
                <td><strong>Guide Hub</strong></td>
                <td>You are on <strong>/full-metal-kaiju-hunters/</strong></td>
                <td><a href="{pages_data['sequel_hub_url']}">Go to FMKH 2 Alpha Guide Hub</a></td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section aria-labelledby="updates-heading">
        <h2 id="updates-heading" class="fmkh-section-heading">Latest Verified Updates</h2>
        <div class="fmkh-updates-list">
          {updates_html}
        </div>
      </section>

      <section aria-labelledby="groups-heading">
        <h2 id="groups-heading" class="fmkh-section-heading">Browse by Task</h2>
        <div class="fmkh-groups-grid">
          <div class="fmkh-group-card">
            <h3>Jaegers &amp; Rankings</h3>
            <p>Pick the right mech for starter lobbies, Solo Endless, and Prestige 100+.</p>
            <ul>
              <li><a href="/{SLUG}/tier-list/">Full {n}-Jaeger Tier List</a></li>
              <li><a href="/{SLUG}/jaegers/">Filterable {n}-Jaeger Database</a></li>
              <li><a href="/{SLUG}/jaegers/?power=Nuclear#jaeger-table">EMP-Immune Nuclear Jaegers</a></li>
            </ul>
          </div>
          <div class="fmkh-group-card">
            <h3>Black Market &amp; Farming</h3>
            <p>Drop tables for every Research Lab material, Ragnarok costs, and equipment switches.</p>
            <ul>
              <li><a href="/{SLUG}/materials-and-research-lab/">All {m_count} Material Drop Routes</a></li>
              <li><a href="/{SLUG}/materials-and-research-lab/#ragnarok-recipe">Ragnarok Exact Crafting Cost</a></li>
              <li><a href="/{SLUG}/codes/">Live Code Status &amp; Coin/DNA Routes</a></li>
            </ul>
          </div>
          <div class="fmkh-group-card">
            <h3>Getting Started &amp; Bosses</h3>
            <p>First-hour swap order, blocking controls, Prestige timing, and all {len(badges)} official badges ({boss_badge_count} Boss).</p>
            <ul>
              <li><a href="/{SLUG}/controls-and-beginner-guide/">Controls, DNA &amp; Beginner Route</a></li>
              <li><a href="/{SLUG}/controls-and-beginner-guide/#boss-badges">All {len(badges)} Official Badges ({boss_badge_count} Boss)</a></li>
              <li><a href="{pages_data['sequel_hub_url']}">Looking for FMKH 2 Alpha?</a></li>
            </ul>
          </div>
        </div>
      </section>

      <section aria-labelledby="overview-heading">
        <h2 id="overview-heading" class="fmkh-section-heading">About Full Metal Kaiju Hunters</h2>
        <div class="fmkh-compare-box">
          <figure class="fmkh-figure">
            {img_tag(f"/assets/{SLUG}/promo/hero-kaiju.webp", "Category 5 Kaiju Slattern towering in storm rain in Full Metal Kaiju Hunters")}
            <figcaption>Category 5 Kaiju Slattern (base HP buffed to 8,000) in Full Metal Kaiju Hunters on Roblox.</figcaption>
          </figure>
          <p>Full Metal Kaiju Hunters launched on Roblox on April 5, 2020 and has crossed <strong>{snap['visits']:,} visits</strong> with an {snap['approval_pct']}% player approval rating. Instead of playing as monsters, squads of up to 8 players pilot massive Jaegers against Kaiju bosses like Otachi, Leatherback, Raiju, Scunner, Slattern, Mega Kaiju, and Obsidian Fury across modes including Story Missions, Escort, and Endless Drones.</p>
        </div>
      </section>

      {render_faq_section(faqs, "Full Metal Kaiju Hunters FAQ")}
    </div>
  </main>
{render_footer(pages_data, updates, n, m_count)}"""


def build_tier_list_page(pages_data: dict, jaegers_data: dict, updates: list[dict], codes_month: str = "") -> str:
    page_obj = next(p for p in pages_data["pages"] if p["slug"] == "tier-list")
    jaegers = sorted(jaegers_data["jaegers"], key=lambda j: j["tier_rank"])
    n = len(jaegers)
    m_count = len(jaegers_data["materials"])
    title = f"Full Metal Kaiju Hunters Tier List — All {n} Jaegers"
    desc = f"Community-reported FMKH tier list ranking all {n} Jaegers (Misery Witch, Atlas Destroyer, Aramaki, Ragnarok, Obsidian Fury) by Prestige stage."

    tiers_order = [
        ("S+", "Meta"),
        ("S", "Top"),
        ("A", "Strong"),
        ("B", "Solid"),
        ("C", "Niche"),
        ("D", "Early"),
    ]
    tier_rows = []
    tier_sections = []
    for t_code, t_sub in tiers_order:
        group = [j for j in jaegers if j["tier"] == t_code]
        if not group:
            continue
        chips = "".join(
            f'<a class="fmkh-tier-chip" href="/{SLUG}/jaegers/?jaeger={j["slug"]}#profile-{j["slug"]}">'
            f'{img_tag(j["icon"], "")}<span>{html.escape(j["name"])}</span></a>'
            for j in group
        )
        tier_rows.append(
            f'<div class="fmkh-tier-row">'
            f'<div class="fmkh-tier-label {tier_class(t_code)}"><span>{html.escape(t_code)}</span><small>{html.escape(t_sub)}</small></div>'
            f'<div class="fmkh-tier-items">{chips}</div>'
            f'</div>'
        )
        bullets = "".join(
            f'<li><strong><a href="/{SLUG}/jaegers/?jaeger={j["slug"]}#profile-{j["slug"]}">{html.escape(j["name"])}</a></strong> ({html.escape(j["mark"])} · {html.escape(j["source"])}): {html.escape(j["summary"])}</li>'
            for j in group
        )
        tier_sections.append(f'<h3 id="tier-{t_code.lower().replace("+", "plus")}">{html.escape(t_code)} Tier ({len(group)} Jaegers)</h3><ul>{bullets}</ul>')

    faqs = [
        {
            "q": "Why is Romeo Blue in D Tier if beginners are told to use it?",
            "a": "Overall rankings weight midgame, Endless, and high-Prestige boss damage. Romeo Blue sits in D Tier at endgame, yet it is the essential Level 1 swap over Brawler Yukon—investing 34 DNA to reach Level 6 unlocks Chest Miniguns and HCR1 (buffed from 8 to 12 damage) so new accounts can safely earn Coins for Cherno Alpha.",
        },
        {
            "q": "Should I craft Aramaki, Ragnarok, or Misery Witch first in the Research Lab?",
            "a": "Aramaki is the easiest Research Lab Jaeger to craft first, Ragnarok is the safest nuclear anti-EMP tank for Solo Endless (1,400 base HP), and Misery Witch is the hardest craft with the strongest late-Prestige rocket and burn output. Skip Midnight Winter and Titan Redeemer until those three are done.",
        },
        {
            "q": "Why does Atlas Destroyer beat Aramaki between Prestige 10 and Prestige 100?",
            "a": "Atlas Destroyer has safer ranged pressure and handles Leatherback EMP waves more reliably in Solo Endless. Aramaki has low base HP and gets shut down by EMP, so it pulls ahead primarily at ultra-high Prestige (P350+) where bosses melt before rebooting matters.",
        },
    ]

    ld_blocks = [breadcrumb_ld(pages_data, "Tier List", page_obj["url"]), faq_ld(faqs)]
    head = render_head(pages_data, title, desc, page_obj["url"], f"/assets/{SLUG}/frames/endless-triple-boss-hud.webp", False, True, ld_blocks)

    return f"""{head}
<body class="fmkh1-theme fmkh1-guide" data-format="tier">
{render_header(pages_data, page_obj["url"])}
  <main id="main-content" class="fmkh-guide-main">
    <div class="fmkh-wrap fmkh-article">
      {render_breadcrumb(pages_data, "Jaeger Tier List")}
      <div class="fmkh-page-head">
        <h1>Full Metal Kaiju Hunters Jaeger Tier List</h1>
        <p class="fmkh-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(pages_data['updated'])} · Patch v1.2b · Community-Reported Rankings for Overall, Solo Endless &amp; Prestige</p>
      </div>

      <div class="fmkh-answer">
        <p><strong>Quick Meta Verdict:</strong> Rankings combine late-2026 community tier lists and endgame gameplay clears across all <strong>{n} verified Jaegers</strong>. For most progression (Prestige 10–100+), <strong>Atlas Destroyer</strong> and <strong>Obsidian Fury</strong> dominate; in the Research Lab endgame, target <strong>Misery Witch</strong> (top burst DPS), <strong>Ragnarok</strong> (1,400 HP Nuclear anti-EMP tank), or <strong>Aramaki</strong> (Prestige 350+ boss shredder).</p>
      </div>

      <div class="fmkh-table-wrap">
        <table class="fmkh-table">
          <thead>
            <tr>
              <th>Priority</th>
              <th>Top Meta Jaeger</th>
              <th>Core Advantage</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>#1 Endgame DPS</strong></td><td>Misery Witch</td><td>200-dmg rocket barrages + Plasma burn (Research Lab)</td></tr>
            <tr><td><strong>#1 Prestige 10–100+</strong></td><td>Atlas Destroyer</td><td>Safest ranged Solo Endless carry (Store)</td></tr>
            <tr><td><strong>#1 Anti-EMP Tank</strong></td><td>Ragnarok</td><td>1,400 base HP, stagger-immune, Nuclear EMP immune</td></tr>
          </tbody>
        </table>
      </div>

      <div class="tier-grid" aria-label="Full Metal Kaiju Hunters S-plus to D Jaeger Tier Grid">
        {"".join(tier_rows)}
      </div>

      <nav class="fmkh-toc" aria-label="Page sections">
        <a href="#best-by-stage">Best by Stage</a>
        <a href="#tier-breakdown">All {n} Tier Notes</a>
        <a href="#balance-changes">Recent Patch Buffs</a>
        <a href="#faq">FAQ</a>
      </nav>

      <h2 id="best-by-stage">Best Jaeger Picks by Progression Stage</h2>
      <div class="fmkh-table-wrap">
        <table class="fmkh-table">
          <thead>
            <tr>
              <th>Goal / Stage</th>
              <th>Best Picks</th>
              <th>Why They Win</th>
              <th>Main Trade-Off</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Day-1 Starter (Lv 1–6)</strong></td>
              <td>Romeo Blue -> Cherno Alpha</td>
              <td>Romeo Blue unlocks Chest Miniguns / HCR1 at 34 DNA; Cherno Alpha blocks up to 1,000 damage with Nuclear EMP immunity.</td>
              <td>Cherno Alpha has the slowest walk speed in the roster.</td>
            </tr>
            <tr>
              <td><strong>Midgame Bridge</strong></td>
              <td>Aftermath Elite or Tomahawk Blaze -> Striker Eureka</td>
              <td>Aftermath Elite only needs Autocannons; Striker Eureka's 200-damage chest missiles keep you safe at range.</td>
              <td>Tomahawk Blaze requires ~10,000+ Coins across three missile weapon unlocks.</td>
            </tr>
            <tr>
              <td><strong>Solo Endless (P10–P100+)</strong></td>
              <td>Atlas Destroyer / Ragnarok</td>
              <td>Atlas Destroyer kits safely from range; Ragnarok ignores Leatherback EMP and stagger with 1,400 base HP.</td>
              <td>Atlas stamina feels tight below P10; Ragnarok is slow against far drone spawns.</td>
            </tr>
            <tr>
              <td><strong>Mega Kaiju &amp; Boss Co-op</strong></td>
              <td>November Ajax / Valor Omega</td>
              <td>November Ajax helps lock down Mega Kaiju &amp; Obsidian Fury in squads; Valor Omega brings heavy ranged knockback.</td>
              <td>Lower solo carry DPS compared to S+ units.</td>
            </tr>
            <tr>
              <td><strong>High Prestige Endgame</strong></td>
              <td>Misery Witch / Aramaki (P350+)</td>
              <td>Misery Witch stacks 200-damage rocket salvos + Plasma burn; Aramaki's 20-hit fire M1 deletes bosses at extreme Prestige.</td>
              <td>High Black Market material grind; Aramaki is fragile vs EMP.</td>
            </tr>
          </tbody>
        </table>
      </div>

      <figure class="fmkh-figure">
        {img_tag(f"/assets/{SLUG}/frames/endless-triple-boss-hud.webp", "Atlas Destroyer fighting Leatherback, Otachi, and Slattern simultaneously during Solo Endless in Full Metal Kaiju Hunters")}
        <figcaption>Solo Endless boss waves stack Leatherback EMP, airborne Otachi, and Slattern—favoring range (Atlas Destroyer) or Nuclear EMP immunity (Ragnarok).</figcaption>
      </figure>

      <h2 id="tier-breakdown">Tier Breakdown for All {n} Jaegers</h2>
      {"".join(tier_sections)}

      <figure class="fmkh-figure">
        {img_tag(f"/assets/{SLUG}/frames/ragnarok-nuclear-combat.webp", "Ragnarok fighting with Warhammer, Cryoslam, Smite, and Nuclear Power indicator in Full Metal Kaiju Hunters")}
        <figcaption>Ragnarok's Nuclear Power icon (bottom right) prevents Leatherback EMP shutdowns while Cryoslam and Smite clear clustered waves.</figcaption>
      </figure>

      <h2 id="balance-changes">Key Balance Changes Affecting Current Rankings</h2>
      <ul>
        <li><strong>Obsidian Fury Buffed Back Into S Tier:</strong> Plasma Chainsaw increased from 40 to 50, Rocket Pods doubled from 30 to 60, and Plasma Beam increased from 10 to 15.</li>
        <li><strong>Gipsy Danger Buffs:</strong> Fists increased from 30 to 60, Fuel Purge increased from 6 to 8 (heat buildup 3 to 5), and Plasma Caster increased from 42 to 75 per shot.</li>
        <li><strong>Gipsy Avenger Rework:</strong> Fists increased from 30 to 60, Fuel Purge increased from 6 to 8 (heat buildup 5 to 8), Plasma Caster increased from 75 to 85 per shot, plus the new Gravity Sling grab to suspend Kaiju mid-fight.</li>
        <li><strong>Cherno Alpha Tank Buff:</strong> Max Blockable Damage jumped from 100 to 1,000, cementing Cherno Alpha as the safest first Store purchase.</li>
        <li><strong>Apex Bleed Scaling Adjustment:</strong> Bleed shifted from percentage damage to flat damage, keeping Apex in S Tier for standard hunts while lowering its deep-wave Endless ceiling compared to Atlas Destroyer and Misery Witch.</li>
      </ul>

      {render_faq_section(faqs)}
      {render_related(pages_data, page_obj, n, m_count, codes_month)}
    </div>
  </main>
{render_footer(pages_data, updates, n, m_count)}"""


def build_jaegers_page(pages_data: dict, jaegers_data: dict, updates: list[dict], codes_month: str = "") -> str:
    page_obj = next(p for p in pages_data["pages"] if p["slug"] == "jaegers")
    jaegers = sorted(jaegers_data["jaegers"], key=lambda j: j["tier_rank"])
    n = len(jaegers)
    m_count = len(jaegers_data["materials"])
    lab_count = sum(1 for j in jaegers if j["source"] == "Research Lab")
    nuc_count = sum(1 for j in jaegers if "Nuclear" in j["power"])

    title = f"Full Metal Kaiju Hunters Jaegers — All {n} Mechs & Stats"
    desc = f"Filter all {n} verified Full Metal Kaiju Hunters Jaegers by tier, Store vs Research Lab unlock, Nuclear EMP immunity, and weapon kit."

    rows_html = []
    cards_html = []
    for j in jaegers:
        weapons_str = ", ".join(j["weapons"])
        is_nuc = "Nuclear" in j["power"]
        pwr_cls = "fmkh-pill fmkh-pill-nuclear" if is_nuc else "fmkh-pill"
        src_cls = "fmkh-pill fmkh-pill-lab" if j["source"] == "Research Lab" else "fmkh-pill"
        rows_html.append(
            f'<tr data-slug="{j["slug"]}" data-name="{html.escape(j["name"])}" '
            f'data-tier="{html.escape(j["tier"])}" data-tier-rank="{j["tier_rank"]}" '
            f'data-mark-num="{j["mark_num"]}" data-source="{html.escape(j["source"])}" '
            f'data-power="{html.escape(j["power"])}" data-weapons="{html.escape(weapons_str)}">'
            f'<td><div class="fmkh-entity-cell">{img_tag(j["icon"], "")}'
            f'<a href="#profile-{j["slug"]}">{html.escape(j["name"])}</a></div></td>'
            f'<td><span class="fmkh-badge {tier_class(j["tier"])}">{html.escape(j["tier"])}</span></td>'
            f'<td>{html.escape(j["mark"])}</td>'
            f'<td><span class="{src_cls}">{html.escape(j["source"])}</span></td>'
            f'<td><span class="{pwr_cls}">{html.escape(j["power"])}</span></td>'
            f'<td>{html.escape(j["role"])}</td>'
            f'</tr>'
        )
        cards_html.append(
            f'<article id="profile-{j["slug"]}" class="fmkh-profile-card" data-slug="{j["slug"]}">'
            f'<div class="fmkh-profile-top">{img_tag(j["icon"], "")}'
            f'<div><h3>{html.escape(j["name"])}</h3>'
            f'<div class="fmkh-profile-meta">'
            f'<span class="fmkh-badge {tier_class(j["tier"])}">{html.escape(j["tier"])} Tier</span>'
            f'<span class="fmkh-pill">{html.escape(j["mark"])}</span>'
            f'<span class="{src_cls}">{html.escape(j["source"])}</span>'
            f'<span class="{pwr_cls}">{html.escape(j["power"])}</span>'
            f'</div></div></div>'
            f'<p><strong>Weapons &amp; Abilities:</strong> {html.escape(weapons_str)}</p>'
            f'<p><strong>Recommended Stage:</strong> {html.escape(j["stage"])}</p>'
            f'<p><strong>Verified Notes:</strong> {html.escape(j["sample_stats"])}. {html.escape(j["summary"])}</p>'
            f'</article>'
        )

    faqs = [
        {
            "q": "How many Jaegers are tracked in this Full Metal Kaiju Hunters database?",
            "a": f"This database tracks {n} gameplay-verified Jaegers from Full Metal Kaiju Hunters (Place 4863916053), covering Starter units, Store Mark 1–7 releases, and all {lab_count} Black Market Research Lab crafts.",
        },
        {
            "q": "Which Jaegers are immune to Leatherback's EMP pulse?",
            "a": f"All {nuc_count} Nuclear-powered Jaegers—including Cherno Alpha, Coyote Tango, Gipsy Danger, Gipsy Avenger, and Ragnarok—ignore Leatherback's EMP reboot window.",
        },
        {
            "q": "Where do I unlock Aramaki, Ragnarok, Misery Witch, Midnight Winter, and Titan Redeemer?",
            "a": f"All {lab_count} of those units are crafted inside the Black Market Research Lab using farmed resources such as Bone Shards, Scrap, Circuits, Steel, Fusion Cores, Neural Relays, Alpha Kaiju DNA, and Breach Shards.",
            "link_href": f"/{SLUG}/materials-and-research-lab/",
            "link_label": "Open the Materials & Research Lab Farming Guide",
        },
    ]

    ld_blocks = [breadcrumb_ld(pages_data, "Jaegers Database", page_obj["url"]), faq_ld(faqs)]
    head = render_head(pages_data, title, desc, page_obj["url"], f"/assets/{SLUG}/frames/store-tomahawk-blaze.webp", False, True, ld_blocks)

    return f"""{head}
<body class="fmkh1-theme fmkh1-guide" data-format="database">
{render_header(pages_data, page_obj["url"])}
  <main id="main-content" class="fmkh-guide-main">
    <div class="fmkh-wrap fmkh-article">
      {render_breadcrumb(pages_data, f"All {n} Jaegers")}
      <div class="fmkh-page-head">
        <h1>Full Metal Kaiju Hunters Jaegers Database</h1>
        <p class="fmkh-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(pages_data['updated'])} · Patch v1.2b · {n} Gameplay-Verified Mechs</p>
      </div>

      <div class="fmkh-answer">
        <p>Filter all <strong>{n} verified Jaegers</strong> by community tier, unlock source (Starter, Store, or {lab_count} Black Market Research Lab crafts), Nuclear EMP immunity ({nuc_count} units), or search directly by weapon name such as <em>Warhammer</em>, <em>Gravity Sling</em>, or <em>Plasma Chainsaw</em>.</p>
      </div>

      <div class="fmkh-filter-bar filter-bar" role="region" aria-label="Filter Jaegers">
        <div class="fmkh-filter-field">
          <label for="fmkh-jaeger-search">Search Jaeger or Weapon</label>
          <input id="fmkh-jaeger-search" type="search" placeholder="e.g. Ragnarok, Warhammer, EMP, Miniguns">
        </div>
        <div class="fmkh-filter-field">
          <label for="fmkh-jaeger-source">Unlock Source</label>
          <select id="fmkh-jaeger-source">
            <option value="All">All Sources</option>
            <option value="Starter">Starter</option>
            <option value="Store">Store</option>
            <option value="Research Lab">Research Lab</option>
          </select>
        </div>
        <div class="fmkh-filter-field">
          <label for="fmkh-jaeger-power">Power / EMP</label>
          <select id="fmkh-jaeger-power">
            <option value="All">All Power Types</option>
            <option value="Nuclear">Nuclear (EMP Immune)</option>
            <option value="Hybrid">Hybrid</option>
            <option value="Digital">Digital</option>
            <option value="Experimental">Experimental</option>
            <option value="Standard">Standard</option>
          </select>
        </div>
        <div class="fmkh-filter-field">
          <label for="fmkh-jaeger-sort">Sort By</label>
          <select id="fmkh-jaeger-sort">
            <option value="tier">Tier Rank (S+ to D)</option>
            <option value="mark">Mark / Lab (High to Low)</option>
            <option value="name">Name (A to Z)</option>
          </select>
        </div>
        <button id="fmkh-jaeger-reset" type="button" class="fmkh-btn fmkh-btn-secondary">Reset</button>
      </div>

      <div class="fmkh-tier-chips-bar" role="group" aria-label="Filter by Tier">
        <button type="button" class="fmkh-chip-btn is-active" data-fmkh-tier="All" aria-pressed="true">All Tiers</button>
        <button type="button" class="fmkh-chip-btn" data-fmkh-tier="S+" aria-pressed="false">S+ Tier</button>
        <button type="button" class="fmkh-chip-btn" data-fmkh-tier="S" aria-pressed="false">S Tier</button>
        <button type="button" class="fmkh-chip-btn" data-fmkh-tier="A" aria-pressed="false">A Tier</button>
        <button type="button" class="fmkh-chip-btn" data-fmkh-tier="B" aria-pressed="false">B Tier</button>
        <button type="button" class="fmkh-chip-btn" data-fmkh-tier="C" aria-pressed="false">C Tier</button>
        <button type="button" class="fmkh-chip-btn" data-fmkh-tier="D" aria-pressed="false">D Tier</button>
      </div>

      <p id="fmkh-jaeger-count" class="fmkh-count-note" aria-live="polite">Showing {n} of {n} verified Jaegers</p>

      <div class="fmkh-table-wrap">
        <table id="jaeger-table" class="fmkh-table">
          <thead>
            <tr>
              <th>Jaeger</th>
              <th>Tier</th>
              <th>Mark / Class</th>
              <th>Source</th>
              <th>Power Core</th>
              <th>Primary Role</th>
            </tr>
          </thead>
          <tbody>
            {"".join(rows_html)}
            <tr id="fmkh-jaeger-empty" hidden>
              <td colspan="6">No Jaegers match your current filters. Click Reset to display all {n} Jaegers.</td>
            </tr>
          </tbody>
        </table>
      </div>

      <figure class="fmkh-figure">
        {img_tag(f"/assets/{SLUG}/frames/store-tomahawk-blaze.webp", "In-game Store view showing Tomahawk Blaze Mark 2 description and Jaeger roster panel in Full Metal Kaiju Hunters")}
        <figcaption>In-game Store menu showing Mark classes, weapon unlocks, and the right-hand Jaeger purchase list.</figcaption>
      </figure>

      <h2 id="profiles">All {n} Jaeger Profiles &amp; Weapon Kits</h2>
      <div class="fmkh-profile-grid">
        {"".join(cards_html)}
      </div>

      {render_faq_section(faqs)}
      {render_related(pages_data, page_obj, n, m_count, codes_month)}
    </div>
  </main>
{render_footer(pages_data, updates, n, m_count)}"""


def build_materials_page(pages_data: dict, jaegers_data: dict, updates: list[dict], codes_month: str = "") -> str:
    page_obj = next(p for p in pages_data["pages"] if p["slug"] == "materials-and-research-lab")
    n = len(jaegers_data["jaegers"])
    materials = jaegers_data["materials"]
    m_count = len(materials)
    extra = jaegers_data["ragnarok_extra_cost"]

    title = f"FMKH Materials & Research Lab — All {m_count} Drop Routes"
    desc = f"Fastest ways to farm all {m_count} Full Metal Kaiju Hunters materials (Breach Shards, Fusion Cores, Neural Relays), Ragnarok recipe, and Fusion Payload switches."

    mat_rows = []
    rag_rows = []
    for m in materials:
        qty_cell = f"{m['ragnarok_qty']:,}" if m["ragnarok_qty"] is not None else "Not required"
        mat_rows.append(
            f'<tr>'
            f'<td><strong>{html.escape(m["name"])}</strong></td>'
            f'<td>{html.escape(m["best_source"])}</td>'
            f'<td>{html.escape(m["avoid"])}</td>'
            f'<td>{html.escape(qty_cell)}</td>'
            f'</tr>'
        )
        if m["ragnarok_qty"] is not None:
            rag_rows.append(f'<tr><td><strong>{html.escape(m["name"])}</strong></td><td>{m["ragnarok_qty"]:,}</td><td>{html.escape(m["best_source"])}</td></tr>')
    rag_mat_count = sum(1 for m in materials if m["ragnarok_qty"] is not None)
    rag_rows.append(f'<tr><td><strong>DNA</strong></td><td>{extra["dna"]:,}</td><td>Escort Striker Eureka (~48 DNA) or Black Market Synthesis</td></tr>')
    rag_rows.append(f'<tr><td><strong>Coins</strong></td><td>{extra["coins"]:,}</td><td>Party Boss Missions &amp; Endless Drones</td></tr>')

    faqs = [
        {
            "q": "What is the fastest way to get Breach Shards in Full Metal Kaiju Hunters?",
            "a": "Play the Escort Striker Eureka to the Breach mission. It drops Breach Shards alongside roughly 48 DNA, Alpha Kaiju DNA, and Bone Shards—far more reliable than single Slattern runs or the 1% Dig for Resources roll.",
        },
        {
            "q": "Where do you farm Electric Cores, Scrap, Circuits, and Steel?",
            "a": "Endless Drones is the single most efficient farm for Scrap, Circuits, Steel, and Electric Cores all at once, and also serves as the backup source for Fusion Cores and Ion Capacitors if your Mega Kaiju clears are slow.",
        },
        {
            "q": "How do you farm Neural Relays without wasting Coins?",
            "a": "Defeat the Obsidian Fury Boss in Siberia. Each clear drops a Neural Relay and 12 DNA. Bring a high-Prestige Ragnarok, a November Ajax squad, or a Fusion Core burst setup to cut down his ranged and melee pressure.",
        },
        {
            "q": "How do the red switches on Fusion Payload and Nuclear Payload work?",
            "a": "A balance update removed the initial payload cooldown and added an anti-macro red switch panel. Toggle every red switch on the detonator panel to arm the payload; Nuclear Payload deals 4,000 damage (buffed from 1,000).",
        },
    ]

    ld_blocks = [breadcrumb_ld(pages_data, "Materials & Research Lab", page_obj["url"]), faq_ld(faqs)]
    head = render_head(pages_data, title, desc, page_obj["url"], f"/assets/{SLUG}/frames/obsidian-fury-boss-hud.webp", False, True, ld_blocks)

    return f"""{head}
<body class="fmkh1-theme fmkh1-guide" data-format="location">
{render_header(pages_data, page_obj["url"])}
  <main id="main-content" class="fmkh-guide-main">
    <div class="fmkh-wrap fmkh-article">
      {render_breadcrumb(pages_data, "Materials & Research Lab")}
      <div class="fmkh-page-head">
        <h1>FMKH Materials, Black Market &amp; Research Lab Guide</h1>
        <p class="fmkh-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(pages_data['updated'])} · Patch v1.2b · {m_count} Crafting Materials</p>
      </div>

      <div class="fmkh-answer">
        <p><strong>Direct Route:</strong> Open <strong>BLACK MARKET</strong> (top-right of the Shatterdome) for Synthesis &amp; Research Lab. Farm <strong>Endless Drones</strong> (Scrap/Circuits/Steel/Electric Cores), <strong>Escort Striker Eureka</strong> (Breach Shards + ~48 DNA), <strong>Obsidian Fury</strong> (Neural Relays), and <strong>Mega Kaiju</strong> (Fusion Cores)—skip Dig for Resources.</p>
      </div>

      <figure class="fmkh-figure">
        {img_tag(f"/assets/{SLUG}/frames/obsidian-fury-boss-hud.webp", "Obsidian Fury boss battle in Siberia showing boss health bar and four Jaeger weapon slots in Full Metal Kaiju Hunters", eager=True)}
        <figcaption>Obsidian Fury in Siberia is the top farming target for Neural Relays (+12 DNA per clear), beating Dig for Resources (5% rate).</figcaption>
      </figure>

      <h2 id="material-routes">All {m_count} Crafting Materials &amp; Fastest Drop Routes</h2>
      <nav class="fmkh-toc" aria-label="Page sections">
        <a href="#material-routes">All {m_count} Material Drops</a>
        <a href="#black-market">Black Market Rules</a>
        <a href="#ragnarok-recipe">Ragnarok Exact Recipe</a>
        <a href="#fusion-payload">Fusion Payload &amp; Equipment</a>
        <a href="#faq">FAQ</a>
      </nav>
      <div class="fmkh-table-wrap">
        <table class="fmkh-table">
          <thead>
            <tr>
              <th>Material</th>
              <th>Fastest Verified Farm</th>
              <th>What to Avoid</th>
              <th>Ragnarok Qty</th>
            </tr>
          </thead>
          <tbody>
            {"".join(mat_rows)}
          </tbody>
        </table>
      </div>

      <div class="fmkh-callout">
        <strong>Smart Over-Farming Tip:</strong> Keep farming extra Fusion Cores, Neural Relays, and Breach Shards even after finishing your first Research Lab craft—all late-game lab releases (Aramaki, Ragnarok, Misery Witch, Titan Redeemer) pull from the same core material pool.
      </div>

      <h2 id="black-market">Black Market Systems: Synthesis vs Dig vs Research Lab</h2>
      <ol>
        <li><strong>DNA Synthesis (Worth Using):</strong> Converts Coins directly into DNA up to a daily cap of <strong>1,000 DNA</strong> (equivalent to 10 full Prestiges). Use excess Coins here once your main Store Jaegers are unlocked.</li>
        <li><strong>Dig for Resources (Skip):</strong> Costs <strong>5,000 Coins per dig</strong> with a daily limit of <strong>10 digs (50,000 Coins/day)</strong>. Breach Shards have only a <strong>1%</strong> drop chance and Neural Relays only <strong>5%</strong>, making direct boss and Endless clears drastically faster.</li>
        <li><strong>Research Lab Craft Priority:</strong> Unlock <strong>Aramaki</strong> first (easiest craft), then <strong>Ragnarok</strong> (Nuclear anti-EMP tank) and <strong>Misery Witch</strong> (hardest craft, top endgame rocket/plasma burst). Leave Midnight Winter and Titan Redeemer for last.</li>
      </ol>

      <figure class="fmkh-figure">
        {img_tag(f"/assets/{SLUG}/frames/aramaki-mega-kaiju.webp", "Aramaki soloing Mega Kaiju in city arena to farm Alpha Kaiju DNA and Fusion Cores in Full Metal Kaiju Hunters")}
        <figcaption>Fast Mega Kaiju clears are the primary route for Alpha Kaiju DNA, Ion Capacitors, and Fusion Cores once your Prestige damage boost scales up.</figcaption>
      </figure>

      <h2 id="ragnarok-recipe">Ragnarok Exact Research Lab Crafting Recipe</h2>
      <p>Ragnarok requires <strong>{rag_mat_count} distinct resource types plus {extra["dna"]:,} DNA and {extra["coins"]:,} Coins</strong>. In return, you get <strong>1,400 Base HP</strong> (higher than Cherno Alpha's base health), full stagger immunity, Nuclear Power EMP immunity, and Warhammer special moves (<strong>Cryoslam</strong> and <strong>Smite</strong>):</p>
      <div class="fmkh-table-wrap">
        <table class="fmkh-table">
          <thead>
            <tr>
              <th>Requirement</th>
              <th>Quantity</th>
              <th>Recommended Farming Route</th>
            </tr>
          </thead>
          <tbody>
            {"".join(rag_rows)}
          </tbody>
        </table>
      </div>

      <h2 id="fusion-payload">Fusion Payload, Nuclear Payload &amp; Endless Equipment</h2>
      <p>Inside the left-hand <strong>Equipment</strong> slot of the Shatterdome Hangar, late-game players pair high-burst payloads with NPC support (such as calling a <strong>Cherno Alpha NPC</strong> ally). Both <strong>Fusion Payload</strong> and <strong>Nuclear Payload</strong> had their initial cooldown removed and now trigger a manual anti-macro switch panel:</p>
      <ol>
        <li>Trigger your Payload when a boss (such as Obsidian Fury or an Endless wave boss) is locked in range.</li>
        <li>Click every glowing <strong>red switch</strong> on the pop-up detonator box to flip them green and arm the core.</li>
        <li>Press the central detonation button—<strong>Nuclear Payload</strong> deals <strong>4,000 damage</strong> (buffed from 1,000), while Fusion Core burst lets high-Prestige squads rapidly finish Obsidian Fury for Neural Relays.</li>
      </ol>

      <figure class="fmkh-figure">
        {img_tag(f"/assets/{SLUG}/frames/fusion-payload-switches.webp", "In-game Fusion Payload detonator panel showing red and green anti-macro switches in Full Metal Kaiju Hunters")}
        <figcaption>Fusion Payload anti-macro switch board: toggle all red switches to arm the central detonation core.</figcaption>
      </figure>

      {render_faq_section(faqs)}
      {render_related(pages_data, page_obj, n, m_count, codes_month)}
    </div>
  </main>
{render_footer(pages_data, updates, n, m_count)}"""


def build_codes_page(
    pages_data: dict,
    codes_data: dict,
    active_codes: list[dict],
    expired_codes: list[dict],
    review_due: list[str],
    as_of: dt.datetime,
    updates: list[dict],
    jaeger_count: int,
    mat_count: int,
) -> str:
    page_obj = next(p for p in pages_data["pages"] if p["slug"] == "codes")
    as_of_date = as_of.astimezone(dt.timezone.utc).date().isoformat()
    verified_date = codes_data["updated"]
    n_act = len(active_codes)

    if as_of_date != verified_date:
        date_phrase = f"status date: {fmt_date_human(as_of_date)}; verified {fmt_date_human(verified_date)}"
    else:
        date_phrase = f"updated {fmt_date_human(verified_date)}"

    month_tag = dt.date.fromisoformat(verified_date).strftime("%b %Y")
    title = f"Full Metal Kaiju Hunters Codes ({month_tag}) — Live Status"
    desc = f"Full Metal Kaiju Hunters (Place 4863916053) codes status checked {verified_date} ({n_act} active), fake code warnings, and fastest Coin & DNA routes."

    is_live = bool(codes_data.get("code_system_live", False))
    codes_month = codes_month_label(codes_data)

    if is_live and active_codes:
        answer_note = (
            f"The in-game promo code system is active in Full Metal Kaiju Hunters (Place 4863916053). "
            f"Copy any of the {n_act} active code(s) from the table below and redeem them inside the lobby."
        )
        rows = "".join(
            f'<tr>'
            f'<td><code data-code-text>{html.escape(c["code"])}</code></td>'
            f'<td>{html.escape(c["reward_summary"])}</td>'
            f'<td>{html.escape(str(c["added"])[:10])}</td>'
            f'<td><button type="button" class="fmkh-copy-btn" data-copy-code="{html.escape(c["code"])}">Copy</button></td>'
            f'</tr>'
            for c in active_codes
        )
        farming_intro = f"Beyond redeeming the {n_act} active promo code(s) listed above, the fastest way to fund Store Jaegers and Research Lab crafts is stacking these verified free grinds:"
        lobby_caption = "Shatterdome hangar lobby layout in Full Metal Kaiju Hunters (Place 4863916053)."
        code_box_answer = f"Yes. The in-game promo code system is live in Full Metal Kaiju Hunters (Place 4863916053), with {n_act} active code(s) listed in the table above ({date_phrase})."
    elif is_live:
        answer_note = (
            f"The promo code system is enabled in Full Metal Kaiju Hunters (Place 4863916053), "
            f"but no active codes are currently running as of {date_phrase}."
        )
        rows = '<tr><td colspan="4"><strong>No active codes are currently running</strong> in Full Metal Kaiju Hunters (Place 4863916053). Check back after the next update or milestone drop.</td></tr>'
        farming_intro = "While no promo codes are currently active, you can accumulate Coins and DNA rapidly using these verified free routes:"
        lobby_caption = "Shatterdome hangar lobby layout in Full Metal Kaiju Hunters (Place 4863916053)."
        code_box_answer = f"Yes. The promo code system is enabled in Full Metal Kaiju Hunters (Place 4863916053), though 0 active codes are currently running ({date_phrase})."
    else:
        answer_note = codes_data["status_note"]
        rows = '<tr><td colspan="4"><strong>No active codes are currently listed</strong> for Full Metal Kaiju Hunters (Place 4863916053). The lobby has no code redemption menu in v1.2b.</td></tr>'
        farming_intro = "While Full Metal Kaiju Hunters v1.2b has no active promo codes, you can accumulate Coins and DNA rapidly using these verified free routes:"
        lobby_caption = "Verified Shatterdome hangar lobby UI in Full Metal Kaiju Hunters v1.2b confirming no promo code redemption button exists."
        code_box_answer = "No. In Full Metal Kaiju Hunters v1.2b (Place 4863916053), the top Shatterdome bar contains Barracks, Store, Shatterdome, Party, Invite, Leaderboards, Settings, and Black Market—there is no promo code input field."

    review_banner = ""
    if review_due:
        review_banner = (
            f'<div class="fmkh-callout"><strong>Re-verification notice:</strong> Scheduled review date '
            f'({html.escape(", ".join(review_due))}) has passed for this status snapshot. Re-check the official Roblox experience page and Tragic Works Discord for newly posted codes.</div>'
        )

    exp_rows = (
        "".join(
            f'<tr><td><code>{html.escape(c["code"])}</code></td><td>{html.escape(c["reward_summary"])}</td><td>{html.escape(str(c.get("added", "—"))[:10])}</td></tr>'
            for c in expired_codes
        )
        if expired_codes
        else '<tr><td colspan="3">No historical promo codes have been distributed in Full Metal Kaiju Hunters v1.2b.</td></tr>'
    )

    warn_rows = "".join(
        f'<tr><td><code>{html.escape(w["code"])}</code></td><td>{html.escape(w["actual_game"])}</td><td>{html.escape(w["why_fails"])}</td></tr>'
        for w in codes_data["cross_game_warnings"]
    )

    faqs = [
        {
            "q": "Does Full Metal Kaiju Hunters have a codes button?",
            "a": code_box_answer,
        },
        {
            "q": "Why do Kaiju Alpha codes not work in Full Metal Kaiju Hunters?",
            "a": "Kaiju Alpha (Place 127403135954624) is a separate Roblox game by a different creator (SULU OPPA). Codes such as RETURN or NOLIMITTOTHELARVA only work in Kaiju Alpha.",
        },
        {
            "q": "Does Full Metal Kaiju Hunters 2 have working codes either?",
            "a": "As of late December 2026, Full Metal Kaiju Hunters 2 Alpha (Place 822864576) also has 0 active public promo codes. You can track sequel code updates on our separate FMKH 2 hub.",
            "link_href": f"{pages_data['sequel_hub_url']}codes/",
            "link_label": "Check Full Metal Kaiju Hunters 2 Codes Status",
        },
    ]

    ld_blocks = [breadcrumb_ld(pages_data, "Codes", page_obj["url"]), faq_ld(faqs)]
    head = render_head(pages_data, title, desc, page_obj["url"], f"/assets/{SLUG}/frames/hangar-brawler-yukon.webp", False, True, ld_blocks)
    step2_lobby = (
        "Open the in-game promo code button in the Shatterdome lobby bar, paste an active code from the table above, and confirm to claim rewards."
        if is_live and active_codes
        else (
            "Open the in-game promo code button in the Shatterdome lobby bar once a new milestone drop goes live (0 active codes are currently running)."
            if is_live
            else "Inspect the top lobby navigation bar inside the Shatterdome hangar—currently only <strong>Barracks, Store, Shatterdome, Party, Invite, Leaderboards, Settings, and Black Market</strong> appear."
        )
    )

    return f"""{head}
<body class="fmkh1-theme fmkh1-guide" data-format="codes">
{render_header(pages_data, page_obj["url"])}
  <main id="main-content" class="fmkh-guide-main">
    <div class="fmkh-wrap fmkh-article">
      {render_breadcrumb(pages_data, "Codes")}
      <div class="fmkh-page-head">
        <h1>Full Metal Kaiju Hunters Codes</h1>
        <p class="fmkh-byline">{html.escape(pages_data['site_name'])} · {html.escape(date_phrase)} · Patch v1.2b</p>
      </div>

      <div class="fmkh-answer">
        <p><strong>{n_act} active codes · {html.escape(date_phrase)}.</strong> {html.escape(answer_note)}</p>
      </div>

      {review_banner}

      <div class="fmkh-table-wrap">
        <table class="fmkh-table">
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

      <nav class="fmkh-toc" aria-label="Page sections">
        <a href="#how-to-check">Where Codes Would Appear</a>
        <a href="#free-farming">Fastest Coin &amp; DNA Routes</a>
        <a href="#fake-codes">Cross-Game Code Warnings</a>
        <a href="#expired-codes">Expired Codes</a>
        <a href="#faq">FAQ</a>
      </nav>

      <h2 id="how-to-check">How to Verify Official Code Drops</h2>
      <ol>
        <li>Open the <a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">official Full Metal Kaiju Hunters Roblox page</a> (Place <code>4863916053</code>) and check whether the description mentions a newly added code menu.</li>
        <li>{step2_lobby}</li>
        <li>Join the <a href="{pages_data['official_discord_url']}" target="_blank" rel="noopener noreferrer">official Tragic Works Discord</a> for patch announcements covering both FMKH 1 and FMKH 2.</li>
      </ol>

      <figure class="fmkh-figure">
        {img_tag(f"/assets/{SLUG}/frames/hangar-brawler-yukon.webp", "Full Metal Kaiju Hunters Shatterdome lobby navigation bar showing Barracks, Store, Shatterdome, Party, Invite, Leaderboards, Settings, and Black Market", eager=True)}
        <figcaption>{html.escape(lobby_caption)}</figcaption>
      </figure>

      <h2 id="free-farming">Fastest Free Coin &amp; DNA Alternatives</h2>
      <p>{html.escape(farming_intro)}</p>
      <ul>
        <li><strong>Escort Striker Eureka to the Breach:</strong> Yields roughly <strong>48 DNA</strong> per clear alongside Breach Shards and Alpha Kaiju DNA.</li>
        <li><strong>Black Market DNA Synthesis:</strong> Trade Coins directly for up to <strong>1,000 DNA per day</strong> (10 Prestiges worth) without wasting Coins on Dig for Resources.</li>
        <li><strong>Obsidian Fury Boss (Siberia):</strong> Reliable <strong>12 DNA + 1 Neural Relay</strong> per clear once your Jaeger is upgraded.</li>
        <li><strong>Party Invites for Early Accounts:</strong> Accept party invites in the lobby rather than running solo fists with Brawler Yukon so you earn mission Coins and DNA immediately.</li>
      </ul>

      <h2 id="fake-codes">Why Third-Party Codes Fail (Cross-Game Mix-Ups)</h2>
      <div class="fmkh-table-wrap">
        <table class="fmkh-table">
          <thead>
            <tr>
              <th>Circulated Code</th>
              <th>Actual Game / Origin</th>
              <th>Why It Fails in FMKH</th>
            </tr>
          </thead>
          <tbody>
            {warn_rows}
          </tbody>
        </table>
      </div>

      <h2 id="expired-codes">Expired Codes Log</h2>
      <div class="fmkh-table-wrap">
        <table class="fmkh-table">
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
      {render_related(pages_data, page_obj, jaeger_count, mat_count, codes_month)}
    </div>
  </main>
{render_footer(pages_data, updates, jaeger_count, mat_count)}"""


def build_controls_beginner_page(
    pages_data: dict,
    jaegers_data: dict,
    codes_data: dict,
    active_codes: list[dict],
    updates: list[dict],
) -> str:
    page_obj = next(p for p in pages_data["pages"] if p["slug"] == "controls-and-beginner-guide")
    n = len(jaegers_data["jaegers"])
    m_count = len(jaegers_data["materials"])
    badges = jaegers_data["badges"]
    boss_badge_count = sum(1 for b in badges if b.get("kind") == "boss")

    title = "FMKH Controls & Beginner Guide — DNA, Prestige & Bosses"
    desc = f"FMKH beginner guide: Romeo Blue to Cherno Alpha start, 34/100 DNA upgrades, PC/Mobile controls & blocking, Prestige boost, and {len(badges)} official badges ({boss_badge_count} Boss)."

    badge_rows = "".join(
        f'<tr><td><strong>{html.escape(b["name"])}</strong></td><td>{html.escape(b["desc"])}</td><td>{b["awarded"]:,}</td></tr>'
        for b in badges
    )

    faqs = [
        {
            "q": "How much DNA does it take to max a Jaeger's level?",
            "a": "Each Jaeger upgrades from Level 1 to Level 10 using 100 total DNA (Level 1 to 2 costs 3 DNA; reaching Level 6 on Romeo Blue to unlock Chest Miniguns / HCR1 takes 34 DNA).",
        },
        {
            "q": "When should you start Prestiging in Full Metal Kaiju Hunters?",
            "a": "Wait until you unlock a mid-to-late powerhouse (such as Striker Eureka, Atlas Destroyer, or your first Black Market Research Lab Jaeger) before pouring heavy DNA into Prestiges. Reaching Prestige 40 grants a +100% Prestige Damage Boost, and late-game veterans scale well past Prestige 100.",
        },
        {
            "q": "How do you block and avoid dying to Otachi or Leatherback?",
            "a": "Hold your Block input (F on PC or the shield icon on Mobile) before heavy melee strikes connect—never hold block blindly until stamina breaks. Against Otachi, use ranged cannons when it takes flight; against Leatherback, bring a Nuclear Jaeger (Cherno Alpha, Gipsy Avenger, or Ragnarok) to ignore EMP shutdowns.",
        },
        {
            "q": "Are there starter promo codes to skip the Level 1 grind?",
            "a": (
                f"Yes—{len(active_codes)} active promo code(s) are currently listed on the Codes page (status date: {codes_data['updated']}). Pair those rewards with swapping to Romeo Blue and joining party invites."
                if active_codes
                else f"No active codes are listed as of status date: {codes_data['updated']}. Instead, swap to Romeo Blue and accept party invites for Mutavore, Knifehead, Onibaba, or Otachi/Leatherback missions."
            ),
        },
    ]

    ld_blocks = [breadcrumb_ld(pages_data, "Controls & Beginner Guide", page_obj["url"]), faq_ld(faqs)]
    head = render_head(pages_data, title, desc, page_obj["url"], f"/assets/{SLUG}/frames/dna-upgrade-romeo-blue.webp", False, True, ld_blocks)

    return f"""{head}
<body class="fmkh1-theme fmkh1-guide" data-format="beginner">
{render_header(pages_data, page_obj["url"])}
  <main id="main-content" class="fmkh-guide-main">
    <div class="fmkh-wrap fmkh-article">
      {render_breadcrumb(pages_data, "Controls & Beginner Guide")}
      <div class="fmkh-page-head">
        <h1>Full Metal Kaiju Hunters Controls &amp; Beginner Guide</h1>
        <p class="fmkh-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(pages_data['updated'])} · Patch v1.2b</p>
      </div>

      <div class="fmkh-answer">
        <p><strong>First 30 Minutes Action Checklist:</strong></p>
        <ol>
          <li>Unequip default <strong>Brawler Yukon</strong> immediately and equip <strong>Romeo Blue</strong> in the Shatterdome hangar.</li>
          <li>Wait for a <strong>Party Invite</strong> in the lobby (do not solo early missions with fists) and clear Knifehead, Mutavore, Onibaba, or Otachi/Leatherback with teammates.</li>
          <li>Open the <strong>Upgrade Jaeger with DNA</strong> slider on Romeo Blue and spend <strong>34 DNA</strong> to hit <strong>Level 6</strong>, then buy <strong>Chest Miniguns</strong> or <strong>HCR1</strong>.</li>
          <li>Save Coins to buy <strong>Cherno Alpha</strong> first (unlock Tesla Fists at Lv 2; 1,000 max block damage + Nuclear EMP immunity).</li>
          <li>Bridge into <strong>Aftermath Elite</strong> (cheap Autocannons only) or <strong>Tomahawk Blaze</strong>, then buy <strong>Striker Eureka</strong> (200-damage chest missiles) and <strong>November Ajax</strong> for Mega Kaiju.</li>
          <li>Hold off heavy <strong>Prestige</strong> grinding and skip <strong>Dig for Resources</strong> until you reach Level 28+ and start crafting Black Market Research Lab Jaegers.</li>
        </ol>
      </div>

      <nav class="fmkh-toc" aria-label="Page sections">
        <a href="#dna-prestige">DNA Upgrades &amp; Prestige</a>
        <a href="#controls">PC &amp; Mobile Controls</a>
        <a href="#boss-tactics">Otachi &amp; Leatherback Tactics</a>
        <a href="#boss-badges">All {len(badges)} Official Badges ({boss_badge_count} Boss)</a>
        <a href="#faq">FAQ</a>
      </nav>

      <h2 id="dna-prestige">How DNA Upgrades &amp; Prestige Work</h2>
      <p>Select any owned Jaeger in the Shatterdome bay and click <strong>UPGRADE</strong> on the right-hand stat panel to open the dual-tab <strong>Levels / Prestiges</strong> menu:</p>
      <ul>
        <li><strong>Levels (1 to 10 = 100 DNA):</strong> Drag the slider to spend DNA (Lv 1 to 2 takes 3 DNA; Lv 6 takes 34 DNA; Lv 10 takes 100 total DNA). Weapon unlocks in the Store check your Jaeger level (for example, Cherno Alpha Tesla Fists unlock at Lv 2; Aftermath Elite Autocannons at Lv 3; Romeo Blue Miniguns/HCR1 at Lv 6).</li>
        <li><strong>Prestiges:</strong> Once a Jaeger reaches Level 10 (<code>100 / 100</code>), the gold <strong>Prestige</strong> button unlocks. Each Prestige stacks permanent <strong>Prestige Damage Boost</strong> (for example, Prestige 40 grants +100% damage boost, scaling past +1,000% for endgame veterans).</li>
        <li><strong>Perks Shortcut:</strong> Use the top-left <strong>Perks</strong> icon inside the Shatterdome bay (or visit Barracks -> Perks) to equip co-pilot bonuses such as EMP recovery reduction.</li>
      </ul>

      <figure class="fmkh-figure">
        {img_tag(f"/assets/{SLUG}/frames/dna-upgrade-romeo-blue.webp", "Romeo Blue Upgrade Jaeger with DNA slider showing Level 6 at 34 out of 100 DNA with Levels and Prestiges tabs in Full Metal Kaiju Hunters", eager=True)}
        <figcaption>Romeo Blue (Health 375 / Stamina 375 / Energy 500) at 34/100 DNA (Level 6)—the exact threshold to unlock Chest Miniguns and HCR1.</figcaption>
      </figure>

      <figure class="fmkh-figure">
        {img_tag(f"/assets/{SLUG}/frames/valor-omega-prestige-11.webp", "Valor Omega Mark 6 at Level 10 100 out of 100 DNA showing the gold Prestige 11 button in Full Metal Kaiju Hunters")}
        <figcaption>Once a Jaeger reaches 100/100 DNA (Level 10), the upgrade button switches to gold Prestige (example: Valor Omega at Prestige 11).</figcaption>
      </figure>

      <h2 id="controls">Controls, Blocking &amp; Combat HUD</h2>
      <div class="fmkh-table-wrap">
        <table class="fmkh-table">
          <thead>
            <tr>
              <th>Action</th>
              <th>PC Input</th>
              <th>Mobile Input</th>
              <th>Combat Rule</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Movement &amp; Aim</strong></td>
              <td><code>W A S D</code> + Mouse Camera</td>
              <td>Left Thumbstick + Drag</td>
              <td>Manage heavy Jaeger turn speed; kite around buildings rather than backing into corners.</td>
            </tr>
            <tr>
              <td><strong>Select Weapon / Slot</strong></td>
              <td>Bottom Hotbar (<code>1–4</code>)</td>
              <td>Tap Bottom Weapon Slots</td>
              <td>Switch off Fists immediately once ranged weapons or signature blades unlock.</td>
            </tr>
            <tr>
              <td><strong>Attack / Fire</strong></td>
              <td><code>Left Click (M1)</code></td>
              <td>Right Sword / Attack Button</td>
              <td>Watch Energy &amp; Stamina bars (bottom left); spamming drains stamina and leaves you exposed.</td>
            </tr>
            <tr>
              <td><strong>Block / Guard</strong></td>
              <td><code>F</code> (Hold / Time)</td>
              <td>Right Shield Button</td>
              <td>Time blocks against telegraphed strikes; missile guard breaks now bleed damage through broken blocks.</td>
            </tr>
            <tr>
              <td><strong>Special Abilities</strong></td>
              <td>Left Ability HUD / Hotkeys</td>
              <td>Tap Left Ability Icons (e.g. Cryoslam / Smite)</td>
              <td>Available on specialized mechs like Ragnarok (Cryoslam / Smite) and Titan Redeemer (Chain Mode).</td>
            </tr>
            <tr>
              <td><strong>First-Person Camera</strong></td>
              <td>Zoom Scroll</td>
              <td>In-Game First-Person Toggle UI</td>
              <td>Mobile received a dedicated First-Person toggle button for cockpit aiming.</td>
            </tr>
          </tbody>
        </table>
      </div>

      <h2 id="boss-tactics">How to Beat Otachi, Leatherback &amp; Early Bosses</h2>
      <ul>
        <li><strong>Otachi:</strong> Otachi frequently leaps airborne and fires acid spray. Avoid relying purely on short-range fists—bring Cherno Alpha's Flame Turbines, Striker Eureka's Chest Missiles, or Atlas Destroyer's ranged beams to punish it in mid-air.</li>
        <li><strong>Leatherback:</strong> Leatherback emits an EMP shockwave that temporarily reboots non-Nuclear Jaegers. Use Nuclear units (<strong>Cherno Alpha, Gipsy Danger, Gipsy Avenger, or Ragnarok</strong>) or equip the EMP reduction perk before running Solo Endless.</li>
        <li><strong>5-Part Armor HUD:</strong> Watch the cyan Jaeger silhouette in the bottom-right corner—green/cyan limbs are intact, while red warnings indicate incoming armor integrity loss.</li>
      </ul>

      <figure class="fmkh-figure">
        {img_tag(f"/assets/{SLUG}/frames/cherno-alpha-otachi-fight.webp", "Cherno Alpha blasting airborne Otachi with upward fire attack while boss health bar displays at top in Full Metal Kaiju Hunters")}
        <figcaption>Cherno Alpha punishing airborne Otachi—keep ranged pressure up whenever Otachi lifts off the ground.</figcaption>
      </figure>

      <h2 id="boss-badges">All {len(badges)} Official Roblox Badges ({boss_badge_count} Boss + 1 Prologue)</h2>
      <p>Verified against Roblox Badges API (Universe <code>1654971928</code>, sampled {html.escape(pages_data['updated'])}):</p>
      <div class="fmkh-table-wrap">
        <table class="fmkh-table">
          <thead>
            <tr>
              <th>Official Badge</th>
              <th>Requirement &amp; Tactical Note</th>
              <th>Players Awarded</th>
            </tr>
          </thead>
          <tbody>
            {badge_rows}
          </tbody>
        </table>
      </div>

      {render_faq_section(faqs)}
      {render_related(pages_data, page_obj, n, m_count, codes_month_label(codes_data))}
    </div>
  </main>
{render_footer(pages_data, updates, n, m_count)}"""


def build_about_page(pages_data: dict, jaegers_data: dict, updates: list[dict]) -> str:
    n = len(jaegers_data["jaegers"])
    m_count = len(jaegers_data["materials"])
    badges = jaegers_data["badges"]
    boss_badge_count = sum(1 for b in badges if b.get("kind") == "boss")
    title = "About the Full Metal Kaiju Hunters Hub"
    desc = f"Methodology, official Roblox Place 4863916053 verification, and editorial scope for the unofficial Full Metal Kaiju Hunters hub on MonsterSurvivors.plus."
    ld_blocks = [breadcrumb_ld(pages_data, "About", f"/{SLUG}/about/")]
    head = render_head(pages_data, title, desc, f"/{SLUG}/about/", f"/assets/{SLUG}/promo/icon.webp", False, False, ld_blocks)
    return f"""{head}
<body class="fmkh1-theme fmkh1-guide" data-format="other">
{render_header(pages_data, f"/{SLUG}/about/")}
  <main id="main-content" class="fmkh-guide-main">
    <div class="fmkh-wrap fmkh-article">
      {render_breadcrumb(pages_data, "About")}
      <div class="fmkh-page-head fmkh-trust-head">
        {img_tag(f"/assets/{SLUG}/promo/icon.webp", "", "fmkh-trust-icon", eager=True)}
        <div>
          <h1>About the Full Metal Kaiju Hunters Hub</h1>
          <p class="fmkh-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(pages_data['updated'])} · Patch v1.2b</p>
        </div>
      </div>

      <div class="fmkh-answer">
        <p>This section of <strong>MonsterSurvivors.plus</strong> is an independent, unofficial fan guide dedicated to <strong>Full Metal Kaiju Hunters</strong> (Roblox Place <code>4863916053</code>, Universe <code>1654971928</code>) created by solo developer <strong>Jordans_Tragedy</strong>. We are not affiliated with Jordans_Tragedy, Tragic Works, Legendary Entertainment, Warner Bros., or Roblox Corporation.</p>
      </div>

      <h2>How Data in This Hub Is Verified</h2>
      <ul>
        <li><strong>Official Roblox Platform APIs:</strong> Experience title, Place ID (<code>4863916053</code>), Universe ID (<code>1654971928</code>), creator identity (<code>Jordans_Tragedy</code>), all {len(badges)} official Roblox badges ({boss_badge_count} Boss badges + Prologue), and public experience status are checked directly against Roblox's public APIs.</li>
        <li><strong>Gameplay Footage &amp; UI Verification:</strong> All {n} Jaegers in our <a href="/{SLUG}/jaegers/">Jaegers Database</a>, {m_count} Black Market crafting materials, Ragnarok's exact resource recipe, DNA upgrade thresholds (34/100 for Lv 6), and Fusion Payload switch mechanics are cross-checked against recorded in-game footage.</li>
        <li><strong>Strict Sequel &amp; Game Separation:</strong> Full Metal Kaiju Hunters (v1.2b, Place <code>4863916053</code>) is maintained independently from our <a href="{pages_data['sequel_hub_url']}">Full Metal Kaiju Hunters 2 Alpha hub</a> (Place <code>822864576</code>) and other Roblox kaiju hubs on this site so players never mix up progression mechanics or codes.</li>
      </ul>

      <h2>Hub Coverage &amp; Corrections</h2>
      <p>This hub covers the <a href="/{SLUG}/tier-list/">Jaeger Tier List</a>, <a href="/{SLUG}/jaegers/">{n}-Jaeger Database</a>, <a href="/{SLUG}/materials-and-research-lab/">Materials &amp; Research Lab Guide</a>, <a href="/{SLUG}/codes/">Live Code Status</a>, and <a href="/{SLUG}/controls-and-beginner-guide/">Controls &amp; Beginner Guide</a>. To report patch changes, newly added Research Lab Jaegers, or factual corrections, reach out via our <a href="/{SLUG}/contact/">Contact page</a>.</p>
    </div>
  </main>
{render_footer(pages_data, updates, n, m_count)}"""


def build_contact_page(pages_data: dict, updates: list[dict], jaeger_count: int, mat_count: int) -> str:
    email = pages_data["contact_email"]
    title = "Contact the FMKH Guide Team — MonsterSurvivors.plus"
    desc = "Report Full Metal Kaiju Hunters patch changes, Research Lab recipes, promo codes, or corrections to the MonsterSurvivors.plus editorial team."
    ld_blocks = [breadcrumb_ld(pages_data, "Contact", f"/{SLUG}/contact/")]
    head = render_head(pages_data, title, desc, f"/{SLUG}/contact/", f"/assets/{SLUG}/promo/icon.webp", False, False, ld_blocks)
    return f"""{head}
<body class="fmkh1-theme fmkh1-guide" data-format="other">
{render_header(pages_data, f"/{SLUG}/contact/")}
  <main id="main-content" class="fmkh-guide-main">
    <div class="fmkh-wrap fmkh-article">
      {render_breadcrumb(pages_data, "Contact")}
      <div class="fmkh-page-head fmkh-trust-head">
        {img_tag(f"/assets/{SLUG}/promo/icon.webp", "", "fmkh-trust-icon", eager=True)}
        <div>
          <h1>Contact the Full Metal Kaiju Hunters Guide Team</h1>
          <p class="fmkh-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(pages_data['updated'])}</p>
        </div>
      </div>

      <div class="fmkh-answer">
        <p>Email the MonsterSurvivors.plus editorial team at <a href="mailto:{html.escape(email)}">{html.escape(email)}</a> to report Full Metal Kaiju Hunters balance updates, new Research Lab crafting costs, official promo codes, or data corrections.</p>
      </div>

      <h2>What You Can Report</h2>
      <ul>
        <li><strong>New Research Lab Crafts &amp; Drop Changes:</strong> Exact material quantities for new Jaegers or changed boss drop rates.</li>
        <li><strong>Official Promo Codes:</strong> If a code redemption system is added to Place <code>4863916053</code>, include the exact code string and link to the Roblox experience page or Tragic Works Discord post.</li>
        <li><strong>Jaeger Balance &amp; Tier Adjustments:</strong> Weapon damage buffs, Prestige scaling adjustments, or new Boss badges.</li>
      </ul>

      <h2>Non-Official Support Notice</h2>
      <p>We cannot recover Roblox accounts, restore lost Coins or DNA, or process in-game moderation appeals. For official developer channels, visit the <a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">Tragic Works Roblox Group</a> or <a href="{pages_data['official_discord_url']}" target="_blank" rel="noopener noreferrer">official Discord server</a>.</p>
    </div>
  </main>
{render_footer(pages_data, updates, jaeger_count, mat_count)}"""


def assert_true(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(msg)


def run_self_tests(pages_data: dict, codes_data: dict, jaegers_data: dict) -> None:
    """Comprehensive memory regression tests (dual-clock UTC, replay, delete-1 mutations, date decoupling)."""
    jaeger_count = len(jaegers_data["jaegers"])
    mat_count = len(jaegers_data["materials"])
    assert_true(jaeger_count >= 20, f"Expected >=20 verified Jaegers, got {jaeger_count}")
    assert_true(mat_count >= 10, f"Expected >=10 verified materials, got {mat_count}")

    def make_code(code: str, added: str = "2026-12-20", expires_at=None, review_by: str = "2027-01-01") -> dict:
        return {
            "code": code,
            "reward_summary": f"5,000 Coins ({code})",
            "added": added,
            "expires_at": expires_at,
            "review_by": review_by,
        }

    # 1. Baseline 0-code state
    t_base = parse_utc("2026-12-25T12:00:00Z")
    act0, exp0, rev0 = filter_active_codes(codes_data, t_base)
    assert_true(len(act0) == 0, f"Expected 0 active codes, got {len(act0)}")
    assert_true(len(rev0) == 0, f"Expected 0 overdue review_by on 2026-12-25, got {rev0}")
    upd0 = dynamic_updates(pages_data, act0, jaeger_count, mat_count)
    h0 = build_codes_page(pages_data, codes_data, act0, exp0, rev0, t_base, upd0, jaeger_count, mat_count)
    assert_true("No active codes are currently listed" in h0 and "0 active codes" in h0, "0-code fallback missing")
    assert_true("While Full Metal Kaiju Hunters v1.2b has no active promo codes" in h0, "0-code farming intro missing")

    # 2. Cross-timezone equivalent instant + same-day timestamped added separators
    sim = dict(
        codes_data,
        code_system_live=True,
        active_codes=[
            make_code("FMKH1_EARLY", added="2026-12-20"),
            make_code("FMKH1_EXP", added="2026-12-21", expires_at="2026-12-25T16:30:00Z"),
            make_code("FMKH1_SAMEDAY_LATE", added="2026-12-25T18:00:00Z"),
            make_code("FMKH1_FUTURE", added="2026-12-29"),
        ],
    )
    a_utc, e_utc, _ = filter_active_codes(sim, parse_utc("2026-12-25T16:30:00Z"))
    a_p8, e_p8, _ = filter_active_codes(sim, parse_utc("2026-12-26T00:30:00+08:00"))
    assert_true([c["code"] for c in a_utc] == ["FMKH1_EARLY"] == [c["code"] for c in a_p8], "Cross-timezone instant drift")
    assert_true(any(e["code"] == "FMKH1_EXP" for e in e_utc) and any(e["code"] == "FMKH1_EXP" for e in e_p8), "Exact expiry boundary failed")

    for sep_sample in ("2026-12-25T18:00:00Z", "2026-12-25t18:00:00Z", "2026-12-25 18:00:00Z"):
        sim_sep = dict(codes_data, code_system_live=True, active_codes=[make_code("FMKH1_SEP", added=sep_sample)])
        a_pre, _, _ = filter_active_codes(sim_sep, parse_utc("2026-12-25T12:00:00Z"))
        assert_true("FMKH1_SEP" not in {c["code"] for c in a_pre}, f"Timestamped added leaked early for {sep_sample}")
        a_at, _, _ = filter_active_codes(sim_sep, parse_utc("2026-12-25T18:00:00Z"))
        assert_true("FMKH1_SEP" in {c["code"] for c in a_at}, f"Timestamped added missing at exact instant for {sep_sample}")

    # 3. Historical replay on 2026-12-22 + active-code copy mutation
    t_hist = parse_utc("2026-12-22T12:00:00Z")
    a_hist, e_hist, r_hist = filter_active_codes(sim, t_hist)
    assert_true({c["code"] for c in a_hist} == {"FMKH1_EARLY", "FMKH1_EXP"}, f"Historical replay mismatch: {a_hist}")
    h_hist = build_codes_page(pages_data, sim, a_hist, e_hist, r_hist, t_hist, dynamic_updates(pages_data, a_hist, jaeger_count, mat_count), jaeger_count, mat_count)
    assert_true("FMKH1_FUTURE" not in h_hist and "FMKH1_SAMEDAY_LATE" not in h_hist, "Future code leaked into replay")
    assert_true("status date: December 22, 2026; verified December 25, 2026" in h_hist, "Replay date decoupling failed")
    assert_true("While Full Metal Kaiju Hunters v1.2b has no active promo codes" not in h_hist, "Stale 0-code copy leaked")
    assert_true("Beyond redeeming the 2 active promo code(s)" in h_hist, "Active-codes copy missing")

    # 4. Overdue review_by test
    t_over = parse_utc("2027-01-06T00:00:00Z")
    a_ov, e_ov, r_ov = filter_active_codes(codes_data, t_over)
    assert_true("2027-01-01" in r_ov, f"Overdue review_by missed: {r_ov}")
    h_ov = build_codes_page(pages_data, codes_data, a_ov, e_ov, r_ov, t_over, upd0, jaeger_count, mat_count)
    assert_true("Re-verification notice" in h_ov, "Overdue review banner missing")

    # 5. live=False zero-leakage test
    sim_off = dict(sim, code_system_live=False)
    a_off, e_off, r_off = filter_active_codes(sim_off, t_base)
    h_off = build_codes_page(pages_data, sim_off, a_off, e_off, r_off, t_base, upd0, jaeger_count, mat_count)
    for leaked in ("FMKH1_EARLY", "FMKH1_EXP", "FMKH1_SAMEDAY_LATE", "FMKH1_FUTURE"):
        assert_true(leaked not in h_off, f"Stale code {leaked} leaked when code_system_live=False")

    # 5b. B01 regression: archived expired_codes preserve historical expired items AND block future items in both live=False & live=True
    sim_fut_exp = dict(
        codes_data,
        code_system_live=False,
        expired_codes=[
            make_code("AUDIT_PAST_EXPIRED", added="2026-12-20T12:00:00Z", expires_at="2026-12-24T12:00:00Z"),
            make_code("AUDIT_EXACT_EXPIRED", added="2026-12-20T12:00:00Z", expires_at="2026-12-25T18:00:00Z"),
            make_code("AUDIT_FUTURE_ONLY", added="2026-12-26T18:00:00Z", expires_at="2026-12-28T18:00:00Z"),
            make_code("AUDIT_FUTURE_EXP", added="2026-12-20T12:00:00Z", expires_at="2026-12-28T18:00:00Z"),
        ],
    )
    t_b01 = parse_utc("2026-12-25T18:00:00Z")
    for live_flag in (False, True):
        sim_case = dict(sim_fut_exp, code_system_live=live_flag)
        a_b01, e_b01, r_b01 = filter_active_codes(sim_case, t_b01)
        h_b01 = build_codes_page(pages_data, sim_case, a_b01, e_b01, r_b01, t_b01, upd0, jaeger_count, mat_count)
        assert_true("AUDIT_PAST_EXPIRED" in h_b01 and "AUDIT_EXACT_EXPIRED" in h_b01, f"B01 historical expired missing (live={live_flag})")
        assert_true("AUDIT_FUTURE_ONLY" not in h_b01 and "AUDIT_FUTURE_EXP" not in h_b01, f"B01 future archived code leaked (live={live_flag})")

    # 5c. B02 regression: full 3-state check (live=True & 1 active, live=True & 0 active, live=False) across answer, caption, FAQ & JSON-LD
    sim_b02 = dict(
        codes_data,
        code_system_live=True,
        active_codes=[make_code("AUDIT_LIVE_ONE", added="2026-12-25T18:00:00Z")],
    )
    a_b02, e_b02, r_b02 = filter_active_codes(sim_b02, t_b01)
    assert_true(len(a_b02) == 1, f"B02 expected 1 active code, got {len(a_b02)}")
    upd_b02 = dynamic_updates(pages_data, a_b02, jaeger_count, mat_count)
    hub_b02 = build_hub_page(pages_data, sim_b02, jaegers_data, a_b02, t_b01, upd_b02)
    codes_b02 = build_codes_page(pages_data, sim_b02, a_b02, e_b02, r_b02, t_b01, upd_b02, jaeger_count, mat_count)
    ctrl_b02 = build_controls_beginner_page(pages_data, jaegers_data, sim_b02, a_b02, upd_b02)
    assert_true("1 active promo code(s) listed" in hub_b02 and "0 active promo codes" not in hub_b02, "B02 Hub FAQ conflict")
    assert_true(
        "in-game promo code system is live" in codes_b02
        and "no redemption input" not in codes_b02
        and "does not have an active promo code redemption box" not in codes_b02
        and "no promo code redemption button exists" not in codes_b02
        and "no promo code input field" not in codes_b02
        and "currently only <strong>Barracks" not in codes_b02
        and "Open the in-game promo code button" in codes_b02,
        "B02 Codes live=True+1active body/steps/caption/FAQ/warnings conflict",
    )
    assert_true("Yes—1 active promo code(s) are currently listed" in ctrl_b02 and "No active codes are listed" not in ctrl_b02, "B02 Controls FAQ conflict")

    sim_b02_zero = dict(codes_data, code_system_live=True, active_codes=[])
    a_z, e_z, r_z = filter_active_codes(sim_b02_zero, t_b01)
    hub_z = build_hub_page(pages_data, sim_b02_zero, jaegers_data, a_z, t_b01, upd0)
    codes_z = build_codes_page(pages_data, sim_b02_zero, a_z, e_z, r_z, t_b01, upd0, jaeger_count, mat_count)
    assert_true(
        "promo code system is enabled" in hub_z
        and "no in-game code redemption box" not in hub_z,
        "B02 Hub live=True+0active FAQ conflict",
    )
    assert_true(
        "promo code system is enabled" in codes_z
        and "no redemption input" not in codes_z
        and "no promo code input field" not in codes_z
        and "does not have an active promo code redemption box" not in codes_z
        and "currently only <strong>Barracks" not in codes_z
        and "paste an active code from the table above" not in codes_z
        and "once a new milestone drop goes live (0 active codes are currently running)" in codes_z,
        "B02 Codes live=True+0active FAQ/steps/answer/warnings conflict",
    )

    # 6. Delete-1 Jaeger & Material mutation assertions across blocks (incl. Ragnarok recipe summary A02)
    mut_j = copy.deepcopy(jaegers_data)
    mut_j["jaegers"].pop()
    mut_j["materials"].pop()
    mn = len(mut_j["jaegers"])
    mm = len(mut_j["materials"])
    m_rag = sum(1 for x in mut_j["materials"] if x["ragnarok_qty"] is not None)
    mut_upd = dynamic_updates(pages_data, act0, mn, mm)

    mut_db = build_jaegers_page(pages_data, mut_j, mut_upd)
    meta_m = re.search(r'<meta name="description" content="([^"]+)"', mut_db)
    ans_m = re.search(r'<div class="fmkh-answer">(.*?)</div>', mut_db, re.S)
    cnt_m = re.search(r'<p id="fmkh-jaeger-count"[^>]*>(.*?)</p>', mut_db, re.S)
    faq_m = re.search(r'<section id="faq"[^>]*>(.*?)</section>', mut_db, re.S)
    assert_true(meta_m and f"Filter all {mn} verified" in meta_m.group(1), "DB mutation meta mismatch")
    assert_true(ans_m and f"<strong>{mn} verified Jaegers</strong>" in ans_m.group(1), "DB mutation answer mismatch")
    assert_true(cnt_m and f"Showing {mn} of {mn} verified Jaegers" in cnt_m.group(1), "DB mutation count mismatch")
    assert_true(faq_m and f"tracks {mn} gameplay-verified Jaegers" in faq_m.group(1), "DB mutation FAQ mismatch")

    mut_mat = build_materials_page(pages_data, mut_j, mut_upd)
    assert_true(f"All {mm} Crafting Materials" in mut_mat and f"All {mat_count} Crafting Materials" not in mut_mat, "Materials delete-1 count mismatch")
    assert_true(f"<strong>{m_rag} distinct resource types" in mut_mat, "Ragnarok recipe count mutation mismatch")

    mut_hub = build_hub_page(pages_data, codes_data, mut_j, act0, t_base, mut_upd)
    hub_cards_m = re.search(r'<div class="fmkh-task-matrix"[^>]*>(.*?)</div>\s*</section>', mut_hub, re.S)
    hub_faq_m = re.search(r'<section id="faq"[^>]*>(.*?)</section>', mut_hub, re.S)
    hub_footer_m = re.search(r'<footer class="site-footer"[^>]*>(.*?)</footer>', mut_hub, re.S)
    assert_true(hub_cards_m and f"All {mn} Jaegers Database" in hub_cards_m.group(1), "Hub cards delete-1 mismatch")
    assert_true(hub_faq_m and f"See the full {mn}-Jaeger Tier List" in hub_faq_m.group(1), "Hub FAQ delete-1 mismatch")
    assert_true(hub_footer_m and f"{mn}-Jaeger tier list &amp; roster database, {mm} Research Lab" in hub_footer_m.group(1), "Hub footer delete-1 mismatch")

    # 7. Cross-page codes_data.updated vs pages_data.updated decoupling (incl. Materials related card A03)
    dec_pages = dict(pages_data, updated="2027-03-10")
    dec_codes = dict(codes_data, updated="2027-02-02")
    dec_cm = codes_month_label(dec_codes)
    ctrl_dec = build_controls_beginner_page(dec_pages, jaegers_data, dec_codes, act0, upd0)
    mat_dec = build_materials_page(dec_pages, jaegers_data, upd0, dec_cm)
    assert_true("status date: 2027-02-02" in ctrl_dec and "status date: 2027-03-10" not in ctrl_dec, "Controls mixed pages_data.updated into codes date")
    assert_true("February 2027" in mat_dec and "March 2027" not in mat_dec, "Materials related card mixed pages_data.updated into codes month")

    print(
        f"SELF_TEST: PASS (0-code baseline, cross-TZ UTC, same-day timestamped added, historical replay, "
        f"B01 archived future zero-leakage, B02 3-page active-code FAQ sync, overdue review_by, live=False, "
        f"delete-1 mutation J:{jaeger_count}->{mn} & M:{mat_count}->{mm} & Rag:{m_rag}, date decoupling)"
    )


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
    """Replace prefix items in-place at first existing index (or append if new) to prevent order drift."""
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
    """Calibrate exact used_on lists & file hashes in data/full-metal-kaiju-hunters-media-manifest.json."""
    mpath = DATA_DIR / f"{SLUG}-media-manifest.json"
    if not mpath.is_file():
        return
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    url_by_path: dict[Path, str] = {}
    for out_path in outputs:
        rel = out_path.relative_to(ROOT).as_posix()
        if rel.endswith("/index.html"):
            url_by_path[out_path] = "/" + rel[: -len("index.html")]
        else:
            url_by_path[out_path] = "/" + rel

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


def sync_shared_files(pages_data: dict, jaegers_data: dict) -> None:
    """Idempotently sync shared host files while preserving original line endings and in-place order."""
    all_files = sorted(p["file"] for p in pages_data["pages"])
    content_files = sorted(p["file"] for p in pages_data["pages"] if not p.get("plain"))
    trust_files = sorted(p["file"] for p in pages_data["pages"] if p.get("plain"))
    jaeger_count = len(jaegers_data["jaegers"])
    mat_count = len(jaegers_data["materials"])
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
        elif eid == "fmkh1-hub-js":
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
            "id": "fmkh1-hub-js",
            "kind": "existing-ui",
            "enabled": True,
            "authorization": "2026-12-25 Full Metal Kaiju Hunters GAME_HUB interactive copy/filter/menu script.",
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

    # 2. sitemap.xml (strict exact-slug regex so /full-metal-kaiju-hunters-2/ is never touched!)
    sm_path = ROOT / "sitemap.xml"
    raw_sm = sm_path.read_bytes()
    sm_crlf = b"\r\n" in raw_sm
    sm_text = raw_sm.decode("utf-8").replace("\r\n", "\n")
    sm_text = re.sub(
        r"\n?[ \t]*<url>\s*<loc>https://monstersurvivors\.plus/full-metal-kaiju-hunters/(?:[^<]*)</loc>.*?</url>",
        "",
        sm_text,
        flags=re.S,
    )
    fm_blocks = []
    for p in pages_data["pages"]:
        prio = "0.9" if p["slug"] == "" else ("0.4" if p.get("plain") else "0.8")
        freq = "monthly" if p.get("plain") else "weekly"
        fm_blocks.append(
            f"    <url>\n"
            f"        <loc>{SITE_ORIGIN}{p['url']}</loc>\n"
            f"        <lastmod>{p['updated']}</lastmod>\n"
            f"        <changefreq>{freq}</changefreq>\n"
            f"        <priority>{prio}</priority>\n"
            f"    </url>"
        )
    if "</urlset>" not in sm_text:
        raise RuntimeError("Missing </urlset> in sitemap.xml")
    sm_text = sm_text.replace("</urlset>", "\n".join(fm_blocks) + "\n</urlset>", 1)
    write_preserving_eol(sm_path, sm_text, sm_crlf)

    # 3. index.html (#more-games card)
    idx_path = ROOT / "index.html"
    raw_idx = idx_path.read_bytes()
    idx_crlf = b"\r\n" in raw_idx
    idx_text = raw_idx.decode("utf-8").replace("\r\n", "\n")
    idx_text = re.sub(
        r'\n?[ \t]*<a href="/full-metal-kaiju-hunters/"[^>]*>.*?</a>',
        "",
        idx_text,
        flags=re.S,
    )
    fm_card = (
        f'                <a href="/{SLUG}/" class="panel guide-card p-5 flex items-start gap-4 no-underline text-inherit">\n'
        f'                    <img src="/assets/{SLUG}/promo/icon.webp" alt="Full Metal Kaiju Hunters game hub" width="64" height="64" loading="lazy" class="w-16 h-16 rounded-xl object-cover shrink-0 border border-gray-700">\n'
        '                    <div>\n'
        '                        <h3 class="text-lg font-bold text-white mb-1">Full Metal Kaiju Hunters</h3>\n'
        f'                        <p class="text-sm text-gray-400">Original Roblox v1.2b Jaeger hub: {jaeger_count}-Jaeger tier list &amp; database, {mat_count} Research Lab drop routes, DNA/Prestige guide, and live code status.</p>\n'
        '                    </div>\n'
        '                </a>'
    )
    anchor_pat = r'(<a href="/full-metal-kaiju-hunters-2/"[^>]*>.*?</a>)'
    idx_text, hits = re.subn(anchor_pat, r"\1\n" + fm_card, idx_text, count=1, flags=re.S)
    if hits != 1:
        raise RuntimeError("Could not locate /full-metal-kaiju-hunters-2/ card inside index.html #more-games")
    write_preserving_eol(idx_path, idx_text, idx_crlf)

    # 4. privacy-policy/index.html (#full-metal-kaiju-hunters anchor section)
    pp_path = ROOT / "privacy-policy" / "index.html"
    raw_pp = pp_path.read_bytes()
    pp_crlf = b"\r\n" in raw_pp
    pp_text = raw_pp.decode("utf-8").replace("\r\n", "\n")
    pp_text = re.sub(
        r'\n?[ \t]*<h3 id="full-metal-kaiju-hunters"[^>]*>.*?</h3>\s*<p[^>]*>.*?</p>',
        "",
        pp_text,
        flags=re.S,
    )
    fm_pp = (
        '\n                <h3 id="full-metal-kaiju-hunters" class="text-xl font-bold mb-3 mt-6">3.8 Full Metal Kaiju Hunters Hub</h3>\n'
        '                <p class="text-gray-300 leading-relaxed">\n'
        '                    Pages inside our unofficial Full Metal Kaiju Hunters (v1.2b) guide hub (<code>/full-metal-kaiju-hunters/</code>) follow this site-wide Privacy Policy, including Google Analytics, Google AdSense on content pages (excluded on hub About and Contact pages), and Cloudflare hosting analytics. External links to the official Roblox experience, Tragic Works group, and Discord server open on their respective platforms under their own privacy policies.\n'
        '                </p>'
    )
    fmkh2_pp_pat = r'(<h3 id="full-metal-kaiju-hunters-2"[^>]*>.*?</h3>\s*<p[^>]*>.*?</p>)'
    pp_text, pp_hits = re.subn(fmkh2_pp_pat, r"\1" + fm_pp, pp_text, count=1, flags=re.S)
    if pp_hits != 1:
        raise RuntimeError("Could not locate #full-metal-kaiju-hunters-2 section in privacy-policy/index.html")
    write_preserving_eol(pp_path, pp_text, pp_crlf)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", default=None, help="ISO timestamp for code filtering")
    ap.add_argument("--as-of-updated", action="store_true", help="Anchor clock to data updated date (CI zero-drift)")
    ap.add_argument("--self-test", action="store_true", help="Run memory regression tests before writing")
    ap.add_argument("--sync-shared", action="store_true", help="Also sync shared host files (integrations, sitemap, index, privacy)")
    ap.add_argument("--sync-manifest", action="store_true", help="Also calibrate used_on & hashes in media manifest")
    args = ap.parse_args()

    pages_data = load_json(f"{SLUG}-pages.json")
    codes_data = load_json(f"{SLUG}-codes.json")
    jaegers_data = load_json(f"{SLUG}-jaegers.json")

    if args.self_test:
        run_self_tests(pages_data, codes_data, jaegers_data)

    if args.as_of_updated:
        as_of = parse_utc(codes_data["updated"] + "T12:00:00Z")
    elif args.as_of:
        as_of = parse_utc(args.as_of)
    else:
        as_of = dt.datetime.now(dt.timezone.utc)

    jaeger_count = len(jaegers_data["jaegers"])
    mat_count = len(jaegers_data["materials"])
    active_codes, expired_codes, review_due = filter_active_codes(codes_data, as_of)
    updates = dynamic_updates(pages_data, active_codes, jaeger_count, mat_count)

    cm = codes_month_label(codes_data)
    outputs = {
        HUB_DIR / "index.html": build_hub_page(pages_data, codes_data, jaegers_data, active_codes, as_of, updates),
        HUB_DIR / "tier-list" / "index.html": build_tier_list_page(pages_data, jaegers_data, updates, cm),
        HUB_DIR / "jaegers" / "index.html": build_jaegers_page(pages_data, jaegers_data, updates, cm),
        HUB_DIR / "materials-and-research-lab" / "index.html": build_materials_page(pages_data, jaegers_data, updates, cm),
        HUB_DIR / "codes" / "index.html": build_codes_page(pages_data, codes_data, active_codes, expired_codes, review_due, as_of, updates, jaeger_count, mat_count),
        HUB_DIR / "controls-and-beginner-guide" / "index.html": build_controls_beginner_page(pages_data, jaegers_data, codes_data, active_codes, updates),
        HUB_DIR / "about" / "index.html": build_about_page(pages_data, jaegers_data, updates),
        HUB_DIR / "contact" / "index.html": build_contact_page(pages_data, updates, jaeger_count, mat_count),
    }

    for out_path, content in outputs.items():
        write_lf(out_path, content)
        print(f"WROTE {out_path.relative_to(ROOT).as_posix()} ({len(content)} chars)")

    if args.sync_shared:
        sync_shared_files(pages_data, jaegers_data)
        print("SYNCED shared host files (integrations.json, sitemap.xml, index.html, privacy-policy/index.html)")

    if args.sync_manifest:
        sync_media_manifest_used_on(outputs)
        print(f"SYNCED media manifest used_on (data/{SLUG}-media-manifest.json)")


if __name__ == "__main__":
    main()
