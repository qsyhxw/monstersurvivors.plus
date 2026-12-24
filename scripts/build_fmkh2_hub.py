#!/usr/bin/env python3
"""Data-driven static generator for the Full Metal Kaiju Hunters 2 GAME_HUB on monstersurvivors.plus (stdlib-only)."""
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
SLUG = "full-metal-kaiju-hunters-2"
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


def img_dims(web_path: str) -> tuple[int, int]:
    """Read real pixel dimensions for WebP/PNG using Python stdlib only."""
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
    w, h = img_dims(web_path)
    src = asset_ver(web_path)
    cls = f' class="{html.escape(css_class)}"' if css_class else ""
    loading = "" if eager else ' loading="lazy"'
    return f'<img src="{src}" alt="{html.escape(alt)}" width="{w}" height="{h}"{cls}{loading}>'


def safe_json_ld(obj: dict) -> str:
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return s.replace("<", "\\u003c")


def parse_utc(ts: str) -> dt.datetime:
    """Normalize ISO date or timestamp (supporting T, t, or space separator and Z/z) into UTC datetime."""
    s = ts.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        s = s + "T00:00:00+00:00"
    elif s.endswith(("Z", "z")):
        s = s[:-1] + "+00:00"
    d = dt.datetime.fromisoformat(s)
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc)


def utc_cal_date(ts_or_dt) -> dt.date:
    if isinstance(ts_or_dt, dt.datetime):
        return ts_or_dt.astimezone(dt.timezone.utc).date()
    return parse_utc(ts_or_dt).date()


def is_added_after(added: str, as_of_utc: dt.datetime) -> bool:
    """Only pure YYYY-MM-DD uses UTC calendar day; any timestamp (T/t/space) compares full UTC instant."""
    s = added.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return utc_cal_date(s) > as_of_utc.date()
    return parse_utc(s) > as_of_utc


def fmt_n(text: str, n: int) -> str:
    return text.replace("{N}", str(n))


def filter_active_codes(codes_data: dict, as_of: dt.datetime) -> tuple[list[dict], list[dict], list[str]]:
    as_of_utc = as_of.astimezone(dt.timezone.utc)
    as_of_day = as_of_utc.date()
    active: list[dict] = []
    expired: list[dict] = []
    review_due: list[str] = []

    for e in codes_data.get("expired_codes", []):
        e_added = e.get("added")
        if e_added and is_added_after(e_added, as_of_utc):
            continue
        expired.append(e)

    top_rb = codes_data.get("review_by")
    if top_rb and utc_cal_date(top_rb) < as_of_day:
        review_due.append(top_rb)

    if not codes_data.get("code_system_live", False):
        return [], expired, sorted(set(review_due))

    for item in codes_data.get("active_codes", []):
        added = item.get("added")
        if added and is_added_after(added, as_of_utc):
            continue
        exp = item.get("expires_at")
        if exp and parse_utc(exp) <= as_of_utc:
            expired.insert(0, {
                "code": item["code"],
                "previous_reward": item.get("reward_summary", "Event reward"),
                "status": "Expired",
            })
        else:
            active.append(item)
            rb = item.get("review_by")
            if rb and utc_cal_date(rb) < as_of_day:
                review_due.append(rb)
    return active, expired, sorted(set(review_due))


def fmt_long_date(iso_ymd: str) -> str:
    d = dt.date.fromisoformat(iso_ymd[:10])
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def fmt_short_date(iso_ymd: str) -> str:
    d = dt.date.fromisoformat(iso_ymd[:10])
    return f"{d.strftime('%b')} {d.day}, {d.year}"


def active_code_count_label(active_codes: list[dict]) -> str:
    n = len(active_codes)
    if n == 0:
        return "0 active codes"
    if n == 1:
        return "1 active code"
    return f"{n} active codes"


def status_day_str(codes_updated: str, as_of: dt.datetime) -> str:
    as_of_ymd = as_of.astimezone(dt.timezone.utc).date().isoformat()
    return as_of_ymd if as_of_ymd != codes_updated[:10] else codes_updated[:10]


def dynamic_updates(pages_data: dict, active_codes: list[dict], jaeger_count: int) -> list[dict]:
    n = len(active_codes)
    if n == 0:
        code_title = "FMKH 2 Codes Status (0 Active in Alpha — Place 822864576)"
    elif n == 1:
        code_title = f"1 Active FMKH 2 Code Listed ({active_codes[0]['code']})"
    else:
        code_title = f"{n} Active FMKH 2 Codes Listed"
    return [
        {"date": pages_data["updated"], "title": f"All {jaeger_count} Verified Jaegers — Tier List & Playstyle Database", "url": f"/{SLUG}/tier-list/"},
        {"date": pages_data["updated"], "title": code_title, "url": f"/{SLUG}/codes/"},
        {"date": pages_data["updated"], "title": "Garrison Mythic Co-Pilot Rerolls (2,500 Credits / 50 Tickets) & Hard Duel Farm", "url": f"/{SLUG}/contracts-and-mythics/"},
    ]


def dynamic_hub_faq(
    pages_data: dict,
    active_codes: list[dict],
    codes_updated: str,
    as_of: dt.datetime,
    jaeger_count: int,
    nuclear_count: int,
) -> list[dict]:
    n = len(active_codes)
    state_ymd = status_day_str(codes_updated, as_of)
    state_long = fmt_long_date(state_ymd)
    checked_long = fmt_long_date(codes_updated)
    if n == 0:
        codes_ans = (
            f"As of {state_long}, no active promotional codes are listed in the public Roblox description "
            "(Place 822864576) or Tragic Works group for Full Metal Kaiju Hunters 2 Alpha. Farm Hard Kaiju Duel missions for fast Credits and Tickets instead."
        )
    elif n == 1:
        c = active_codes[0]
        codes_ans = (
            f"1 active code is listed for Full Metal Kaiju Hunters 2 as of {state_long}: {c['code']} "
            f"({c.get('reward_summary', 'Free reward')})."
        )
    else:
        names = ", ".join(c["code"] for c in active_codes)
        codes_ans = (
            f"{n} active codes are listed for Full Metal Kaiju Hunters 2 as of {state_long}: {names}. "
            "Open the Codes page for rewards and one-click copy buttons."
        )
    return [
        {
            "q": "Is Full Metal Kaiju Hunters 2 out on Roblox right now?",
            "a": f"Yes. Full Metal Kaiju Hunters 2 is live in Alpha on Roblox (Place ID 822864576, Universe 342897443) by verified creator Jordans_Tragedy, supporting up to 12 players per server.",
            "link_label": "Check Controls & First 30 Minutes Guide",
            "link_url": f"/{SLUG}/controls-and-beginner-guide/",
        },
        {
            "q": "Are there any active Full Metal Kaiju Hunters 2 codes?",
            "a": codes_ans,
            "link_label": "Open the FMKH 2 Codes tracker",
            "link_url": f"/{SLUG}/codes/",
        },
        {
            "q": "What is the best Jaeger in Full Metal Kaiju Hunters 2?",
            "a": f"Across all {jaeger_count} verified Jaegers in our database, Striker Eureka, Crimson Typhoon, Cherno Alpha, and Apex lead the S-tier for endgame solo and boss runs, while Brawler Yukon is the safest starter pick for early cash farming.",
            "link_label": f"See the full {jaeger_count}-Jaeger Tier List",
            "link_url": f"/{SLUG}/tier-list/",
        },
        {
            "q": "How do you get Contracts and Mythics in Full Metal Kaiju Hunters 2?",
            "a": "Open STORE and select the GARRISON tab to recruit Mythic co-pilots (which roll 3 passives such as Adrenaline III, Iron Guard II, and Field Repair I); each reroll costs 2,500 Credits or 50 Tickets. Progress Contracts and farm Credits quickly by repeating Hard Kaiju Duel missions.",
            "link_label": "Read the Contracts & Mythics Guide",
            "link_url": f"/{SLUG}/contracts-and-mythics/",
        },
        {
            "q": "How do you survive Leatherback's EMP attack?",
            "a": f"Leatherback triggers a Systems Offline EMP burst that disables vulnerable digital frames for 4.2 seconds. Bring one of the {nuclear_count} Nuclear-powered Jaegers such as Cherno Alpha or Gipsy Danger, or disengage before the dorsal EMP flash fires.",
            "link_label": "Filter all Nuclear Jaegers in the Database",
            "link_url": f"/{SLUG}/jaegers/?power=Nuclear#jaeger-table",
        },
        {
            "q": "Where is the official Full Metal Kaiju Hunters 2 Discord, and are scripts safe?",
            "a": "The official community hub is hosted by Tragic Works at discord.gg/tragicworks for Alpha patch notes and future code drops. Avoid third-party exploit scripts, as Roblox anti-cheat and developer moderation ban accounts using unauthorized executors.",
            "link_label": "View Official Channels & Code Tracker",
            "link_url": f"/{SLUG}/codes/#official-channels",
        },
    ]


def breadcrumb_ld(pages_data: dict, page_name: str, page_url: str) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": pages_data["game"], "item": f"https://monstersurvivors.plus{pages_data['hub_url']}"},
            {"@type": "ListItem", "position": 2, "name": page_name, "item": f"https://monstersurvivors.plus{page_url}"},
        ],
    }


def faq_ld(items: list[dict]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": it["q"],
                "acceptedAnswer": {"@type": "Answer", "text": it["a"]},
            }
            for it in items
        ],
    }


