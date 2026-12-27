#!/usr/bin/env python3
"""Data-driven static generator for the Kaiju Omega GAME_HUB on monstersurvivors.plus (stdlib-only)."""
import argparse
import datetime as dt
import hashlib
import html
import json
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SLUG = "kaiju-omega"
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
    """Read real pixel dimensions for WebP/PNG using Python stdlib only (CI zero third-party deps)."""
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


def parse_iso(ts: str) -> dt.datetime:
    if len(ts) == 10 and ts[4] == "-" and ts[7] == "-":
        ts = ts + "T00:00:00+00:00"
    elif ts.endswith("Z"):
        ts = ts[:-1] + "+00:00"
    d = dt.datetime.fromisoformat(ts)
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d


def filter_active_codes(codes_data: dict, as_of: dt.datetime) -> tuple[list[dict], list[dict], list[str]]:
    active = []
    expired = []
    for e in codes_data.get("expired_codes", []):
        e_added = e.get("added")
        if e_added and parse_iso(e_added) > as_of:
            continue
        expired.append(e)
    review_due = []
    top_rb = codes_data.get("review_by")
    if top_rb and parse_iso(top_rb) < as_of:
        review_due.append(top_rb)
    if not codes_data.get("code_system_live", False):
        return [], expired, sorted(set(review_due))
    for item in codes_data.get("active_codes", []):
        added = item.get("added")
        if added and parse_iso(added) > as_of:
            continue
        exp = item.get("expires_at")
        if exp and parse_iso(exp) <= as_of:
            expired.insert(0, {
                "code": item["code"],
                "previous_reward": item.get("reward_summary", "Event reward"),
                "status": "Expired",
            })
        else:
            active.append(item)
            rb = item.get("review_by")
            if rb and parse_iso(rb) < as_of:
                review_due.append(rb)
    return active, expired, sorted(set(review_due))


def fmt_long_date(iso_ymd: str) -> str:
    d = dt.date.fromisoformat(iso_ymd[:10])
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def fmt_short_date(iso_ymd: str) -> str:
    d = dt.date.fromisoformat(iso_ymd[:10])
    return f"{d.strftime('%b')} {d.day}, {d.year}"


def fmt_month_year(iso_ymd: str) -> str:
    d = dt.date.fromisoformat(iso_ymd[:10])
    return f"{d.strftime('%B')} {d.year}"


def active_code_count_label(active_codes: list[dict]) -> str:
    n = len(active_codes)
    if n == 0:
        return "0 active codes"
    if n == 1:
        return "1 active code"
    return f"{n} active codes"


def dynamic_updates(pages_data: dict, active_codes: list[dict], roster_count: int) -> list[dict]:
    n = len(active_codes)
    if n == 0:
        code_title = "Kaiju Omega Codes Checked (0 Active — Kaiju Infinity Place 121212383083318)"
    elif n == 1:
        code_title = f"1 Active Kaiju Omega Code Listed ({active_codes[0]['code']})"
    else:
        code_title = f"{n} Active Kaiju Omega Codes Listed for Kaiju Infinity"
    return [
        {"date": pages_data["updated"], "title": code_title, "url": f"/{SLUG}/codes/"},
        {"date": pages_data["updated"], "title": f"Verified {roster_count}-Kaiju Roster Database & Move Slots", "url": f"/{SLUG}/kaiju-list/"},
        {"date": pages_data["updated"], "title": "Supernova Boss Raid Loot & G-Coins Event Rotation", "url": f"/{SLUG}/boss-raid-and-g-coins/"},
    ]


def group_name_short(pages_data: dict) -> str:
    return pages_data.get("roblox_group_name") or "KAIJU OMEGA"


def group_name_display(pages_data: dict) -> str:
    g = group_name_short(pages_data)
    if g == "KAIJU OMEGA":
        return g
    return f"{g} (formerly KAIJU OMEGA)"


def dynamic_hub_faq(
    active_codes: list[dict],
    codes_updated: str,
    pages_updated: str,
    roster_count: int,
    flyers_count: int,
    roblox_title: str,
    group_disp: str = "KAIJU OMEGA",
) -> list[dict]:
    n = len(active_codes)
    codes_date_long = fmt_long_date(codes_updated)
    pages_date_long = fmt_long_date(pages_updated)
    if n == 0:
        codes_ans = (
            f"As of {codes_date_long}, no active promotional codes are listed in the public Roblox game description "
            f"or {group_disp} group description (Group ID 879593332) for {roblox_title} (Place 121212383083318). "
            "Codes such as RETURN or NOLIMITTOTHELARVA belong to Kaiju Alpha and do not work here."
        )
    elif n == 1:
        c = active_codes[0]
        codes_ans = (
            f"1 active code is currently listed for Kaiju Omega (Kaiju Infinity): {c['code']} "
            f"({c.get('reward_summary', 'Free reward')}). Check any playtime or group requirement before redeeming."
        )
    else:
        names = ", ".join(c["code"] for c in active_codes)
        codes_ans = (
            f"{n} active codes are currently listed for Kaiju Omega (Kaiju Infinity): {names}. "
            "Open the Codes page for full rewards and copy buttons."
        )
    return [
        {
            "q": "Where can I find Kaiju Omega on Roblox right now?",
            "a": f"As of {pages_date_long}, the public experience published by {group_disp} (Group ID 879593332) is live on Roblox under the title {roblox_title} at Place ID 121212383083318 (Universe 10612180512). Its fifth official thumbnail still displays the KAIJU OMEGA logo.",
            "link_label": "See Place ID check & official group links",
            "link_url": f"/{SLUG}/#name-change",
        },
        {
            "q": "Are there any working Kaiju Omega codes right now?",
            "a": codes_ans,
            "link_label": "Open the Kaiju Omega Codes tracker",
            "link_url": f"/{SLUG}/codes/",
        },
        {
            "q": "Is Kaiju Omega the same game as Kaiju Alpha?",
            "a": f"No. Kaiju Omega (currently listed as {roblox_title}, Place 121212383083318) is run by {group_disp} (Group ID 879593332) and uses G-Coins as its currency. Kaiju Alpha (Place 127403135954624) is a separate game by SULU OPPA that uses Cells and has its own promo codes.",
            "link_label": "Check code differences on the Codes page",
            "link_url": f"/{SLUG}/codes/#alpha-vs-omega",
        },
        {
            "q": "What currency does Kaiju Omega use and how do you farm it?",
            "a": "Kaiju Omega uses G-Coins (displayed in the bottom-left HUD alongside Exp x2 and Coins x2 timers). High-yield farming focuses on server-wide Boss Raid events (where single-match Supernova Boss footage showed +12,500 raid loot, a +3,500 max-level bonus, and a 25,000 G-Coins pickup prompt) plus Juggernaut and Last Man Standing rotations.",
            "link_label": "Read the Boss Raid & G-Coins farming guide",
            "link_url": f"/{SLUG}/boss-raid-and-g-coins/",
        },
        {
            "q": "What are the PC and PlayStation controls in Kaiju Omega?",
            "a": "On PC, press 1 through 4 (plus 5 on five-skill fighters) for attacks, G for Ultimate, R and T for Roars, Shift to Sprint, Space to Fly on aerial fighters, and Left Click (M1) for melee combos. On PlayStation, Square/Triangle/Circle/Cross trigger Attacks 1–4, R2 triggers Attack 5, and L2 fires Ultimate.",
            "link_label": "View the full Controls & Beginner Guide",
            "link_url": f"/{SLUG}/controls-and-beginner-guide/",
        },
        {
            "q": "Which kaiju can fly in Kaiju Omega?",
            "a": f"Across the {roster_count} gameplay-verified fighters in our database, {flyers_count} confirmed aerial picks support Space Flight: Void Ghidorah, Ultraman, and Gamera. Flying kaiju excel at escaping ground AoE and reaching Boss Raid loot drops first.",
            "link_label": "Filter all flying kaiju in the Roster Database",
            "link_url": f"/{SLUG}/kaiju-list/?category=Flyers#roster-table",
        },
    ]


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
    icon_html = img_tag(f"/assets/{SLUG}/promo/icon.webp", "", "ko-brand-icon", eager=True)
    nav_links = []
    for p in pages_data["pages"]:
        if not p.get("nav"):
            continue
        curr = ' aria-current="page"' if p["url"] == current_url else ""
        nav_links.append(f'<a href="{p["url"]}"{curr}>{html.escape(p["short_title"])}</a>')
    return f"""  <a class="ko-skip" href="#main-content">Skip to main content</a>
  <header class="ko-header">
    <div class="ko-wrap ko-header-inner">
      <a class="ko-brand" href="{pages_data['hub_url']}">
        {icon_html}
        <span class="ko-brand-text">
          <span class="ko-brand-title">{html.escape(pages_data['game'])}</span>
          <span class="ko-brand-sub">{html.escape(pages_data['brand_subtitle'])}</span>
        </span>
      </a>
      <button type="button" class="ko-menu-btn" data-ko-menu-btn aria-expanded="false" aria-controls="ko-primary-nav">Menu</button>
      <nav class="ko-nav" id="ko-primary-nav" aria-label="Kaiju Omega navigation">
        {"".join(nav_links)}
      </nav>
    </div>
  </header>"""


def render_footer(pages_data: dict, updates: list[dict]) -> str:
    guide_links = []
    for p in pages_data["pages"]:
        if p.get("footer"):
            guide_links.append(f'<li><a href="{p["url"]}">{html.escape(p["short_title"])}</a></li>')
    upd_links = []
    for u in updates[:3]:
        upd_links.append(f'<li><a href="{u["url"]}">{html.escape(u["title"])}</a></li>')
    return f"""  <footer class="site-footer" data-reg>
    <div class="ko-wrap">
      <div class="footer-grid">
        <div>
          <p class="footer-brand">{html.escape(pages_data['game'])} Guide Hub</p>
          <p class="footer-tagline">{html.escape(pages_data['footer']['tagline'])}</p>
          <p class="footer-disclaimer">{html.escape(pages_data['footer']['disclaimer'])}</p>
          <p class="footer-version">{html.escape(pages_data['version_label'])} · Updated {html.escape(pages_data['updated'])}</p>
        </div>
        <div class="footer-col">
          <h2>Guides</h2>
          <ul>
            <li><a href="{pages_data['hub_url']}">Hub Home</a></li>
            {"".join(guide_links)}
          </ul>
        </div>
        <div class="footer-col">
          <h2>Recent Updates</h2>
          <ul>
            {"".join(upd_links)}
          </ul>
        </div>
        <div class="footer-col">
          <h2>Official Links</h2>
          <ul>
            <li><a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Kaiju Infinity on Roblox</a></li>
            <li><a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">{html.escape(group_name_short(pages_data))} Group</a></li>
          </ul>
        </div>
      </div>
      <div class="footer-info">
        <div class="footer-info-links">
          <a href="/{SLUG}/about/">About</a>
          <a href="/{SLUG}/contact/">Contact</a>
          <a href="/privacy-policy/#kaiju-omega">Privacy</a>
          <a href="/#more-games">More games</a>
        </div>
        <span>Hosted on MonsterSurvivors.plus</span>
      </div>
    </div>
  </footer>
  <script defer src="{asset_ver(f'/assets/{SLUG}/hub.js')}"></script>
</body>
</html>
"""