def render_head(
    pages_data: dict,
    title: str,
    description: str,
    canonical_path: str,
    og_image: str,
    is_hub: bool,
    include_ads: bool,
    json_ld_blocks: list[dict],
) -> str:
    canonical_url = f"https://monstersurvivors.plus{canonical_path}"
    og_img_url = f"https://monstersurvivors.plus{og_image}"
    theme_href = asset_ver(f"/assets/{SLUG}/theme.css")
    hub_link = f'\n  <link rel="stylesheet" href="{asset_ver(f"/assets/{SLUG}/hub.css")}">' if is_hub else ""
    ads_block = (
        f'\n  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>'
        if include_ads
        else ""
    )
    ld_html = "\n".join(
        f'  <script type="application/ld+json">{safe_json_ld(b)}</script>'
        for b in json_ld_blocks
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}">
  <link rel="canonical" href="{canonical_url}">
  <meta name="robots" content="index, follow">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(description)}">
  <meta property="og:url" content="{canonical_url}">
  <meta property="og:image" content="{og_img_url}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(title)}">
  <meta name="twitter:description" content="{html.escape(description)}">
  <meta name="twitter:image" content="{og_img_url}">
  <link rel="icon" href="/favicon.ico" sizes="any">
  <link rel="stylesheet" href="{theme_href}">{hub_link}
  <script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
  <script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{GA_ID}');</script>{ads_block}
{ld_html}
</head>"""


def render_header(pages_data: dict, current_url: str) -> str:
    icon_html = img_tag(f"/assets/{SLUG}/promo/icon.webp", "", "fm-brand-icon", eager=True)
    nav_links = []
    for p in pages_data["pages"]:
        if not p.get("nav"):
            continue
        curr = ' aria-current="page"' if p["url"] == current_url else ""
        nav_links.append(f'<a href="{p["url"]}"{curr}>{html.escape(p["short_title"])}</a>')
    return f"""  <a class="skip-link" href="#main-content">Skip to main content</a>
  <header class="fm-header">
    <div class="fm-header-inner">
      <a class="fm-brand" href="{pages_data['hub_url']}">
        {icon_html}
        <span class="fm-brand-text">
          <span class="fm-brand-title">{html.escape(pages_data['game'])}</span>
          <span class="fm-brand-sub">{html.escape(pages_data['brand_subtitle'])}</span>
        </span>
      </a>
      <button type="button" class="fm-menu-btn" data-fm-menu-btn aria-expanded="false" aria-controls="fm-primary-nav">Menu</button>
      <nav class="fm-nav" id="fm-primary-nav" aria-label="Full Metal Kaiju Hunters 2 navigation">
        {"".join(nav_links)}
      </nav>
    </div>
  </header>"""


def render_breadcrumb(pages_data: dict, current_label: str) -> str:
    return (
        f'<nav class="fm-breadcrumb" aria-label="Breadcrumb">'
        f'<a href="{pages_data["hub_url"]}">{html.escape(pages_data["game"])}</a>'
        f' <span aria-hidden="true">›</span> '
        f'<span>{html.escape(current_label)}</span>'
        f'</nav>'
    )


def render_faq_section(items: list[dict], heading: str = "Frequently Asked Questions") -> str:
    cards = []
    for it in items:
        more = ""
        if it.get("link_url") and it.get("link_label"):
            more = f'\n          <div class="fm-faq-more"><a href="{it["link_url"]}">{html.escape(it["link_label"])} →</a></div>'
        cards.append(
            f'        <article class="fm-faq-item">\n'
            f'          <h3>{html.escape(it["q"])}</h3>\n'
            f'          <p>{html.escape(it["a"])}</p>{more}\n'
            f'        </article>'
        )
    return (
        f'      <section id="faq">\n'
        f'        <h2>{html.escape(heading)}</h2>\n'
        f'        <div class="fm-faq-list">\n'
        + "\n".join(cards)
        + "\n        </div>\n"
        f'      </section>'
    )


def render_related(pages_data: dict, urls: list[str], jaeger_count: int) -> str:
    by_url = {p["url"]: p for p in pages_data["pages"]}
    cards = []
    for u in urls:
        p = by_url.get(u)
        if not p:
            continue
        title = fmt_n(p.get("card_title") or p.get("short_title") or p["title"], jaeger_count)
        desc = fmt_n(p.get("card_desc") or f"Return to the {pages_data['game']} tactical overview.", jaeger_count)
        thumb = img_tag(p["thumb"], "", "", eager=False)
        cards.append(
            f'          <a class="fm-related-card" href="{p["url"]}">'
            f'{thumb}'
            f'<div><strong>{html.escape(title)}</strong><span>{html.escape(desc)}</span></div>'
            f'</a>'
        )
    return (
        f'      <section class="fm-related" aria-label="Related guides">\n'
        f'        <h2>Related Full Metal Kaiju Hunters 2 Guides</h2>\n'
        f'        <div class="fm-related-grid">\n'
        + "\n".join(cards)
        + "\n        </div>\n"
        f'      </section>'
    )


def render_footer(pages_data: dict, updates: list[dict], jaeger_count: int) -> str:
    guide_links = []
    for p in pages_data["pages"]:
        if p.get("footer"):
            guide_links.append(f'<a href="{p["url"]}">{html.escape(p["short_title"])}</a>')
    upd_links = [
        f'<a href="{u["url"]}">{html.escape(fmt_short_date(u["date"]))} — {html.escape(u["title"])}</a>'
        for u in updates[:3]
    ]
    hub_js = asset_ver(f"/assets/{SLUG}/hub.js")
    tagline = fmt_n(pages_data["footer"]["tagline"], jaeger_count)
    return f"""  <footer class="site-footer" data-reg>
    <div class="footer-grid">
      <div class="footer-brand">
        <strong>{html.escape(pages_data['game'])} Hub</strong>
        <p>{html.escape(tagline)}</p>
        <p>{html.escape(pages_data['footer']['disclaimer'])}</p>
      </div>
      <div class="footer-col">
        <h2>Core Guides</h2>
        {"".join(guide_links)}
      </div>
      <div class="footer-col">
        <h2>Latest Updates</h2>
        {"".join(upd_links)}
        <p class="footer-version">{html.escape(pages_data['version_label'])}</p>
      </div>
      <div class="footer-col">
        <h2>Official Links</h2>
        <a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Roblox Experience (Place 822864576)</a>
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
    jaeger_count = len(jaegers)
    nuclear_count = sum(1 for j in jaegers if j["power_group"] == "Nuclear")
    s_tier = [j for j in jaegers if j["tier"] == "S"]
    strip_picks = jaegers[:6]

    snap = pages_data["platform_snapshot"]
    code_lbl = active_code_count_label(active_codes)
    state_ymd = status_day_str(codes_data["updated"], as_of)

    title = pages_data["pages"][0]["title"]
    desc = (
        f"Full Metal Kaiju Hunters 2 guide: {code_lbl}, {jaeger_count}-Jaeger tier list & database, "
        "Garrison Mythic rerolls, and verified PC/Mobile controls."
    )
    faq_items = dynamic_hub_faq(pages_data, active_codes, codes_data["updated"], as_of, jaeger_count, nuclear_count)
    ld_blocks = [
        {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": title,
            "description": desc,
            "url": f"https://monstersurvivors.plus/{SLUG}/",
        },
        faq_ld(faq_items),
    ]
    head = render_head(pages_data, title, desc, f"/{SLUG}/", f"/assets/{SLUG}/promo/hero.webp", True, True, ld_blocks)

    hero_main = img_tag(f"/assets/{SLUG}/promo/hero.webp", "Striker Eureka seen through green night-vision optics in Full Metal Kaiju Hunters 2", "", eager=True)
    hero_sub_1 = img_tag(f"/assets/{SLUG}/promo/hero-tacit.webp", "Tacit Ronin Mark I blade Jaeger in storm lighting", "", eager=False)
    hero_sub_2 = img_tag(f"/assets/{SLUG}/promo/hero-ajax.webp", "November Ajax Mark VI blue armored Jaeger", "", eager=False)

    strip_html = []
    for j in strip_picks:
        strip_html.append(
            f'<a class="fm-jaeger-pill" href="/{SLUG}/jaegers/?jaeger={j["slug"]}#jaeger-table">'
            f'{img_tag(j["icon"], "", "", eager=True)}'
            f'<span class="fm-jaeger-pill-text"><strong>{html.escape(j["name"])}</strong><span>{html.escape(j["mark"])} · {html.escape(j["tier"])}-Tier</span></span>'
            f'</a>'
        )

    cards_sorted = sorted([p for p in pages_data["pages"] if p.get("card")], key=lambda x: x.get("card_order", 99))
    lead_cards = [p for p in cards_sorted if p.get("card_featured")]
    stack_cards = [p for p in cards_sorted if not p.get("card_featured")]

    lead_html = []
    for p in lead_cards:
        lead_html.append(
            f'<a class="fm-lead-card" href="{p["url"]}">'
            f'{img_tag(p["thumb"], "", "", eager=False)}'
            f'<div><span class="fm-badge fm-badge-s">{html.escape(p["short_title"])}</span><h3>{html.escape(fmt_n(p["card_title"], jaeger_count))}</h3><p>{html.escape(fmt_n(p["card_desc"], jaeger_count))}</p></div>'
            f'</a>'
        )

    stack_html = []
    for p in stack_cards:
        desc_line = fmt_n(p["card_desc"], jaeger_count)
        if p["slug"] == "codes":
            desc_line = f"{code_lbl.capitalize()} as of {fmt_short_date(state_ymd)} (Place 822864576), official Discord tracker, and fastest Credit/Ticket routes."
        stack_html.append(
            f'<a class="fm-stack-card" href="{p["url"]}">'
            f'{img_tag(p["thumb"], "", "", eager=False)}'
            f'<div><h3>{html.escape(fmt_n(p["card_title"], jaeger_count))}</h3><p>{html.escape(desc_line)}</p></div>'
            f'</a>'
        )
    for ex in pages_data.get("extra_hub_cards", []):
        ex_desc = ex["desc"]
        if "Nuclear" in ex["title"]:
            ex_desc = f"Filter directly to all {nuclear_count} Nuclear Jaegers built to resist Leatherback's 4.2s EMP offline window."
        stack_html.append(
            f'<a class="fm-stack-card" href="{ex["url"]}">'
            f'{img_tag(ex["thumb"], "", "", eager=False)}'
            f'<div><h3>{html.escape(ex["title"])}</h3><p>{html.escape(ex_desc)}</p></div>'
            f'</a>'
        )

    s_preview_rows = []
    for j in s_tier:
        s_preview_rows.append(
            f'<div class="fm-preview-row">'
            f'<div class="fm-preview-left">{img_tag(j["icon"], "", "", eager=False)}'
            f'<div><a href="/{SLUG}/jaegers/?jaeger={j["slug"]}#jaeger-table">{html.escape(j["name"])}</a>'
            f'<small>{html.escape(j["mark"])} · {html.escape(j["power_source"])} · {html.escape(j["role"])}</small></div></div>'
            f'<span class="fm-badge fm-badge-s">S-Tier</span>'
            f'</div>'
        )

    upd_items = "".join(
        f'<li><span class="fm-update-date">{html.escape(u["date"])}</span>'
        f'<a href="{u["url"]}">{html.escape(u["title"])}</a></li>'
        for u in updates
    )

    return f"""{head}
<body class="fmkh2-theme fmkh2-hub" data-format="hub">
{render_header(pages_data, f"/{SLUG}/")}
  <main id="main-content" class="fm-hub-main">
    <section class="fm-hero-band">
      <div class="fm-wrap fm-hero-grid">
        <div class="fm-hero-copy">
          <div class="fm-telemetry">
            <span class="fm-pill-live">Roblox Alpha · Live</span>
            <span class="fm-pill-meta">Updated {html.escape(pages_data['updated'])}</span>
            <span class="fm-pill-unofficial">Unofficial Hub</span>
          </div>
          <h1>Full Metal Kaiju Hunters 2 Guide &amp; Wiki</h1>
          <p class="fm-hero-lead">Verified {jaeger_count}-Jaeger tier list and stats database, live Alpha code check ({html.escape(code_lbl)}), Garrison Mythic co-pilot reroll costs, and real PC/Mobile HUD controls for Place <code>822864576</code>.</p>
          <div class="fm-hero-metrics">
            <div class="fm-metric-cell"><span class="fm-metric-val">{jaeger_count} Jaegers</span><span class="fm-metric-lbl">{len(s_tier)} S-Tier · {nuclear_count} Nuclear</span></div>
            <div class="fm-metric-cell"><span class="fm-metric-val">{html.escape(code_lbl.title())}</span><span class="fm-metric-lbl">Alpha · Place 822864576</span></div>
            <div class="fm-metric-cell"><span class="fm-metric-val">{snap['max_players']}-Player</span><span class="fm-metric-lbl">{snap['approval_pct']:.0f}% Approval · Alpha</span></div>
          </div>
          <div class="fm-hero-actions">
            <a class="fm-btn fm-btn-primary" href="/{SLUG}/tier-list/">View Jaeger Tier List</a>
            <a class="fm-btn fm-btn-secondary" href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Play on Roblox</a>
          </div>
        </div>
        <div class="fm-hero-visual">
          <div class="fm-hero-main-shot">{hero_main}</div>
          <div class="fm-hero-sub-row">
            <div class="fm-hero-sub-card">{hero_sub_1}</div>
            <div class="fm-hero-sub-card">{hero_sub_2}</div>
          </div>
        </div>
      </div>
    </section>

    <section class="fm-jaeger-strip-band" aria-label="Popular Jaegers quick jump">
      <div class="fm-wrap">
        <div class="fm-strip-head">
          <span class="fm-strip-label">Direct Jaeger Profiles</span>
          <a class="fm-strip-all" href="/{SLUG}/jaegers/">Filter all {jaeger_count} Jaegers →</a>
        </div>
        <div class="fm-jaeger-strip" data-hub-entries>
          {"".join(strip_html)}
        </div>
      </div>
    </section>

    <section class="fm-section">
      <div class="fm-wrap">
        <div class="fm-section-head">
          <h2>Shatterdome Tactical Guides</h2>
          <p>Start with the exact system you need: rankings, mech database, codes, Mythic co-pilots, or combat controls.</p>
        </div>
        <div class="fm-deck-grid" data-hub-entries>
          <div class="fm-deck-leads">
            {"".join(lead_html)}
          </div>
          <div class="fm-deck-stack">
            {"".join(stack_html)}
          </div>
        </div>
      </div>
    </section>

    <section class="fm-section fm-section-alt" id="latest-updates">
      <div class="fm-wrap fm-intel-grid">
        <div class="fm-intel-box">
          <h2>Current S-Tier Jaeger Snapshot ({len(s_tier)} Meta Picks)</h2>
          <div class="fm-preview-list">
            {"".join(s_preview_rows)}
          </div>
          <p style="margin:0.85rem 0 0;"><a href="/{SLUG}/tier-list/">Compare all {jaeger_count} Jaegers across S, A, B, and C tiers →</a></p>
        </div>
        <div class="fm-intel-box">
          <h2>Latest Alpha Updates &amp; Checks</h2>
          <ul class="fm-update-list">
            {upd_items}
          </ul>
          <p style="margin:0.85rem 0 0;font-size:0.88rem;color:var(--fm-muted);">Roblox Place <code>822864576</code> · Creator <strong>{html.escape(snap['creator'])}</strong> · Official <a href="{pages_data['official_discord_url']}" target="_blank" rel="noopener noreferrer">Tragic Works Discord</a>.</p>
        </div>
      </div>
    </section>

    <section class="fm-section">
      <div class="fm-wrap">
        <div class="fm-section-head">
          <h2>Browse Full Metal Kaiju Hunters 2 by System</h2>
          <p>Every guide in this hub is built from verified Roblox API metadata and live December 2026 Alpha gameplay.</p>
        </div>
        <div class="fm-group-grid">
          <div class="fm-group-card">
            <h3>Jaegers &amp; Meta</h3>
            <p>Compare Mark I–VII frames, Nuclear vs. Digital cores, and upgraded combat samples.</p>
            <ul>
              <li><a href="/{SLUG}/tier-list/">Jaeger Tier List (S to C)</a></li>
              <li><a href="/{SLUG}/jaegers/">All {jaeger_count} Jaegers Filterable Database</a></li>
              <li><a href="/{SLUG}/jaegers/?power=Nuclear#jaeger-table">Nuclear &amp; EMP-Safe Frames ({nuclear_count})</a></li>
            </ul>
          </div>
          <div class="fm-group-card">
            <h3>Economy, Codes &amp; Crew</h3>
            <p>Track Alpha code drops, Garrison Mythic rerolls, and fast solo Credit farming.</p>
            <ul>
              <li><a href="/{SLUG}/codes/">FMKH 2 Codes ({html.escape(code_lbl)})</a></li>
              <li><a href="/{SLUG}/contracts-and-mythics/">Contracts, Garrison Mythics &amp; Cash Farm</a></li>
              <li><a href="/{SLUG}/contracts-and-mythics/#passives">8 Verified Co-Pilot Passives</a></li>
            </ul>
          </div>
          <div class="fm-group-card">
            <h3>Combat, Upgrades &amp; Bosses</h3>
            <p>Master PC/Mobile HUD controls, 48-point Mastery sliders, and Cat IV/V boss counters.</p>
            <ul>
              <li><a href="/{SLUG}/controls-and-beginner-guide/">PC &amp; Mobile Controls + First 30 Minutes</a></li>
              <li><a href="/{SLUG}/controls-and-beginner-guide/#upgrades">Upgrade Tree &amp; 8 Mastery Stats</a></li>
              <li><a href="/{SLUG}/controls-and-beginner-guide/#bosses">Leatherback EMP &amp; Otachi Counters</a></li>
            </ul>
          </div>
        </div>
      </div>
    </section>

    <section class="fm-section fm-section-alt">
      <div class="fm-wrap">
{render_faq_section(faq_items, "Full Metal Kaiju Hunters 2 FAQ")}
      </div>
    </section>
  </main>
{render_footer(pages_data, updates, jaeger_count)}"""


def build_codes_page(
    pages_data: dict,
    codes_data: dict,
    active_codes: list[dict],
    expired_codes: list[dict],
    review_due: list[str],
    as_of: dt.datetime,
    updates: list[dict],
    jaeger_count: int,
) -> str:
    n = len(active_codes)
    code_lbl = active_code_count_label(active_codes)
    state_ymd = status_day_str(codes_data["updated"], as_of)
    state_long = fmt_long_date(state_ymd)
    checked_long = fmt_long_date(codes_data["updated"])

    title = pages_data["pages"][3]["title"]
    desc = (
        f"Full Metal Kaiju Hunters 2 codes ({code_lbl}, {fmt_short_date(state_ymd)}): Place 822864576 status, "
        "official Discord tracker, and fastest Credit farming."
    )

    if n == 0:
        table_rows = (
            '            <tr>'
            '<td colspan="4"><strong>No active codes are currently listed</strong> in the public Roblox experience description '
            f'(<code>Place 822864576</code>, description: <code>alpha</code>) or Tragic Works group as of {html.escape(state_long)}.</td>'
            '</tr>'
        )
        answer_text = (
            f"There are currently <strong>{html.escape(code_lbl)}</strong> for Full Metal Kaiju Hunters 2 on Roblox "
            f"(status date: {html.escape(state_long)}; last verified {html.escape(checked_long)}). "
            "Because the game is in early Alpha, currency comes from repeating <strong>Hard Kaiju Duel</strong> missions rather than promo codes."
        )
    else:
        rows_list = []
        for c in active_codes:
            rows_list.append(
                f'            <tr>'
                f'<td><code data-code-text>{html.escape(c["code"])}</code></td>'
                f'<td>{html.escape(c.get("reward_summary", "Free reward"))}</td>'
                f'<td>{html.escape(c.get("added", state_ymd))}</td>'
                f'<td><button type="button" class="fm-copy-btn" data-copy-code="{html.escape(c["code"])}">Copy</button></td>'
                f'</tr>'
            )
        table_rows = "\n".join(rows_list)
        answer_text = (
            f"<strong>{html.escape(code_lbl.capitalize())}</strong> listed by the developer for Full Metal Kaiju Hunters 2 "
            f"(status date: {html.escape(state_long)}; verified {html.escape(checked_long)}). Use the Copy buttons below."
        )

    review_banner = ""
    if review_due:
        review_banner = (
            f'      <div class="fm-notice"><strong>Re-verification notice:</strong> Scheduled review date '
            f'({html.escape(", ".join(review_due))}) has passed. Confirm the live Roblox description or official Discord before relying on zero-code status.</div>'
        )

    expired_rows = ""
    if expired_codes:
        exp_list = "".join(
            f'<tr><td><code>{html.escape(e["code"])}</code></td><td>{html.escape(e.get("previous_reward", "—"))}</td><td>{html.escape(e.get("status", "Expired"))}</td></tr>'
            for e in expired_codes
        )
    else:
        exp_list = '<tr><td colspan="3">No retired promo codes have been archived during the December 2026 Alpha phase yet.</td></tr>'
    expired_rows = exp_list

    cross_rows = "".join(
        f'<tr><td><code>{html.escape(w["code"])}</code></td><td>{html.escape(w["actual_game"])}</td><td>{html.escape(w["why_fails"])}</td></tr>'
        for w in codes_data.get("cross_game_warnings", [])
    )

    faq_items = [
        {
            "q": "Are there any working Full Metal Kaiju Hunters 2 codes right now?",
            "a": f"As of {state_long}, {code_lbl} are published in the public Roblox description or Tragic Works group for Place 822864576.",
        },
        {
            "q": "Where will new Full Metal Kaiju Hunters 2 codes be posted first?",
            "a": "Milestone and update codes are posted first in the official Tragic Works Discord server (discord.gg/tragicworks) and the Roblox experience description box.",
        },
        {
            "q": "How do I earn Credits and Tickets quickly without codes?",
            "a": "Open MISSIONS, pick a 1-Jaeger KAIJU DUEL contract such as Knifehead, and clear it repeatedly on Hard difficulty. Spend Credits or 50 Tickets per reroll in STORE > GARRISON once your primary Jaeger is upgraded.",
        },
    ]

    ld_blocks = [breadcrumb_ld(pages_data, "Codes", f"/{SLUG}/codes/"), faq_ld(faq_items)]
    head = render_head(pages_data, title, desc, f"/{SLUG}/codes/", f"/assets/{SLUG}/frames/duel-cash-route.webp", False, True, ld_blocks)

    fig_duel = img_tag(f"/assets/{SLUG}/frames/duel-cash-route.webp", "Full Metal Kaiju Hunters 2 Kaiju Duel briefing showing Credits, Tokens, and Tickets currencies at top right", "", eager=False)
    fig_garrison = img_tag(f"/assets/{SLUG}/frames/garrison-mythic-reroll.webp", "STORE > GARRISON interface showing Credits and 50 Tickets reroll costs", "", eager=False)

    if n == 0:
        free_currency_intro = (
            "While Alpha has no active promo codes, you can steadily stockpile all three top-right currencies "
            "(<strong>Credits</strong>, <strong>Upgrade/Mastery Tokens</strong>, and <strong>Tickets</strong>) through two reliable loops:"
        )
    else:
        free_currency_intro = (
            f"Beyond redeeming the {n} active promo code(s) listed above, your fastest repeatable income for "
            "<strong>Credits</strong>, <strong>Upgrade/Mastery Tokens</strong>, and <strong>Tickets</strong> comes from two reliable loops:"
        )

    return f"""{head}
<body class="fmkh2-theme fmkh2-guide" data-format="codes">
{render_header(pages_data, f"/{SLUG}/codes/")}
  <main id="main-content" class="fm-guide-main">
    <div class="fm-wrap fm-article">
      {render_breadcrumb(pages_data, "Codes")}
      <div class="fm-page-head">
        <h1>Full Metal Kaiju Hunters 2 Codes ({html.escape(fmt_short_date(state_ymd))})</h1>
        <p class="fm-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(codes_data['updated'])} · Roblox Alpha</p>
      </div>

      <div class="fm-answer">
        <p>{answer_text}</p>
      </div>
      {review_banner}

      <p class="fm-count-bar">{html.escape(code_lbl)} · Place 822864576 Alpha tracker</p>
      <div class="fm-table-wrap">
        <table class="fm-table">
          <thead>
            <tr><th>Code</th><th>Reward</th><th>Added</th><th>Copy</th></tr>
          </thead>
          <tbody>
{table_rows}
          </tbody>
        </table>
      </div>

      <nav class="fm-toc" aria-label="On this page">
        <a href="#how-to-redeem">How to Check &amp; Redeem</a>
        <a href="#free-currency">Fastest Free Credits</a>
        <a href="#expired">Expired &amp; Wrong-Game Codes</a>
        <a href="#official-channels">Official Code Channels</a>
        <a href="#faq">FAQ</a>
      </nav>

      <h2 id="how-to-redeem">How to Check &amp; Redeem Codes When Released</h2>
      <ol class="fm-steps">
        <li>Launch the verified experience at <a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Full Metal Kaiju Hunters 2 on Roblox (Place 822864576)</a>.</li>
        <li>Inspect the top navigation bar (<code>JAEGER BAY</code>, <code>MISSIONS</code>, <code>CONTRACTS</code>, <code>STORE</code>, <code>BARRACKS</code>, <code>SHATTERDOME</code>) alongside the top-right <code>QUESTS</code> and <code>SETTINGS</code> buttons.</li>
        <li>When Jordans_Tragedy activates a promo code input box in a future Alpha or Beta patch, enter the exact case-sensitive string and claim your Credits, Mastery Tokens, or Tickets immediately.</li>
      </ol>

      <h2 id="free-currency">Best Free Credit &amp; Ticket Alternatives Right Now</h2>
      <p>{free_currency_intro}</p>
      <ul>
        <li><strong>Hard Kaiju Duel Farming:</strong> Open <code>MISSIONS</code>, choose a <code>1 Jaeger Drop Team</code> Kaiju Duel (such as Knifehead), and set difficulty to <strong>Hard</strong> for the fastest solo clear-to-payout cycle.</li>
        <li><strong>Quests &amp; Contracts:</strong> Always check the top-right <code>QUESTS</code> button and the <code>CONTRACTS</code> menu before deploying so mission kills progress multiple payouts at once. See our full <a href="/{SLUG}/contracts-and-mythics/">Contracts &amp; Mythics Farming Guide</a>.</li>
      </ul>
      <figure class="fm-figure">
        {fig_duel}
        <figcaption>Kaiju Duel briefing screen displaying the three in-game currencies (Credits, Tokens, and Tickets) in the upper-right bar.</figcaption>
      </figure>
      <figure class="fm-figure">
        {fig_garrison}
        <figcaption>Credits (2,500) and Tickets (50) earned from missions fund Garrison co-pilot rerolls for Legendary and Mythic passives.</figcaption>
      </figure>

      <h2 id="expired">Expired Codes &amp; Common Wrong-Game Codes</h2>
      <div class="fm-table-wrap">
        <table class="fm-table">
          <thead><tr><th>Code</th><th>Previous Reward</th><th>Status</th></tr></thead>
          <tbody>{expired_rows}</tbody>
        </table>
      </div>
      <h3>Codes From Other Roblox Kaiju Games (Do Not Work Here)</h3>
      <div class="fm-table-wrap">
        <table class="fm-table">
          <thead><tr><th>Code</th><th>Actual Game</th><th>Why It Fails in FMKH 2</th></tr></thead>
          <tbody>{cross_rows}</tbody>
        </table>
      </div>

      <h2 id="official-channels">Where New FMKH 2 Codes Are Posted</h2>
      <p>New Alpha milestone announcements and patch notes are posted directly in the <a href="{pages_data['official_discord_url']}" target="_blank" rel="noopener noreferrer">official Tragic Works Discord server</a>. Avoid third-party "code generators" or Roblox executor scripts.</p>

{render_faq_section(faq_items)}
{render_related(pages_data, pages_data["pages"][3]["related"], jaeger_count)}
    </div>
  </main>
{render_footer(pages_data, updates, jaeger_count)}"""