def render_breadcrumb(pages_data: dict, current_title: str) -> str:
    return f"""<nav class="ko-crumb" aria-label="Breadcrumb">
        <a href="{pages_data['hub_url']}">{html.escape(pages_data['game'])}</a>
        <span aria-hidden="true">/</span>
        <span aria-current="page">{html.escape(current_title)}</span>
      </nav>"""


def breadcrumb_ld(pages_data: dict, page_title: str, page_url: str) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": pages_data["game"], "item": f"https://monstersurvivors.plus{pages_data['hub_url']}"},
            {"@type": "ListItem", "position": 2, "name": page_title, "item": f"https://monstersurvivors.plus{page_url}"},
        ],
    }


def faq_ld(items: list[dict]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": item["q"],
                "acceptedAnswer": {"@type": "Answer", "text": item["a"]},
            }
            for item in items
        ],
    }


def render_faq_section(items: list[dict], heading: str = "Frequently Asked Questions") -> str:
    blocks = []
    for item in items:
        link_html = ""
        if item.get("link_url") and item.get("link_label"):
            link_html = f'<div class="ko-faq-link"><a href="{item["link_url"]}">{html.escape(item["link_label"])} &rarr;</a></div>'
        blocks.append(
            f'<details class="ko-faq-item" open><summary>{html.escape(item["q"])}</summary><p>{html.escape(item["a"])}</p>{link_html}</details>'
        )
    return f"""<section id="faq">
        <h2>{html.escape(heading)}</h2>
        <div class="ko-faq-list">
          {"".join(blocks)}
        </div>
      </section>"""


def render_related(pages_data: dict, related_urls: list[str]) -> str:
    by_url = {p["url"]: p for p in pages_data["pages"]}
    cards = []
    for u in related_urls:
        p = by_url.get(u)
        if not p:
            continue
        title = p.get("card_title") or (f"{pages_data['game']} Guide Hub" if p["url"] == pages_data["hub_url"] else p["short_title"])
        desc = p.get("card_desc") or "Return to the Kaiju Omega hub overview, roster strip, and recent update feed."
        thumb = img_tag(p["thumb"], "", "", eager=False)
        cards.append(
            f'<a class="ko-related-card" href="{p["url"]}">{thumb}<span class="ko-related-body">'
            f'<span class="ko-related-title">{html.escape(title)}</span>'
            f'<span class="ko-related-desc">{html.escape(desc)}</span></span></a>'
        )
    return f"""<section class="ko-related" aria-label="Related guides">
        <h2>Related Kaiju Omega Guides</h2>
        <div class="ko-related-grid">
          {"".join(cards)}
        </div>
      </section>"""


def build_hub_page(
    pages_data: dict,
    codes_data: dict,
    roster_data: dict,
    active_codes: list[dict],
    review_due: list[str],
    updates: list[dict],
) -> str:
    kaiju_list = roster_data["kaiju"]
    roster_count = len(kaiju_list)
    flyers_count = sum(1 for k in kaiju_list if k.get("can_fly"))
    code_label = active_code_count_label(active_codes)
    snap = pages_data["platform_snapshot"]
    pages_date_long = fmt_long_date(pages_data["updated"])
    roblox_upd_short = fmt_short_date(snap["last_updated"])
    roblox_title = pages_data["roblox_current_title"]
    group_short = group_name_short(pages_data)
    group_disp = group_name_display(pages_data)
    faq_items = dynamic_hub_faq(active_codes, codes_data["updated"], pages_data["updated"], roster_count, flyers_count, roblox_title, group_disp)

    title = "Kaiju Omega Guide & Wiki — Codes, Roster & Controls"
    desc = (
        f"Kaiju Omega ({roblox_title}, Place 121212383083318): {code_label}, "
        f"{roster_count} verified fighters, PC/Console controls & Boss Raid G-Coins."
    )

    # Signature 6-fighter strip right below the horizon fold
    strip_items = [k for k in kaiju_list if k.get("featured_strip")][:6]
    strip_html = []
    for k in strip_items:
        tag_text = "Space Fly" if k["can_fly"] else f"{k['attack_slots']} Attacks + G"
        strip_html.append(
            f'<a class="ko-fighter-chip" href="/{SLUG}/kaiju-list/#profile-{k["id"]}">'
            f'{img_tag(k["icon"], "", "", eager=True)}'
            f'<span class="ko-fighter-chip-info">'
            f'<span class="ko-fighter-name">{html.escape(k["name"])}</span>'
            f'<span class="ko-fighter-tag">{html.escape(tag_text)}</span>'
            f'</span></a>'
        )

    # 6 Hub task cards: 2 wide featured + 4 compact (4 page cards + 2 anchor cards)
    page_cards = sorted([p for p in pages_data["pages"] if p.get("card")], key=lambda x: x.get("card_order", 99))
    entry_cards = []
    for p in page_cards:
        feat = " is-featured" if p.get("card_featured") else ""
        c_desc = p["card_desc"]
        if p["slug"] == "codes":
            c_desc = f"Current status: {code_label} on Place 121212383083318, why Kaiju Alpha codes fail here, and free G-Coins sources."
        elif p["slug"] == "kaiju-list":
            c_desc = f"Searchable database of {roster_count} gameplay-verified fighters with attack slots, flight tags, and combat tips."
        entry_cards.append(
            f'<a class="ko-entry-card{feat}" href="{p["url"]}">'
            f'{img_tag(p["thumb"], "", "ko-entry-thumb", eager=bool(p.get("card_featured")))}'
            f'<span class="ko-entry-body">'
            f'<span class="ko-entry-title">{html.escape(p["card_title"])}</span>'
            f'<span class="ko-entry-desc">{html.escape(c_desc)}</span>'
            f'</span></a>'
        )
    for ec in pages_data.get("extra_hub_cards", []):
        entry_cards.append(
            f'<a class="ko-entry-card" href="{ec["url"]}">'
            f'{img_tag(ec["thumb"], "", "ko-entry-thumb", eager=False)}'
            f'<span class="ko-entry-body">'
            f'<span class="ko-entry-title">{html.escape(ec["title"])}</span>'
            f'<span class="ko-entry-desc">{html.escape(ec["desc"])}</span>'
            f'</span></a>'
        )

    review_note = ""
    if review_due:
        review_note = f" (manual re-check overdue since {review_due[0]})"

    if active_codes:
        codes_preview_rows = "".join(
            f'<tr><td><span class="ko-code-badge">{html.escape(c["code"])}</span></td><td>{html.escape(c.get("reward_summary", ""))}</td></tr>'
            for c in active_codes[:3]
        )
        codes_preview_html = (
            f'<p><strong>{html.escape(code_label.capitalize())}</strong> · updated {html.escape(codes_data["updated"])}{html.escape(review_note)}.</p>'
            f'<div class="ko-table-wrap"><table class="ko-table"><thead><tr><th>Code</th><th>Reward</th></tr></thead><tbody>{codes_preview_rows}</tbody></table></div>'
        )
    else:
        codes_preview_html = (
            f'<p><strong>{html.escape(code_label.capitalize())}</strong>{html.escape(review_note)}. '
            f'As of {html.escape(codes_data["updated"])}, no active promo codes are listed in the public Roblox description for '
            f'<strong>{html.escape(pages_data["roblox_current_title"])}</strong>. '
            f'Avoid copying Kaiju Alpha codes (like <code>RETURN</code>) into this game; join Boss Raid events instead (recorded single-match loot footage showed a 25,000 G-Coins pickup prompt plus raid payouts).</p>'
            f'<p><a class="ko-btn ko-btn-ghost" href="/{SLUG}/codes/">Open Full Code Status &amp; Check Guide</a></p>'
        )

    roster_preview_rows = []
    for k in kaiju_list[:4]:
        hp_str = f"{k['sample_max_hp']:,}" if k.get("sample_max_hp") is not None else "—"
        fly_str = "Space Fly" if k["can_fly"] else "Ground"
        roster_preview_rows.append(
            f'<tr><td><a href="/{SLUG}/kaiju-list/#profile-{k["id"]}">{html.escape(k["name"])}</a></td>'
            f'<td>{html.escape(k["role"])}</td><td>{k["attack_slots"]} + G</td><td>{fly_str}</td><td>{hp_str}</td></tr>'
        )

    upd_html = "".join(
        f'<li><span class="ko-update-date">{html.escape(u["date"])}</span><a href="{u["url"]}">{html.escape(u["title"])}</a></li>'
        for u in updates
    )

    ld_blocks = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": f"{pages_data['game']} Guide & Wiki",
            "url": f"https://monstersurvivors.plus/{SLUG}/",
        },
        faq_ld(faq_items),
    ]

    head = render_head(pages_data, title, desc, f"/{SLUG}/", f"/assets/{SLUG}/promo/hero.webp", True, True, ld_blocks)
    hero_img = img_tag(f"/assets/{SLUG}/promo/hero.webp", "Kaiju Omega official artwork showing mecha and evolved kaiju clashing over a city", "", eager=True)

    return f"""{head}
<body class="ko-theme ko-hub" data-format="hub">
{render_header(pages_data, f"/{SLUG}/")}
  <main id="main-content">
    <section class="ko-horizon" aria-label="Kaiju Omega overview">
      <div class="ko-wrap ko-horizon-inner">
        <div>
          <span class="ko-eyebrow">Unofficial Roblox Hub · Now Titled Kaiju Infinity</span>
          <h1>Kaiju Omega Guide &amp; Wiki</h1>
          <p class="ko-status-line">
            <span>Roblox (PC / Mobile / Console)</span>
            <span>·</span>
            <span>Free to Play</span>
            <span>·</span>
            <span>Roblox Updated {html.escape(roblox_upd_short)}</span>
            <span>·</span>
            <span>Updated {html.escape(pages_data['updated'])}</span>
          </p>
          <p class="ko-horizon-lead">
            Looking for <strong>Kaiju Omega</strong> on Roblox? As of {html.escape(pages_date_long)}, the experience by <strong>{html.escape(group_disp)}</strong> is live as
            <strong>{html.escape(pages_data['roblox_current_title'])}</strong> (Place <code>121212383083318</code>). Track current code status,
            compare {roster_count} gameplay-checked fighters, master PC and PlayStation controls, and farm G-Coins from Boss Raids.
          </p>
          <div class="ko-hero-actions">
            <a class="ko-btn ko-btn-primary" href="/{SLUG}/codes/">Check Codes ({html.escape(code_label)})</a>
            <a class="ko-btn ko-btn-secondary" href="/{SLUG}/kaiju-list/">Browse {roster_count} Kaiju</a>
            <a class="ko-btn ko-btn-ghost" href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Play on Roblox</a>
          </div>
        </div>
        <aside class="ko-terminal" aria-label="Verified Roblox experience snapshot">
          <div class="ko-terminal-art">{hero_img}</div>
          <div class="ko-terminal-body">
            <div class="ko-terminal-row"><span class="ko-terminal-label">Current Roblox Title</span><span class="ko-terminal-val ko-terminal-val-gold">{html.escape(pages_data['roblox_current_title'])}</span></div>
            <div class="ko-terminal-row"><span class="ko-terminal-label">Official Creator Group</span><span class="ko-terminal-val">{html.escape(group_short)} (ID 879593332)</span></div>
            <div class="ko-terminal-row"><span class="ko-terminal-label">Current Code Status</span><span class="ko-terminal-val">{html.escape(code_label.capitalize())}</span></div>
            <div class="ko-terminal-row"><span class="ko-terminal-label">Main Currency / Cap</span><span class="ko-terminal-val">G-Coins · Max Level 200</span></div>
            <div class="ko-terminal-row"><span class="ko-terminal-label">API Snapshot ({html.escape(snap['sampled_utc'])})</span><span class="ko-terminal-val">{snap['visits']:,} visits · {snap['approval_pct']}% rating</span></div>
          </div>
        </aside>
      </div>
    </section>

    <section class="ko-strip-band" aria-label="Featured verified kaiju shortcuts">
      <div class="ko-wrap">
        <div class="ko-strip-head">
          <h2 class="ko-strip-title" style="margin:0;padding:0;border:none;font-size:0.88rem;">Verified Roster Shortcuts ({roster_count} Fighters)</h2>
          <a class="ko-strip-all" href="/{SLUG}/kaiju-list/">View full database &rarr;</a>
        </div>
        <div class="ko-roster-strip">
          {"".join(strip_html)}
        </div>
      </div>
    </section>

    <div class="ko-wrap">
      <section class="ko-hub-section" data-hub-entries aria-label="Core Kaiju Omega guides">
        <h2>Start Here: Core Kaiju Omega Guides</h2>
        <div class="ko-entries-grid">
          {"".join(entry_cards)}
        </div>
      </section>

      <section class="ko-hub-section" aria-label="Live code and roster data preview">
        <h2>Live Tracker: Codes &amp; Endgame Fighter Snapshot</h2>
        <div class="ko-preview-grid">
          <div class="ko-preview-panel">
            <h3>Official Code Status</h3>
            {codes_preview_html}
          </div>
          <div class="ko-preview-panel">
            <h3>Top Verified Endgame &amp; High-Tier Picks</h3>
            <div class="ko-table-wrap">
              <table class="ko-table">
                <thead>
                  <tr><th>Kaiju</th><th>Role</th><th>Kit</th><th>Mobility</th><th>Sample L200 HP</th></tr>
                </thead>
                <tbody>
                  {"".join(roster_preview_rows)}
                </tbody>
              </table>
            </div>
            <p><a href="/{SLUG}/kaiju-list/?category=Endgame#roster-table">Filter all {roster_count} verified fighters &rarr;</a></p>
          </div>
        </div>
      </section>

      <section class="ko-hub-section" id="name-change">
        <h2>Why Kaiju Omega Is Listed as Kaiju Infinity on Roblox</h2>
        <div class="ko-answer">
          <p><strong>Direct answer:</strong> Search Roblox for <strong>{html.escape(pages_data['roblox_current_title'])}</strong> published by <strong>{html.escape(group_disp)}</strong> (Group ID <code>879593332</code>, Place ID <code>121212383083318</code>, Universe <code>10612180512</code>). As of {html.escape(pages_date_long)}, this is the group's sole public experience; its game icon displays <em>Kaiju Infinity</em> while its fifth official Roblox thumbnail still carries the <em>KAIJU OMEGA</em> logo.</p>
        </div>
        <div class="ko-table-wrap">
          <table class="ko-table">
            <thead>
              <tr><th>Check Item</th><th>Kaiju Omega (This Hub)</th><th>Kaiju Alpha (Separate Game)</th></tr>
            </thead>
            <tbody>
              <tr><td>Current Roblox Title</td><td><strong>{html.escape(pages_data['roblox_current_title'])}</strong></td><td>Kaiju Alpha (Update 58)</td></tr>
              <tr><td>Place ID</td><td><code>121212383083318</code></td><td><code>127403135954624</code></td></tr>
              <tr><td>Creator Group</td><td>{html.escape(group_disp)} (ID 879593332)</td><td>SULU OPPA (ID 706620526, Verified)</td></tr>
              <tr><td>In-Game Currency</td><td><strong>G-Coins</strong></td><td>Cells</td></tr>
              <tr><td>Promo Codes Shared?</td><td>No — check <a href="/{SLUG}/codes/">Kaiju Omega Codes</a></td><td>Separate — see <a href="/kaiju-alpha/codes/">Kaiju Alpha Codes</a></td></tr>
            </tbody>
          </table>
        </div>
      </section>

      <section class="ko-hub-section">
        <h2>Recent Hub Updates</h2>
        <ul class="ko-updates-list">
          {upd_html}
        </ul>
      </section>

      <div class="ko-hub-section">
        {render_faq_section(faq_items)}
      </div>
    </div>
  </main>
{render_footer(pages_data, updates)}"""