def build_tier_list_page(pages_data: dict, jaegers_data: dict, updates: list[dict]) -> str:
    jaegers = jaegers_data["jaegers"]
    n = len(jaegers)
    by_tier = {"S": [], "A": [], "B": [], "C": []}
    for j in jaegers:
        by_tier[j["tier"]].append(j)

    title = pages_data["pages"][1]["title"]
    desc = (
        f"Full Metal Kaiju Hunters 2 Tier List for all {n} verified Jaegers (S to C): "
        "Striker Eureka, Crimson Typhoon, Cherno Alpha, Apex, and best starters."
    )

    tier_rows_html = []
    for t in ("S", "A", "B", "C"):
        chips = []
        for j in by_tier[t]:
            chips.append(
                f'<a class="fm-tier-chip" href="#rank-{j["slug"]}">'
                f'{img_tag(j["icon"], "", "", eager=(t in {"S", "A"}))}'
                f'<span>{html.escape(j["name"])}</span>'
                f'</a>'
            )
        tier_rows_html.append(
            f'        <div class="fm-tier-row">\n'
            f'          <div class="fm-tier-label fm-tier-{t.lower()}">{t}</div>\n'
            f'          <div class="fm-tier-items">{"".join(chips)}</div>\n'
            f'        </div>'
        )

    breakdown_blocks = []
    tier_desc = {
        "S": "Endgame solo carries and top squad anchors for Hard/Extreme missions, Leatherback EMP fights, and Cat V Slattern raids.",
        "A": "Strong Mark III–VII specialists that clear all Alpha content reliably with slightly tighter execution or narrower utility.",
        "B": "Best early progression and Supply-shop frames—ideal for building your Credit reserve before endgame contracts.",
        "C": "Early Mark I Supply-shop frames outclassed in durability or DPS ceiling once Cherno Alpha and Striker Eureka are unlocked.",
    }
    for t in ("S", "A", "B", "C"):
        cards = []
        for j in by_tier[t]:
            stat_pills = []
            if j["sample_hull"] is not None:
                stat_pills.append(f'<span class="fm-stat-pill">Sample Hull: {j["sample_hull"]}</span>')
            if j["sample_guard"] is not None:
                stat_pills.append(f'<span class="fm-stat-pill">Sample Guard: {j["sample_guard"]}</span>')
            if j["sample_speed_mph"] is not None:
                stat_pills.append(f'<span class="fm-stat-pill">Sample Speed: {j["sample_speed_mph"]} MPH</span>')
            stat_strip = f'<div class="fm-stat-strip">{"".join(stat_pills)}</div>' if stat_pills else ""
            cards.append(
                f'        <article class="fm-profile-card" id="rank-{j["slug"]}">\n'
                f'          <div class="fm-profile-head">\n'
                f'            {img_tag(j["icon"], "", "", eager=False)}\n'
                f'            <div>\n'
                f'              <h3>{html.escape(j["name"])}</h3>\n'
                f'              <div class="fm-profile-meta"><span class="fm-badge fm-badge-{t.lower()}">{t}-Tier</span><span class="fm-badge">{html.escape(j["mark"])}</span><span class="fm-badge">{html.escape(j["power_source"])}</span></div>\n'
                f'            </div>\n'
                f'          </div>\n'
                f'          {stat_strip}\n'
                f'          <p><strong>Why it ranks {t}:</strong> {html.escape(j["summary"])}</p>\n'
                f'          <p><strong>Trade-off:</strong> {html.escape(j["tradeoff"])} <a href="/{SLUG}/jaegers/?jaeger={j["slug"]}#jaeger-table">Full profile →</a></p>\n'
                f'        </article>'
            )
        breakdown_blocks.append(
            f'      <h2 id="tier-{t.lower()}">{t}-Tier Jaegers ({len(by_tier[t])})</h2>\n'
            f'      <p>{html.escape(tier_desc[t])}</p>\n'
            f'      <div class="fm-profile-grid">\n'
            + "\n".join(cards)
            + "\n      </div>"
        )

    faq_items = [
        {
            "q": "Which Jaeger is the best overall in Full Metal Kaiju Hunters 2?",
            "a": "Striker Eureka and Crimson Typhoon share the highest endgame damage ceiling for solo Extreme clears when upgraded, while Cherno Alpha is the strongest frontline tank thanks to its Nuclear reactor and massive upgraded Guard and Hull pool.",
        },
        {
            "q": "What is the best starter Jaeger in FMKH 2?",
            "a": "Brawler Yukon is the safest early pick because its homing missiles and straightforward melee strings clear early Kaiju Duels reliably while you grind Credits for Supply and Contract frames.",
        },
        {
            "q": "Why does Crimson Typhoon scale so well late-game?",
            "a": "Crimson Typhoon mounts two co-pilot slots alongside your main pilot and features an 18-node Upgrade Tree (including Saw Claws), allowing you to stack double Legendary or Mythic passives and reach 245 MPH in upgraded gameplay samples.",
        },
    ]

    ld_blocks = [breadcrumb_ld(pages_data, "Tier List", f"/{SLUG}/tier-list/"), faq_ld(faq_items)]
    head = render_head(pages_data, title, desc, f"/{SLUG}/tier-list/", f"/assets/{SLUG}/frames/cherno-knifehead-duel.webp", False, True, ld_blocks)

    fig_cherno = img_tag(f"/assets/{SLUG}/frames/cherno-knifehead-duel.webp", "Cherno Alpha brawling Knifehead in coastal arena with live PC HUD", "", eager=False)
    fig_apex = img_tag(f"/assets/{SLUG}/frames/apex-red-hud.webp", "Apex Jaeger-Kaiju hybrid displaying crimson HUD bars and top-right threat radar", "", eager=False)

    return f"""{head}
<body class="fmkh2-theme fmkh2-guide" data-format="tier">
{render_header(pages_data, f"/{SLUG}/tier-list/")}
  <main id="main-content" class="fm-guide-main">
    <div class="fm-wrap fm-article">
      {render_breadcrumb(pages_data, "Tier List")}
      <div class="fm-page-head">
        <h1>Full Metal Kaiju Hunters 2 Tier List — Best Jaeger Picks</h1>
        <p class="fm-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(pages_data['updated'])} · {html.escape(jaegers_data['version_tag'])} · Community-Reported Rankings · ranked for Solo Extreme, Boss Raids &amp; Progression</p>
      </div>

      <div class="fm-answer">
        <p><strong>Top picks across all {n} verified Jaegers:</strong> <strong>Striker Eureka</strong> (burst DPS), <strong>Crimson Typhoon</strong> (2 co-pilots), <strong>Cherno Alpha</strong> (EMP-safe tank), and <strong>Apex</strong> (solo agility); start with <strong>Brawler Yukon</strong>.</p>
      </div>

      <div class="tier-grid" aria-label="Full Metal Kaiju Hunters 2 Jaeger Tier List">
{chr(10).join(tier_rows_html)}
      </div>

      <h2 id="best-by-goal">Best Jaeger by Mission Goal</h2>
      <nav class="fm-toc" aria-label="On this page">
        <a href="#best-by-goal">Best by Goal</a>
        <a href="#tier-s">S-Tier ({len(by_tier['S'])})</a>
        <a href="#tier-a">A-Tier ({len(by_tier['A'])})</a>
        <a href="#tier-b">B-Tier ({len(by_tier['B'])})</a>
        <a href="#tier-c">C-Tier ({len(by_tier['C'])})</a>
        <a href="#faq">FAQ</a>
      </nav>
      <p>Rankings combine December 2026 solo Extreme gameplay footage and community tier consensus. Pick according to the mission in front of you rather than tier letter alone:</p>
      <div class="fm-table-wrap">
        <table class="fm-table">
          <thead><tr><th>Goal</th><th>Best Picks</th><th>Why They Win</th><th>Main Trade-Off</th></tr></thead>
          <tbody>
            <tr><td><strong>Best Starter &amp; Cash Farm</strong></td><td><a href="#rank-brawler-yukon">Brawler Yukon</a></td><td>Homing missiles + forgiving melee strings clear Hard Kaiju Duels early.</td><td>Slower clear time in Extreme multi-Kaiju waves.</td></tr>
            <tr><td><strong>Solo Extreme Clears</strong></td><td><a href="#rank-crimson-typhoon">Crimson Typhoon</a>, <a href="#rank-striker-eureka">Striker Eureka</a></td><td>18-node Saw Claws + 2 co-pilot slots, or 3-weapon Chest Cannon burst.</td><td>Need full Upgrade Tree / Mastery investment first.</td></tr>
            <tr><td><strong>Leatherback EMP Counter</strong></td><td><a href="#rank-cherno-alpha">Cherno Alpha</a>, <a href="#rank-gipsy-danger">Gipsy Danger</a></td><td>Nuclear reactors + Cherno's 1,850 Hull / 1,000 Guard upgraded tank ceiling.</td><td>Lower sprint speed (112 MPH sample on Cherno) vs. flyers.</td></tr>
            <tr><td><strong>High-Skill Solo Agility</strong></td><td><a href="#rank-apex">Apex</a>, <a href="#rank-saber-athena">Saber Athena</a></td><td>Fastest dash spacing and parry/counter windows; Apex carries a custom crimson radar HUD.</td><td>Punishes missed dodges harshly.</td></tr>
            <tr><td><strong>4-Jaeger Squad Support</strong></td><td><a href="#rank-november-ajax">November Ajax</a>, <a href="#rank-coyote-tango">Coyote Tango</a></td><td>Stun/taser control setups or shoulder mortar artillery behind frontline tanks.</td><td>Lower solo boss DPS; net control weakens on Slattern.</td></tr>
          </tbody>
        </table>
      </div>

      <figure class="fm-figure">
        {fig_cherno}
        <figcaption>Cherno Alpha trading heavy blows with Knifehead—nuclear power and a 1,000-Guard upgraded ceiling make it the safest frontline anchor.</figcaption>
      </figure>

{chr(10).join(breakdown_blocks)}

      <figure class="fm-figure">
        {fig_apex}
        <figcaption>Apex features a unique crimson HUD and top-right threat radar built around high-speed solo flanking.</figcaption>
      </figure>

      <h2>Alpha Patch Notes &amp; Balance Context</h2>
      <p>Full Metal Kaiju Hunters 2 is actively patched in Alpha (latest Roblox update: <strong>{html.escape(fmt_long_date(pages_data['platform_snapshot']['last_updated']))}</strong>). Recent Crimson Typhoon updates pushed its 18-node tree and parry reliability into S-tier, while Leatherback's 4.2-second EMP shutdown raised the practical value of Nuclear Jaegers like Cherno Alpha and Gipsy Danger.</p>

{render_faq_section(faq_items)}
{render_related(pages_data, pages_data["pages"][1]["related"], n)}
    </div>
  </main>
{render_footer(pages_data, updates, n)}"""


def build_jaegers_page(pages_data: dict, jaegers_data: dict, updates: list[dict]) -> str:
    jaegers = jaegers_data["jaegers"]
    n = len(jaegers)
    nuclear_n = sum(1 for j in jaegers if j["power_group"] == "Nuclear")

    title = fmt_n(pages_data["pages"][2]["title"], n)
    desc = (
        f"Searchable FMKH 2 Jaegers database of all {n} verified mechs: "
        "Striker Eureka, Apex, Cherno Alpha, Gipsy Danger, Crimson Typhoon, and Saber Athena."
    )

    rows_html = []
    cards_html = []
    for j in jaegers:
        sample_cell = (
            f"Hull {j['sample_hull']} / Guard {j['sample_guard']} / {j['sample_speed_mph']} MPH (upgraded sample)"
            if j["sample_hull"] is not None
            else "Varies by Mastery (0–48 pts)"
        )
        rows_html.append(
            f'            <tr data-slug="{j["slug"]}" data-name="{html.escape(j["name"])}" '
            f'data-tier="{j["tier"]}" data-tier-rank="{j["tier_rank"]}" '
            f'data-mark-num="{j["mark_num"]}" data-power="{html.escape(j["power_group"])}" '
            f'data-weapons="{html.escape(" | ".join(j["weapons"]))}">\n'
            f'              <td><a class="fm-entity-cell" href="#profile-{j["slug"]}">{img_tag(j["icon"], "", "fm-cell-icon", eager=False)}<span>{html.escape(j["name"])}</span></a></td>\n'
            f'              <td><span class="fm-badge fm-badge-{j["tier"].lower()}">{j["tier"]}-Tier</span></td>\n'
            f'              <td>{html.escape(j["mark"])}</td>\n'
            f'              <td>{html.escape(j["power_source"])}</td>\n'
            f'              <td>{html.escape(j["role"])}</td>\n'
            f'              <td>{html.escape(sample_cell)}</td>\n'
            f'            </tr>'
        )

        stat_pills = [
            f'<span class="fm-stat-pill">Crew: {html.escape(j["crew_slots"])}</span>',
            f'<span class="fm-stat-pill">Unlock: {html.escape(j["acquisition"])}</span>',
        ]
        if j["sample_hull"] is not None:
            stat_pills.append(f'<span class="fm-stat-pill">Sample Hull: {j["sample_hull"]}</span>')
            stat_pills.append(f'<span class="fm-stat-pill">Sample Guard: {j["sample_guard"]}</span>')
            stat_pills.append(f'<span class="fm-stat-pill">Sample Energy: {j["sample_energy"]}</span>')
            stat_pills.append(f'<span class="fm-stat-pill">Sample Speed: {j["sample_speed_mph"]} MPH</span>')

        weapons_li = "".join(f"<li>{html.escape(w)}</li>" for w in j["weapons"])
        cards_html.append(
            f'        <article class="fm-profile-card" id="profile-{j["slug"]}" data-slug="{j["slug"]}">\n'
            f'          <div class="fm-profile-head">\n'
            f'            {img_tag(j["icon"], "", "", eager=False)}\n'
            f'            <div>\n'
            f'              <h3>{html.escape(j["name"])}</h3>\n'
            f'              <div class="fm-profile-meta">'
            f'<span class="fm-badge fm-badge-{j["tier"].lower()}">{j["tier"]}-Tier</span>'
            f'<span class="fm-badge">{html.escape(j["mark"])}</span>'
            f'<span class="fm-badge">{html.escape(j["power_source"])}</span>'
            f'</div>\n'
            f'            </div>\n'
            f'          </div>\n'
            f'          <div class="fm-stat-strip">{"".join(stat_pills)}</div>\n'
            f'          <p>{html.escape(j["summary"])}</p>\n'
            f'          <p><strong>How to play:</strong> {html.escape(j["playstyle"])}</p>\n'
            f'          <p><strong>Best for:</strong> {html.escape(j["best_for"])}. <strong>Note:</strong> {html.escape(j["stats_note"])}.</p>\n'
            f'          <ul>{weapons_li}</ul>\n'
            f'        </article>'
        )

    faq_items = [
        {
            "q": f"How many Jaegers are verified in this Full Metal Kaiju Hunters 2 database?",
            "a": f"This database tracks {n} gameplay-verified Jaegers across Mark I through Mark VII plus the Apex Hybrid, including {nuclear_n} Nuclear frames, 3 Electric/Digital frames, Diesel-powered Crimson Typhoon, and Apex.",
        },
        {
            "q": "Are the Hull, Guard, and Speed numbers base level-0 stats?",
            "a": "No. Figures listed for Striker Eureka (1,064 Hull / 123 MPH), Crimson Typhoon (1,093 Hull / 245 MPH), and Cherno Alpha (1,850 Hull / 1,000 Guard / 112 MPH) are observed upgraded in-game samples with Upgrade Tree or Mastery sliders allocated.",
        },
        {
            "q": "Where do I buy Supply Jaegers versus Contract Jaegers?",
            "a": "Early Mark I units including Tacit Ronin, Romeo Blue, Horizon Brave, and Coyote Tango appear under the STORE > SUPPLY > JAEGERS tab, while late-game frames require progressing Contracts and earning Credits/Tickets.",
        },
    ]

    ld_blocks = [breadcrumb_ld(pages_data, "Jaegers Database", f"/{SLUG}/jaegers/"), faq_ld(faq_items)]
    head = render_head(pages_data, title, desc, f"/{SLUG}/jaegers/", f"/assets/{SLUG}/frames/supply-jaegers-shop.webp", False, True, ld_blocks)

    fig_supply = img_tag(f"/assets/{SLUG}/frames/supply-jaegers-shop.webp", "Full Metal Kaiju Hunters 2 Supply shop showing Tacit Ronin, Romeo Blue, Horizon Brave, Coyote Tango, Bunker Buster, and Vehicles", "", eager=False)

    return f"""{head}
<body class="fmkh2-theme fmkh2-guide" data-format="database">
{render_header(pages_data, f"/{SLUG}/jaegers/")}
  <main id="main-content" class="fm-guide-main">
    <div class="fm-wrap fm-article">
      {render_breadcrumb(pages_data, "Jaegers Database")}
      <div class="fm-page-head">
        <h1>Full Metal Kaiju Hunters 2 Jaegers — All {n} Verified Mechs</h1>
        <p class="fm-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(pages_data['updated'])} · {html.escape(jaegers_data['version_tag'])}</p>
      </div>

      <div class="fm-answer">
        <p>Filter all <strong>{n} verified Jaegers</strong> by tier, power core ({nuclear_n} Nuclear, 3 Digital, 1 Diesel, 1 Hybrid), or weapon role. Click any mech name in the table to jump directly to its full playstyle profile and observed upgraded stat sample below.</p>
      </div>

      <div class="fm-chip-row" role="group" aria-label="Filter by tier">
        <button type="button" class="fm-chip-btn is-active" data-fm-tier="All" aria-pressed="true">All Tiers ({n})</button>
        <button type="button" class="fm-chip-btn" data-fm-tier="S" aria-pressed="false">S-Tier</button>
        <button type="button" class="fm-chip-btn" data-fm-tier="A" aria-pressed="false">A-Tier</button>
        <button type="button" class="fm-chip-btn" data-fm-tier="B" aria-pressed="false">B-Tier</button>
        <button type="button" class="fm-chip-btn" data-fm-tier="C" aria-pressed="false">C-Tier</button>
      </div>

      <div class="fm-filter-bar filter-bar">
        <div class="fm-filter-field">
          <label for="fm-jaeger-search">Search Jaeger / Weapon</label>
          <input id="fm-jaeger-search" type="search" placeholder="e.g. Striker, Apex, Nuclear, Blades...">
        </div>
        <div class="fm-filter-field">
          <label for="fm-jaeger-power">Power Core</label>
          <select id="fm-jaeger-power">
            <option value="All">All Power Cores</option>
            <option value="Nuclear">Nuclear (EMP-Safe)</option>
            <option value="Digital">Electric / Digital</option>
            <option value="Diesel">Diesel</option>
            <option value="Hybrid">Jaeger-Kaiju Hybrid</option>
          </select>
        </div>
        <div class="fm-filter-field">
          <label for="fm-jaeger-sort">Sort By</label>
          <select id="fm-jaeger-sort">
            <option value="tier">Tier Rank (S → C)</option>
            <option value="mark">Mark Generation (High → Low)</option>
            <option value="name">Name (A → Z)</option>
          </select>
        </div>
        <button type="button" id="fm-jaeger-reset" class="fm-btn fm-btn-secondary">Reset</button>
      </div>

      <p id="fm-jaeger-count" class="fm-count-bar" aria-live="polite">Showing {n} of {n} verified Jaegers</p>
      <div class="fm-table-wrap">
        <table id="jaeger-table" class="fm-table">
          <thead>
            <tr>
              <th>Jaeger</th>
              <th>Tier</th>
              <th>Mark</th>
              <th>Power Core</th>
              <th>Combat Role</th>
              <th>Observed Stat Sample</th>
            </tr>
          </thead>
          <tbody>
{chr(10).join(rows_html)}
            <tr id="fm-jaeger-empty" hidden><td colspan="6">No Jaegers match your current filter. Click <strong>Reset</strong> to restore all {n} mechs.</td></tr>
          </tbody>
        </table>
      </div>

      <h2 id="supply-shop">Supply Shop vs. Contract Unlocks</h2>
      <p>The <code>STORE &gt; SUPPLY</code> menu lists early Mark I frames (<strong>Tacit Ronin</strong>, <strong>Romeo Blue</strong>, <strong>Horizon Brave</strong>, and <strong>Coyote Tango</strong>) alongside equipment such as the <strong>Bunker Buster</strong> (<code>1,500 Credits</code>) and three support vehicles (<code>1,000</code> and <code>10,000 Credits</code>). Endgame mechs like Striker Eureka, Crimson Typhoon, Cherno Alpha, Gipsy Danger, and Apex sit behind deeper progression and <a href="/{SLUG}/contracts-and-mythics/">Contracts</a>.</p>
      <figure class="fm-figure">
        {fig_supply}
        <figcaption>In-game SUPPLY shop showing Tacit Ronin, Romeo Blue, Horizon Brave, Coyote Tango, Bunker Buster (1,500 Credits), Vehicles, and the red CAT V Slattern world boss alert.</figcaption>
      </figure>

      <h2 id="profiles">All {n} Jaeger Tactical Profiles &amp; Playstyles</h2>
      <div class="fm-profile-grid">
{chr(10).join(cards_html)}
      </div>

{render_faq_section(faq_items)}
{render_related(pages_data, pages_data["pages"][2]["related"], n)}
    </div>
  </main>
{render_footer(pages_data, updates, n)}"""


def build_contracts_mythics_page(pages_data: dict, jaegers_data: dict, updates: list[dict]) -> str:
    passives = jaegers_data["copilot_passives"]
    jaeger_count = len(jaegers_data["jaegers"])
    title = pages_data["pages"][4]["title"]
    desc = (
        "FMKH 2 Contracts & Mythics guide: Garrison co-pilot rerolls (2,500 Credits / 50 Tickets), "
        "8 verified passives, and Hard Kaiju Duel farming."
    )

    passive_rows = "".join(
        f'<tr><td><strong>{html.escape(p["name"])}</strong></td><td>{html.escape(p["observed_rarity"])}</td>'
        f'<td>{html.escape(p["effect"])}</td><td>{html.escape(p["best_on"])}</td></tr>'
        for p in passives
    )

    faq_items = [
        {
            "q": "What are Mythics in Full Metal Kaiju Hunters 2 and how do you get them?",
            "a": "Mythics are the highest rarity tier of recruitable co-pilots inside STORE > GARRISON. Mythic co-pilots roll with 3 simultaneous combat passives (such as Adrenaline III, Iron Guard II, and Field Repair I) and are obtained by rerolling the 3-card Garrison pool for 2,500 Credits or 50 Tickets per roll.",
        },
        {
            "q": "How do you get Contracts and farm Credits fast?",
            "a": "Check the top-bar CONTRACTS tab and top-right QUESTS button before every run, then queue a 1-Jaeger KAIJU DUEL mission (such as Knifehead) on Hard difficulty for the fastest repeatable Credit and Ticket loop.",
        },
        {
            "q": "How much does an extra Crew Slot cost in Garrison?",
            "a": "In the STORE > GARRISON top bar, clicking + SLOT expands your crew roster (shown up to 15 slots) for 2,500 Credits per slot.",
        },
    ]

    ld_blocks = [breadcrumb_ld(pages_data, "Contracts & Mythics", f"/{SLUG}/contracts-and-mythics/"), faq_ld(faq_items)]
    head = render_head(pages_data, title, desc, f"/{SLUG}/contracts-and-mythics/", f"/assets/{SLUG}/frames/garrison-mythic-reroll.webp", False, True, ld_blocks)

    fig_garrison = img_tag(f"/assets/{SLUG}/frames/garrison-mythic-reroll.webp", "STORE > GARRISON recruit screen displaying Mythic Dominic Ramirez with 3 passives and 2,500 Credits / 50 Tickets reroll buttons", "", eager=True)
    fig_missions = img_tag(f"/assets/{SLUG}/frames/missions-globe-front.webp", "MISSIONS holographic globe showing Los Angeles, SCUD Escort, K-Day, Extermination, Kaiju Duel, and Easy-Extreme buttons", "", eager=False)
    fig_duel = img_tag(f"/assets/{SLUG}/frames/duel-cash-route.webp", "KAIJU DUEL briefing screen for 1-Jaeger Knifehead solo farming", "", eager=False)

    return f"""{head}
<body class="fmkh2-theme fmkh2-guide" data-format="location">
{render_header(pages_data, f"/{SLUG}/contracts-and-mythics/")}
  <main id="main-content" class="fm-guide-main">
    <div class="fm-wrap fm-article">
      {render_breadcrumb(pages_data, "Contracts & Mythics")}
      <div class="fm-page-head">
        <h1>FMKH 2 Contracts, Mythics &amp; Cash Farming Guide</h1>
        <p class="fm-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(pages_data['updated'])} · Roblox Alpha</p>
      </div>

      <div class="fm-answer">
        <p><strong>Direct route:</strong> Open <code>STORE &gt; GARRISON</code> to roll for <strong>Mythic Co-Pilots</strong> (3 passive slots; <strong>2,500 Credits</strong> or <strong>50 Tickets</strong> per reroll). To fund both Garrison rerolls and Contract Jaegers quickly, stack active <code>CONTRACTS</code> / <code>QUESTS</code> and repeat <strong>Hard Kaiju Duel</strong> (1-Jaeger Knifehead) missions.</p>
      </div>

      <figure class="fm-figure">
        {fig_garrison}
        <figcaption>STORE &gt; GARRISON showing Mythic Dominic Ramirez (3 passives) and 2,500 Credits / 50 Tickets rerolls.</figcaption>
      </figure>

      <h2 id="mythics-steps">How to Get Mythic Co-Pilots in Garrison</h2>
      <nav class="fm-toc" aria-label="On this page">
        <a href="#mythics-steps">How to Roll Mythics</a>
        <a href="#passives">8 Verified Co-Pilot Passives</a>
        <a href="#contracts-loop">How to Get Contracts</a>
        <a href="#cash-farm">Fastest Cash &amp; Ticket Route</a>
        <a href="#faq">FAQ</a>
      </nav>
      <ol class="fm-steps">
        <li>Click <strong>STORE</strong> on the top bar and switch to the yellow <strong>GARRISON</strong> tab (between <code>SUPPLY</code> and <code>PREMIUM</code>).</li>
        <li>Inspect all three candidate cards before clicking <strong>PICK</strong>. Common pilots carry <strong>1 passive</strong>, Legendary pilots carry <strong>2 passives</strong>, and red-tier <strong>Mythic</strong> pilots carry <strong>3 passives</strong> simultaneously.</li>
        <li>If no Legendary or Mythic pilot appears, click <strong>REROLL</strong> at the bottom-left using <strong>2,500 Credits</strong> (recommended once you farm Hard Duels) or <strong>50 Tickets</strong>.</li>
        <li>Expand your roster with <strong>+ SLOT</strong> (<code>2,500 Credits</code>, up to 15 crew) before buying multiple specialists, then assign your best co-pilot inside <code>JAEGER BAY</code>—note that <a href="/{SLUG}/jaegers/?jaeger=crimson-typhoon#jaeger-table">Crimson Typhoon</a> holds <strong>2 co-pilots</strong> at once.</li>
      </ol>

      <h2 id="passives">Verified Co-Pilot Passives (Garrison Pool)</h2>
      <p>These passive effects and tiers were recorded directly from Alpha Garrison and Jaeger Bay screens:</p>
      <div class="fm-table-wrap">
        <table class="fm-table">
          <thead><tr><th>Passive</th><th>Observed Tier</th><th>Exact In-Game Effect</th><th>Best Jaegers</th></tr></thead>
          <tbody>{passive_rows}</tbody>
        </table>
      </div>

      <h2 id="contracts-loop">How to Get Contracts &amp; Progress Mission Modes</h2>
      <p>Your progression in Full Metal Kaiju Hunters 2 splits across four mission modes on the <strong>MISSIONS</strong> holographic globe (covering sectors such as <code>Vladivostok</code>, <code>Manila</code>, <code>Hong Kong</code>, <code>Neo Tokyo</code>, and <code>Los Angeles</code>):</p>
      <div class="fm-table-wrap">
        <table class="fm-table">
          <thead><tr><th>Mode</th><th>Team Size</th><th>Best Use</th></tr></thead>
          <tbody>
            <tr><td><strong>Kaiju Duel</strong></td><td>1 Jaeger Drop Team</td><td>Fastest repeatable Credit/Ticket farming on Hard difficulty (solo Knifehead).</td></tr>
            <tr><td><strong>Extermination</strong></td><td>Squad</td><td>Locating breach flares and clearing sequential Kaiju targets for contract kills.</td></tr>
            <tr><td><strong>SCUD Escort</strong></td><td>4 Jaeger Drop Team</td><td>Team-based escort &amp; defense; pairs well with Phalanx I squad mitigation.</td></tr>
            <tr><td><strong>K-Day / World Boss</strong></td><td>Squad</td><td>High-intensity Trespasser or timed Cat V Slattern alerts off Vladivostok.</td></tr>
          </tbody>
        </table>
      </div>
      <figure class="fm-figure">
        {fig_missions}
        <figcaption>MISSIONS holographic war table showing sector liberation progress, squad roster, and Easy / Normal / Hard / Extreme difficulty toggles.</figcaption>
      </figure>

      <h2 id="cash-farm">Fastest Solo Cash &amp; Ticket Grind Route</h2>
      <ol class="fm-steps">
        <li>Open <code>QUESTS</code> (top-right) and <code>CONTRACTS</code> (top-bar) first so every duel clear counts toward active objectives.</li>
        <li>Select a sector with an active <strong>KAIJU DUEL</strong> node (1-Jaeger Knifehead) and toggle difficulty to <strong>Hard</strong> (step down to Normal only if your starter Jaeger lacks Missile/Guard upgrades).</li>
        <li>Use <a href="/{SLUG}/jaegers/?jaeger=brawler-yukon#jaeger-table">Brawler Yukon</a> early, then switch to <a href="/{SLUG}/jaegers/?jaeger=striker-eureka#jaeger-table">Striker Eureka</a> or <a href="/{SLUG}/jaegers/?jaeger=cherno-alpha#jaeger-table">Cherno Alpha</a> to cut clear times in half.</li>
        <li>Reinvest early Credits into your primary Jaeger's Upgrade Tree and 48 Mastery points before burning 2,500 Credits per roll chasing Mythic co-pilots.</li>
      </ol>
      <figure class="fm-figure">
        {fig_duel}
        <figcaption>Selecting KAIJU DUEL (1 Jaeger Drop Team) lets you deploy solo without waiting for a 4-player lobby.</figcaption>
      </figure>

{render_faq_section(faq_items)}
{render_related(pages_data, pages_data["pages"][4]["related"], jaeger_count)}
    </div>
  </main>
{render_footer(pages_data, updates, jaeger_count)}"""