def build_codes_page(
    pages_data: dict,
    codes_data: dict,
    active_codes: list[dict],
    expired_codes: list[dict],
    review_due: list[str],
    updates: list[dict],
) -> str:
    code_label = active_code_count_label(active_codes)
    n = len(active_codes)
    codes_month_year = fmt_month_year(codes_data["updated"])
    title = f"Kaiju Omega Codes ({codes_month_year}) — Status & Kaiju Infinity"
    desc = (
        f"Kaiju Omega (Kaiju Infinity Place 121212383083318) codes: {code_label} as of "
        f"{codes_data['updated']}. See why Kaiju Alpha codes fail and Boss Raid G-Coins tips."
    )

    group_short = group_name_short(pages_data)
    group_disp = group_name_display(pages_data)
    review_banner = ""
    if review_due:
        review_banner = (
            f'<div class="ko-alert"><strong>Re-verification notice:</strong> Scheduled review date '
            f'<code>{html.escape(review_due[0])}</code> has passed. Confirm new drops in the official {html.escape(group_disp)} group before redeeming.</div>'
        )

    roblox_title = pages_data["roblox_current_title"]
    roblox_title_html = html.escape(roblox_title)
    if active_codes:
        rows = []
        for c in active_codes:
            rows.append(
                f'<tr><td><span class="ko-code-badge" data-code-text>{html.escape(c["code"])}</span></td>'
                f'<td>{html.escape(c.get("reward_summary", ""))}</td>'
                f'<td>{html.escape(c.get("added", codes_data["updated"]))}</td>'
                f'<td><button type="button" class="ko-copy-btn" data-copy-code="{html.escape(c["code"])}">Copy</button></td></tr>'
            )
        active_table_body = "".join(rows)
        lead_answer = (
            f"<strong>{n} active Kaiju Omega code{'s are' if n != 1 else ' is'} currently listed</strong> for "
            f"{roblox_title_html} (Place <code>121212383083318</code>), last checked {html.escape(codes_data['updated'])}."
        )
    else:
        active_table_body = (
            '<tr><td><span class="ko-code-badge">None active</span></td>'
            '<td>No active promo codes listed in public Roblox descriptions as of check date</td>'
            f'<td>Checked {html.escape(codes_data["updated"])}</td>'
            '<td><a href="#free-g-coins">Farm G-Coins</a></td></tr>'
        )
        lead_answer = (
            f"<strong>No active codes are currently listed for Kaiju Omega ({roblox_title_html}).</strong> "
            f"As of {html.escape(codes_data['updated'])}, the public Roblox game description for Place <code>121212383083318</code> "
            f"and the {html.escape(group_disp)} group description (ID <code>879593332</code>) list no active promo codes. Codes like <code>RETURN</code> "
            f"and <code>NOLIMITTOTHELARVA</code> belong to Kaiju Alpha and will not work in Kaiju Infinity."
        )

    mis_rows = "".join(
        f'<tr><td><span class="ko-code-badge">{html.escape(m["code"])}</span></td>'
        f'<td>{html.escape(m["actual_game"])}</td><td>{html.escape(m["why_it_fails"])}</td></tr>'
        for m in codes_data.get("misattributed_codes", [])
    )

    exp_rows = ""
    if expired_codes:
        exp_rows = "".join(
            f'<tr><td><span class="ko-code-badge">{html.escape(e["code"])}</span></td>'
            f'<td>{html.escape(e.get("previous_reward", ""))}</td><td>{html.escape(e.get("status", "Expired"))}</td></tr>'
            for e in expired_codes
        )
    else:
        exp_rows = '<tr><td>None recorded</td><td>No retired official Kaiju Omega codes logged yet</td><td>Tracked</td></tr>'

    faq_items = [
        {
            "q": "Why are RETURN and NOLIMITTOTHELARVA not working in Kaiju Omega?",
            "a": f"Those codes were published by SULU OPPA for Kaiju Alpha (Place 127403135954624), which is a different Roblox game using Cells. Kaiju Omega runs under {group_disp} (Place 121212383083318) as {roblox_title} and does not share Kaiju Alpha's code list.",
        },
        {
            "q": "Where can you check for official Kaiju Omega code updates?",
            "a": f"Check the official {group_disp} Roblox group (Group ID 879593332) and the {roblox_title} game page description (Place 121212383083318) after major patches to verify whether any official promo codes have been added.",
        },
        {
            "q": "What is a strong free way to earn G-Coins without codes?",
            "a": "Join server-wide Boss Raid events in the circular arena and collect boss-clear payouts and ground coin pickups, while rotating into Juggernaut and Last Man Standing during Coins x2 windows.",
        },
    ]

    ld_blocks = [
        breadcrumb_ld(pages_data, "Codes", f"/{SLUG}/codes/"),
        faq_ld(faq_items),
    ]

    head = render_head(
        pages_data, title, desc, f"/{SLUG}/codes/", f"/assets/{SLUG}/frames/city-combat-kiryu.webp", False, True, ld_blocks
    )
    frame_hud = img_tag(
        f"/assets/{SLUG}/frames/city-combat-kiryu.webp",
        "Kaiju Omega in-game city HUD showing the top-left Menu button, settings gear icon, and Juggernaut event countdown timer",
        "",
        eager=False,
    )
    frame_loot = img_tag(
        f"/assets/{SLUG}/frames/boss-raid-loot.webp",
        "Supernova Boss Raid completion screen in Kaiju Omega showing +12,500 G-Coins Boss Raid loot, +3,500 max-level bonus, and 25,000 G-Coins pickup",
        "",
        eager=False,
    )

    return f"""{head}
<body class="ko-theme ko-guide" data-format="codes">
{render_header(pages_data, f"/{SLUG}/codes/")}
  <main id="main-content" class="ko-guide-main">
    <div class="ko-wrap ko-article">
      {render_breadcrumb(pages_data, "Codes")}
      <div class="ko-page-head">
        <h1>Kaiju Omega Codes ({html.escape(codes_month_year)})</h1>
        <p class="ko-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(codes_data['updated'])} · {html.escape(pages_data['version_label'])}</p>
      </div>

      <div class="ko-answer">
        <p>{lead_answer}</p>
      </div>
      {review_banner}

      <p><strong>{html.escape(code_label)} · updated {html.escape(codes_data['updated'])}</strong></p>
      <div class="ko-table-wrap">
        <table class="ko-table">
          <thead>
            <tr><th>Code</th><th>Reward / Status</th><th>Added / Checked</th><th>Action</th></tr>
          </thead>
          <tbody>
            {active_table_body}
          </tbody>
        </table>
      </div>

      <nav class="ko-toc" aria-label="On this page">
        <a href="#how-to-check">How to Check &amp; Redeem</a>
        <a href="#alpha-vs-omega">Misattributed Codes</a>
        <a href="#expired-codes">Expired Codes</a>
        <a href="#free-g-coins">Fast Free G-Coins</a>
        <a href="#multilingual-status">ES / PT / ID Status</a>
        <a href="#faq">FAQ</a>
      </nav>

      <h2 id="how-to-check">How to Verify Official Codes &amp; Patch Notices</h2>
      <ol class="ko-steps">
        <li>Open the verified experience: <a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">{html.escape(pages_data['official_game_label'])}</a> (confirm the creator reads <strong>{html.escape(group_short)}</strong> and Place ID is <code>121212383083318</code>).</li>
        <li>Before launching, check the Roblox game description and the <a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">{html.escape(pages_data['official_group_label'])}</a> page for any official announcement or newly listed promo strings.</li>
        <li>Compare any string you find online against the misattributed Kaiju Alpha list below so you do not waste time testing codes from a different experience.</li>
        <li>If the developer adds a promo-code redemption system in a future update, enter verified codes exactly as capitalized and re-check group membership requirements.</li>
      </ol>
      <figure class="ko-figure">
        {frame_hud}
        <figcaption>In-game city combat HUD showing the top-left Menu button, settings gear icons, bottom skill bar, and Juggernaut countdown timer.</figcaption>
      </figure>

      <h2 id="alpha-vs-omega">Codes That Do Not Work Here (Kaiju Alpha Mix-Up)</h2>
      <p>Many third-party code pages list Kaiju Alpha codes under the Kaiju Omega name. If you are playing <strong>Kaiju Alpha</strong> instead of Kaiju Omega / Kaiju Infinity, use our separate <a href="/kaiju-alpha/codes/">Kaiju Alpha Codes</a> tracker.</p>
      <div class="ko-table-wrap">
        <table class="ko-table">
          <thead>
            <tr><th>Code</th><th>Actual Game</th><th>Why It Fails in Kaiju Omega</th></tr>
          </thead>
          <tbody>
            {mis_rows}
          </tbody>
        </table>
      </div>

      <h2 id="expired-codes">Expired Kaiju Omega Codes</h2>
      <div class="ko-table-wrap">
        <table class="ko-table">
          <thead>
            <tr><th>Code</th><th>Previous Reward</th><th>Status</th></tr>
          </thead>
          <tbody>
            {exp_rows}
          </tbody>
        </table>
      </div>

      <h2 id="free-g-coins">Best Free G-Coins Alternative While 0 Codes Are Active</h2>
      <p>Because Kaiju Omega runs on <strong>G-Coins</strong> rather than promo-code handouts, active server events are the main free progression source. In recorded single-match Supernova Boss Raid footage, clearing the boss displayed a <strong>+12,500 G-Coins Boss Raid loot</strong> popup, a <strong>+3,500 G-Coins</strong> max-level bonus, and a <strong>25,000 G-Coins</strong> pick-up prompt on the arena floor (actual payouts may vary by match and patch).</p>
      <figure class="ko-figure">
        {frame_loot}
        <figcaption>Single-match Supernova Boss Raid reward example showing Boss Raid loot, max-level G-Coins bonus, and the 25,000 G-Coins ground pickup.</figcaption>
      </figure>
      <p>Follow the full event timer rotation in our <a href="/{SLUG}/boss-raid-and-g-coins/">Boss Raid &amp; G-Coins Farming Guide</a>.</p>

      <h2 id="multilingual-status">Quick Status in Español, Português &amp; Bahasa Indonesia</h2>
      <ul>
        <li><strong>Español (Códigos de Kaiju Omega):</strong> Hasta el {html.escape(codes_data['updated'])}, hay <strong>{n} códigos activos</strong> en <em>{roblox_title_html}</em> (grupo {html.escape(group_short)}, Place <code>121212383083318</code>). Los códigos como <code>RETURN</code> son de <a href="/kaiju-alpha/es/codigos/">Kaiju Alpha</a>.</li>
        <li><strong>Português (Códigos de Kaiju Omega):</strong> Em {html.escape(codes_data['updated'])}, há <strong>{n} códigos ativos</strong> em <em>{roblox_title_html}</em> (Place <code>121212383083318</code>). Se você joga Kaiju Alpha, veja <a href="/kaiju-alpha/pt/codigos/">Códigos de Kaiju Alpha</a>.</li>
        <li><strong>Bahasa Indonesia (Kode Kaiju Omega):</strong> Per {html.escape(codes_data['updated'])}, belum ada kode aktif resmi untuk <em>{roblox_title_html}</em> (grup {html.escape(group_short)}). Kumpulkan G-Coins cepat lewat event Boss Raid.</li>
      </ul>

      {render_faq_section(faq_items)}
      {render_related(pages_data, pages_data["pages"][1]["related"])}
    </div>
  </main>
{render_footer(pages_data, updates)}"""


def build_roster_page(pages_data: dict, roster_data: dict, updates: list[dict]) -> str:
    kaiju = roster_data["kaiju"]
    total = len(kaiju)
    flyers = sum(1 for k in kaiju if k.get("can_fly"))
    five_slot = sum(1 for k in kaiju if k.get("attack_slots") == 5)
    title = f"Kaiju Omega Kaiju List — All {total} Verified Fighters & Moves"
    desc = (
        f"Filter all {total} gameplay-verified Kaiju Omega (Kaiju Infinity) fighters: Earth Godzilla, "
        f"Void Ghidorah, Ultraman, Gamera, Shimo, attack slots, {flyers} flyers, and tips."
    )

    categories = ["All", "Endgame", "MonsterVerse", "Godzilla Variants", "Crossover & Tokusatsu", "Flyers"]
    cat_buttons = "".join(
        f'<button type="button" class="ko-cat-btn" data-ko-cat="{html.escape(c)}" aria-pressed="{"true" if c == "All" else "false"}">{html.escape(c)}</button>'
        for c in categories
    )

    table_rows = []
    profile_cards = []
    for idx, k in enumerate(kaiju):
        hp_num = k["sample_max_hp"] if k.get("sample_max_hp") is not None else -1
        hp_display = f"{k['sample_max_hp']:,}" if k.get("sample_max_hp") is not None else "—"
        fly_text = "Yes (Space)" if k["can_fly"] else "No"
        fly_attr = "true" if k["can_fly"] else "false"
        thumb = img_tag(k["icon"], "", "ko-entity-thumb", eager=(idx < 6))
        # First column links to #profile-{id} below (never self-looping tr#id)
        table_rows.append(
            f'<tr data-kaiju-id="{k["id"]}" data-name="{html.escape(k["name"])}" '
            f'data-category="{html.escape(k["category"])}" data-attacks="{k["attack_slots"]}" '
            f'data-hp="{hp_num}" data-fly="{fly_attr}" data-order="{idx}">'
            f'<td><div class="ko-entity-cell">{thumb}<a href="#profile-{k["id"]}">{html.escape(k["name"])}</a></div></td>'
            f'<td>{html.escape(k["category"])}</td>'
            f'<td>{html.escape(k["role"])}</td>'
            f'<td>{k["attack_slots"]}</td>'
            f'<td>{fly_text}</td>'
            f'<td>{hp_display}</td>'
            f'</tr>'
        )
        p_img = img_tag(k["icon"], "", "ko-profile-img", eager=False)
        energy_pill = f'<span class="ko-pill ko-pill-teal">Sample Energy: {k["sample_energy"]}</span>' if k.get("sample_energy") is not None else ""
        hp_pill = f'<span class="ko-pill ko-pill-gold">Sample L200 HP: {k["sample_max_hp"]:,}</span>' if k.get("sample_max_hp") is not None else ""
        profile_cards.append(
            f'<article class="ko-profile-card" id="profile-{k["id"]}" data-kaiju-id="{k["id"]}">'
            f'<div class="ko-profile-head">{p_img}<div>'
            f'<h3>{html.escape(k["name"])}</h3>'
            f'<div class="ko-profile-meta">'
            f'<span class="ko-pill ko-pill-mag">{html.escape(k["category"])}</span>'
            f'<span class="ko-pill">{k["attack_slots"]} Attacks + G Ult</span>'
            f'<span class="ko-pill">{html.escape(k["special_key"])}</span>'
            f'{hp_pill}{energy_pill}'
            f'</div></div></div>'
            f'<p>{html.escape(k["summary"])}</p>'
            f'<div class="ko-profile-tip"><strong>Combat tip:</strong> {html.escape(k["combat_tip"])}</div>'
            f'</article>'
        )

    unverified_pills = " · ".join(html.escape(n) for n in roster_data.get("community_searched_unverified", []))

    faq_items = [
        {
            "q": "Who are the strongest endgame kaiju in Kaiju Omega?",
            "a": "Earth Godzilla (single-match Level 200 HUD reading of 11,400 HP) and Void Ghidorah (11,000 HP with Space Flight) anchor the endgame roster. Both can be worked toward through G-Coins grinding rather than paid passes.",
        },
        {
            "q": "Why are some searched kaiju marked as unverified below?",
            "a": "Kaiju Omega rotates models across frequent updates under its Kaiju Infinity title. This database only lists the 15 fighters with confirmed December 2026 in-game footage and HUD data so you do not waste time chasing removed or renamed models.",
        },
        {
            "q": "How many kaiju have 5 attack slots?",
            "a": f"{five_slot} of the {total} verified fighters carry 5 attack keys plus G Ultimate: Evolved Godzilla, Thermonuclear Godzilla, Supernova Kong, Ultraman, Omega Man, Rawa, and Thundatross.",
        },
    ]

    ld_blocks = [
        breadcrumb_ld(pages_data, "Kaiju List", f"/{SLUG}/kaiju-list/"),
        faq_ld(faq_items),
    ]

    head = render_head(
        pages_data, title, desc, f"/{SLUG}/kaiju-list/", f"/assets/{SLUG}/icons/earth-godzilla.webp", False, True, ld_blocks
    )

    return f"""{head}
<body class="ko-theme ko-guide" data-format="database">
{render_header(pages_data, f"/{SLUG}/kaiju-list/")}
  <main id="main-content" class="ko-guide-main">
    <div class="ko-wrap ko-article-wide">
      {render_breadcrumb(pages_data, "Kaiju List")}
      <div class="ko-page-head">
        <h1>Kaiju Omega Kaiju List ({total} Verified Fighters)</h1>
        <p class="ko-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(roster_data['updated'])} · {html.escape(pages_data['version_label'])}</p>
      </div>

      <div class="ko-answer">
        <p>Filter all <strong>{total} gameplay-verified Kaiju Omega (Kaiju Infinity) fighters</strong> by category or flight capability ({flyers} Space Flight picks), and sort by attack slot count ({five_slot} five-skill kits) or sample Level 200 HP. Cells marked <code>—</code> have no confirmed single-match Level 200 HP reading yet.</p>
      </div>

      <section id="roster-table" aria-label="Searchable kaiju roster database">
        <div class="ko-toolbar filter-bar">
          <div class="ko-field">
            <label for="ko-roster-search">Search kaiju, role, or category</label>
            <input id="ko-roster-search" class="ko-input" type="search" placeholder="e.g. Void Ghidorah, Ultraman, Space, Tank..." autocomplete="off">
          </div>
          <div class="ko-field">
            <label for="ko-roster-sort">Sort fighters</label>
            <select id="ko-roster-sort" class="ko-select">
              <option value="featured">Recommended Order</option>
              <option value="hp-desc">Sample Max HP (High to Low)</option>
              <option value="attacks-desc">Attack Slots (High to Low)</option>
              <option value="name-asc">Name (A to Z)</option>
            </select>
          </div>
          <div class="ko-cat-bar" role="group" aria-label="Filter by category">
            {cat_buttons}
          </div>
        </div>
        <p id="ko-roster-count" class="ko-count-bar" aria-live="polite">Showing {total} of {total} verified kaiju</p>
        <div class="ko-table-wrap">
          <table id="ko-roster-table" class="ko-table">
            <thead>
              <tr>
                <th>Kaiju</th>
                <th>Category</th>
                <th>Combat Role</th>
                <th>Attack Slots</th>
                <th>Can Fly</th>
                <th>Sample L200 HP</th>
              </tr>
            </thead>
            <tbody>
              {"".join(table_rows)}
              <tr id="ko-roster-empty" hidden>
                <td colspan="6">No verified kaiju match your current filter. Clear the search box or select <strong>All</strong> to view all {total} fighters.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <h2 id="fighter-profiles">Verified Fighter Profiles &amp; Combat Tips</h2>
      <p>Select any fighter name above to jump straight to its full kit breakdown. Need the exact PC, PlayStation, and mobile buttons? Check the <a href="/{SLUG}/controls-and-beginner-guide/">Controls &amp; Beginner Guide</a>.</p>
      <div class="ko-profile-grid">
        {"".join(profile_cards)}
      </div>

      <h2 id="community-searched">Frequently Searched Kaiju Pending Verification</h2>
      <p>Players also search for the following names across YouTube and Roblox discussions, though their current availability in Place <code>121212383083318</code> has not been verified in December 2026 live HUD footage: <strong>{unverified_pills}</strong>. Check the in-game Menu roster after major Friday updates before saving G-Coins exclusively for rotated characters.</p>

      {render_faq_section(faq_items)}
      {render_related(pages_data, pages_data["pages"][2]["related"])}
    </div>
  </main>
{render_footer(pages_data, updates)}"""