def build_controls_beginner_page(pages_data: dict, jaegers_data: dict, codes_data: dict, updates: list[dict]) -> str:
    mastery = jaegers_data["mastery_stats"]
    bosses = jaegers_data["bosses"]
    jaeger_count = len(jaegers_data["jaegers"])
    title = pages_data["pages"][5]["title"]
    desc = (
        "FMKH 2 controls & beginner guide: PC/Mobile buttons, 5-part limb HUD, "
        "48-point Mastery upgrades, and Leatherback EMP / Otachi boss counters."
    )

    mastery_rows = "".join(
        f'<tr><td><strong>{html.escape(m["name"])}</strong></td><td>{html.escape(m["effect"])}</td><td>{html.escape(m["priority"])}</td></tr>'
        for m in mastery
    )
    boss_rows = "".join(
        f'<tr><td><strong>{html.escape(b["name"])}</strong></td><td><span class="fm-badge">{html.escape(b["category"])}</span></td>'
        f'<td>{html.escape(b["signature"])}</td><td>{html.escape(b["counter"])}</td></tr>'
        for b in bosses
    )

    faq_items = [
        {
            "q": "What are the PC controls in Full Metal Kaiju Hunters 2?",
            "a": "On PC, use LMB for Light Attack, RMB for Heavy Attack, 1/2/3 to switch weapon slots (such as Fists, Sting Blades, and Chest Cannons), R for your Salvo/Special ability, Z for Attack Helicopter call-in, and X for Strafing Run call-in. Check the bottom-center SETTINGS button in-match for movement, block, and dodge bindings.",
        },
        {
            "q": "What does SYSTEMS OFFLINE — EMP INTERFERENCE DETECTED mean?",
            "a": "Leatherback's EMP shockwave temporarily shuts down non-immune Jaegers for 4.2 seconds (Control Bus Recovery). Fighting with a Nuclear Jaeger such as Cherno Alpha or Gipsy Danger, or dodging out of EMP range before the burst triggers, prevents getting caught helpless.",
        },
        {
            "q": "Can I reset Mastery Upgrade points on a Jaeger?",
            "a": "Yes. Open JAEGER BAY > UPGRADES > MASTERY UPGRADES to adjust your 48 stat points across Hull, Armor, Guard, Melee Damage, Ranged Damage, Stamina, Energy Regen, and Reload Time using the RESET and CLEAR buttons.",
        },
    ]

    ld_blocks = [breadcrumb_ld(pages_data, "Controls & Beginner Guide", f"/{SLUG}/controls-and-beginner-guide/"), faq_ld(faq_items)]
    head = render_head(pages_data, title, desc, f"/{SLUG}/controls-and-beginner-guide/", f"/assets/{SLUG}/frames/striker-combat-hud.webp", False, True, ld_blocks)

    fig_hud = img_tag(f"/assets/{SLUG}/frames/striker-combat-hud.webp", "Striker Eureka PC combat HUD showing 5-part limb wireframe, Hull/Energy/Poise/Guard bars, Z/X call-ins, 1-3 weapons, and LMB/RMB/R controls", "", eager=True)
    fig_mobile = img_tag(f"/assets/{SLUG}/frames/otachi-mobile-hud.webp", "Mobile touch control layout (LOCK, GUARD, DODGE, STING BLADES) during airborne Otachi fight", "", eager=False)
    fig_tree = img_tag(f"/assets/{SLUG}/frames/crimson-upgrade-tree.webp", "Crimson Typhoon Jaeger Bay 18-node Upgrade Tree showing Saw Claws and base kit branches", "", eager=False)
    fig_mastery = img_tag(f"/assets/{SLUG}/frames/cherno-mastery-panel.webp", "Cherno Alpha Mastery Upgrades panel with 48 points across 8 upgradeable attributes", "", eager=False)
    fig_emp = img_tag(f"/assets/{SLUG}/frames/leatherback-emp-offline.webp", "Leatherback EMP warning banner: SYSTEMS OFFLINE — EMP INTERFERENCE DETECTED — CONTROL BUS RECOVERY / 4.2s", "", eager=False)

    return f"""{head}
<body class="fmkh2-theme fmkh2-guide" data-format="beginner">
{render_header(pages_data, f"/{SLUG}/controls-and-beginner-guide/")}
  <main id="main-content" class="fm-guide-main">
    <div class="fm-wrap fm-article">
      {render_breadcrumb(pages_data, "Controls & Beginner Guide")}
      <div class="fm-page-head">
        <h1>Full Metal Kaiju Hunters 2 Controls &amp; Beginner Guide</h1>
        <p class="fm-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(pages_data['updated'])} · Roblox Alpha</p>
      </div>

      <div class="fm-answer">
        <p><strong>First 30 minutes summary:</strong> start on <strong>Easy</strong> or <strong>Normal Kaiju Duel</strong> to learn blocking and limb preservation, switch weapons with <code>1</code>/<code>2</code>/<code>3</code>, call air support with <code>Z</code> and <code>X</code>, upgrade one starter Jaeger before rolling Garrison co-pilots, and verify <a href="/{SLUG}/codes/">Codes</a> (status date: {html.escape(codes_data['updated'])}) only through official channels.</p>
      </div>

      <h2 id="first-30-min">First 30 Minutes Checklist</h2>
      <ol class="fm-steps">
        <li><strong>Equip Brawler Yukon &amp; check Quests:</strong> Open <code>JAEGER BAY</code> to confirm your active frame and check top-right <code>QUESTS</code> before deploying.</li>
        <li><strong>Start with 1-Jaeger Kaiju Duel:</strong> Queue a solo Knifehead duel on Easy/Normal first—heavy Jaegers turn slowly, so face threats early and use Target Lock.</li>
        <li><strong>Protect Arms &amp; Legs:</strong> Watch the bottom-left 5-part wireframe (<code>TORSO</code>, <code>L ARM</code>, <code>R ARM</code>, <code>L LEG</code>, <code>R LEG</code>). Losing arms disables melee attacks; losing legs cripples dodge speed.</li>
        <li><strong>Use Z &amp; X Call-Ins on Cooldown:</strong> Trigger <code>Z</code> (Attack Helicopter) and <code>X</code> (Strafing Run) to chip bosses while your reactor energy refills.</li>
        <li><strong>Dump early points into Upgrade Tree + Mastery:</strong> Unlock weapon branches first, then prioritize <strong>Hull</strong>, <strong>Armor</strong>, and <strong>Melee/Ranged Damage</strong> across your 48 Mastery points.</li>
        <li><strong>Move to Hard Duels before rolling Mythics:</strong> Once your starter clears Hard reliably, stockpile Credits for <a href="/{SLUG}/contracts-and-mythics/">Garrison Mythic rerolls</a> and S-tier Jaegers.</li>
      </ol>

      <nav class="fm-toc" aria-label="On this page">
        <a href="#controls">PC &amp; Mobile Controls</a>
        <a href="#hud-bars">Combat HUD &amp; Limb Damage</a>
        <a href="#upgrades">Upgrade Tree &amp; 8 Mastery Stats</a>
        <a href="#bosses">Boss Counters (EMP &amp; Flyers)</a>
        <a href="#faq">FAQ</a>
      </nav>

      <h2 id="controls">Verified PC &amp; Mobile Controls</h2>
      <div class="fm-table-wrap">
        <table class="fm-table">
          <thead><tr><th>Action</th><th>PC Input (Verified HUD)</th><th>Mobile Touch Button</th><th>Combat Role</th></tr></thead>
          <tbody>
            <tr><td><strong>Light Attack</strong></td><td><code>LMB</code></td><td><code>LIGHT</code></td><td>Fast melee combo starter; preserves reactor energy.</td></tr>
            <tr><td><strong>Heavy Attack</strong></td><td><code>RMB</code></td><td><code>HEAVY</code> / Heavy tap</td><td>High poise damage and stagger punish after a block or dodge.</td></tr>
            <tr><td><strong>Weapon Slots</strong></td><td><code>1</code> / <code>2</code> / <code>3</code></td><td>Bottom weapon bar</td><td>Cycles Fists, Blades (e.g. Sting Blades), and Chest/Ranged Cannons.</td></tr>
            <tr><td><strong>Special / Salvo</strong></td><td><code>R</code></td><td><code>SALVO</code></td><td>Fires high-burst salvo or signature weapon (watch Heat bar).</td></tr>
            <tr><td><strong>Attack Helicopter</strong></td><td><code>Z</code></td><td>Call-in icon</td><td>Deploys air-support helicopter fire (buffed +25% by Danger Close).</td></tr>
            <tr><td><strong>Strafing Run</strong></td><td><code>X</code></td><td>Call-in icon</td><td>Marks target for jet strafing pass; tracks Kaiju with Danger Close.</td></tr>
            <tr><td><strong>Lock / Guard / Dodge</strong></td><td>In-match <code>SETTINGS</code></td><td><code>LOCK</code> / <code>GUARD</code> / <code>DODGE</code></td><td>Keep Target Lock active against mobile bosses; time Guard &amp; Dodge for i-frames.</td></tr>
            <tr><td><strong>HUD &amp; Systems</strong></td><td>Bottom bar (<code>SYSTEMS</code>, <code>PROTOCOLS</code>, <code>HIDE HUD</code>)</td><td>Top menu</td><td>Toggle tactical protocols, HUD visibility, and keybind settings.</td></tr>
          </tbody>
        </table>
      </div>
      <figure class="fm-figure">
        {fig_hud}
        <figcaption>Live PC combat HUD on Striker Eureka showing 5-part limb durability (bottom-left), Z/X call-ins, 1–3 weapon slots, Heat bar, and LMB/RMB/R Salvo controls (bottom-right).</figcaption>
      </figure>
      <figure class="fm-figure">
        {fig_mobile}
        <figcaption>Mobile touch layout during an Otachi boss fight showing bottom-left thumbstick and right-side LOCK, GUARD, DODGE, and STING BLADES buttons.</figcaption>
      </figure>

      <h2 id="hud-bars">Understanding Hull, Energy, Poise &amp; Guard</h2>
      <ul>
        <li><strong>HULL (White bar):</strong> Total structural health tied to your Torso and limbs. When a limb drops to zero, specific punches or mobility options fail until repaired.</li>
        <li><strong>ENERGY (Blue bar):</strong> Powers ranged weapons, thrusters, and specials. Draining your reactor to zero interrupts attacks and leaves you exposed—pair high-consumption Jaegers with <strong>Energy Regen</strong> Mastery or an <strong>Overclock</strong> co-pilot.</li>
        <li><strong>POISE (Yellow bar):</strong> Determines stagger resistance during trades. Heavy tanks like <a href="/{SLUG}/jaegers/?jaeger=cherno-alpha#jaeger-table">Cherno Alpha</a> (200 Poise upgraded sample) resist interruptions far better than agile blades.</li>
        <li><strong>GUARD (Bottom bar):</strong> Absorbs blocked hits before guard-break. Boost with Mastery Guard or <strong>Iron Guard II</strong> (+50% Guard, +50% refill).</li>
      </ul>

      <h2 id="upgrades">Upgrade Tree &amp; 48-Point Mastery Allocation</h2>
      <p>Inside <code>JAEGER BAY &gt; UPGRADES</code>, every Jaeger has two separate progression tabs: the node-based <strong>UPGRADE TREE</strong> (for example, Crimson Typhoon has 18/18 nodes including its Saw Claws branch) and <strong>MASTERY UPGRADES</strong> (48 freely allocatable stat points with <code>RESET</code> and <code>CLEAR</code> buttons).</p>
      <div class="fm-table-wrap">
        <table class="fm-table">
          <thead><tr><th>Mastery Stat</th><th>Effect</th><th>Recommended Priority</th></tr></thead>
          <tbody>{mastery_rows}</tbody>
        </table>
      </div>
      <figure class="fm-figure">
        {fig_tree}
        <figcaption>Crimson Typhoon's 18-node Upgrade Tree inside Jaeger Bay, branching into Saw Claws and reactor specials.</figcaption>
      </figure>
      <figure class="fm-figure">
        {fig_mastery}
        <figcaption>Cherno Alpha's Mastery Upgrades tab displaying all 8 stat sliders (48/48 points allocated) plus RESET and CLEAR controls.</figcaption>
      </figure>

      <h2 id="bosses">Boss Counter Tactics (Leatherback EMP, Otachi &amp; Slattern)</h2>
      <div class="fm-table-wrap">
        <table class="fm-table">
          <thead><tr><th>Kaiju Boss</th><th>Category</th><th>Key Mechanic</th><th>Winning Counter</th></tr></thead>
          <tbody>{boss_rows}</tbody>
        </table>
      </div>
      <figure class="fm-figure">
        {fig_emp}
        <figcaption>Leatherback's EMP burst triggers a 4.2-second SYSTEMS OFFLINE shutdown on vulnerable digital Jaegers—use Nuclear frames or dash out before the flash.</figcaption>
      </figure>

{render_faq_section(faq_items)}
{render_related(pages_data, pages_data["pages"][5]["related"], jaeger_count)}
    </div>
  </main>
{render_footer(pages_data, updates, jaeger_count)}"""


def build_about_page(pages_data: dict, jaegers_data: dict, updates: list[dict]) -> str:
    n = len(jaegers_data["jaegers"])
    title = "About the FMKH 2 Hub — MonsterSurvivors.plus"
    desc = "Editorial verification standards, Roblox API checks, and non-affiliation notice for the unofficial Full Metal Kaiju Hunters 2 hub."
    ld_blocks = [breadcrumb_ld(pages_data, "About", f"/{SLUG}/about/")]
    head = render_head(pages_data, title, desc, f"/{SLUG}/about/", f"/assets/{SLUG}/promo/icon.webp", False, False, ld_blocks)
    return f"""{head}
<body class="fmkh2-theme fmkh2-guide" data-format="other">
{render_header(pages_data, f"/{SLUG}/about/")}
  <main id="main-content" class="fm-guide-main">
    <div class="fm-wrap fm-article">
      {render_breadcrumb(pages_data, "About")}
      <div class="fm-page-head fm-trust-head">
        {img_tag(f"/assets/{SLUG}/promo/icon.webp", "", "fm-trust-icon", eager=True)}
        <div>
          <h1>About the Full Metal Kaiju Hunters 2 Hub</h1>
          <p class="fm-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(pages_data['updated'])}</p>
        </div>
      </div>

      <div class="fm-answer">
        <p>This Full Metal Kaiju Hunters 2 (FMKH 2) guide hub is an independent, unofficial fan resource hosted on <strong>MonsterSurvivors.plus</strong>. It is not affiliated with, endorsed by, or connected to Jordans_Tragedy, Tragic Works, Legendary Entertainment, Warner Bros., or Roblox Corporation.</p>
      </div>

      <h2>How Data in This Hub Is Verified</h2>
      <ul>
        <li><strong>Official Roblox Platform Metadata:</strong> Experience title, Place ID (<code>822864576</code>), Universe ID (<code>342897443</code>), creator account (<code>Jordans_Tragedy</code>), group ID (<code>14133367</code>), and public update timestamps are checked directly against Roblox's public APIs.</li>
        <li><strong>Live Alpha Gameplay Verification:</strong> All {n} Jaegers in our <a href="/{SLUG}/jaegers/">Jaegers Database</a>, Garrison reroll prices (2,500 Credits / 50 Tickets), PC and Mobile HUD keybinds, 8 Mastery stat sliders, and Leatherback's 4.2s EMP offline warning are verified against December 2026 Alpha gameplay footage.</li>
        <li><strong>Clear Entity Separation:</strong> Full Metal Kaiju Hunters 2 is covered separately from <a href="/kaiju-alpha/">Kaiju Alpha</a>, <a href="/kaiju-omega/">Kaiju Omega</a>, and <a href="/mechs-vs-kaiju-s-ragdoll/">Mechs vs Kaiju's Ragdoll</a> so players never mix up promo codes or mechanics.</li>
      </ul>

      <h2>Hub Scope &amp; Corrections</h2>
      <p>This hub covers the <a href="/{SLUG}/tier-list/">Jaeger Tier List</a>, <a href="/{SLUG}/jaegers/">{n}-Jaeger Database</a>, <a href="/{SLUG}/codes/">Live Code Status</a>, <a href="/{SLUG}/contracts-and-mythics/">Contracts &amp; Mythics Farming</a>, and <a href="/{SLUG}/controls-and-beginner-guide/">Controls, Upgrades &amp; Boss Tactics</a>. Because FMKH 2 is actively patched in Alpha, submit new codes, Jaeger balance adjustments, or corrections through our <a href="/{SLUG}/contact/">Contact page</a>.</p>
    </div>
  </main>
{render_footer(pages_data, updates, n)}"""


def build_contact_page(pages_data: dict, updates: list[dict], jaeger_count: int) -> str:
    email = pages_data["contact_email"]
    title = "Contact the FMKH 2 Team — MonsterSurvivors.plus"
    desc = "Report new Full Metal Kaiju Hunters 2 Alpha promo codes, Jaeger stat changes, or patch updates to MonsterSurvivors.plus."
    ld_blocks = [breadcrumb_ld(pages_data, "Contact", f"/{SLUG}/contact/")]
    head = render_head(pages_data, title, desc, f"/{SLUG}/contact/", f"/assets/{SLUG}/promo/icon.webp", False, False, ld_blocks)
    return f"""{head}
<body class="fmkh2-theme fmkh2-guide" data-format="other">
{render_header(pages_data, f"/{SLUG}/contact/")}
  <main id="main-content" class="fm-guide-main">
    <div class="fm-wrap fm-article">
      {render_breadcrumb(pages_data, "Contact")}
      <div class="fm-page-head fm-trust-head">
        {img_tag(f"/assets/{SLUG}/promo/icon.webp", "", "fm-trust-icon", eager=True)}
        <div>
          <h1>Contact the Full Metal Kaiju Hunters 2 Guide Team</h1>
          <p class="fm-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(pages_data['updated'])}</p>
        </div>
      </div>

      <div class="fm-answer">
        <p>Email the MonsterSurvivors.plus editorial team at <a href="mailto:{html.escape(email)}">{html.escape(email)}</a> to report newly released FMKH 2 codes, Jaeger balance patches, or factual corrections.</p>
      </div>

      <h2>What You Can Report</h2>
      <ul>
        <li><strong>New Official Promo Codes:</strong> Include the exact code string, reward description, and link to the Roblox experience page or Tragic Works Discord announcement.</li>
        <li><strong>Jaeger &amp; Upgrade Updates:</strong> Report new Mark-series additions, Supply shop prices, Contract unlock steps, or Mastery cap changes.</li>
        <li><strong>Boss &amp; Co-Pilot Adjustments:</strong> Flag new Kaiju encounters, EMP recovery duration tweaks, or newly discovered Mythic passive tiers.</li>
      </ul>

      <h2>Non-Official Support Notice</h2>
      <p>We cannot restore Roblox accounts, refund Credits or Tickets, or resolve in-game moderation tickets. For direct developer support, visit the official <a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">Tragic Works Roblox Group</a> or <a href="{pages_data['official_discord_url']}" target="_blank" rel="noopener noreferrer">official Discord server</a>.</p>
    </div>
  </main>
{render_footer(pages_data, updates, jaeger_count)}"""