def build_controls_page(pages_data: dict, codes_data: dict, updates: list[dict]) -> str:
    title = "Kaiju Omega Controls & Beginner Guide — PC, Console, Mobile"
    desc = "Verified Kaiju Omega (Kaiju Infinity) controls for PC, PlayStation, and Mobile, HUD bars (Max Level 200, G-Coins), and your first 30 minutes."

    faq_items = [
        {
            "q": "What is the max level in Kaiju Omega?",
            "a": "In-game HUD footage confirms a Level 200 cap, where the green EXP bar turns gold and reads MAX LEVEL. Once maxed, Boss Raid completions convert extra progression into bonus G-Coins.",
        },
        {
            "q": "How do you fly in Kaiju Omega on PC?",
            "a": "Press Space to trigger Fly or Space Flight on aerial fighters such as Void Ghidorah, Ultraman, and Gamera. Grounded titans display Sprint (Shift) or a stance button (such as V on Earth Godzilla) instead.",
        },
        {
            "q": "Can you play Kaiju Omega on PlayStation or mobile?",
            "a": "Yes. PlayStation controllers map Attacks 1–4 to Square/Triangle/Circle/Cross, Attack 5 to R2, Ultimate to L2, and Roars to D-Pad Right/Left. Mobile players get touch buttons for Lock-On, M1 Punch, Sprint, and Block on the right side of the screen.",
        },
    ]
    ld_blocks = [
        breadcrumb_ld(pages_data, "Controls & Guide", f"/{SLUG}/controls-and-beginner-guide/"),
        faq_ld(faq_items),
    ]
    head = render_head(
        pages_data, title, desc, f"/{SLUG}/controls-and-beginner-guide/", f"/assets/{SLUG}/frames/hud-pc-controls.webp", False, True, ld_blocks
    )
    fig_pc = img_tag(
        f"/assets/{SLUG}/frames/hud-pc-controls.webp",
        "Earth Godzilla Level 200 PC HUD in Kaiju Omega displaying keys 1 to 4, G Ultimate, R and T Roars, V, Shift Sprint, Exp x2, Coins x2, and G-Coins",
        "",
        eager=True,
    )
    fig_fly = img_tag(
        f"/assets/{SLUG}/frames/hud-flight-void.webp",
        "Void Ghidorah in-game HUD showing the Space Fly keybind alongside Health, Max Level, Energy, and Ultimate bars",
        "",
        eager=False,
    )
    fig_ps = img_tag(
        f"/assets/{SLUG}/frames/hud-console-events.webp",
        "Evolved Godzilla PlayStation controller HUD showing Square, Triangle, Circle, Cross, R2 Attack 5, L2 Ultimate, and Next Juggernaut timer",
        "",
        eager=False,
    )
    fig_mob = img_tag(
        f"/assets/{SLUG}/frames/supernova-kong-duel.webp",
        "Supernova Kong mobile gameplay HUD showing right-hand Lock-On, M1 melee fist, Sprint, and Shield Block touch buttons",
        "",
        eager=False,
    )

    return f"""{head}
<body class="ko-theme ko-guide" data-format="beginner">
{render_header(pages_data, f"/{SLUG}/controls-and-beginner-guide/")}
  <main id="main-content" class="ko-guide-main">
    <div class="ko-wrap ko-article">
      {render_breadcrumb(pages_data, "Controls & Guide")}
      <div class="ko-page-head">
        <h1>Kaiju Omega Controls &amp; Beginner Guide</h1>
        <p class="ko-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(pages_data['pages'][3]['updated'])} · {html.escape(pages_data['version_label'])}</p>
      </div>

      <div class="ko-answer">
        <p><strong>First 30 Minutes Action Plan:</strong></p>
        <ol class="ko-steps">
          <li>Join <a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">{html.escape(pages_data['roblox_current_title'])}</a> (Place <code>121212383083318</code> by {html.escape(group_name_short(pages_data))}).</li>
          <li>Spawn on <a href="/{SLUG}/kaiju-list/#profile-godzilla-2019">Godzilla 2019</a> or <a href="/{SLUG}/kaiju-list/#profile-kiryu">Kiryu</a> and smash downtown blocks for early G-Coins.</li>
          <li>Manage Energy (blue) and trigger Ultimate (<code>G</code> / <code>L2</code>) at <code>100/100</code>.</li>
          <li>Drop city farming immediately when bottom-left <strong>Boss Raid</strong> or <strong>Juggernaut</strong> starts.</li>
          <li>Level one fighter to <strong>Level 200 (Max Level)</strong> so boss clears pay extra G-Coins.</li>
          <li>Unlock a flyer (<a href="/{SLUG}/kaiju-list/#profile-gamera">Gamera</a> / <a href="/{SLUG}/kaiju-list/#profile-ultraman">Ultraman</a>) before saving for <a href="/{SLUG}/kaiju-list/#profile-void-ghidorah">Void Ghidorah</a> or <a href="/{SLUG}/kaiju-list/#profile-earth-godzilla">Earth Godzilla</a>.</li>
        </ol>
      </div>

      <h2 id="controls-table">Verified Controls (PC, PlayStation &amp; Mobile)</h2>
      <nav class="ko-toc" aria-label="On this page">
        <a href="#controls-table">Controls</a>
        <a href="#hud-breakdown">HUD Bars</a>
        <a href="#beginner-mistakes">Early Mistakes</a>
        <a href="#faq">FAQ</a>
      </nav>
      <p>Every binding below is taken directly from active Kaiju Omega / Kaiju Infinity combat HUD bars. Note that Attack 5 only appears on 5-skill fighters (such as Evolved Godzilla, Ultraman, Omega Man, Rawa, and Thundatross).</p>
      <div class="ko-table-wrap">
        <table class="ko-table">
          <thead>
            <tr><th>Action</th><th>PC Keyboard / Mouse</th><th>PlayStation Controller</th><th>Mobile Touch</th></tr>
          </thead>
          <tbody>
            <tr><td>Basic Melee Combo (M1)</td><td>Left Click (M1)</td><td>R1 / Basic Trigger</td><td>Right-side Fist button</td></tr>
            <tr><td>Attack 1 – Attack 4</td><td>Keys <code>1</code>, <code>2</code>, <code>3</code>, <code>4</code></td><td><code>Square</code>, <code>Triangle</code>, <code>Circle</code>, <code>Cross</code></td><td>Bottom skill slots 1–4</td></tr>
            <tr><td>Attack 5 (5-Skill Kaiju)</td><td>Key <code>5</code></td><td><code>R2</code></td><td>Bottom skill slot 5</td></tr>
            <tr><td>Ultimate / Special</td><td>Key <code>G</code> (at 100/100 bar)</td><td><code>L2</code></td><td>Bottom Ultimate button</td></tr>
            <tr><td>Roar 1 / Roar 2</td><td>Keys <code>R</code> / <code>T</code></td><td><code>D-Right</code> / <code>D-Left</code></td><td>Bottom Roar 1 / Roar 2 slots</td></tr>
            <tr><td>Fly / Space Flight</td><td><code>Space</code> (aerial kaiju)</td><td>Jump / Flight prompt</td><td>Flight / Up-Down toggle</td></tr>
            <tr><td>Sprint / Stance / Block</td><td><code>Shift</code> Sprint · <code>V</code> (Earth G)</td><td>Stick / Guard prompt</td><td>Right-side Sprint &amp; Shield buttons</td></tr>
            <tr><td>Switch Kaiju / Settings</td><td>Top-left <strong>Menu</strong> &amp; Gear</td><td>Menu cursor toggle</td><td>Top-left <strong>Menu</strong> pill</td></tr>
          </tbody>
        </table>
      </div>

      <figure class="ko-figure">
        {fig_pc}
        <figcaption>PC skill bar on Level 200 Earth Godzilla showing keys 1–4, G Ultimate, R/T Roars, V, Shift Sprint, and bottom-left Exp x2 / Coins x2 boost timers.</figcaption>
      </figure>

      <h2 id="hud-breakdown">Understanding the Four HUD Bars &amp; Boost Timers</h2>
      <ul>
        <li><strong>Health (Red Bar):</strong> Scales with your kaiju level up to Level 200. Disengage before dropping below 25% HP so you avoid feeding enemy kill streaks while <code>In Combat</code> is active.</li>
        <li><strong>EXP (Green Bar → Gold Max Level):</strong> Leveling to <code>LEVEL 200</code> turns the bar gold (<code>MAX LEVEL</code>) and unlocks bonus G-Coins conversion on boss completions.</li>
        <li><strong>Energy (Blue Bar):</strong> Fuels beam skills and heavy attacks (for example, 360–390 max Energy on endgame titans). Weave M1 strikes between numbered skills to let Energy regenerate.</li>
        <li><strong>Ultimate (Purple Bar):</strong> Charges from <code>0/100</code> to <code>100/100</code> through combat and building destruction. Hold <code>G</code> / <code>L2</code> for boss vulnerability phases or grouped brawlers.</li>
      </ul>
      <figure class="ko-figure">
        {fig_fly}
        <figcaption>Void Ghidorah combat HUD highlighting the dedicated Space Fly slot and four color-coded status meters.</figcaption>
      </figure>
      <figure class="ko-figure">
        {fig_ps}
        <figcaption>Console HUD on Evolved Godzilla displaying PlayStation button glyphs, right-side Up/Down/Lock prompts, and the Next: Juggernaut countdown.</figcaption>
      </figure>

      <h2 id="beginner-mistakes">Common Beginner Mistakes to Avoid</h2>
      <ul>
        <li><strong>Buying too many mid-tier kaiju early:</strong> Spreading G-Coins across five low-level monsters slows your reach to Level 200 and delays endgame picks like Void Ghidorah or Earth Godzilla.</li>
        <li><strong>Ignoring server event countdowns:</strong> City destruction provides steady downtime G-Coins, while rotating server events such as Boss Raids add lump-sum payouts and pickup prompts (see the <a href="/{SLUG}/boss-raid-and-g-coins/">Boss Raid guide</a> for single-match loot samples).</li>
        <li><strong>Entering Kaiju Alpha codes:</strong> Kaiju Omega uses G-Coins and has no active promo codes listed in its public Roblox descriptions as of {html.escape(codes_data['updated'])}; always verify on our <a href="/{SLUG}/codes/">Codes status page</a>.</li>
        <li><strong>Fighting giant tanks face-to-face on mobile without Lock-On:</strong> Toggle the right-hand target lock and shield icons so beams track cleanly while strafing.</li>
      </ul>
      <figure class="ko-figure">
        {fig_mob}
        <figcaption>Mobile touch layout in a Supernova Kong duel showing the Lock-On, Melee Fist, Sprint, and Block buttons.</figcaption>
      </figure>

      {render_faq_section(faq_items)}
      {render_related(pages_data, pages_data["pages"][3]["related"])}
    </div>
  </main>
{render_footer(pages_data, updates)}"""