def assert_true(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(msg)


def run_self_tests(pages_data: dict, codes_data: dict, jaegers_data: dict) -> None:
    """Comprehensive memory regression tests (dual-clock UTC, replay, mutation, decoupled dates)."""
    jaeger_count = len(jaegers_data["jaegers"])
    assert_true(jaeger_count >= 10, f"Expected >=10 verified Jaegers, got {jaeger_count}")

    def make_code(code: str, added: str = "2026-12-20", expires_at=None, review_by: str = "2026-12-31") -> dict:
        return {
            "code": code,
            "reward_summary": f"5,000 Credits ({code})",
            "added": added,
            "expires_at": expires_at,
            "review_by": review_by,
        }

    # 1. Baseline 0-code state
    t_base = parse_utc("2026-12-24T12:00:00Z")
    act0, exp0, rev0 = filter_active_codes(codes_data, t_base)
    assert_true(len(act0) == 0, f"Expected 0 active codes, got {len(act0)}")
    assert_true(len(rev0) == 0, f"Expected 0 overdue review_by on 2026-12-24, got {rev0}")
    upd0 = dynamic_updates(pages_data, act0, jaeger_count)
    h0 = build_codes_page(pages_data, codes_data, act0, exp0, rev0, t_base, upd0, jaeger_count)
    assert_true("No active codes are currently listed" in h0 and "0 active codes" in h0, "0-code fallback missing")
    assert_true("While Alpha has no active promo codes" in h0, "0-code farming intro missing")

    # 2. Cross-timezone equivalent instant test + same-day timestamped added boundary (B02)
    sim = dict(
        codes_data,
        code_system_live=True,
        active_codes=[
            make_code("FMKH_EARLY", added="2026-12-20"),
            make_code("FMKH_EXP", added="2026-12-21", expires_at="2026-12-24T16:30:00Z"),
            make_code("FMKH_SAMEDAY_LATE", added="2026-12-24T18:00:00Z"),
            make_code("FMKH_FUTURE", added="2026-12-28"),
        ],
    )
    a_utc, e_utc, _ = filter_active_codes(sim, parse_utc("2026-12-24T16:30:00Z"))
    a_p8, e_p8, _ = filter_active_codes(sim, parse_utc("2026-12-25T00:30:00+08:00"))
    assert_true([c["code"] for c in a_utc] == ["FMKH_EARLY"] == [c["code"] for c in a_p8], "Cross-timezone instant drift")
    assert_true(any(e["code"] == "FMKH_EXP" for e in e_utc) and any(e["code"] == "FMKH_EXP" for e in e_p8), "Exact expiry boundary failed")

    # Same-day timestamped added (T, lowercase t, and space separators) must NOT leak 6h early at 12:00Z, and MUST appear at 18:00Z
    for sep_sample in ("2026-12-24T18:00:00Z", "2026-12-24t18:00:00Z", "2026-12-24 18:00:00Z"):
        sim_sep = dict(codes_data, code_system_live=True, active_codes=[make_code("FMKH_SEP", added=sep_sample)])
        a_pre, _, _ = filter_active_codes(sim_sep, parse_utc("2026-12-24T12:00:00Z"))
        assert_true("FMKH_SEP" not in {c["code"] for c in a_pre}, f"Timestamped added leaked early for {sep_sample}")
        a_at, _, _ = filter_active_codes(sim_sep, parse_utc("2026-12-24T18:00:00Z"))
        assert_true("FMKH_SEP" in {c["code"] for c in a_at}, f"Timestamped added missing at exact instant for {sep_sample}")

    # 3. Historical replay on 2026-12-22 + 1-active-code farming copy mutation (B01)
    t_hist = parse_utc("2026-12-22T12:00:00Z")
    a_hist, e_hist, r_hist = filter_active_codes(sim, t_hist)
    assert_true({c["code"] for c in a_hist} == {"FMKH_EARLY", "FMKH_EXP"}, f"Historical replay active mismatch: {a_hist}")
    h_hist = build_codes_page(pages_data, sim, a_hist, e_hist, r_hist, t_hist, dynamic_updates(pages_data, a_hist, jaeger_count), jaeger_count)
    assert_true("FMKH_FUTURE" not in h_hist and "FMKH_SAMEDAY_LATE" not in h_hist, "Future code leaked into historical replay")
    assert_true("status date: December 22, 2026; verified December 24, 2026" in h_hist, "Historical replay date decoupling failed")
    assert_true("While Alpha has no active promo codes" not in h_hist, "Stale 0-code farming copy leaked into active-codes page")
    assert_true("Beyond redeeming the 2 active promo code(s)" in h_hist, "Active-codes farming copy missing")

    # 4. Overdue review_by test
    t_over = parse_utc("2027-01-05T00:00:00Z")
    a_ov, e_ov, r_ov = filter_active_codes(codes_data, t_over)
    assert_true("2026-12-31" in r_ov, f"Overdue review_by missed: {r_ov}")
    h_ov = build_codes_page(pages_data, codes_data, a_ov, e_ov, r_ov, t_over, upd0, jaeger_count)
    assert_true("Re-verification notice" in h_ov, "Overdue review banner missing")

    # 5. live=False zero-leakage test
    sim_off = dict(sim, code_system_live=False)
    a_off, e_off, r_off = filter_active_codes(sim_off, t_base)
    h_off = build_codes_page(pages_data, sim_off, a_off, e_off, r_off, t_base, upd0, jaeger_count)
    for leaked in ("FMKH_EARLY", "FMKH_EXP", "FMKH_SAMEDAY_LATE", "FMKH_FUTURE"):
        assert_true(leaked not in h_off, f"Stale code {leaked} leaked when code_system_live=False")

    # 6. Single-source-of-truth delete-1 mutation test across Database, Hub cards, FAQ & Footer (B01)
    mut_jaegers = copy.deepcopy(jaegers_data)
    mut_jaegers["jaegers"].pop()
    m_n = len(mut_jaegers["jaegers"])
    assert_true(m_n == jaeger_count - 1, "Mutation did not reduce jaeger count by 1")
    mut_upd = dynamic_updates(pages_data, act0, m_n)
    mut_db = build_jaegers_page(pages_data, mut_jaegers, mut_upd)
    meta_m = re.search(r'<meta name="description" content="([^"]+)"', mut_db)
    ans_m = re.search(r'<div class="fm-answer">(.*?)</div>', mut_db, re.S)
    cnt_m = re.search(r'<p id="fm-jaeger-count"[^>]*>(.*?)</p>', mut_db, re.S)
    faq_m = re.search(r'<section id="faq">(.*?)</section>', mut_db, re.S)
    assert_true(meta_m and f"all {m_n} verified mechs" in meta_m.group(1), "Mutation meta description mismatch")
    assert_true(ans_m and f"<strong>{m_n} verified Jaegers</strong>" in ans_m.group(1), "Mutation answer count mismatch")
    assert_true(cnt_m and f"Showing {m_n} of {m_n} verified Jaegers" in cnt_m.group(1), "Mutation count bar mismatch")
    assert_true(faq_m and f"tracks {m_n} gameplay-verified Jaegers" in faq_m.group(1), "Mutation FAQ count mismatch")

    mut_hub = build_hub_page(pages_data, codes_data, mut_jaegers, act0, t_base, mut_upd)
    hub_cards_m = re.search(r'<div class="fm-deck-grid"[^>]*>(.*?)</div>\s*</div>\s*</section>', mut_hub, re.S)
    hub_faq_m = re.search(r'<section id="faq">(.*?)</section>', mut_hub, re.S)
    hub_footer_m = re.search(r'<footer class="site-footer"[^>]*>(.*?)</footer>', mut_hub, re.S)
    assert_true(hub_cards_m and f"All {m_n} Jaegers Database" in hub_cards_m.group(1) and f"all {m_n} Jaegers" in hub_cards_m.group(1), "Hub cards delete-1 count mismatch")
    assert_true(hub_faq_m and f"See the full {m_n}-Jaeger Tier List" in hub_faq_m.group(1), "Hub FAQ link delete-1 count mismatch")
    assert_true(hub_footer_m and f"{m_n}-Jaeger tier list &amp; database" in hub_footer_m.group(1), "Hub footer tagline delete-1 count mismatch")
    assert_true(f"{jaeger_count}-Jaeger" not in mut_hub and f"All {jaeger_count} Jaegers" not in mut_hub, "Stale pre-mutation Jaeger count leaked in Hub")

    # 7. Cross-page codes_data.updated vs pages_data.updated decoupling
    dec_pages = dict(pages_data, updated="2027-03-10")
    dec_codes = dict(codes_data, updated="2027-02-02")
    ctrl_dec = build_controls_beginner_page(dec_pages, jaegers_data, dec_codes, upd0)
    assert_true("status date: 2027-02-02" in ctrl_dec and "status date: 2027-03-10" not in ctrl_dec, "Controls mixed pages_data.updated into codes date")

    print(
        f"SELF_TEST: PASS (0-code baseline, cross-TZ UTC, same-day timestamped added, historical replay, "
        f"active-code copy switch, overdue review_by, live=False zero-leakage, "
        f"delete-1 mutation {jaeger_count}->{m_n} across DB/Hub/Cards/FAQ/Footer, date decoupling)"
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
    for idx, x in enumerate(arr):
        if x.startswith(prefix):
            if first_idx is None:
                first_idx = len(kept)
        else:
            kept.append(x)
    if first_idx is None:
        return kept + new_items
    return kept[:first_idx] + new_items + kept[first_idx:]


def sync_shared_files(pages_data: dict, jaegers_data: dict, active_codes: list[dict]) -> None:
    """Idempotently sync shared host files while preserving original line endings and in-place order."""
    all_files = sorted(p["file"] for p in pages_data["pages"])
    content_files = sorted(p["file"] for p in pages_data["pages"] if not p.get("plain"))
    trust_files = sorted(p["file"] for p in pages_data["pages"] if p.get("plain"))
    jaeger_count = len(jaegers_data["jaegers"])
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
        if eid in {"analytics-1", "mvkr-ga-inline"}:
            entry["include"] = upsert_preserving_order(entry.get("include", []), prefix, all_files)
        elif eid == "adsense-3":
            entry["include"] = upsert_preserving_order(entry.get("include", []), prefix, content_files)
            entry["exclude"] = upsert_preserving_order(entry.get("exclude", []), prefix, trust_files)
        elif eid == "fmkh2-hub-js":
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
            "id": "fmkh2-hub-js",
            "kind": "existing-ui",
            "enabled": True,
            "authorization": "2026-12-24 Full Metal Kaiju Hunters 2 GAME_HUB interactive copy/filter/menu script.",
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
        r"\n?[ \t]*<url>\s*<loc>https://monstersurvivors\.plus/full-metal-kaiju-hunters-2/[^<]*</loc>.*?</url>",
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
            f"        <loc>https://monstersurvivors.plus{p['url']}</loc>\n"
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
        r'\n?[ \t]*<a href="/full-metal-kaiju-hunters-2/"[^>]*>.*?</a>',
        "",
        idx_text,
        flags=re.S,
    )
    fm_card = (
        f'                <a href="/{SLUG}/" class="panel guide-card p-5 flex items-start gap-4 no-underline text-inherit">\n'
        f'                    <img src="/assets/{SLUG}/promo/icon.webp" alt="Full Metal Kaiju Hunters 2 game hub" width="64" height="64" loading="lazy" class="w-16 h-16 rounded-xl object-cover shrink-0 border border-gray-700">\n'
        '                    <div>\n'
        '                        <h3 class="text-lg font-bold text-white mb-1">Full Metal Kaiju Hunters 2</h3>\n'
        f'                        <p class="text-sm text-gray-400">Roblox Alpha Jaeger hub: {jaeger_count}-Jaeger tier list &amp; database, live code status, Garrison Mythic rerolls, and PC/Mobile HUD controls.</p>\n'
        '                    </div>\n'
        '                </a>'
    )
    anchor_pat = r'(<a href="/kaiju-omega/"[^>]*>.*?</a>)'
    idx_text, hits = re.subn(anchor_pat, r"\1\n" + fm_card, idx_text, count=1, flags=re.S)
    if hits != 1:
        raise RuntimeError("Could not locate /kaiju-omega/ card inside index.html #more-games")
    write_preserving_eol(idx_path, idx_text, idx_crlf)

    # 4. privacy-policy/index.html (#full-metal-kaiju-hunters-2 anchor section)
    pp_path = ROOT / "privacy-policy" / "index.html"
    raw_pp = pp_path.read_bytes()
    pp_crlf = b"\r\n" in raw_pp
    pp_text = raw_pp.decode("utf-8").replace("\r\n", "\n")
    pp_text = re.sub(
        r'\n?[ \t]*<h3 id="full-metal-kaiju-hunters-2"[^>]*>.*?</h3>\s*<p[^>]*>.*?</p>',
        "",
        pp_text,
        flags=re.S,
    )
    fm_pp = (
        '\n                <h3 id="full-metal-kaiju-hunters-2" class="text-xl font-bold mb-3 mt-6">3.7 Full Metal Kaiju Hunters 2 Hub</h3>\n'
        '                <p class="text-gray-300 leading-relaxed">\n'
        '                    Pages inside our unofficial Full Metal Kaiju Hunters 2 guide hub (<code>/full-metal-kaiju-hunters-2/</code>) follow this site-wide Privacy Policy, including Google Analytics, Google AdSense on content pages (excluded on hub About and Contact pages), and Cloudflare hosting analytics. External links to the official Roblox experience, Tragic Works group, and Discord server open on their respective platforms under their own privacy policies.\n'
        '                </p>'
    )
    ko_pp_pat = r'(<h3 id="kaiju-omega"[^>]*>.*?</h3>\s*<p[^>]*>.*?</p>)'
    pp_text, pp_hits = re.subn(ko_pp_pat, r"\1" + fm_pp, pp_text, count=1, flags=re.S)
    if pp_hits != 1:
        raise RuntimeError("Could not locate #kaiju-omega section in privacy-policy/index.html")
    write_preserving_eol(pp_path, pp_text, pp_crlf)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", default=None, help="ISO timestamp for code filtering")
    ap.add_argument("--as-of-updated", action="store_true", help="Anchor clock to data updated date (CI zero-drift)")
    ap.add_argument("--self-test", action="store_true", help="Run memory regression tests before writing")
    ap.add_argument("--sync-shared", action="store_true", help="Also sync shared host files (integrations, sitemap, index, privacy)")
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
    active_codes, expired_codes, review_due = filter_active_codes(codes_data, as_of)
    updates = dynamic_updates(pages_data, active_codes, jaeger_count)

    outputs = {
        HUB_DIR / "index.html": build_hub_page(pages_data, codes_data, jaegers_data, active_codes, as_of, updates),
        HUB_DIR / "tier-list" / "index.html": build_tier_list_page(pages_data, jaegers_data, updates),
        HUB_DIR / "jaegers" / "index.html": build_jaegers_page(pages_data, jaegers_data, updates),
        HUB_DIR / "codes" / "index.html": build_codes_page(pages_data, codes_data, active_codes, expired_codes, review_due, as_of, updates, jaeger_count),
        HUB_DIR / "contracts-and-mythics" / "index.html": build_contracts_mythics_page(pages_data, jaegers_data, updates),
        HUB_DIR / "controls-and-beginner-guide" / "index.html": build_controls_beginner_page(pages_data, jaegers_data, codes_data, updates),
        HUB_DIR / "about" / "index.html": build_about_page(pages_data, jaegers_data, updates),
        HUB_DIR / "contact" / "index.html": build_contact_page(pages_data, updates, jaeger_count),
    }

    for out_path, content in outputs.items():
        write_lf(out_path, content)
        print(f"WROTE {out_path.relative_to(ROOT).as_posix()} ({len(content)} chars)")

    if args.sync_shared:
        sync_shared_files(pages_data, jaegers_data, active_codes)
        print("SYNCED shared host files (integrations.json, sitemap.xml, index.html, privacy-policy/index.html)")


if __name__ == "__main__":
    main()