def build_boss_raid_page(pages_data: dict, updates: list[dict]) -> str:
    title = "Kaiju Omega Boss Raid & G-Coins Guide — Supernova Farming"
    desc = "Boss Raid & G-Coins farming guide for Kaiju Omega (Kaiju Infinity): single-match Supernova raid payouts, pickup prompts, and event rotation."

    faq_items = [
        {
            "q": "How much G-Coins can a Supernova Boss Raid drop?",
            "a": "In recorded single-match Boss Raid footage, defeating the boss awarded +12,500 G-Coins (Boss Raid loot), +3,500 G-Coins as a max-level bonus, plus a 25,000 G-Coins pick-up bundle on the arena floor. Actual server payouts may vary by contribution and patch tuning.",
        },
        {
            "q": "Can you unlock Void Ghidorah and Earth Godzilla without spending Robux?",
            "a": "Yes. Both Void Ghidorah and Earth Godzilla are grindable free-to-play through G-Coins farming; chaining Boss Raids, Juggernaut events, and Coins x2 windows is a high-yield F2P farming route.",
        },
        {
            "q": "What world events rotate in Kaiju Omega?",
            "a": "Active server timers cycle through Boss Raid (such as the Supernova Boss arena), Juggernaut, and Last Man Standing, tracked in the bottom-left HUD above your G-Coins total.",
        },
    ]
    ld_blocks = [
        breadcrumb_ld(pages_data, "Boss Raid & G-Coins", f"/{SLUG}/boss-raid-and-g-coins/"),
        faq_ld(faq_items),
    ]
    head = render_head(
        pages_data, title, desc, f"/{SLUG}/boss-raid-and-g-coins/", f"/assets/{SLUG}/frames/boss-raid-loot.webp", False, True, ld_blocks
    )
    fig_loot = img_tag(
        f"/assets/{SLUG}/frames/boss-raid-loot.webp",
        "Supernova Boss Raid completion inside the circular white arena showing +12,500 G-Coins Boss Raid loot, +3,500 max-level bonus, and TAP 25,000 G-Coins ground pickup",
        "",
        eager=True,
    )
    fig_arena = img_tag(
        f"/assets/{SLUG}/frames/boss-raid-arena.webp",
        "Multiple kaiju surrounding the Supernova Kong world boss inside the circular Boss Raid arena",
        "",
        eager=False,
    )
    fig_city = img_tag(
        f"/assets/{SLUG}/frames/city-combat-kiryu.webp",
        "Downtown city skyline with Kiryu and bottom-left Juggernaut event timer for downtime G-Coins farming",
        "",
        eager=False,
    )

    return f"""{head}
<body class="ko-theme ko-guide" data-format="location">
{render_header(pages_data, f"/{SLUG}/boss-raid-and-g-coins/")}
  <main id="main-content" class="ko-guide-main">
    <div class="ko-wrap ko-article">
      {render_breadcrumb(pages_data, "Boss Raid & G-Coins")}
      <div class="ko-page-head">
        <h1>Kaiju Omega Boss Raid &amp; G-Coins Farming Guide</h1>
        <p class="ko-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(pages_data['pages'][4]['updated'])} · {html.escape(pages_data['version_label'])}</p>
      </div>

      <div class="ko-answer">
        <p><strong>High-Yield Boss Raid Route:</strong> Watch the bottom-left event timer for <strong>Boss Raid</strong>, bring a flyer or ranged beam kaiju to survive the circular arena, and collect boss-clear payouts plus any dropped floor pickup prompt (single-match Supernova footage showed a <strong>25,000 G-Coins</strong> pickup alongside raid loot).</p>
      </div>

      <figure class="ko-figure">
        {fig_loot}
        <figcaption>Single-match Supernova Boss Raid victory frame showing +12,500 G-Coins Boss Raid loot, +3,500 max-level bonus, and a 25,000 G-Coins pickup prompt.</figcaption>
      </figure>

      <h2 id="supernova-steps">Step-by-Step Supernova Boss Raid Strategy</h2>
      <nav class="ko-toc" aria-label="On this page">
        <a href="#supernova-steps">Boss Raid Steps</a>
        <a href="#event-rotation">Event Rotation</a>
        <a href="#f2p-endgame">F2P Grind Path</a>
        <a href="#faq">FAQ</a>
      </nav>
      <ol class="ko-steps">
        <li><strong>Pre-charge your Ultimate before entering:</strong> Smash nearby buildings while the event countdown drops under 1 minute so you enter the circular Boss Raid arena with <code>100/100</code> purple Ultimate ready.</li>
        <li><strong>Bring mobility or ranged pressure:</strong> Aerial fighters like <a href="/{SLUG}/kaiju-list/#profile-void-ghidorah">Void Ghidorah</a>, <a href="/{SLUG}/kaiju-list/#profile-ultraman">Ultraman</a>, and <a href="/{SLUG}/kaiju-list/#profile-gamera">Gamera</a> — or ranged artillery like <a href="/{SLUG}/kaiju-list/#profile-kiryu">Kiryu</a> — avoid the boss's close-range shockwaves while dealing uninterrupted damage.</li>
        <li><strong>Circle the outer ring during dogpiles:</strong> Supernova Kong cleaves heavily through crowded melee clusters. Rotate around the white arena stairs and unload numbered beam attacks when the boss targets tankier titans.</li>
        <li><strong>Bring a Level 200 kaiju when farming coins:</strong> In recorded Level 200 raid footage, fighting at <code>MAX LEVEL</code> displayed an extra <code>+3,500 G-COINS</code> completion popup ("Your kaiju is at the highest level!").</li>
        <li><strong>Watch the boss's final 10% HP for floor pickup prompts:</strong> Move toward the center as the boss falls so you can interact quickly if a G-Coins pickup prompt spawns (shown as <code>TAP 25,000 G-Coins Pick up</code> in single-match footage).</li>
      </ol>
      <figure class="ko-figure">
        {fig_arena}
        <figcaption>Team Boss Raid fight against Supernova Kong in the circular arena. Keeping distance around the outer floor reduces surprise AoE knockouts.</figcaption>
      </figure>

      <h2 id="event-rotation">World Events &amp; Downtime G-Coins Sources</h2>
      <p>Between Boss Raids, your bottom-left HUD counts down the next server activity alongside active <code>Exp x2</code> and <code>Coins x2</code> timers. Rotate cleanly through all three modes rather than idling in spawn:</p>
      <div class="ko-table-wrap">
        <table class="ko-table">
          <thead>
            <tr><th>Activity / Event</th><th>Where to Track</th><th>Observed Reward Pattern</th><th>Best Fighter Type</th></tr>
          </thead>
          <tbody>
            <tr><td><strong>Boss Raid (Supernova Boss)</strong></td><td>Bottom-left <code>Event: Boss Raid</code></td><td>Single-match sample: +12,500 loot + 3,500 max-level bonus + 25,000 floor drop</td><td>Flyers (Void Ghidorah, Gamera, Ultraman) or ranged beams</td></tr>
            <tr><td><strong>Juggernaut</strong></td><td>Bottom-left <code>Next: Juggernaut</code></td><td>High PvP combat damage &amp; survival payouts</td><td>High-HP tanks (Earth Godzilla, Evolved Godzilla)</td></tr>
            <tr><td><strong>Last Man Standing</strong></td><td>Bottom-left <code>Next: Last Man Standing</code></td><td>Placement G-Coins &amp; EXP burst</td><td>Mobile duelists &amp; flyers (Ultraman, Kong Axe, Gamera)</td></tr>
            <tr><td><strong>Downtown City Destruction</strong></td><td>Open city map (between timers)</td><td>Steady G-Coins &amp; Ultimate meter refill</td><td>Wide-AoE fighters (Thermonuclear Godzilla, Kiryu)</td></tr>
          </tbody>
        </table>
      </div>
      <figure class="ko-figure">
        {fig_city}
        <figcaption>Downtown city combat frame with Kiryu showing the top-left Menu bar and bottom-left Juggernaut event countdown timer.</figcaption>
      </figure>

      <h2 id="f2p-endgame">F2P Grind Path to Void Ghidorah &amp; Earth Godzilla</h2>
      <ol class="ko-steps">
        <li>Push one dependable starter or crossover fighter to <strong>Level 200</strong> so you can benefit from max-level G-Coins bonuses observed in Boss Raid clears.</li>
        <li>Prioritize servers with active <code>Coins x2</code> and <code>Exp x2</code> timers visible in the lower-left HUD.</li>
        <li>Unlock a <strong>Space Flight</strong> fighter (<a href="/{SLUG}/kaiju-list/#profile-gamera">Gamera</a> or <a href="/{SLUG}/kaiju-list/#profile-ultraman">Ultraman</a>) if you struggle to reach arena drops before faster players.</li>
        <li>Spend accumulated G-Coins on your primary endgame target: choose <a href="/{SLUG}/kaiju-list/#profile-void-ghidorah">Void Ghidorah</a> for aerial control and fast raid rotations, or <a href="/{SLUG}/kaiju-list/#profile-earth-godzilla">Earth Godzilla</a> for raw size and 11,400-HP area dominance.</li>
      </ol>

      {render_faq_section(faq_items)}
      {render_related(pages_data, pages_data["pages"][4]["related"])}
    </div>
  </main>
{render_footer(pages_data, updates)}"""


def build_about_page(pages_data: dict, roster_data: dict, updates: list[dict]) -> str:
    roster_count = len(roster_data["kaiju"])
    title = "About the Kaiju Omega Guide Hub — MonsterSurvivors.plus"
    desc = "Editorial methodology, Roblox API verification, and non-affiliation notice for the unofficial Kaiju Omega (Kaiju Infinity) hub."
    ld_blocks = [breadcrumb_ld(pages_data, "About", f"/{SLUG}/about/")]
    head = render_head(pages_data, title, desc, f"/{SLUG}/about/", f"/assets/{SLUG}/promo/icon.webp", False, False, ld_blocks)
    return f"""{head}
<body class="ko-theme ko-guide" data-format="other">
{render_header(pages_data, f"/{SLUG}/about/")}
  <main id="main-content" class="ko-guide-main">
    <div class="ko-wrap ko-article">
      {render_breadcrumb(pages_data, "About")}
      <div class="ko-page-head ko-trust-head">
        {img_tag(f"/assets/{SLUG}/promo/icon.webp", "Kaiju Omega hub icon", "ko-trust-icon", eager=True)}
        <div>
          <h1>About the Kaiju Omega Guide Hub</h1>
          <p class="ko-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(pages_data['pages'][5]['updated'])}</p>
        </div>
      </div>

      <div class="ko-answer">
        <p>This Kaiju Omega (now titled <strong>{html.escape(pages_data['roblox_current_title'])}</strong>) guide hub is an independent, unofficial fan resource published on <strong>MonsterSurvivors.plus</strong>. It is not affiliated with, endorsed by, or connected to {html.escape(group_name_display(pages_data))} (Light Studio Games Group), Toho Company Ltd., Passion Republic Games, or Roblox Corporation.</p>
      </div>

      <h2>How Data in This Hub Is Verified</h2>
      <ul>
        <li><strong>Official Roblox Platform Metadata:</strong> Experience title, Place ID (<code>121212383083318</code>), Universe ID (<code>10612180512</code>), creator group (<code>879593332</code>), and update timestamps are checked directly against Roblox's public Games, Groups, and Votes APIs.</li>
        <li><strong>In-Game Gameplay Verification:</strong> All {roster_count} fighters in our <a href="/{SLUG}/kaiju-list/">Kaiju List</a>, PC/PlayStation/Mobile control bindings, G-Coins HUD labels, and Boss Raid reward samples are cross-checked against live December 2026 gameplay footage.</li>
        <li><strong>Clear Entity Separation:</strong> We explicitly separate Kaiju Omega / Kaiju Infinity from <a href="/kaiju-alpha/">Kaiju Alpha</a> so players do not waste time entering incompatible codes or looking for the wrong currency.</li>
      </ul>

      <h2>Hub Coverage &amp; Corrections</h2>
      <p>This hub covers <a href="/{SLUG}/codes/">Codes &amp; Status</a>, the <a href="/{SLUG}/kaiju-list/">{roster_count}-Fighter Roster Database</a>, <a href="/{SLUG}/controls-and-beginner-guide/">Controls &amp; Beginner Guide</a>, and <a href="/{SLUG}/boss-raid-and-g-coins/">Boss Raid &amp; G-Coins Farming</a>. Because Roblox kaiju experiences update rapidly, stats and roster availability can shift at any time. Report new codes, balance changes, or corrections via our <a href="/{SLUG}/contact/">Contact page</a>.</p>
    </div>
  </main>
{render_footer(pages_data, updates)}"""


def build_contact_page(pages_data: dict, updates: list[dict]) -> str:
    email = pages_data["contact_email"]
    title = "Contact the Kaiju Omega Guide Team — MonsterSurvivors.plus"
    desc = "Report new Kaiju Omega (Kaiju Infinity) promo codes, roster additions, or stat updates to the MonsterSurvivors.plus editorial team."
    ld_blocks = [breadcrumb_ld(pages_data, "Contact", f"/{SLUG}/contact/")]
    head = render_head(pages_data, title, desc, f"/{SLUG}/contact/", f"/assets/{SLUG}/promo/icon.webp", False, False, ld_blocks)
    return f"""{head}
<body class="ko-theme ko-guide" data-format="other">
{render_header(pages_data, f"/{SLUG}/contact/")}
  <main id="main-content" class="ko-guide-main">
    <div class="ko-wrap ko-article">
      {render_breadcrumb(pages_data, "Contact")}
      <div class="ko-page-head ko-trust-head">
        {img_tag(f"/assets/{SLUG}/promo/icon.webp", "Kaiju Omega hub icon", "ko-trust-icon", eager=True)}
        <div>
          <h1>Contact the Kaiju Omega Guide Team</h1>
          <p class="ko-byline">{html.escape(pages_data['site_name'])} · Updated {html.escape(pages_data['pages'][6]['updated'])}</p>
        </div>
      </div>

      <div class="ko-answer">
        <p>Reach the MonsterSurvivors.plus editorial team directly at <a href="mailto:{html.escape(email)}">{html.escape(email)}</a> for Kaiju Omega (Kaiju Infinity) code tips, roster updates, or factual corrections.</p>
      </div>

      <h2>What You Can Report</h2>
      <ul>
        <li><strong>New Official Promo Codes:</strong> Share the exact code string, reward text, and link to the {html.escape(group_name_display(pages_data))} group announcement or game description.</li>
        <li><strong>Roster &amp; Move Changes:</strong> Report newly added kaiju, remodeled kits, Level 200 HP/Energy values, or rotated characters removed from the Menu list.</li>
        <li><strong>Boss Raid &amp; Event Adjustments:</strong> Flag changes to Supernova Boss Raid payouts, floor pickup amounts, or event rotation timers.</li>
      </ul>

      <h2>Non-Official Support Notice</h2>
      <p>We cannot recover Roblox accounts, restore lost G-Coins, or process in-game purchases. For game bugs or moderation issues, contact the developer through the official <a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">{html.escape(group_name_short(pages_data))} Roblox Group</a>.</p>
    </div>
  </main>
{render_footer(pages_data, updates)}"""


def assert_true(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(msg)


def run_self_tests(pages_data: dict, codes_data: dict, roster_data: dict) -> None:
    """Explicit 3-tier memory regression tests (0 active, historical replay, single expiry, overdue review_by, live=False)."""
    roster_count = len(roster_data["kaiju"])
    assert_true(roster_count >= 12, f"Expected >=12 verified kaiju, got {roster_count}")

    def make_code(code: str, added: str = "2026-12-20", expires_at=None, review_by: str = "2026-12-29") -> dict:
        return {
            "code": code,
            "reward_summary": f"10,000 G-Coins ({code})",
            "added": added,
            "expires_at": expires_at,
            "review_by": review_by,
        }

    # 1. Production 0-code state (code_system_live=False)
    baseline_as_of = parse_iso(codes_data["updated"] + "T12:00:00Z")
    act0, exp0, rev0 = filter_active_codes(codes_data, baseline_as_of)
    assert_true(len(act0) == 0, f"Expected 0 active codes in baseline, got {len(act0)}")
    assert_true(len(rev0) == 0, f"Expected 0 overdue review_by on {codes_data['updated']}, got {rev0}")
    upd0 = dynamic_updates(pages_data, act0, roster_count)
    h0 = build_codes_page(pages_data, codes_data, act0, exp0, rev0, upd0)
    assert_true("No active codes are currently listed" in h0, "0-code fallback missing")
    assert_true("0 active codes" in h0, "0 active codes count missing")

    # 2. Overdue review_by test (review_by + 1 day > review_by)
    expected_rb = codes_data["review_by"]
    overdue_as_of = parse_iso(expected_rb + "T00:00:00Z") + dt.timedelta(days=1)
    act_rev, exp_rev, rev_due = filter_active_codes(codes_data, overdue_as_of)
    assert_true(expected_rb in rev_due, f"Overdue review_by failed: expected {expected_rb} in {rev_due}")
    h_rev = build_codes_page(pages_data, codes_data, act_rev, exp_rev, rev_due, dynamic_updates(pages_data, act_rev, roster_count))
    assert_true("Re-verification notice" in h_rev, "Overdue review banner missing")

    # 3. Historical replay + single expiry test with 3 synthetic codes
    sim_data = dict(
        codes_data,
        code_system_live=True,
        active_codes=[
            make_code("OMEGA_EARLY", added="2026-12-18"),
            make_code("OMEGA_EXP", added="2026-12-19", expires_at="2026-12-21T00:00:00Z"),
            make_code("OMEGA_FUTURE", added="2026-12-25"),
        ],
    )
    # On 2026-12-20: EARLY + EXP active, FUTURE not leaked
    act_mid, _, _ = filter_active_codes(sim_data, parse_iso("2026-12-20T12:00:00Z"))
    mid_names = {c["code"] for c in act_mid}
    assert_true(mid_names == {"OMEGA_EARLY", "OMEGA_EXP"}, f"Mid-timeline replay failed: {mid_names}")

    # On 2026-12-22: EXP moves to expired, EARLY stays active, FUTURE still hidden
    act_post, exp_post, _ = filter_active_codes(sim_data, parse_iso("2026-12-22T12:00:00Z"))
    assert_true([c["code"] for c in act_post] == ["OMEGA_EARLY"], f"Single expiry active set failed: {act_post}")
    assert_true(any(e["code"] == "OMEGA_EXP" for e in exp_post), "Expired code did not migrate to expired table")
    upd_post = dynamic_updates(pages_data, act_post, roster_count)
    hub_1 = build_hub_page(pages_data, sim_data, roster_data, act_post, [], upd_post)
    assert_true("1 active code" in hub_1 and "OMEGA_EARLY" in hub_1, "Hub dynamic 1-code rendering failed")
    assert_true("OMEGA_FUTURE" not in hub_1, "Future code leaked into hub")

    # 3b. Exact expiry boundary (as_of == expires_at) -> immediately expired
    act_exact, exp_exact, _ = filter_active_codes(sim_data, parse_iso("2026-12-21T00:00:00Z"))
    assert_true(
        [c["code"] for c in act_exact] == ["OMEGA_EARLY"] and any(e["code"] == "OMEGA_EXP" for e in exp_exact),
        f"Exact expiry timestamp boundary failed: active={act_exact}, expired={exp_exact}",
    )

    # 3c. Future archived expired_code (added > as_of) must not leak on historical replay (both live=True and live=False)
    for live_flag in (True, False):
        arch_sim = dict(
            sim_data,
            code_system_live=live_flag,
            expired_codes=[{"code": "FUTURE_ARCHIVED", "previous_reward": "5k G-Coins", "added": "2026-12-23", "status": "Expired"}],
        )
        act_ar, exp_ar, rev_ar = filter_active_codes(arch_sim, parse_iso("2026-12-22T12:00:00Z"))
        assert_true(
            not any(e["code"] == "FUTURE_ARCHIVED" for e in exp_ar),
            f"Future archived code leaked in filter (live={live_flag})",
        )
        h_ar = build_codes_page(pages_data, arch_sim, act_ar, exp_ar, rev_ar, dynamic_updates(pages_data, act_ar, roster_count))
        assert_true("FUTURE_ARCHIVED" not in h_ar, f"Future archived code leaked into HTML (live={live_flag})")

    # 4. Verify live=False drops all synthetic codes cleanly with zero leakage
    off_sim = dict(sim_data, code_system_live=False)
    act_off, exp_off, rev_off = filter_active_codes(off_sim, parse_iso("2026-12-22T12:00:00Z"))
    assert_true(len(act_off) == 0, "live=False did not zero active codes")
    h_off = build_codes_page(pages_data, off_sim, act_off, exp_off, rev_off, dynamic_updates(pages_data, act_off, roster_count))
    for leaked in ("OMEGA_EARLY", "OMEGA_EXP", "OMEGA_FUTURE"):
        assert_true(leaked not in h_off, f"Stale code {leaked} leaked when code_system_live=False")

    # 5. Per-section roster count consistency & decoupled codes/pages date check
    roster_html = build_roster_page(pages_data, roster_data, upd0)
    assert_true(f"Showing {roster_count} of {roster_count} verified kaiju" in roster_html, "Roster count bar mismatch")
    assert_true(f"All {roster_count} Verified Fighters" in roster_html, "Roster title count mismatch")
    assert_true(f"<strong>{roster_count} gameplay-verified" in roster_html, "Roster answer count mismatch")

    decoupled_pages = dict(pages_data, updated="2027-02-07")
    decoupled_codes = dict(codes_data, updated="2027-01-03")
    ctrl_dec = build_controls_page(decoupled_pages, decoupled_codes, upd0)
    assert_true(
        "public Roblox descriptions as of 2027-01-03" in ctrl_dec and "public Roblox descriptions as of 2027-02-07" not in ctrl_dec,
        "Controls page mixed pages_data.updated into codes check date",
    )

    # 6. Dynamic roblox_current_title & roblox_group_name propagation mutation test (no hardcoded stale title)
    mut_title = "Kaiju Infinity SYNTHETIC TEST TITLE"
    mut_group = "Synthetic-Group-Test"
    mut_pages = dict(pages_data, roblox_current_title=mut_title, roblox_group_name=mut_group)
    for page_name, rendered in (
        ("hub", build_hub_page(mut_pages, codes_data, roster_data, act0, [], upd0)),
        ("codes", build_codes_page(mut_pages, codes_data, act0, exp0, [], upd0)),
        ("controls", build_controls_page(mut_pages, codes_data, upd0)),
        ("about", build_about_page(mut_pages, roster_data, upd0)),
    ):
        assert_true(mut_title in rendered, f"Dynamic roblox_current_title missing on {page_name}")
        assert_true(mut_group in rendered, f"Dynamic roblox_group_name missing on {page_name}")
        for stale in ("Kaiju Infinity UPDATE!!!", "Kaiju Infinity ADMIN ABUSE!!!", "Kaiju Infinity G24 UPDATE REVAMP!", "Kaiju Infinity G24 UPDATE 3 hours", "Kaiju Alfa Revamped!"):
            assert_true(stale not in rendered, f"Stale hardcoded title '{stale}' leaked on {page_name}")
    contact_mut = build_contact_page(mut_pages, upd0)
    assert_true(mut_group in contact_mut, "Dynamic roblox_group_name missing on contact")

    print(
        f"SELF_TEST: PASS (0-code baseline, overdue review_by, historical replay, single expiry, "
        f"live=False zero-leakage, stdlib img_dims, {roster_count}-kaiju count consistency)"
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


def sync_shared_files(pages_data: dict, roster_data: dict, active_codes: list[dict]) -> None:
    """Idempotently sync shared host files while preserving original line endings and other hubs."""
    all_files = sorted(p["file"] for p in pages_data["pages"])
    content_files = sorted(p["file"] for p in pages_data["pages"] if not p.get("plain"))
    trust_files = sorted(p["file"] for p in pages_data["pages"] if p.get("plain"))
    roster_count = len(roster_data["kaiju"])

    # 1. config/integrations.json
    cfg_path = ROOT / "config" / "integrations.json"
    raw_cfg = cfg_path.read_bytes()
    cfg_crlf = b"\r\n" in raw_cfg
    cfg = json.loads(raw_cfg.decode("utf-8"))
    hub_js_src = asset_ver(f"/assets/{SLUG}/hub.js")

    def replace_ko_inplace(arr: list[str], new_items: list[str]) -> list[str]:
        first_idx = next((i for i, x in enumerate(arr) if x.startswith(f"{SLUG}/")), None)
        cleaned = [x for x in arr if not x.startswith(f"{SLUG}/")]
        if first_idx is None:
            return cleaned + new_items
        return cleaned[:first_idx] + new_items + cleaned[first_idx:]

    found_ko_js = False
    for entry in cfg.get("integrations", []):
        eid = entry.get("id")
        if eid in {"analytics-1", "mvkr-ga-inline"}:
            inc = entry.get("include", [])
            if "**/*.html" not in inc:
                entry["include"] = replace_ko_inplace(inc, all_files)
        elif eid == "adsense-3":
            entry["include"] = replace_ko_inplace(entry.get("include", []), content_files)
            entry["exclude"] = replace_ko_inplace(entry.get("exclude", []), trust_files)
        elif eid == "ko-hub-js":
            found_ko_js = True
            entry["include"] = all_files
            entry["exclude"] = []
            entry["checks"] = [{
                "attrs": {"src": hub_js_src},
                "boolean_attrs": ["defer"],
                "count": 1,
                "location": "body",
                "tag": "script",
            }]
    if not found_ko_js:
        cfg["integrations"].append({
            "id": "ko-hub-js",
            "kind": "existing-ui",
            "enabled": True,
            "authorization": "2026-12-22 Kaiju Omega GAME_HUB interactive copy/filter/menu script.",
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

    # 2. sitemap.xml (in-place order-preserving update)
    sm_path = ROOT / "sitemap.xml"
    raw_sm = sm_path.read_bytes()
    sm_crlf = b"\r\n" in raw_sm
    sm_text = raw_sm.decode("utf-8").replace("\r\n", "\n")
    ko_url_pat = re.compile(
        r"\n?[ \t]*<url>\s*<loc>https://monstersurvivors\.plus/kaiju-omega/[^<]*</loc>.*?</url>",
        flags=re.S,
    )
    ko_blocks = []
    for p in pages_data["pages"]:
        prio = "0.9" if p["slug"] == "" else ("0.4" if p.get("plain") else "0.8")
        freq = "monthly" if p.get("plain") else "weekly"
        ko_blocks.append(
            f"    <url>\n"
            f"        <loc>https://monstersurvivors.plus{p['url']}</loc>\n"
            f"        <lastmod>{p['updated']}</lastmod>\n"
            f"        <changefreq>{freq}</changefreq>\n"
            f"        <priority>{prio}</priority>\n"
            f"    </url>"
        )
    replacement_block = "\n".join(ko_blocks)
    first_match = ko_url_pat.search(sm_text)
    if first_match:
        prefix = "\n" if first_match.group(0).startswith("\n") else ""
        start = first_match.start()
        sm_no_ko = ko_url_pat.sub("", sm_text)
        sm_text = sm_no_ko[:start] + prefix + replacement_block + sm_no_ko[start:]
    else:
        sm_text = sm_text.replace("</urlset>", replacement_block + "\n</urlset>", 1)
    write_preserving_eol(sm_path, sm_text, sm_crlf)

    # 3. index.html (#more-games card)
    idx_path = ROOT / "index.html"
    raw_idx = idx_path.read_bytes()
    idx_crlf = b"\r\n" in raw_idx
    idx_text = raw_idx.decode("utf-8").replace("\r\n", "\n")
    # Strip any prior kaiju-omega card cleanly
    idx_text = re.sub(
        r'\n?[ \t]*<a href="/kaiju-omega/"[^>]*>.*?</a>',
        "",
        idx_text,
        flags=re.S,
    )
    ko_card = (
        '                <a href="/kaiju-omega/" class="panel guide-card p-5 flex items-start gap-4 no-underline text-inherit">\n'
        '                    <img src="/assets/kaiju-omega/promo/icon.webp" alt="Kaiju Omega game hub" width="64" height="64" loading="lazy" class="w-16 h-16 rounded-xl object-cover shrink-0 border border-gray-700">\n'
        '                    <div>\n'
        '                        <h3 class="text-lg font-bold text-white mb-1">Kaiju Omega</h3>\n'
        f'                        <p class="text-sm text-gray-400">Roblox Kaiju Infinity hub: live code status, {roster_count} verified fighters, PC/Console controls, and Boss Raid G-Coins routes.</p>\n'
        '                    </div>\n'
        '                </a>'
    )
    anchor_pat = r'(<a href="/kaiju-alpha/"[^>]*>.*?</a>)'
    if not re.search(anchor_pat, idx_text, flags=re.S):
        raise RuntimeError("Could not locate /kaiju-alpha/ card inside index.html #more-games")
    idx_text = re.sub(anchor_pat, r"\1\n" + ko_card, idx_text, count=1, flags=re.S)
    write_preserving_eol(idx_path, idx_text, idx_crlf)

    # 4. privacy-policy/index.html (#kaiju-omega anchor section)
    pp_path = ROOT / "privacy-policy" / "index.html"
    raw_pp = pp_path.read_bytes()
    pp_crlf = b"\r\n" in raw_pp
    pp_text = raw_pp.decode("utf-8").replace("\r\n", "\n")
    pp_text = re.sub(
        r'\n?[ \t]*<h3 id="kaiju-omega"[^>]*>.*?</h3>\s*<p[^>]*>.*?</p>',
        "",
        pp_text,
        flags=re.S,
    )
    ko_pp = (
        '\n                <h3 id="kaiju-omega" class="text-xl font-bold mb-3 mt-6">3.6 Kaiju Omega Hub</h3>\n'
        '                <p class="text-gray-300 leading-relaxed">\n'
        f'                    Pages inside our unofficial Kaiju Omega (Kaiju Infinity) guide hub (<code>/kaiju-omega/</code>) follow this site-wide Privacy Policy, including Google Analytics, Google AdSense on content pages (excluded on hub About and Contact pages), and Cloudflare hosting analytics. External links to the {html.escape(group_name_display(pages_data))} Roblox group and experience open on Roblox\'s own platform under Roblox Corporation\'s privacy policy.\n'
        '                </p>'
    )
    ka_pp_pat = r'(<h3 id="kaiju-alpha"[^>]*>.*?</h3>\s*<p[^>]*>.*?</p>)'
    if not re.search(ka_pp_pat, pp_text, flags=re.S):
        raise RuntimeError("Could not locate #kaiju-alpha section in privacy-policy/index.html")
    pp_text = re.sub(ka_pp_pat, r"\1" + ko_pp, pp_text, count=1, flags=re.S)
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
    roster_data = load_json(f"{SLUG}-roster.json")

    if args.self_test:
        run_self_tests(pages_data, codes_data, roster_data)

    if args.as_of_updated:
        as_of = parse_iso(codes_data["updated"] + "T12:00:00Z")
    elif args.as_of:
        as_of = parse_iso(args.as_of)
    else:
        as_of = dt.datetime.now(dt.timezone.utc)

    active_codes, expired_codes, review_due = filter_active_codes(codes_data, as_of)
    updates = dynamic_updates(pages_data, active_codes, len(roster_data["kaiju"]))

    outputs = {
        HUB_DIR / "index.html": build_hub_page(pages_data, codes_data, roster_data, active_codes, review_due, updates),
        HUB_DIR / "codes" / "index.html": build_codes_page(pages_data, codes_data, active_codes, expired_codes, review_due, updates),
        HUB_DIR / "kaiju-list" / "index.html": build_roster_page(pages_data, roster_data, updates),
        HUB_DIR / "controls-and-beginner-guide" / "index.html": build_controls_page(pages_data, codes_data, updates),
        HUB_DIR / "boss-raid-and-g-coins" / "index.html": build_boss_raid_page(pages_data, updates),
        HUB_DIR / "about" / "index.html": build_about_page(pages_data, roster_data, updates),
        HUB_DIR / "contact" / "index.html": build_contact_page(pages_data, updates),
    }

    for out_path, content in outputs.items():
        write_lf(out_path, content)
        print(f"WROTE {out_path.relative_to(ROOT).as_posix()} ({len(content)} chars)")

    if args.sync_shared:
        sync_shared_files(pages_data, roster_data, active_codes)
        print("SYNCED shared host files (integrations.json, sitemap.xml, index.html, privacy-policy/index.html)")


if __name__ == "__main__":
    main()
