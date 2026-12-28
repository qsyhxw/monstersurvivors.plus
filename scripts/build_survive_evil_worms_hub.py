#!/usr/bin/env python3
"""Data-driven static generator for the Survive Evil Worms GAME_HUB on monstersurvivors.plus (stdlib-only)."""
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
SLUG = "survive-evil-worms"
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


def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    norm = text.replace("\r\n", "\n")
    if not norm.endswith("\n"):
        norm += "\n"
    path.write_bytes(norm.encode("utf-8"))


def write_preserving_eol(path: Path, text: str, orig_crlf: bool) -> None:
    norm = text.replace("\r\n", "\n")
    if not norm.endswith("\n"):
        norm += "\n"
    out = norm.replace("\n", "\r\n") if orig_crlf else norm
    path.write_bytes(out.encode("utf-8"))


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
    return f"{d.strftime('%b')} {d.day}, {d.year}"


def filter_codes(codes_data: dict, as_of: dt.datetime) -> tuple[list[dict], list[dict], bool]:
    is_live = bool(codes_data.get("redemption_live", True))
    active: list[dict] = []
    expired: list[dict] = []
    for item in codes_data.get("expired_codes", []):
        added = parse_utc(item["added"])
        if added <= as_of:
            expired.append(item)
    for item in codes_data.get("codes", []):
        added = parse_utc(item["added"])
        if added > as_of:
            continue
        exp_raw = item.get("expires_at")
        if exp_raw and parse_utc(exp_raw) <= as_of:
            expired.append(item)
        elif is_live:
            active.append(item)
        else:
            expired.append(item)
    review_raw = codes_data.get("review_by")
    review_due = bool(review_raw and parse_utc(review_raw) <= as_of)
    return active, expired, review_due


def format_code_list_text(active_codes: list[dict]) -> str:
    parts = [f"{c['code']} ({c['reward_text']})" for c in active_codes]
    if len(parts) == 1:
        return parts[0]
    if len(parts) == 2:
        return f"{parts[0]} and {parts[1]}"
    return ", ".join(parts[:-1]) + f", and {parts[-1]}"


def sum_code_rewards(active_codes: list[dict]) -> tuple[int, int]:
    total_worms = sum(int(c.get("worms", 0)) for c in active_codes)
    total_tickets = sum(int(c.get("tickets", 0)) for c in active_codes)
    return total_worms, total_tickets


def dynamic_updates(pages_data: dict, codes_data: dict, active_codes: list[dict], db_data: dict) -> list[dict]:
    n = len(active_codes)
    tw, tt = sum_code_rewards(active_codes)
    is_live = bool(codes_data.get("redemption_live", True))
    if is_live and n > 0:
        code_line = f"{n} Active Codes Live ({tw:,} Worms & {tt} Tickets)"
    elif is_live:
        code_line = "Code Menu Live (0 Active Promo Codes Listed)"
    else:
        code_line = "Code Redemption Currently Paused (Archived List)"
    gear_n = len(db_data["gear"])
    pass_n = len(db_data["gamepasses"])
    enemy_n = len(db_data["enemies"])
    return [
        {"date": codes_data["updated"], "title": code_line, "url": f"/{SLUG}/codes/"},
        {"date": pages_data["updated"], "title": f"5-Slot Weapon Locker ({gear_n} Items & {pass_n} Passes) + Budget Calculator", "url": f"/{SLUG}/weapons-and-loadouts/"},
        {"date": pages_data["updated"], "title": f"All 9 Worm Types + Broodmother Boss ({enemy_n}-Entry Threat Guide)", "url": f"/{SLUG}/worms-and-boss-guide/"},
    ]


def breadcrumb_ld(pages_data: dict, page_title: str, page_url: str) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": pages_data["brand_name"], "item": f"{SITE_ORIGIN}/{SLUG}/"},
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


def render_faq_section(faqs: list[dict], heading: str = "Frequently Asked Questions") -> str:
    items = []
    for item in faqs:
        more = ""
        if item.get("link_url") and item.get("link_label"):
            more = f'\n          <div class="sew-faq-more"><a href="{html.escape(item["link_url"])}">{html.escape(item["link_label"])}</a></div>'
        items.append(
            f"""        <article class="sew-faq-item">
          <h3>{html.escape(item['q'])}</h3>
          <p>{html.escape(item['a'])}</p>{more}
        </article>"""
        )
    return f"""    <section id="faq" class="sew-card">
      <h2>{html.escape(heading)}</h2>
      <div class="sew-faq-list">
{chr(10).join(items)}
      </div>
    </section>"""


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
  <meta property="og:site_name" content="{html.escape(pages_data['brand_name'])} Guide">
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
    mob_links = []
    for p in pages_data["pages"]:
        if p.get("nav"):
            cur = ' aria-current="page"' if p["url"] == current_url else ""
            link = f'<a href="{p["url"]}"{cur}>{html.escape(p["nav_label"])}</a>'
            nav_links.append(link)
            mob_links.append(link)
    icon_src = asset_ver(f"/assets/{SLUG}/promo/icon.webp")
    return f"""  <a class="sew-skip" href="#main-content">Skip to main content</a>
  <header class="sew-header">
    <div class="sew-wrap sew-header-inner">
      <a class="sew-brand" href="{pages_data['hub_url']}">
        <span class="sew-brand-mark"><img src="{icon_src}" alt="" width="34" height="34"></span>
        <span class="sew-brand-text">
          <span class="sew-brand-title">{html.escape(pages_data['brand_name'])}</span>
          <span class="sew-brand-sub">{html.escape(pages_data['brand_sub'])}</span>
        </span>
      </a>
      <nav class="sew-nav" aria-label="Survive Evil Worms navigation">
        {chr(10).join("        " + x for x in nav_links).strip()}
      </nav>
      <button id="sew-menu-btn" class="sew-menu-btn" type="button" aria-expanded="false" aria-controls="sew-mobile-nav">Menu</button>
    </div>
    <nav id="sew-mobile-nav" class="sew-mobile-nav" aria-label="Mobile navigation" hidden>
      <a href="{pages_data['hub_url']}"{' aria-current="page"' if current_url == pages_data['hub_url'] else ''}>Hub Home</a>
      {chr(10).join("      " + x for x in mob_links).strip()}
    </nav>
  </header>"""


def render_footer(pages_data: dict, updates: list[dict]) -> str:
    ft = pages_data["footer"]
    guide_links = [
        f'          <li><a href="{p["url"]}">{html.escape(p["short_title"])}</a></li>'
        for p in pages_data["pages"]
        if p.get("footer")
    ]
    upd_links = [
        f'          <li><a href="{u["url"]}">{html.escape(u["title"])}</a></li>'
        for u in updates[:3]
    ]
    off_links = [
        f'          <li><a href="{o["url"]}" target="_blank" rel="noopener noreferrer">{html.escape(o["label"])}</a></li>'
        for o in ft["official"]
    ]
    info_links = [
        f'        <a href="{i["url"]}">{html.escape(i["label"])}</a>'
        for i in ft["info"]
    ]
    hub_js_src = asset_ver(f"/assets/{SLUG}/hub.js")
    return f"""  <footer class="site-footer" data-reg>
    <div class="sew-wrap">
      <div class="footer-grid">
        <div class="footer-brand">
          <strong>{html.escape(pages_data['brand_name'])} Guide</strong>
          <p>{html.escape(ft['tagline'])}</p>
          <p>{html.escape(ft['disclaimer'])}</p>
        </div>
        <div class="footer-col">
          <h2>Core Guides</h2>
          <ul>
{chr(10).join(guide_links)}
          </ul>
        </div>
        <div class="footer-col">
          <h2>Recent Updates</h2>
          <ul>
{chr(10).join(upd_links)}
          </ul>
        </div>
        <div class="footer-col">
          <h2>Official Links</h2>
          <ul>
{chr(10).join(off_links)}
          </ul>
        </div>
      </div>
      <p class="footer-version">{html.escape(ft['version'])}</p>
      <div class="footer-info">
{chr(10).join(info_links)}
      </div>
    </div>
  </footer>
  <script src="{hub_js_src}" defer></script>
</body>
</html>"""


def render_related(pages_data: dict, related_urls: list[str]) -> str:
    by_url = {p["url"]: p for p in pages_data["pages"]}
    cards = []
    for u in related_urls:
        p = by_url.get(u)
        if not p:
            continue
        ic = img_tag(p["icon"], "", "sew-icon-sq")
        cards.append(
            f"""        <a class="sew-related-card" href="{p['url']}">
          {ic}
          <div>
            <strong>{html.escape(p['short_title'])}</strong>
            <span>{html.escape(p['desc'][:92])}</span>
          </div>
        </a>"""
        )
    return f"""    <section class="sew-card">
      <h2>Next Guides in Survive Evil Worms</h2>
      <div class="sew-related-grid">
{chr(10).join(cards)}
      </div>
    </section>"""


def render_breadcrumbs(pages_data: dict, page_label: str) -> str:
    return f"""    <nav class="sew-crumbs" aria-label="Breadcrumb">
      <ol>
        <li><a href="{pages_data['hub_url']}">{html.escape(pages_data['brand_name'])}</a></li>
        <li aria-current="page">{html.escape(page_label)}</li>
      </ol>
    </nav>"""


def build_hub_page(pages_data: dict, codes_data: dict, db_data: dict, active_codes: list[dict], updates: list[dict]) -> str:
    page = next(p for p in pages_data["pages"] if p["slug"] == "")
    tw, tt = sum_code_rewards(active_codes)
    is_live = bool(codes_data.get("redemption_live", True))
    n_codes = len(active_codes)
    n_gear = len(db_data["gear"])
    n_enemies = len(db_data["enemies"])
    n_passes = len(db_data["gamepasses"])

    if is_live and n_codes > 0:
        code_chips = []
        for c in active_codes:
            code_chips.append(
                f"""          <div class="sew-hero-code-chip">
            <code>{html.escape(c['code'])}</code>
            <span>{html.escape(c['reward_text'])}</span>
            <button type="button" class="sew-copy-btn" data-copy-code="{html.escape(c['code'])}" data-default-label="Copy">Copy</button>
          </div>"""
            )
        code_word = "code" if n_codes == 1 else "codes"
        hero_codes_block = f"""        <div class="sew-hero-codes">
          <div class="sew-hero-codes-head">
            <span>{n_codes} Active {code_word.title()} ({tw:,} Worms &amp; {tt} Tickets)</span>
            <a href="/{SLUG}/codes/" style="color:#ff9cc2;text-decoration:underline;">All code steps</a>
          </div>
          <div class="sew-hero-codes-list">
{chr(10).join(code_chips)}
          </div>
        </div>"""
        codes_faq_a = f"Yes. {n_codes} working promo {code_word} {'is' if n_codes == 1 else 'are'} currently active in the in-game Shop menu: {format_code_list_text(active_codes)}, totaling {tw:,} Worms and {tt} Tickets."
        hero_code_lead = f"{n_codes} active Shop {code_word} ({tw:,} Worms &amp; {tt} Tickets)"
        hero_cta_codes = "Claim Active Codes"
        rem_hub = max(2300 - tw, 0)
        budget_note_hub = f"~2,300 Worms est. ({rem_hub:,} after active {code_word}; Heal Pistol reported)"
        farm_faq_hub = f"Redeem active Shop {code_word} for an instant {tw:,}-Worm boost, equip Salt Thrower (300 Worms) and save for Heal Pistol (2,000 Worms, community-reported), then hold open mid-map spawn zones so Surges funnel into your slow cone."
        hub_code_card_title = "Active Codes & Shop Redeem Steps"
        hub_code_card_desc = f"Claim {tw:,} Worms and {tt} Tickets from {n_codes} active {code_word} plus the 4-step Watch Ad reward ladder."
        hub_start_sub = "Jump straight to active codes, weapon locker prices, boss weak points, or solo farming loops."
    elif is_live:
        hero_codes_block = f"""        <div class="sew-hero-codes">
          <div class="sew-hero-codes-head">
            <span>Code Menu Live (0 Active Promo Codes)</span>
            <a href="/{SLUG}/codes/" style="color:#ff9cc2;text-decoration:underline;">Check status</a>
          </div>
          <p style="margin:0;font-size:0.9rem;color:#d5cce0;">No public codes are active right now. Use the Shop Watch Ad ladder for free Worms and Tickets.</p>
        </div>"""
        codes_faq_a = "The in-game Shop code box is active, though no public promo codes are listed at the moment. You can still claim free Worms and Tickets from the Watch Ad ladder inside the Shop."
        hero_code_lead = "Shop code status and Watch Ad rewards"
        hero_cta_codes = "Check Code Status"
        budget_note_hub = "~2,300 Worms est. (0 active code bonus; Heal Pistol reported)"
        farm_faq_hub = "Start with the Shop Watch Ad ladder for free Worms, equip Salt Thrower (300 Worms) and save for Heal Pistol (2,000 Worms, community-reported), then hold open mid-map spawn zones so Surges funnel into your slow cone."
        hub_code_card_title = "Code Tracker & Shop Redeem Steps"
        hub_code_card_desc = "0 active promo codes right now—check Shop redemption steps and the 4-step Watch Ad reward ladder."
        hub_start_sub = "Jump straight to Shop code status, weapon locker prices, boss weak points, or solo farming loops."
    else:
        hero_codes_block = f"""        <div class="sew-hero-codes">
          <div class="sew-hero-codes-head">
            <span>Code Redemption Currently Paused</span>
            <a href="/{SLUG}/codes/" style="color:#ff9cc2;text-decoration:underline;">Archived list</a>
          </div>
          <p style="margin:0;font-size:0.9rem;color:#d5cce0;">Redemption is paused in the current build. Check the archive and Watch Ad rewards instead.</p>
        </div>"""
        codes_faq_a = "Code redemption is paused in the current snapshot. Check the archived codes table and free Watch Ad rewards on the Codes page."
        hero_code_lead = "archived Shop code status and Watch Ad rewards"
        hero_cta_codes = "View Code Archive"
        budget_note_hub = "~2,300 Worms est. (redemption paused; Heal Pistol reported)"
        farm_faq_hub = "Use the Shop Watch Ad ladder for free Worms, equip Salt Thrower (300 Worms) and save for Heal Pistol (2,000 Worms, community-reported), then hold open mid-map spawn zones so Surges funnel into your slow cone."
        hub_code_card_title = "Code Redemption Status & Archive"
        hub_code_card_desc = "Code redemption is paused—check the archived codes log and the 4-step Watch Ad reward ladder."
        hub_start_sub = "Jump straight to the archived code log, weapon locker prices, boss weak points, or solo farming loops."

    slot_links = []
    for sl in db_data["slots"]:
        slot_links.append(
            f"""        <a class="sew-slot-link" href="/{SLUG}/weapons-and-loadouts/?slot={html.escape(sl['id'])}#sew-gear-table">
          {img_tag(sl['icon'], '', '', eager=True)}
          <div>
            <strong>{html.escape(sl['name'])}</strong>
            <span>Slot {html.escape(sl['key'])}</span>
          </div>
        </a>"""
        )

    hub_tasks_top = [
        (f"/{SLUG}/codes/", "Codes & Free Rewards", hub_code_card_title, hub_code_card_desc, "/assets/survive-evil-worms/icons/pass-starter.webp"),
        (f"/{SLUG}/weapons-and-loadouts/", "5-Slot Weapon Locker", "Weapons, Buildings & Budget Tool", f"Filter all {n_gear} verified weapons and defensive buildings, compare {n_passes} passes, and calculate Worms gaps.", "/assets/survive-evil-worms/icons/w-salt-thrower.webp"),
    ]
    hub_tasks_sub = [
        (f"/{SLUG}/worms-and-boss-guide/", "Enemies & Bosses", "All 9 Worm Types & Boss Counters", "Threat tier list plus sac-breaking tactics for The Broodmother and Final Wave Worm Copter.", "/assets/survive-evil-worms/icons/e-broodmother.webp"),
        (f"/{SLUG}/beginner-farming-guide/", "Fast Worms Loop", "First 30 Minutes & Solo Farming", "300-Worm Salt Thrower and community-reported 2,000-Worm Heal Pistol progression plus PC and mobile controls.", "/assets/survive-evil-worms/icons/w-acid-blowpipe.webp"),
        (f"/{SLUG}/weapons-and-loadouts/?slot=Building#sew-gear-table", "Base Defenses", "Flak Nest & Charge Shed Holds", "Filter deployable structures that anchor rail tunnels, quarry ledges, and Tier 3 solo holds.", "/assets/survive-evil-worms/icons/b-flak-nest.webp"),
        (f"/{SLUG}/weapons-and-loadouts/#gamepasses", "Roblox Bundles", f"All {n_passes} Official Game Passes", "Live Roblox Robux prices from the 9-Robux Starter Bundle to 999-Robux VIP and off-sale wraps.", "/assets/survive-evil-worms/icons/pass-vip.webp"),
    ]

    top_cards_html = "\n".join(
        f"""        <a class="sew-task-card sew-task-card-featured" href="{url}">
          {img_tag(ic, '', '')}
          <div class="sew-task-body">
            <span class="sew-task-tag">{html.escape(tag)}</span>
            <h3>{html.escape(title)}</h3>
            <p>{html.escape(desc)}</p>
          </div>
        </a>"""
        for url, tag, title, desc, ic in hub_tasks_top
    )
    sub_cards_html = "\n".join(
        f"""        <a class="sew-task-card" href="{url}">
          {img_tag(ic, '', '')}
          <div class="sew-task-body">
            <span class="sew-task-tag">{html.escape(tag)}</span>
            <h3>{html.escape(title)}</h3>
            <p>{html.escape(desc)}</p>
          </div>
        </a>"""
        for url, tag, title, desc, ic in hub_tasks_sub
    )

    upd_items = "\n".join(
        f"""          <li>
            <time datetime="{u['date']}">{fmt_date_human(u['date'])}</time>
            <a href="{u['url']}">{html.escape(u['title'])}</a>
          </li>"""
        for u in updates
    )

    faqs = [
        {
            "q": "Does Survive Evil Worms have working Roblox codes?",
            "a": codes_faq_a,
            "link_url": f"/{SLUG}/codes/",
            "link_label": "Open Codes & Shop Redeem Guide",
        },
        {
            "q": "What is the best first weapon to buy in Survive Evil Worms?",
            "a": "Buy the Salt Thrower (300 Worms, Common Special slot) first. Its wide fan deals 20 damage every 0.3 seconds and slows every worm in the cone by 50% for 3 seconds, making early Surge waves much safer to farm.",
            "link_url": f"/{SLUG}/weapons-and-loadouts/?item=salt-thrower#sew-gear-table",
            "link_label": "See Salt Thrower stats in Weapon Locker",
        },
        {
            "q": "How do you beat The Broodmother boss?",
            "a": "Focus-fire the pink weak-point sacs tracked beneath the boss health bar (different matches display 4 or 5 sac icons, and breaking each advances the on-screen Sac broken counter). Keep strafing laterally so spawned pink blobs and swarms cannot box you in.",
            "link_url": f"/{SLUG}/worms-and-boss-guide/#the-broodmother",
            "link_label": "Read full Broodmother & Worm Copter breakdown",
        },
        {
            "q": "How do you break free when a worm wraps around you?",
            "a": "On PC, mash the Space bar immediately when the Mash Space to break free prompt appears. On mobile or tablet, repeatedly tap the Tap to break free prompt while teammates shoot the burrower.",
            "link_url": f"/{SLUG}/beginner-farming-guide/#controls",
            "link_label": "Check PC & Mobile Controls Table",
        },
        {
            "q": "Is Survive Evil Worms free to play and which platforms are supported?",
            "a": "Yes, Survive Evil Worms is free to play on Roblox (Place ID 102572017957768) across Desktop, Mobile, Tablet, and Console with up to 10 players per server.",
        },
        {
            "q": "How do you farm Worms fast as a beginner?",
            "a": farm_faq_hub,
            "link_url": f"/{SLUG}/beginner-farming-guide/",
            "link_label": "Open First 30 Minutes & Fast Worms Guide",
        },
    ]

    ld_blocks = [
        {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": page["title"],
            "description": page["desc"],
            "url": f"{SITE_ORIGIN}{page['url']}",
            "dateModified": page["updated"],
        },
        faq_ld(faqs),
    ]

    body = f"""<body class="sew-theme sew-hub" data-format="hub">
{render_header(pages_data, page['url'])}
  <main id="main-content">
    <section class="sew-hub-hero">
      <div class="sew-wrap sew-hero-grid">
        <div>
          <div class="sew-status-strip">
            <span class="sew-status-pill">Roblox · Free · 10-Player Co-op</span>
            <span class="sew-status-pill">Updated {fmt_date_human(page['updated'])}</span>
            <span class="sew-status-pill sew-status-pill-unofficial">Unofficial Fan Guide</span>
          </div>
          <h1>Survive Evil Worms Guide &amp; Wiki</h1>
          <p class="sew-hero-sub">Check {hero_code_lead}, verified 5-slot Weapon Locker loadouts, all 9 worm types plus The Broodmother &amp; Worm Copter boss counters, and fast Worms farming routes for Roblox Place {db_data['roblox_snapshot']['place_id']}.</p>
          <div class="sew-hero-actions">
            <a class="sew-btn" href="/{SLUG}/codes/">{hero_cta_codes}</a>
            <a class="sew-btn sew-btn-dark" href="/{SLUG}/weapons-and-loadouts/">Weapon Locker &amp; Builds</a>
            <a class="sew-btn sew-btn-dark" href="{pages_data['roblox_url']}" target="_blank" rel="noopener noreferrer">Play on Roblox</a>
          </div>
{hero_codes_block}
        </div>
        <div class="sew-hero-stage">
          {img_tag('/assets/survive-evil-worms/promo/hero-worms.webp', 'Survive Evil Worms official action art showing a survivor blasting a swarm of pink worms with a launcher', '', eager=True)}
          <div class="sew-hero-stage-bar">
            <span>Patch: <strong>Dec 25, 2026</strong> · Creator: <strong>vVoxicity</strong></span>
            <span>Desktop · Mobile · Console</span>
          </div>
        </div>
      </div>
    </section>

    <div class="sew-wrap sew-slot-rail-wrap">
      <div class="sew-slot-rail" aria-label="Filter weapons by loadout slot">
{chr(10).join(slot_links)}
      </div>
    </div>

    <div class="sew-wrap">
      <section class="sew-section" data-hub-entries>
        <div class="sew-section-head">
          <h2>Start Here: Core Survive Evil Worms Guides</h2>
          <p>{html.escape(hub_start_sub)}</p>
        </div>
        <div class="sew-mosaic-top">
{top_cards_html}
        </div>
        <div class="sew-mosaic-sub">
{sub_cards_html}
        </div>
      </section>

      <section class="sew-section sew-preview-split">
        <div class="sew-card" style="margin-bottom:0;">
          <h2>Top Early &amp; Solo Loadout Preview</h2>
          <p>Skip trial-and-error purchases. Start with the ~2,300-Worm estimated survival core (Salt Thrower 300 + Heal Pistol 2,000, community-reported), then pivot into Acid Blowpipe + Flak Nest for solo fast-kill runs.</p>
          <div class="sew-table-wrap">
            <table class="sew-table">
              <thead>
                <tr>
                  <th>Loadout Track</th>
                  <th>Key Weapons</th>
                  <th>Target Cost</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td><strong>Beginner Farm Core</strong></td>
                  <td>M1A1 Thompson + Salt Thrower + Heal Pistol</td>
                  <td>{budget_note_hub}</td>
                </tr>
                <tr>
                  <td><strong>Solo Choke Clear</strong></td>
                  <td>AKM + Acid Blowpipe + Thumper + Flak Nest</td>
                  <td>Mid-game unlock track</td>
                </tr>
                <tr>
                  <td><strong>Boss &amp; Aerial Hold</strong></td>
                  <td>Rifle Primary + Salt Thrower + Flak Nest</td>
                  <td>Built for Broodmother &amp; Copter</td>
                </tr>
              </tbody>
            </table>
          </div>
          <a class="sew-btn sew-btn-secondary" href="/{SLUG}/weapons-and-loadouts/#budget-planner">Open Worms Budget Calculator</a>
        </div>

        <div class="sew-card" style="margin-bottom:0;">
          <h2>Latest Hub Updates</h2>
          <ul class="sew-updates-list">
{upd_items}
          </ul>
          <figure class="sew-figure" style="margin:14px 0 0;">
            {img_tag('/assets/survive-evil-worms/promo/promo-cliff.webp', 'Hundreds of pink worms scaling a cliff wall in Survive Evil Worms on Roblox', '')}
          </figure>
        </div>
      </section>

      <section class="sew-card sew-prose">
        <h2>About Survive Evil Worms on Roblox</h2>
        <p>Created by <strong>vVoxicity</strong> on November 27, 2026 and updated December 25, 2026, <strong>Survive Evil Worms</strong> pits up to 10 cooperative survivors against waves of 1,000+ burrowing, spitting, flying, and rolling worms. Each match escalates through timed <strong>Surges</strong>, sudden <strong>Ambush</strong> spawns, <strong>Wave 9 Spider Stampedes</strong>, and major bosses including <strong>The Broodmother</strong> and the <strong>Final Wave Worm Copter</strong>.</p>
        <p>Between rounds, spend earned <strong>Worms</strong> and <strong>Tickets</strong> inside the 5-slot <strong>Weapon Locker</strong> (Primary, Secondary, Special, Gadget, and Building) or grab free currency from the <a href="/{SLUG}/codes/">Shop Codes &amp; Watch Ad menu</a>. You can also check official community sneak peeks in the <a href="{pages_data['group_url']}" target="_blank" rel="noopener noreferrer">Too Many Worms Roblox group</a>.</p>
        <figure class="sew-figure">
          {img_tag('/assets/survive-evil-worms/promo/promo-ball.webp', 'Giant Worm Ball towering over Worm Spiders and quarry trenches in Survive Evil Worms', '')}
        </figure>
      </section>

{render_faq_section(faqs, 'Survive Evil Worms FAQ')}
    </div>
  </main>
{render_footer(pages_data, updates)}"""
    return render_head(pages_data, page["title"], page["desc"], page["url"], page["thumb"], True, True, ld_blocks) + "\n" + body


def build_codes_page(
    pages_data: dict,
    codes_data: dict,
    active_codes: list[dict],
    expired_codes: list[dict],
    review_due: bool,
    updates: list[dict],
) -> str:
    page = next(p for p in pages_data["pages"] if p["slug"] == "codes")
    tw, tt = sum_code_rewards(active_codes)
    n = len(active_codes)
    is_live = bool(codes_data.get("redemption_live", True))
    review_note = " (scheduled manual re-check due)" if review_due else ""

    if is_live and n > 0:
        status_banner = f"{n} active code{'s' if n != 1 else ''} · total value {tw:,} Worms &amp; {tt} Tickets · updated {fmt_date_human(codes_data['updated'])}{review_note}"
        rows = []
        for c in active_codes:
            rows.append(
                f"""            <tr>
              <td><code class="sew-code-pill">{html.escape(c['code'])}</code></td>
              <td><strong>{html.escape(c['reward_text'])}</strong></td>
              <td>{fmt_date_human(c['added'])}</td>
              <td><button type="button" class="sew-copy-btn" data-copy-code="{html.escape(c['code'])}" data-default-label="Copy">Copy</button></td>
            </tr>"""
            )
        rows_html = "\n".join(rows)
        code_word = "code" if n == 1 else "codes"
        first_faq_a = f"As of {fmt_date_human(codes_data['updated'])}, {n} {code_word} {'is' if n == 1 else 'are'} active: {format_code_list_text(active_codes)}, giving {tw:,} Worms and {tt} Tickets in total."
        robux_intro = f"Before buying raw Worms with Robux, redeem the {n} active {code_word} first ({tw:,} free Worms alone beats the 19-Robux jar). If you still plan to top up, compare Worms-per-Robux ratios from the live Shop menu:"
        codes_lead = f"Copy {n} active Survive Evil Worms promo {code_word} for {tw:,} Worms and {tt} Tickets, follow the exact in-game Shop redeem steps, and claim the 4-tier free Watch Ad ladder."
    elif is_live:
        status_banner = f"0 active codes · Shop code box is live · updated {fmt_date_human(codes_data['updated'])}{review_note}"
        rows_html = '            <tr><td colspan="4">No active public codes are listed right now. Check the Watch Ad ladder below for free Worms and Tickets.</td></tr>'
        first_faq_a = f"As of {fmt_date_human(codes_data['updated'])}, no active public codes are listed, though the Shop Codes menu remains open."
        robux_intro = "Before buying raw Worms with Robux, claim the free Watch Ad reward ladder first (350 Worms and 1 Ticket). If you still plan to top up, compare Worms-per-Robux ratios from the live Shop menu:"
        codes_lead = "Track live Survive Evil Worms Shop code status, follow the exact in-game Shop redeem steps, and claim the 4-tier free Watch Ad reward ladder."
    else:
        status_banner = f"Code redemption paused · 0 active codes · updated {fmt_date_human(codes_data['updated'])}{review_note}"
        rows_html = '            <tr><td colspan="4">Code redemption is currently paused in this build. Previously released codes are archived below.</td></tr>'
        first_faq_a = f"Code redemption is paused as of {fmt_date_human(codes_data['updated'])}. Previously released codes are kept in the expired archive on this page."
        robux_intro = "Code redemption is paused in the current snapshot, so claim the free Watch Ad reward ladder first before buying raw Worms with Robux. Compare Worms-per-Robux ratios from the live Shop menu:"
        codes_lead = "Review archived Survive Evil Worms codes while redemption is paused, plus the 4-tier free Watch Ad ladder and Shop Robux pack rates."

    if expired_codes:
        exp_rows = "\n".join(
            f"            <tr><td><code>{html.escape(e['code'])}</code></td><td>{html.escape(e['reward_text'])}</td><td>{fmt_date_human(e['added'])}</td></tr>"
            for e in expired_codes
        )
    else:
        exp_rows = '            <tr><td colspan="3">No retired codes recorded yet in this snapshot.</td></tr>'

    ad_rows = "\n".join(
        f"            <tr><td><strong>{html.escape(a['step'])}</strong></td><td>{html.escape(a['reward'])}</td><td>{html.escape(a['unlock'])}</td></tr>"
        for a in codes_data["ad_ladder"]
    )
    pack_rows = "\n".join(
        f"            <tr><td><strong>{p['worms']:,} Worms</strong></td><td>{html.escape(p['bonus_label'])}</td><td>{p['robux']} Robux</td><td>{p['worms'] / p['robux']:.1f} Worms / Robux</td></tr>"
        for p in codes_data["robux_packs"]
    )

    faqs = [
        {"q": "Which Survive Evil Worms codes work right now?", "a": first_faq_a},
        {
            "q": "Why is a Survive Evil Worms code not working?",
            "a": "Enter codes in ALL CAPS with no leading or trailing spaces inside the Shop menu Codes bar. Each code can only be redeemed once per Roblox account, and older codes may expire after a major patch.",
        },
        {
            "q": "What should I spend my code Worms on first?",
            "a": "Spend 300 Worms immediately on the Salt Thrower in the Special slot, then save the remaining Worms plus match income toward the Heal Pistol (2,000 Worms, community-reported) in the Gadget slot.",
            "link_url": f"/{SLUG}/weapons-and-loadouts/#budget-planner",
            "link_label": "Plan your first unlocks in the Budget Calculator",
        },
        {
            "q": "Where do new Survive Evil Worms codes drop?",
            "a": "New codes are announced alongside milestone patches and developer feedback posts in the official Too Many Worms Roblox community group and in-game Shop updates.",
        },
    ]

    ld_blocks = [
        breadcrumb_ld(pages_data, page["short_title"], page["url"]),
        faq_ld(faqs),
    ]

    body = f"""<body class="sew-theme sew-guide" data-format="codes">
{render_header(pages_data, page['url'])}
  <main id="main-content" class="sew-main">
    <div class="sew-wrap">
{render_breadcrumbs(pages_data, page['short_title'])}
      <header class="sew-page-head">
        <h1>Survive Evil Worms Codes (December 2026)</h1>
        <p class="sew-meta-line">MonsterSurvivors.plus · Updated {fmt_date_human(codes_data['updated'])} · Roblox Update Dec 25, 2026</p>
        <p class="sew-lead">{codes_lead}</p>
      </header>

      <section class="sew-answer-box">
        <p class="sew-answer-title">{status_banner}</p>
        <div class="sew-table-wrap">
          <table class="sew-table">
            <thead>
              <tr>
                <th>Code</th>
                <th>Reward</th>
                <th>Added</th>
                <th>Copy</th>
              </tr>
            </thead>
            <tbody>
{rows_html}
            </tbody>
          </table>
        </div>
        <p style="margin:0;font-size:0.9rem;color:var(--sew-muted);">Codes are listed as shown in the in-game Shop menu and are case-sensitive. Use the Copy button above or select the code manually.</p>
      </section>

      <nav class="sew-toc" aria-label="On this page">
        <a href="#how-to-redeem">How to Redeem</a>
        <a href="#free-ad-ladder">Free Watch Ad Ladder</a>
        <a href="#robux-value">Robux Pack Rates</a>
        <a href="#expired-codes">Expired Codes</a>
        <a href="#faq">FAQ</a>
      </nav>

      <section id="how-to-redeem" class="sew-card sew-prose">
        <h2>How to Redeem Survive Evil Worms Codes</h2>
        <ol>
          <li>Launch <a href="{pages_data['roblox_url']}" target="_blank" rel="noopener noreferrer">Survive Evil Worms on Roblox</a> and stay on the lobby screen (or press <strong>M</strong> mid-match to open the menu).</li>
          <li>Click <strong>Shop</strong> on the left menu stack (marked with a red <em>Free</em> tag when ad rewards are ready).</li>
          <li>Look at the bottom of the Shop window under the <strong>Codes</strong> heading.</li>
          <li>Type or paste an active code into the <em>Enter a code</em> field in exact uppercase letters and press the bright lime <strong>Redeem</strong> button.</li>
          <li>Confirm your top-right <strong>Tickets</strong> and <strong>Worms</strong> counters increase immediately, then spend your first 300 Worms in the <a href="/{SLUG}/weapons-and-loadouts/">Weapon Locker</a>.</li>
        </ol>
        <figure class="sew-figure">
          {img_tag('/assets/survive-evil-worms/frames/shop-codes-ui.webp', 'Survive Evil Worms in-game Shop menu showing the Codes text box, lime Redeem button, and four Robux Worms packs', '', eager=True)}
          <figcaption>The Codes input bar sits directly beneath the four Worms currency packs inside the Shop window.</figcaption>
        </figure>
      </section>

      <section id="free-ad-ladder" class="sew-card sew-prose">
        <h2>Free Shop Watch Ad Reward Ladder</h2>
        <p>Right above the Codes bar, the Shop offers a four-step free reward ladder. Completing all four tiers yields <strong>350 Worms, 1 Ticket, and the Denim Common weapon wrap</strong> without spending Robux.</p>
        <div class="sew-table-wrap">
          <table class="sew-table">
            <thead>
              <tr>
                <th>Tier</th>
                <th>Reward</th>
                <th>Unlock Rule</th>
              </tr>
            </thead>
            <tbody>
{ad_rows}
            </tbody>
          </table>
        </div>
        <figure class="sew-figure">
          {img_tag('/assets/survive-evil-worms/frames/watch-ad-rewards.webp', 'Survive Evil Worms Shop Watch Ad reward ladder displaying 100 Worms, 1 Ticket, Denim Common wrap, and 250 Worms', '')}
          <figcaption>Each Watch Ad tier unlocks sequentially in the Shop menu above the Codes input bar.</figcaption>
        </figure>
      </section>

      <section id="robux-value" class="sew-card sew-prose">
        <h2>Shop Worms Packs: Robux Efficiency Comparison</h2>
        <p>{robux_intro}</p>
        <div class="sew-table-wrap">
          <table class="sew-table">
            <thead>
              <tr>
                <th>Pack Size</th>
                <th>In-Game Bonus Tag</th>
                <th>Robux Price</th>
                <th>Rate (Worms / Robux)</th>
              </tr>
            </thead>
            <tbody>
{pack_rows}
            </tbody>
          </table>
        </div>
        <p>Looking for weapon bundles instead of raw currency? Check all 9 official passes on the <a href="/{SLUG}/weapons-and-loadouts/#gamepasses">Weapons &amp; Game Passes page</a>, or join the <a href="{pages_data['group_url']}" target="_blank" rel="noopener noreferrer">Too Many Worms Roblox group</a> for developer code drops.</p>
      </section>

      <section id="expired-codes" class="sew-card">
        <h2>Expired &amp; Archived Codes</h2>
        <div class="sew-table-wrap">
          <table class="sew-table">
            <thead>
              <tr>
                <th>Code</th>
                <th>Previous Reward</th>
                <th>Added</th>
              </tr>
            </thead>
            <tbody>
{exp_rows}
            </tbody>
          </table>
        </div>
      </section>

{render_faq_section(faqs, 'Survive Evil Worms Codes FAQ')}
{render_related(pages_data, page['related'])}
    </div>
  </main>
{render_footer(pages_data, updates)}"""
    return render_head(pages_data, page["title"], page["desc"], page["url"], page["thumb"], False, True, ld_blocks) + "\n" + body


def build_weapons_page(pages_data: dict, codes_data: dict, db_data: dict, active_codes: list[dict], updates: list[dict]) -> str:
    page = next(p for p in pages_data["pages"] if p["slug"] == "weapons-and-loadouts")
    tw, tt = sum_code_rewards(active_codes)
    gear = db_data["gear"]
    passes = db_data["gamepasses"]
    priced_items = [g for g in gear if isinstance(g.get("cost_worms"), int) and g["cost_worms"] > 0]

    gear_rows = []
    for g in gear:
        r_cls = "sew-badge-" + g["rarity"].lower()
        cost_num = str(g["cost_worms"]) if isinstance(g.get("cost_worms"), int) else "999999"
        gear_rows.append(
            f"""            <tr id="gear-{html.escape(g['slug'])}" data-slug="{html.escape(g['slug'])}" data-slot="{html.escape(g['slot'])}" data-rarity="{html.escape(g['rarity'])}" data-name="{html.escape(g['name'].lower())}" data-cost="{cost_num}">
              <td>
                <div class="sew-item-cell">
                  {img_tag(g['icon'], '', 'sew-icon-box')}
                  <strong>{html.escape(g['name'])}</strong>
                </div>
              </td>
              <td>{html.escape(g['slot'])}</td>
              <td><span class="sew-badge {r_cls}">{html.escape(g['rarity'])}</span></td>
              <td><strong>{html.escape(g['cost_label'])}</strong></td>
              <td>{html.escape(g['verified_stats'])}</td>
              <td>{html.escape(g['role'])}</td>
            </tr>"""
        )

    pass_rows = []
    for gp in passes:
        price_txt = f"{gp['price_robux']} Robux" if gp["for_sale"] and gp["price_robux"] is not None else "Off-sale"
        status_txt = "On Sale" if gp["for_sale"] else "Off-sale"
        pass_rows.append(
            f"""            <tr>
              <td>
                <div class="sew-item-cell">
                  {img_tag(gp['icon'], '', 'sew-icon-sq')}
                  <strong>{html.escape(gp['name'])}</strong>
                </div>
              </td>
              <td><strong>{price_txt}</strong></td>
              <td>{status_txt}</td>
              <td>{html.escape(gp['note'])}</td>
            </tr>"""
        )

    calc_checks = []
    for item in priced_items:
        checked = " checked" if item["slug"] in {"salt-thrower", "heal-pistol"} else ""
        reported_attr = ' data-reported="true"' if "reported" in item["cost_label"].lower() else ""
        calc_checks.append(
            f"""          <label style="display:flex;align-items:center;gap:8px;padding:8px 10px;background:var(--sew-surface-alt);border:2px solid var(--sew-border);border-radius:5px;cursor:pointer;">
            <input type="checkbox" data-item-key="{html.escape(item['slug'])}" data-cost-worms="{item['cost_worms']}"{reported_attr}{checked}>
            <span><strong>{html.escape(item['name'])}</strong> ({html.escape(item['cost_label'])} · {html.escape(item['slot'])})</span>
          </label>"""
        )

    n_act = len(active_codes)
    w_is_live = bool(codes_data.get("redemption_live", True))
    code_word_w = "code" if n_act == 1 else "codes"
    if w_is_live and n_act > 0:
        w_code_faq_a = f"Salt Thrower (300 Worms) plus Heal Pistol (2,000 Worms, community-reported) totals an estimated 2,300 Worms. Redeeming {n_act} active {code_word_w} covers {tw:,} Worms, leaving an estimated {max(2300 - tw, 0):,} Worms to farm in matches."
        w_loadout_note = f"Best early setup for Wave 1–8 farming. Estimated <strong>2,300 Worms</strong> total (Heal Pistol 2,000 community-reported; ~{max(2300 - tw, 0):,} Worms remaining after redeeming {n_act} <a href=\"/{SLUG}/codes/\">active {code_word_w}</a>)."
        w_calc_intro = f"Check the priced Weapon Locker items you want next and enter your current Worms balance (Heal Pistol uses its 2,000-Worm community-reported estimate). Toggle the active-code bonus ({tw:,} Worms from {n_act} live {code_word_w}) to estimate how many Worms remain to farm."
        w_lead_tail = "and estimate your remaining Worms gap after redeeming active codes."
    elif w_is_live:
        w_code_faq_a = "Salt Thrower (300 Worms) plus Heal Pistol (2,000 Worms, community-reported) totals an estimated 2,300 Worms. With 0 active promo codes listed right now, farm Surges and claim the Shop Watch Ad ladder to reach that target."
        w_loadout_note = f"Best early setup for Wave 1–8 farming. Estimated <strong>2,300 Worms</strong> total (Heal Pistol 2,000 community-reported; 0 active promo codes listed right now—check <a href=\"/{SLUG}/codes/\">Shop Watch Ad rewards</a>)."
        w_calc_intro = "Check the priced Weapon Locker items you want next and enter your current Worms balance (Heal Pistol uses its 2,000-Worm community-reported estimate) to see how many Worms remain to farm (0 active promo codes listed right now)."
        w_lead_tail = "and estimate your remaining Worms gap with 0 active promo codes currently listed."
    else:
        w_code_faq_a = "Salt Thrower (300 Worms) plus Heal Pistol (2,000 Worms, community-reported) totals an estimated 2,300 Worms. Because code redemption is currently paused, farm Surges and claim the Shop Watch Ad ladder to reach that target."
        w_loadout_note = f"Best early setup for Wave 1–8 farming. Estimated <strong>2,300 Worms</strong> total (Heal Pistol 2,000 community-reported; code redemption is paused—check the <a href=\"/{SLUG}/codes/\">code archive &amp; Watch Ad ladder</a>)."
        w_calc_intro = "Check the priced Weapon Locker items you want next and enter your current Worms balance (Heal Pistol uses its 2,000-Worm community-reported estimate) to see how many Worms remain while code redemption is paused."
        w_lead_tail = "and estimate your remaining Worms gap while code redemption is paused."

    faqs = [
        {
            "q": "What are the five loadout slots in the Weapon Locker?",
            "a": "The Weapon Locker splits gear into five slots: Primary (Slot 1), Secondary (Slot 2), Special (Slot 3), Gadget (Slot 4), and Building (deployable structures such as Flak Nest and Charge Shed).",
        },
        {
            "q": "Why is Salt Thrower better than M72 LAW for new players?",
            "a": "M72 LAW costs 50 Worms for single-burst explosive hits, while Salt Thrower (300 Worms) sprays a wide fan dealing 20 damage every 0.3 seconds and slowing every worm in the cone by 50% for 3 seconds across a 6-second tank.",
        },
        {
            "q": "How much does the beginner farming loadout cost after codes?",
            "a": w_code_faq_a,
        },
        {
            "q": "Is the Legendary Wraps Bundle still available to buy?",
            "a": "No. In the Roblox Game Passes catalog checked on Dec 28, 2026, Legendary Wraps Bundle is marked off-sale, while the other eight passes (Starter Bundle through VIP) remain on sale.",
        },
    ]

    ld_blocks = [
        breadcrumb_ld(pages_data, page["short_title"], page["url"]),
        {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": "Survive Evil Worms Weapon Locker Filter & Worms Budget Planner",
            "applicationCategory": "GameApplication",
            "operatingSystem": "Web",
            "url": f"{SITE_ORIGIN}{page['url']}",
        },
        faq_ld(faqs),
    ]

    body = f"""<body class="sew-theme sew-guide" data-format="database">
{render_header(pages_data, page['url'])}
  <main id="main-content" class="sew-main">
    <div class="sew-wrap">
{render_breadcrumbs(pages_data, page['short_title'])}
      <header class="sew-page-head">
        <h1>Survive Evil Worms Weapons, Buildings &amp; Best Loadouts</h1>
        <p class="sew-meta-line">MonsterSurvivors.plus · Updated {fmt_date_human(page['updated'])} · {len(gear)} Verified Locker Items &amp; {len(passes)} Official Passes</p>
        <p class="sew-lead">Filter verified weapons and defensive structures across all five Weapon Locker slots, compare early and solo loadouts, {w_lead_tail}</p>
      </header>

      <section class="sew-card" id="locker-database">
        <h2>Weapon Locker &amp; Building Database</h2>
        <div class="sew-filter-bar">
          <div class="sew-filter-field">
            <label for="sew-filter-search">Search item, stat, or role</label>
            <input id="sew-filter-search" type="search" placeholder="e.g. Salt Thrower, Acid, Flak Nest, slow">
          </div>
          <div class="sew-filter-field">
            <label for="sew-filter-slot">Loadout Slot</label>
            <select id="sew-filter-slot">
              <option value="all">All 5 Slots</option>
              <option value="Primary">Primary (Slot 1)</option>
              <option value="Secondary">Secondary (Slot 2)</option>
              <option value="Special">Special (Slot 3)</option>
              <option value="Gadget">Gadget (Slot 4)</option>
              <option value="Building">Building</option>
            </select>
          </div>
          <div class="sew-filter-field">
            <label for="sew-filter-rarity">Rarity / Type</label>
            <select id="sew-filter-rarity">
              <option value="all">All Rarities</option>
              <option value="Starter">Starter</option>
              <option value="Common">Common</option>
              <option value="Uncommon">Uncommon</option>
              <option value="Rare">Rare</option>
              <option value="Epic">Epic</option>
              <option value="Building">Building</option>
            </select>
          </div>
          <div class="sew-filter-field">
            <label for="sew-filter-sort">Sort by</label>
            <select id="sew-filter-sort">
              <option value="default">Slot Order (Default)</option>
              <option value="cost-asc">Price (Lowest First)</option>
              <option value="name-asc">Name (A-Z)</option>
            </select>
          </div>
          <button id="sew-filter-reset" type="button" class="sew-btn sew-btn-secondary">Reset</button>
        </div>

        <p id="sew-filter-count" class="sew-count-bar" aria-live="polite">Showing {len(gear)} of {len(gear)} verified weapons &amp; buildings</p>

        <div class="sew-table-wrap">
          <table id="sew-gear-table" class="sew-table">
            <thead>
              <tr>
                <th>Item</th>
                <th>Slot</th>
                <th>Rarity</th>
                <th>Price</th>
                <th>Observed Stats &amp; Behavior</th>
                <th>Best Role</th>
              </tr>
            </thead>
            <tbody>
{chr(10).join(gear_rows)}
              <tr id="sew-empty-row" hidden>
                <td colspan="6">No weapons or buildings match that filter. Click Reset to view all {len(gear)} items.</td>
              </tr>
            </tbody>
          </table>
        </div>
        <figure class="sew-figure">
          {img_tag('/assets/survive-evil-worms/frames/weapon-locker-salt.webp', 'Survive Evil Worms Weapon Locker displaying Primary, Secondary, Special, Gadget, Building slots and Salt Thrower stat bars', '', eager=True)}
          <figcaption>In-game Weapon Locker showing the 5 loadout slots on the left and Salt Thrower stats (20 / 0.3 s cone, 50% slow for 3 s, 6 s tank, 2.5 s pump) on the right.</figcaption>
        </figure>
      </section>

      <nav class="sew-toc" aria-label="On this page">
        <a href="#best-loadouts">Best Loadouts</a>
        <a href="#budget-planner">Worms Budget Calculator</a>
        <a href="#gamepasses">9 Official Game Passes</a>
        <a href="#faq">FAQ</a>
      </nav>

      <section id="best-loadouts" class="sew-section">
        <div class="sew-two-col">
          <article class="loadout">
            <h2>Beginner Budget Farm Loadout</h2>
            <p>{w_loadout_note}</p>
            <div class="sew-loadout-slots">
              <div class="sew-slot-mini">
                {img_tag('/assets/survive-evil-worms/icons/w-m1a1-thompson.webp', '', 'sew-icon-box')}
                <div><span>Primary</span><strong>M1A1 Thompson</strong></div>
              </div>
              <div class="sew-slot-mini">
                {img_tag('/assets/survive-evil-worms/icons/w-glock-19.webp', '', 'sew-icon-box')}
                <div><span>Secondary</span><strong>Glock 19</strong></div>
              </div>
              <div class="sew-slot-mini">
                {img_tag('/assets/survive-evil-worms/icons/w-salt-thrower.webp', '', 'sew-icon-box')}
                <div><span>Special · 300</span><strong>Salt Thrower</strong></div>
              </div>
              <div class="sew-slot-mini">
                {img_tag('/assets/survive-evil-worms/icons/w-heal-pistol.webp', '', 'sew-icon-box')}
                <div><span>Gadget · 2,000 est. (reported)</span><strong>Heal Pistol</strong></div>
              </div>
            </div>
            <p style="margin:0;">Hold mid-map spawns with Salt Thrower to tag and slow dozens of worms per Surge, switch to M1A1 Thompson for Worm Spiders, and fire Heal Pistol whenever health drops near 50%.</p>
          </article>

          <article class="loadout">
            <h2>Solo Choke-Point Clear Loadout</h2>
            <p>Community-proven setup for fast-kill solo farming in rail tunnels and open quarry choke holds.</p>
            <div class="sew-loadout-slots">
              <div class="sew-slot-mini">
                {img_tag('/assets/survive-evil-worms/icons/w-akm.webp', '', 'sew-icon-box')}
                <div><span>Primary · Rare</span><strong>AKM</strong></div>
              </div>
              <div class="sew-slot-mini">
                {img_tag('/assets/survive-evil-worms/icons/w-acid-blowpipe.webp', '', 'sew-icon-box')}
                <div><span>Secondary</span><strong>Acid Blowpipe</strong></div>
              </div>
              <div class="sew-slot-mini">
                {img_tag('/assets/survive-evil-worms/icons/w-thumper.webp', '', 'sew-icon-box')}
                <div><span>Special · Epic</span><strong>Thumper</strong></div>
              </div>
              <div class="sew-slot-mini">
                {img_tag('/assets/survive-evil-worms/icons/b-flak-nest.webp', '', 'sew-icon-box')}
                <div><span>Building</span><strong>Flak Nest (T3)</strong></div>
              </div>
            </div>
            <p style="margin:0;">Place Flak Nest (or Charge Shed) at a funnel, upgrade it toward Tier 3 with match points, and blanket incoming worms in Acid Blowpipe clouds (12 AoE damage per tick) while repairing mid-wave.</p>
          </article>
        </div>
      </section>

      <section id="budget-planner" class="sew-calc-box" style="margin-bottom:24px;">
        <h2>Worms Upgrade Budget Planner</h2>
        <p>{w_calc_intro}</p>
        <form id="sew-budget-calc" data-code-worms="{tw}">
          <div class="sew-calc-grid">
            <div class="sew-filter-field">
              <label for="sew-calc-current">Your current Worms balance</label>
              <input id="sew-calc-current" type="number" min="0" max="10000000" step="1" value="100">
            </div>
            <label style="display:flex;align-items:center;gap:10px;padding:10px 12px;background:var(--sew-surface-alt);border:2px solid var(--sew-border);border-radius:5px;cursor:pointer;align-self:end;min-height:44px;">
              <input id="sew-calc-codes" type="checkbox" checked>
              <span>Include active codes bonus (<strong>+{tw:,} Worms</strong>)</span>
            </label>
          </div>
          <div class="sew-calc-grid">
{chr(10).join(calc_checks)}
          </div>
          <div class="sew-calc-out" aria-live="polite">
            <p style="margin:0 0 6px;">Selected Shopping List: <strong id="sew-calc-total">~2,300 Worms est. (2 items)</strong></p>
            <p style="margin:0 0 6px;">Available Worms: <strong id="sew-calc-have">{100 + tw:,} Worms</strong></p>
            <p style="margin:0 0 6px;">Gap to Farm: <strong id="sew-calc-need">{'0 Worms remaining' if max(2300 - (100 + tw), 0) == 0 else f'~{max(2300 - (100 + tw), 0):,} Worms est. remaining'}</strong></p>
            <p id="sew-calc-note" style="margin:0;font-size:0.9rem;color:#d5cce0;"></p>
          </div>
        </form>
      </section>

      <section id="gamepasses" class="sew-card sew-prose">
        <h2>All {len(passes)} Official Roblox Game Passes &amp; Bundles</h2>
        <p>Prices and availability below come directly from the official Roblox Game Passes catalog for Universe {db_data['roblox_snapshot']['universe_id']} as of {fmt_date_human(page['updated'])}. You can inspect pass details on the <a href="{pages_data['roblox_url']}" target="_blank" rel="noopener noreferrer">official Roblox game page</a>.</p>
        <div class="sew-table-wrap">
          <table class="sew-table">
            <thead>
              <tr>
                <th>Bundle / Pass</th>
                <th>Robux Price</th>
                <th>Status</th>
                <th>Observed Contents &amp; Notes</th>
              </tr>
            </thead>
            <tbody>
{chr(10).join(pass_rows)}
            </tbody>
          </table>
        </div>
      </section>

{render_faq_section(faqs, 'Weapons & Loadouts FAQ')}
{render_related(pages_data, page['related'])}
    </div>
  </main>
{render_footer(pages_data, updates)}"""
    return render_head(pages_data, page["title"], page["desc"], page["url"], page["thumb"], False, True, ld_blocks) + "\n" + body


def build_bosses_page(pages_data: dict, db_data: dict, updates: list[dict]) -> str:
    page = next(p for p in pages_data["pages"] if p["slug"] == "worms-and-boss-guide")
    enemies = db_data["enemies"]

    tiers_order = [("S", "sew-tier-s"), ("A", "sew-tier-a"), ("B", "sew-tier-b"), ("C", "sew-tier-c")]
    tier_rows = []
    for t_key, t_cls in tiers_order:
        chips = []
        for e in enemies:
            if e["tier"] == t_key:
                chips.append(
                    f"""            <a class="sew-tier-chip" href="#enemy-{html.escape(e['slug'])}">
              {img_tag(e['icon'], '', '')}
              <span>{html.escape(e['name'])}</span>
            </a>"""
                )
        tier_rows.append(
            f"""        <div class="sew-tier-row">
          <div class="sew-tier-label {t_cls}">{t_key}</div>
          <div class="sew-tier-chips">
{chr(10).join(chips)}
          </div>
        </div>"""
        )

    enemy_rows = []
    for e in enemies:
        enemy_rows.append(
            f"""            <tr id="enemy-{html.escape(e['slug'])}">
              <td>
                <div class="sew-item-cell">
                  {img_tag(e['icon'], '', 'sew-icon-box')}
                  <strong>{html.escape(e['name'])}</strong>
                </div>
              </td>
              <td><strong>{html.escape(e['tier'])}</strong></td>
              <td>{html.escape(e['category'])}</td>
              <td>{html.escape(e['hp_note'])}</td>
              <td>{html.escape(e['threat'])}</td>
              <td>{html.escape(e['counter'])}</td>
            </tr>"""
        )

    faqs = [
        {
            "q": "How many weak-point sacs does The Broodmother have?",
            "a": "The Broodmother displays multiple pink sac indicators beneath its overhead boss health bar—recorded matches show either 4 or 5 sac icons depending on the encounter. Breaking each sac advances the on-screen Sac broken counter (for example, 3 of 5 broken).",
        },
        {
            "q": "How much HP does a Worm Spider have?",
            "a": "In-game combat HUD snapshots show Worm Spider at 110 HP (110/110). It becomes most dangerous during Wave 9 Spider Stampedes when packs rush simultaneously.",
        },
        {
            "q": "How do you survive the Final Wave Worm Copter?",
            "a": "Walk backward while spraying Salt Thrower or firing Acid Blowpipe to keep ground swarms and Worm Balls off your heels, then focus rifle and Flak Nest fire upward to down the Worm Copter.",
        },
        {
            "q": "What triggers a Surge during a wave?",
            "a": "The top wave bar tracks a live Surge countdown (for example, Surge in 20 kills). Reaching zero triggers an instant mass spawn such as +62 or +133 worms climbing out of the mud.",
        },
    ]

    ld_blocks = [
        breadcrumb_ld(pages_data, page["short_title"], page["url"]),
        faq_ld(faqs),
    ]

    body = f"""<body class="sew-theme sew-guide" data-format="tier">
{render_header(pages_data, page['url'])}
  <main id="main-content" class="sew-main">
    <div class="sew-wrap">
{render_breadcrumbs(pages_data, page['short_title'])}
      <header class="sew-page-head">
        <h1>Survive Evil Worms Bosses &amp; All 9 Worm Types Tier List</h1>
        <p class="sew-meta-line">MonsterSurvivors.plus · Updated {fmt_date_human(page['updated'])} · Community-Reported Threat Rankings · Ranked for Late-Wave Survival</p>
        <p class="sew-lead">Threat tier list covering all 9 regular and elite worm variants plus both major bosses — The Broodmother and Final Wave Worm Copter — with sac weak points and counter loadouts.</p>
      </header>

      <section class="sew-answer-box">
        <p class="sew-answer-title">Community-Reported Threat Tier Grid (Click any enemy to jump to its counter)</p>
        <div class="tier-grid">
{chr(10).join(tier_rows)}
        </div>
      </section>

      <nav class="sew-toc" aria-label="On this page">
        <a href="#the-broodmother">The Broodmother Boss</a>
        <a href="#worm-copter-boss">Final Wave: Worm Copter</a>
        <a href="#wave-events">Surges, Ambushes &amp; Stampedes</a>
        <a href="#enemy-table">Full Enemy Counter Table</a>
        <a href="#faq">FAQ</a>
      </nav>

      <section id="the-broodmother" class="sew-card sew-prose">
        <h2>The Broodmother Boss Guide (Sac Weak Points)</h2>
        <p><strong>The Broodmother</strong> is a towering multi-legged spider boss whose overhead HUD health readout varies across recorded encounters (observed single-match samples include <strong>54,149 HP</strong> and <strong>132,768 HP</strong>). Directly beneath its health bar sit <strong>pink weak-point sac indicators</strong>—recorded matches show either <strong>4 or 5 sacs</strong> depending on the run, so always track your current match HUD counter.</p>
        <ol>
          <li><strong>Focus-fire the weak-point sacs first:</strong> Destroying each glowing sac triggers the on-screen <em>Sac broken!</em> progress banner (such as <em>3 of 5 broken</em>) and wears down the boss much faster than spraying armored legs.</li>
          <li><strong>Clear pink spawn blobs immediately:</strong> The Broodmother drops large pulsing pink egg sacs onto the arena floor. Break them with sustained primary fire or splash damage before extra swarms trap your retreat path.</li>
          <li><strong>Never bunch up under its body:</strong> Spread out in a loose arc with your 10-player squad so one stomp or burrower wrap does not down multiple teammates at once.</li>
        </ol>
        <div class="sew-two-col">
          <figure class="sew-figure" style="margin:0;">
            {img_tag('/assets/survive-evil-worms/frames/broodmother-boss.webp', 'The Broodmother boss towering over players with overhead health bar and four pink sac icons', '', eager=True)}
            <figcaption>Recorded Broodmother encounter showing an overhead combat HP readout and 4 pink sac indicators at top center.</figcaption>
          </figure>
          <figure class="sew-figure" style="margin:0;">
            {img_tag('/assets/survive-evil-worms/frames/broodmother-sacs.webp', 'In-game HUD showing five sac icons and Sac broken! 3 of 5 broken during a Broodmother fight', '')}
            <figcaption>Another recorded Broodmother match showing 5 sac icons and the on-screen Sac broken! (3 of 5 broken) banner.</figcaption>
          </figure>
        </div>
      </section>

      <section id="worm-copter-boss" class="sew-card sew-prose">
        <h2>Final Wave: Down the Worm Copter</h2>
        <p>In standard wave matches, the climax shifts to <strong>FINAL WAVE · Down the copter!</strong>. While the airborne <strong>Worm Copter</strong> hovers overhead, ground spawns continue pushing <strong>Worm Balls</strong> and thick packs straight into your team.</p>
        <ul>
          <li><strong>Backpedal and sweep the ground:</strong> Walk backward across open lanes (snow ridges or quarry rims) while spraying <a href="/{SLUG}/weapons-and-loadouts/?item=salt-thrower#sew-gear-table">Salt Thrower</a> or <a href="/{SLUG}/weapons-and-loadouts/?item=acid-blowpipe#sew-gear-table">Acid Blowpipe</a> so ground worms stay slowed at arm's length.</li>
          <li><strong>Anchor anti-air with Flak Nest:</strong> A Tier 3 <a href="/{SLUG}/weapons-and-loadouts/?item=flak-nest#sew-gear-table">Flak Nest</a> chips both flyers and the Worm Copter while you reload your Primary rifle.</li>
          <li><strong>Save Heal Pistol for Final Wave spikes:</strong> Trigger healing around 50% HP instead of waiting until a Burrower or Worm Ball cuts your escape route.</li>
        </ul>
        <figure class="sew-figure">
          {img_tag('/assets/survive-evil-worms/frames/worm-copter-final-wave.webp', 'FINAL WAVE Down the copter objective banner with Worm Ball and dense pink ground swarm on the snow map', '')}
          <figcaption>Final Wave displays the Down the copter objective banner while dense Worm Ball and ground swarms push across the snow map.</figcaption>
        </figure>
      </section>

      <section id="wave-events" class="sew-card sew-prose">
        <h2>Wave Events: Surges, Ambushes &amp; Wave 9 Spider Stampede</h2>
        <p>Standard waves do not trickle evenly. Watch the top HUD for three recurring mid-wave spikes:</p>
        <ul>
          <li><strong>Surge countdown (e.g. Surge in 20 kills):</strong> Reaching the kill threshold erupts 60–130+ worms out of the mud at once. Reload before the counter hits zero, then sweep the cluster for huge Worms payouts.</li>
          <li><strong>Ambush! (Wave 4–5+):</strong> Worms burst directly around your position rather than from distant edges. Sprint immediately (<code>Shift</code>) toward an open lane so you are not encircled.</li>
          <li><strong>Wave 9 — Spider Stampede:</strong> Packs of 110-HP Worm Spiders sprint across the arena together. Pre-aim choke points with rifles and slow cones before they close to melee range.</li>
        </ul>
        <figure class="sew-figure">
          {img_tag('/assets/survive-evil-worms/frames/snow-wave-spider-snake.webp', 'Wave 8 snow map combat HUD displaying Worm Spider 110/110 HP and segmented Worm Snake health bar', '')}
          <figcaption>Wave 8–9 mix fast 110-HP Worm Spiders with multi-segment Worm Snakes during Surge spikes.</figcaption>
        </figure>
      </section>

      <section id="enemy-table" class="sew-card">
        <h2>All {len(enemies)} Bosses &amp; Worm Variants Counter Table</h2>
        <div class="sew-table-wrap">
          <table class="sew-table">
            <thead>
              <tr>
                <th>Enemy</th>
                <th>Threat Tier</th>
                <th>Class</th>
                <th>Observed HP / Scale</th>
                <th>Main Danger</th>
                <th>Best Counter</th>
              </tr>
            </thead>
            <tbody>
{chr(10).join(enemy_rows)}
            </tbody>
          </table>
        </div>
      </section>

{render_faq_section(faqs, 'Worms & Bosses FAQ')}
{render_related(pages_data, page['related'])}
    </div>
  </main>
{render_footer(pages_data, updates)}"""
    return render_head(pages_data, page["title"], page["desc"], page["url"], page["thumb"], False, True, ld_blocks) + "\n" + body


def build_beginner_page(pages_data: dict, codes_data: dict, active_codes: list[dict], updates: list[dict]) -> str:
    page = next(p for p in pages_data["pages"] if p["slug"] == "beginner-farming-guide")
    tw, tt = sum_code_rewards(active_codes)
    rem_after_codes = max(2300 - tw, 0)
    n_act_b = len(active_codes)
    b_is_live = bool(codes_data.get("redemption_live", True))
    code_word_b = "code" if n_act_b == 1 else "codes"
    if b_is_live and n_act_b > 0:
        b_step1 = f'<strong>Redeem active codes before your first wave:</strong> Open <strong>Shop</strong> and enter {n_act_b} <a href="/{SLUG}/codes/">working {code_word_b}</a> for an instant <strong>{tw:,} Worms and {tt} Tickets</strong>.'
        b_step5 = f'<strong>Save ~2,000 Worms (community-reported) for Heal Pistol:</strong> After active {code_word_b} and Salt Thrower, you need an estimated <strong>{rem_after_codes:,} farmed Worms</strong> to unlock <a href="/{SLUG}/weapons-and-loadouts/?item=heal-pistol#sew-gear-table">Heal Pistol</a> in Slot 4. Pop it whenever HP drops near 50%.'
        b_mistake1 = f'<strong>Skipping active codes and grinding bare-handed:</strong> Missing the {n_act_b} free {code_word_b} ({tw:,} Worms) delays Salt Thrower and Heal Pistol by multiple matches. Grab them on the <a href="/{SLUG}/codes/">Codes page</a> first.'
    elif b_is_live:
        b_step1 = f'<strong>Claim free Shop rewards before your first wave:</strong> Open <strong>Shop</strong>, check the <a href="/{SLUG}/codes/">Codes tracker (0 active)</a>, and clear the free Watch Ad ladder for early Worms and Tickets.'
        b_step5 = f'<strong>Save ~2,000 Worms (community-reported) for Heal Pistol:</strong> Farm mid-map Surges with Salt Thrower until you reach the community-reported 2,000-Worm target to unlock <a href="/{SLUG}/weapons-and-loadouts/?item=heal-pistol#sew-gear-table">Heal Pistol</a> in Slot 4. Pop it whenever HP drops near 50%.'
        b_mistake1 = f'<strong>Ignoring free Shop rewards:</strong> Even with 0 active promo codes right now, check the <a href="/{SLUG}/codes/">Codes &amp; Watch Ad page</a> early so you do not miss free Worms, Tickets, or the Denim wrap.'
    else:
        b_step1 = f'<strong>Claim Watch Ad rewards while code redemption is paused:</strong> Open <strong>Shop</strong>, review the <a href="/{SLUG}/codes/">archived codes log</a>, and clear the free Watch Ad ladder for early Worms and Tickets.'
        b_step5 = f'<strong>Save ~2,000 Worms (community-reported) for Heal Pistol:</strong> While code redemption is paused, farm mid-map Surges with Salt Thrower until you reach the community-reported 2,000-Worm target to unlock <a href="/{SLUG}/weapons-and-loadouts/?item=heal-pistol#sew-gear-table">Heal Pistol</a> in Slot 4. Pop it whenever HP drops near 50%.'
        b_mistake1 = f'<strong>Ignoring Watch Ad rewards while codes are paused:</strong> Check the <a href="/{SLUG}/codes/">Code Archive &amp; Watch Ad page</a> early so you do not miss free Worms, Tickets, or the Denim wrap.'

    faqs = [
        {
            "q": "What does Join as Ghost mean on the deploy screen?",
            "a": "When you join a server mid-wave, the bright lime button reads Join as Ghost with a respawn countdown timer. You can spectate the arena until the timer completes and deploy with your equipped Weapon Locker loadout.",
        },
        {
            "q": "Is solo farming or a 10-player server better for beginners?",
            "a": "Start in a full 10-player server while you still use M1A1 Thompson and Salt Thrower so teammates keep waves moving into high-payout Surges. Switch to solo choke-point farming once you unlock Acid Blowpipe, Heal Pistol, and Flak Nest or Charge Shed.",
        },
        {
            "q": "How do you escape when a worm grabs you on PC or mobile?",
            "a": "Mash the Space bar repeatedly on PC when Mash Space to break free appears, or tap the Tap to break free prompt rapidly on mobile and tablet.",
        },
        {
            "q": "Should beginners spend Worms on weapon wraps early?",
            "a": "No. Cosmetic wraps do not increase damage or survivability. Put your first ~2,300 Worms (estimated) into Salt Thrower (300) and Heal Pistol (2,000, community-reported), and claim free wraps like Denim from the Shop Watch Ad ladder.",
        },
    ]

    ld_blocks = [
        breadcrumb_ld(pages_data, page["short_title"], page["url"]),
        faq_ld(faqs),
    ]

    body = f"""<body class="sew-theme sew-guide" data-format="beginner">
{render_header(pages_data, page['url'])}
  <main id="main-content" class="sew-main">
    <div class="sew-wrap">
{render_breadcrumbs(pages_data, page['short_title'])}
      <header class="sew-page-head">
        <h1>Survive Evil Worms Beginner Guide: Fast Worms &amp; Controls</h1>
        <p class="sew-meta-line">MonsterSurvivors.plus · Updated {fmt_date_human(page['updated'])} · First 30 Minutes &amp; Solo Farm Loops</p>
        <p class="sew-lead">Skip wasted early purchases. Follow this exact 6-step opening loop to hit your Salt Thrower + Heal Pistol core fast, master solo choke holds, and learn PC and mobile controls.</p>
      </header>

      <section class="sew-answer-box sew-prose">
        <p class="sew-answer-title">First 30 Minutes Checklist (Do These 6 Things in Order)</p>
        <ol>
          <li>{b_step1}</li>
          <li><strong>Buy Salt Thrower (300 Worms) immediately:</strong> Open <strong>Weapons → Special</strong> and equip <a href="/{SLUG}/weapons-and-loadouts/?item=salt-thrower#sew-gear-table">Salt Thrower</a>. Its 50% slow cone lets you tag entire packs safely.</li>
          <li><strong>Join a busy 10-player lobby:</strong> Full servers push through Wave 1–8 faster, triggering frequent <em>Surge</em> spawns where multi-kills stack Worms quickly.</li>
          <li><strong>Hold mid-map spawns with two exit lanes:</strong> Stand near center spawn zones (or elevated quarry machinery/rocks) and spray Salt Thrower while backpedaling—never corner yourself while reloading.</li>
          <li>{b_step5}</li>
          <li><strong>Upgrade toward solo choke farming:</strong> Once you own <strong>Acid Blowpipe</strong> plus a deployable building (<strong>Flak Nest</strong> or <strong>Charge Shed</strong>), lock down narrow rail tunnels for rapid solo kills.</li>
        </ol>
      </section>

      <nav class="sew-toc" aria-label="On this page">
        <a href="#early-farming">Beginner Fast Worms Loop</a>
        <a href="#solo-farming">Solo Choke-Point Farming</a>
        <a href="#controls">PC &amp; Mobile Controls</a>
        <a href="#mistakes">Common Beginner Mistakes</a>
        <a href="#faq">FAQ</a>
      </nav>

      <section id="early-farming" class="sew-card sew-prose">
        <h2>Beginner Fast Worms Farming Loop (Salt Thrower + Heal Pistol)</h2>
        <p>Most new players stall because they fire single-target pistols at one worm at a time. In Survive Evil Worms, income scales with how many worms you tag during <strong>Surges</strong>.</p>
        <ul>
          <li><strong>Wave 1–3 positioning:</strong> Move toward open mid-map terrain where mud spawns cluster (such as the central snow basin or the Flooded Quarry yellow excavator rim).</li>
          <li><strong>Sweep, then reload while sprinting:</strong> Fan the Salt Thrower across the entire front edge of the swarm to apply the 3-second 50% slow, then hit <code>R</code> while holding <code>Shift</code> to sprint backward during the 2.5-second pump reload.</li>
          <li><strong>Heal at half health, not 10 HP:</strong> Spitters and Burrowers punish low-HP greeding. Trigger Heal Pistol around 50% HP so its cooldown is already ticking before the next Surge.</li>
        </ul>
        <div class="sew-two-col">
          <figure class="sew-figure" style="margin:0;">
            {img_tag('/assets/survive-evil-worms/frames/deploy-lobby-quarry.webp', 'Survive Evil Worms lobby menu showing Join as Ghost, Weapons, Shop, Skins, and Flooded Quarry excavator', '', eager=True)}
            <figcaption>Lobby view overlooking the Flooded Quarry excavator—an ideal elevated reference point for early waves.</figcaption>
          </figure>
          <figure class="sew-figure" style="margin:0;">
            {img_tag('/assets/survive-evil-worms/frames/snow-wave-salt-thrower.webp', 'Player spraying Salt Thrower in the center of the snow outpost map during Wave 2 for multi-kill worm squashes', '')}
            <figcaption>Center-map Surge sweeping with Salt Thrower stacks rapid multi-kills (Worm squashed x9) on Wave 2.</figcaption>
          </figure>
        </div>
      </section>

      <section id="solo-farming" class="sew-card sew-prose">
        <h2>Mid-Game Solo Farming: Acid Blowpipe + Defensive Buildings</h2>
        <p>Once you unlock <strong>Acid Blowpipe</strong> (Secondary slot) and defensive buildings like <strong>Flak Nest</strong> or <strong>Charge Shed</strong>, you can farm high kill counts without relying on public lobby teammates:</p>
        <ol>
          <li><strong>Deploy your structure at a funnel:</strong> Set a <strong>Flak Nest</strong> near an open choke or place a <strong>Charge Shed</strong> inside rail-track corridors so worms file through one narrow lane.</li>
          <li><strong>Layer green toxic clouds:</strong> Fire Acid Blowpipe directly onto the bottleneck. Each lingering cloud ticks <strong>12 AoE damage</strong> continuously across dozens of overlapping worms.</li>
          <li><strong>Upgrade and repair between Surges:</strong> Spend match points to push Flak Nest up to <strong>Tier 3</strong> and hit Repair whenever its HUD bar shows <em>Attacked</em>.</li>
          <li><strong>Watch aerial transitions:</strong> Swap to your Primary rifle (AKM or M1A1 Thompson) when Flying Worms or the <a href="/{SLUG}/worms-and-boss-guide/#worm-copter-boss">Final Wave Worm Copter</a> spawn overhead.</li>
        </ol>
        <div class="sew-two-col">
          <figure class="sew-figure" style="margin:0;">
            {img_tag('/assets/survive-evil-worms/frames/solo-flak-nest-acid.webp', 'Solo player defending a Flak Nest with Acid Blowpipe poison cloud and 4-slot AKM, Acid Blowpipe, Thumper, Heal Pistol HUD', '')}
            <figcaption>Acid Blowpipe toxic clouds melt clustered swarms right in front of an active Flak Nest.</figcaption>
          </figure>
          <figure class="sew-figure" style="margin:0;">
            {img_tag('/assets/survive-evil-worms/frames/charge-shed-tunnel.webp', 'Rail tunnel choke hold using Charge Shed and Acid Blowpipe clouds during Final Wave', '')}
            <figcaption>Rail tunnels funnel ground waves into a single Acid Blowpipe kill zone beside Charge Shed.</figcaption>
          </figure>
        </div>
      </section>

      <section id="controls" class="sew-card sew-prose">
        <h2>PC &amp; Mobile Controls Reference</h2>
        <div class="sew-table-wrap">
          <table class="sew-table">
            <thead>
              <tr>
                <th>Action</th>
                <th>PC / Keyboard</th>
                <th>Mobile / Tablet HUD</th>
              </tr>
            </thead>
            <tbody>
              <tr><td><strong>Switch Weapons / Gadget</strong></td><td>Keys <code>1</code>, <code>2</code>, <code>3</code>, <code>4</code></td><td>Tap bottom hotbar weapon slots</td></tr>
              <tr><td><strong>Fire / Aim</strong></td><td>Left Click (Fire) / Right Click (Aim)</td><td>Right-side <strong>Fire</strong> and <strong>Aim</strong> buttons</td></tr>
              <tr><td><strong>Reload</strong></td><td><code>R</code></td><td>Right-side <strong>Reload</strong> button</td></tr>
              <tr><td><strong>Sprint</strong></td><td><code>Shift</code></td><td>Right-side <strong>Sprint</strong> button</td></tr>
              <tr><td><strong>Jump</strong></td><td><code>Space</code></td><td>Right-side <strong>Jump</strong> button</td></tr>
              <tr><td><strong>Zoom Camera</strong></td><td>Mouse <code>Scroll</code> wheel</td><td><strong>Lock zoom</strong> button</td></tr>
              <tr><td><strong>Open Lobby / Weapon Menu</strong></td><td><code>M</code></td><td>Top-left Roblox / HUD menu buttons</td></tr>
              <tr><td><strong>Break Free from Burrower Wrap</strong></td><td><strong>Mash Space</strong> rapidly</td><td><strong>Tap to break free</strong> rapidly</td></tr>
            </tbody>
          </table>
        </div>
        <figure class="sew-figure">
          {img_tag('/assets/survive-evil-worms/frames/mobile-touch-controls.webp', 'Survive Evil Worms combat mobile touch HUD displaying the left movement stick and right-side Fire, Aim, Reload, Sprint, Jump, and Lock zoom buttons', '')}
          <figcaption>In-combat mobile touch HUD displaying the movement stick on the left and Fire, Aim, Reload, Sprint, Jump, and Lock zoom controls on the right.</figcaption>
        </figure>
      </section>

      <section id="mistakes" class="sew-card sew-prose">
        <h2>Four Beginner Mistakes That End Runs Early</h2>
        <ul>
          <li>{b_mistake1}</li>
          <li><strong>Buying cosmetics before Heal Pistol:</strong> Weapon wraps are purely visual. Lock in survival utility first, then collect free wraps from the Watch Ad ladder.</li>
          <li><strong>Backing into quarry walls during reloads:</strong> Always kite in wide loops or along open snow flats so an <em>Ambush!</em> spawn never traps you with zero escape lane.</li>
          <li><strong>Ignoring Broodmother sacs:</strong> Shooting legs wastes ammo while egg sacs keep flooding the arena—check the <a href="/{SLUG}/worms-and-boss-guide/#the-broodmother">Broodmother Boss Guide</a> for sac-priority targeting.</li>
        </ul>
      </section>

{render_faq_section(faqs, 'Beginner & Farming FAQ')}
{render_related(pages_data, page['related'])}
    </div>
  </main>
{render_footer(pages_data, updates)}"""
    return render_head(pages_data, page["title"], page["desc"], page["url"], page["thumb"], False, True, ld_blocks) + "\n" + body


def build_about_page(pages_data: dict, db_data: dict, updates: list[dict]) -> str:
    page = next(p for p in pages_data["pages"] if p["slug"] == "about")
    ld_blocks = [breadcrumb_ld(pages_data, page["short_title"], page["url"])]
    body = f"""<body class="sew-theme sew-guide" data-format="other">
{render_header(pages_data, page['url'])}
  <main id="main-content" class="sew-main">
    <div class="sew-wrap sew-prose-col">
      <header class="sew-page-head">
        <h1>About the Survive Evil Worms Guide Hub</h1>
        <p class="sew-meta-line">MonsterSurvivors.plus · Updated {fmt_date_human(page['updated'])}</p>
        <p class="sew-lead">Editorial scope, verification method, and unofficial fan-site disclosure for our Survive Evil Worms Roblox hub.</p>
      </header>

      <section class="sew-card sew-prose">
        <h2>Unofficial Fan Guide Disclosure</h2>
        <p>This Survive Evil Worms hub (<code>/{SLUG}/</code>) is an independent fan resource published on <strong>MonsterSurvivors.plus</strong>. It is not affiliated with, endorsed by, or sponsored by <strong>vVoxicity</strong>, the <strong>Too Many Worms</strong> Roblox group, or <strong>Roblox Corporation</strong>. All game names, icons, and in-game visuals belong to their respective owners.</p>

        <h2>How Data on This Hub Is Verified</h2>
        <ul>
          <li><strong>Official Roblox Catalog Data:</strong> Place ID ({db_data['roblox_snapshot']['place_id']}), Universe ID ({db_data['roblox_snapshot']['universe_id']}), server player limits (10 players), platform support, and all {len(db_data['gamepasses'])} Game Pass prices and availability states are checked directly against public Roblox APIs.</li>
          <li><strong>In-Game HUD &amp; Menu Verification:</strong> Weapon Locker slot structure (Primary, Secondary, Special, Gadget, Building), Salt Thrower stat bars, Shop code redemption steps, Watch Ad reward tiers, Robux pack rates, and Broodmother / Worm Copter combat mechanics are cross-checked against recorded in-game footage.</li>
          <li><strong>Clear Scope Boundaries:</strong> Boss HUD health readouts and sac counts vary across recorded matches (for example, 54,149 HP vs. 132,768 HP and 4 vs. 5 sac indicators), so they are presented as observed match samples rather than universal fixed constants; community threat rankings and Heal Pistol pricing are clearly labeled as community-reported.</li>
        </ul>

        <h2>Covered Sections</h2>
        <p>This hub maintains four core guides: <a href="/{SLUG}/codes/">Codes &amp; Shop Economy</a>, <a href="/{SLUG}/weapons-and-loadouts/">Weapons, Buildings &amp; Budget Planner</a>, <a href="/{SLUG}/worms-and-boss-guide/">All 9 Worm Types &amp; Boss Counters</a>, and <a href="/{SLUG}/beginner-farming-guide/">Beginner &amp; Fast Worms Farming Guide</a>. To report expired codes or patch changes, visit our <a href="/{SLUG}/contact/">Contact page</a>.</p>
        <figure class="sew-figure">
          {img_tag('/assets/survive-evil-worms/promo/hero-worms.webp', 'Survive Evil Worms official Roblox cover art depicting a rocket blast scattering pink worms', '')}
        </figure>
      </section>
    </div>
  </main>
{render_footer(pages_data, updates)}"""
    return render_head(pages_data, page["title"], page["desc"], page["url"], page["thumb"], False, False, ld_blocks) + "\n" + body


def build_contact_page(pages_data: dict, updates: list[dict]) -> str:
    page = next(p for p in pages_data["pages"] if p["slug"] == "contact")
    email = pages_data["contact_email"]
    ld_blocks = [breadcrumb_ld(pages_data, page["short_title"], page["url"])]
    body = f"""<body class="sew-theme sew-guide" data-format="other">
{render_header(pages_data, page['url'])}
  <main id="main-content" class="sew-main">
    <div class="sew-wrap sew-prose-col">
      <header class="sew-page-head">
        <h1>Contact the Survive Evil Worms Guide Team</h1>
        <p class="sew-meta-line">MonsterSurvivors.plus · Updated {fmt_date_human(page['updated'])}</p>
        <p class="sew-lead">Send code expiration reports, newly discovered Weapon Locker prices, or boss patch updates to keep this hub accurate.</p>
      </header>

      <section class="sew-card sew-prose">
        <h2>Direct Editorial Email</h2>
        <p>Reach the MonsterSurvivors.plus editorial team at <a href="mailto:{email}">{email}</a>. Include <strong>Survive Evil Worms</strong> in your subject line so we can route the update quickly.</p>

        <h2>Helpful Update Reports</h2>
        <ul>
          <li><strong>Expired or New Promo Codes:</strong> Share the exact code string, reward amounts (Worms and Tickets), and the date you redeemed it in the Shop menu.</li>
          <li><strong>Weapon Locker Prices &amp; Stats:</strong> Send newly added Primary, Secondary, Special, Gadget, or Building prices and stat-bar readings after a patch.</li>
          <li><strong>Boss &amp; Map Balance Changes:</strong> Note any adjustments to The Broodmother sacs, Worm Copter Final Wave spawns, or Game Pass availability.</li>
        </ul>

        <h2>Account &amp; Game Support Notice</h2>
        <p>This is an unofficial guide site and cannot access Roblox accounts, refund Robux purchases, or resolve in-game server bugs. For official game feedback, post directly in the <a href="{pages_data['group_url']}" target="_blank" rel="noopener noreferrer">Too Many Worms Roblox community group</a>. Review our <a href="/privacy-policy/#survive-evil-worms">Privacy Policy</a> for site data handling details.</p>
        <figure class="sew-figure">
          {img_tag('/assets/survive-evil-worms/frames/shop-codes-ui.webp', 'Survive Evil Worms in-game Shop menu showing the Codes text box and four Robux Worms packs', '')}
        </figure>
      </section>
    </div>
  </main>
{render_footer(pages_data, updates)}"""
    return render_head(pages_data, page["title"], page["desc"], page["url"], page["thumb"], False, False, ld_blocks) + "\n" + body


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


def render_root_card_code_blurb(codes_data: dict, active_codes: list[dict]) -> str:
    tw, tt = sum_code_rewards(active_codes)
    is_live = bool(codes_data.get("redemption_live", True))
    if is_live and active_codes:
        return f"active codes ({tw:,} Worms &amp; {tt} Tickets)"
    if is_live:
        return "Shop code tracker (0 active) &amp; Watch Ad rewards"
    return "code archive (redemption paused) &amp; Watch Ad rewards"


def sync_shared_files(pages_data: dict, codes_data: dict, db_data: dict, active_codes: list[dict]) -> None:
    all_files = sorted(p["file"] for p in pages_data["pages"])
    content_files = sorted(p["file"] for p in pages_data["pages"] if not p.get("plain"))
    trust_files = sorted(p["file"] for p in pages_data["pages"] if p.get("plain"))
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
        elif eid == "survive-evil-worms-hub-js":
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
            "id": "survive-evil-worms-hub-js",
            "kind": "existing-ui",
            "enabled": True,
            "authorization": "2026-12-28 Survive Evil Worms GAME_HUB copy-code, 5-slot Weapon Locker filter, Worms budget planner & mobile nav script.",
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
        r"\n?[ \t]*<url>\s*<loc>https://monstersurvivors\.plus/survive-evil-worms/(?:[^<]*)</loc>.*?</url>",
        "",
        sm_text,
        flags=re.S,
    )
    sew_blocks = []
    for p in pages_data["pages"]:
        prio = "0.9" if p["slug"] == "" else ("0.4" if p.get("plain") else "0.8")
        freq = "monthly" if p.get("plain") else "weekly"
        sew_blocks.append(
            f"    <url>\n"
            f"        <loc>{SITE_ORIGIN}{p['url']}</loc>\n"
            f"        <lastmod>{p['updated']}</lastmod>\n"
            f"        <changefreq>{freq}</changefreq>\n"
            f"        <priority>{prio}</priority>\n"
            f"    </url>"
        )
    if "</urlset>" not in sm_text:
        raise RuntimeError("Missing </urlset> in sitemap.xml")
    sm_text = sm_text.replace("</urlset>", "\n".join(sew_blocks) + "\n</urlset>", 1)
    write_preserving_eol(sm_path, sm_text, sm_crlf)

    # 3. index.html (#more-games card)
    idx_path = ROOT / "index.html"
    raw_idx = idx_path.read_bytes()
    idx_crlf = b"\r\n" in raw_idx
    idx_text = raw_idx.decode("utf-8").replace("\r\n", "\n")
    idx_text = re.sub(
        r'\n?[ \t]*<a href="/survive-evil-worms/"[^>]*>.*?</a>',
        "",
        idx_text,
        flags=re.S,
    )
    code_blurb = render_root_card_code_blurb(codes_data, active_codes)
    sew_card = (
        f'                <a href="/{SLUG}/" class="panel guide-card p-5 flex items-start gap-4 no-underline text-inherit">\n'
        f'                    <img src="/assets/{SLUG}/promo/icon.webp" alt="Survive Evil Worms game hub" width="64" height="64" loading="lazy" class="w-16 h-16 rounded-xl object-cover shrink-0 border border-gray-700">\n'
        '                    <div>\n'
        '                        <h3 class="text-lg font-bold text-white mb-1">Survive Evil Worms</h3>\n'
        f'                        <p class="text-sm text-gray-400">Unofficial Roblox co-op shooter hub: {code_blurb}, 5-slot Weapon Locker &amp; budget tool, all 9 worm types + Broodmother boss, and solo farming.</p>\n'
        '                    </div>\n'
        '                </a>'
    )
    anchor_pat = r'(<a href="/kaiju-impact-godzilla-x-kong-titan-brawler/"[^>]*>.*?</a>)'
    idx_text, hits = re.subn(anchor_pat, r"\1\n" + sew_card, idx_text, count=1, flags=re.S)
    if hits != 1:
        raise RuntimeError("Could not locate /kaiju-impact-godzilla-x-kong-titan-brawler/ card inside index.html #more-games")
    write_preserving_eol(idx_path, idx_text, idx_crlf)

    # 4. privacy-policy/index.html (#survive-evil-worms section)
    pp_path = ROOT / "privacy-policy" / "index.html"
    raw_pp = pp_path.read_bytes()
    pp_crlf = b"\r\n" in raw_pp
    pp_text = raw_pp.decode("utf-8").replace("\r\n", "\n")
    pp_text = re.sub(
        r'\n?[ \t]*<h3 id="survive-evil-worms"[^>]*>.*?</h3>\s*<p[^>]*>.*?</p>',
        "",
        pp_text,
        flags=re.S,
    )
    sew_pp = (
        f'\n                <h3 id="{SLUG}" class="text-xl font-bold mb-3 mt-6">3.10 Survive Evil Worms Hub</h3>\n'
        '                <p class="text-gray-300 leading-relaxed">\n'
        f'                    Pages inside our unofficial Survive Evil Worms guide hub (<code>/{SLUG}/</code>) follow this site-wide Privacy Policy, including Google Analytics, Google AdSense on content pages (excluded on hub About and Contact pages), and Cloudflare hosting analytics. External links to the official Roblox experience and Too Many Worms Roblox group open on Roblox under its own privacy policy.\n'
        '                </p>'
    )
    ki_pp_pat = r'(<h3 id="kaiju-impact-godzilla-x-kong-titan-brawler"[^>]*>.*?</h3>\s*<p[^>]*>.*?</p>)'
    pp_text, pp_hits = re.subn(ki_pp_pat, r"\1" + sew_pp, pp_text, count=1, flags=re.S)
    if pp_hits != 1:
        raise RuntimeError("Could not locate #kaiju-impact-godzilla-x-kong-titan-brawler section in privacy-policy/index.html")
    write_preserving_eol(pp_path, pp_text, pp_crlf)


def run_self_tests(pages_data: dict, codes_data: dict, db_data: dict) -> None:
    def render_all_content(c_data: dict, as_of_dt: dt.datetime) -> tuple[list[dict], list[dict], bool, dict[str, str]]:
        a, e, d = filter_codes(c_data, as_of_dt)
        u = dynamic_updates(pages_data, c_data, a, db_data)
        docs = {
            "hub": build_hub_page(pages_data, c_data, db_data, a, u),
            "codes": build_codes_page(pages_data, c_data, a, e, d, u),
            "weapons": build_weapons_page(pages_data, c_data, db_data, a, u),
            "bosses": build_bosses_page(pages_data, db_data, u),
            "beginner": build_beginner_page(pages_data, c_data, a, u),
            "about": build_about_page(pages_data, db_data, u),
            "contact": build_contact_page(pages_data, u),
        }
        return a, e, d, docs

    # 1. Dual-clock 5-state full-site render tests (live+2, live+1, live+0, paused, historical replay)
    as_of_now = parse_utc(codes_data["updated"] + "T12:00:00Z")
    act, exp, due, rendered = render_all_content(codes_data, as_of_now)
    assert len(act) == 2 and len(exp) == 0 and not due, f"Expected 2 active codes, got {len(act)}, {len(exp)}, {due}"
    tw, tt = sum_code_rewards(act)
    assert tw == 1250 and tt == 10, f"Expected 1250 Worms & 10 Tickets, got {tw}, {tt}"

    # Single-code state: only WEAPONSFORYOU (750W + 5T); must never mention BOSSHUNT or 1,250 or 'both'
    c_one = copy.deepcopy(codes_data)
    c_one["codes"] = [c_one["codes"][0]]
    act1, exp1, _, docs1 = render_all_content(c_one, as_of_now)
    assert len(act1) == 1 and len(exp1) == 0
    for k in ("hub", "codes", "weapons", "beginner"):
        assert "BOSSHUNT" not in docs1[k], f"Single-code state leaked BOSSHUNT on {k}"
        assert "1,250" not in docs1[k], f"Single-code state leaked 1,250 on {k}"
        assert "both active codes" not in docs1[k].lower(), f"Single-code state leaked 'both active codes' on {k}"
    assert "WEAPONSFORYOU" in docs1["codes"] and "1,550" in docs1["hub"]

    # Zero-code live state: must never leak any code name, 1,250, or 'Working Shop codes'
    c_zero = copy.deepcopy(codes_data)
    c_zero["codes"] = []
    act0, exp0, _, docs0 = render_all_content(c_zero, as_of_now)
    assert len(act0) == 0 and len(exp0) == 0
    for k in ("hub", "codes", "weapons", "beginner"):
        for forbidden in (
            "WEAPONSFORYOU",
            "BOSSHUNT",
            "1,250",
            "1,050",
            "Working Shop codes",
            "both active codes",
            "Active Codes &amp; Shop Redeem Steps",
            "Claim Active Codes",
            "Jump straight to active codes",
            "live code status",
        ):
            assert forbidden not in docs0[k], f"Zero-code state leaked {forbidden!r} on {k}"
    assert "0 active codes" in docs0["codes"]
    assert "Code Tracker &amp; Shop Redeem Steps" in docs0["hub"]
    assert "0 active promo codes currently listed" in docs0["weapons"]
    assert "Codes tracker (0 active)" in docs0["beginner"]
    assert render_root_card_code_blurb(c_zero, act0) == "Shop code tracker (0 active) &amp; Watch Ad rewards"

    # Paused state: codes move to expired archive on codes page; hub/weapons/beginner/root card reflect paused state
    c_paused = copy.deepcopy(codes_data)
    c_paused["redemption_live"] = False
    act_p, exp_p, _, docs_p = render_all_content(c_paused, as_of_now)
    assert len(act_p) == 0 and len(exp_p) == 2
    assert "Code redemption paused" in docs_p["codes"]
    assert "Code Redemption Status &amp; Archive" in docs_p["hub"]
    assert "while code redemption is paused" in docs_p["weapons"]
    assert "while code redemption is paused" in docs_p["beginner"]
    assert render_root_card_code_blurb(c_paused, act_p) == "code archive (redemption paused) &amp; Watch Ad rewards"
    assert render_root_card_code_blurb(codes_data, act) == "active codes (1,250 Worms &amp; 10 Tickets)"
    for k in ("hub", "weapons", "beginner"):
        for forbidden in (
            "WEAPONSFORYOU",
            "BOSSHUNT",
            "1,250",
            "1,050",
            "Working Shop codes",
            "Active Codes &amp; Shop Redeem Steps",
            "Claim Active Codes",
            "Jump straight to active codes",
            "live code status",
            "Active Codes",
        ):
            assert forbidden not in docs_p[k], f"Paused state leaked {forbidden!r} on {k}"

    # Historical replay before codes were added (2026-12-20): zero future code leak across ALL pages
    act_old, exp_old, _, docs_old = render_all_content(codes_data, parse_utc("2026-12-20T00:00:00Z"))
    assert len(act_old) == 0 and len(exp_old) == 0
    for k, doc in docs_old.items():
        for forbidden in ("WEAPONSFORYOU", "BOSSHUNT", "1,250", "1,050"):
            assert forbidden not in doc, f"Historical replay leaked {forbidden!r} on {k}"

    # Past review_by check
    _, _, due_past = filter_codes(codes_data, parse_utc("2027-01-05T00:00:00Z"))
    assert due_past is True, "review_by past check failed"

    # 2. Data & math integrity assertions
    assert len(db_data["slots"]) == 5
    assert len(db_data["gear"]) == 15
    assert len(db_data["gamepasses"]) == 9
    assert len(db_data["enemies"]) == 10
    salt = next(g for g in db_data["gear"] if g["slug"] == "salt-thrower")
    heal = next(g for g in db_data["gear"] if g["slug"] == "heal-pistol")
    assert salt["cost_worms"] + heal["cost_worms"] == 2300
    assert 2300 - tw == 1050

    # 3. Full render + JSON-LD + ad isolation + zero-unused-assets check
    for name, doc in rendered.items():
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', doc, re.S):
            json.loads(m.group(1))
        if name in {"about", "contact"}:
            assert "adsbygoogle" not in doc, f"AdSense leaked into trust page {name}"
        else:
            assert "adsbygoogle" in doc, f"AdSense missing on content page {name}"
        assert "G-511JG9F2HD" in doc, f"GA4 missing on {name}"
        ids = re.findall(r'\bid="([^"]+)"', doc)
        dups = sorted({x for x in ids if ids.count(x) > 1})
        assert not dups, f"Duplicate HTML id(s) on {name}: {dups}"

    all_html = "\n".join(rendered.values())
    assets_root = ROOT / "assets" / SLUG
    unused = []
    for p in sorted(assets_root.rglob("*.webp")):
        web = "/" + p.relative_to(ROOT).as_posix()
        if web not in all_html:
            unused.append(web)
    assert not unused, f"Unused assets detected on disk: {unused}"
    print("SELF_TEST_PASS: 5-state full-site sync, historical replay, math, JSON-LD, ad-isolation & 100% asset usage verified")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", default=None, help="ISO timestamp for code filtering")
    ap.add_argument("--as-of-updated", action="store_true", help="Anchor clock to data updated date")
    ap.add_argument("--self-test", action="store_true", help="Run memory regression tests before writing")
    ap.add_argument("--self-test-only", action="store_true", help="Run memory regression tests and exit")
    ap.add_argument("--sync-shared", action="store_true", help="Sync integrations.json, sitemap.xml, index.html, privacy-policy")
    ap.add_argument("--sync-manifest", action="store_true", help="Calibrate used_on & hashes in media manifest")
    args = ap.parse_args()

    pages_data = load_json(f"{SLUG}-pages.json")
    codes_data = load_json(f"{SLUG}-codes.json")
    db_data = load_json(f"{SLUG}-db.json")

    if args.self_test or args.self_test_only:
        run_self_tests(pages_data, codes_data, db_data)
        if args.self_test_only:
            return

    if args.as_of_updated:
        as_of = parse_utc(codes_data["updated"] + "T12:00:00Z")
    elif args.as_of:
        as_of = parse_utc(args.as_of)
    else:
        as_of = dt.datetime.now(dt.timezone.utc)

    active_codes, expired_codes, review_due = filter_codes(codes_data, as_of)
    updates = dynamic_updates(pages_data, codes_data, active_codes, db_data)

    outputs = {
        HUB_DIR / "index.html": build_hub_page(pages_data, codes_data, db_data, active_codes, updates),
        HUB_DIR / "codes" / "index.html": build_codes_page(pages_data, codes_data, active_codes, expired_codes, review_due, updates),
        HUB_DIR / "weapons-and-loadouts" / "index.html": build_weapons_page(pages_data, codes_data, db_data, active_codes, updates),
        HUB_DIR / "worms-and-boss-guide" / "index.html": build_bosses_page(pages_data, db_data, updates),
        HUB_DIR / "beginner-farming-guide" / "index.html": build_beginner_page(pages_data, codes_data, active_codes, updates),
        HUB_DIR / "about" / "index.html": build_about_page(pages_data, db_data, updates),
        HUB_DIR / "contact" / "index.html": build_contact_page(pages_data, updates),
    }

    for out_path, content in outputs.items():
        write_lf(out_path, content)
        print(f"WROTE {out_path.relative_to(ROOT).as_posix()} ({len(content)} chars)")

    if args.sync_shared:
        sync_shared_files(pages_data, codes_data, db_data, active_codes)
        print("SYNCED shared host files (integrations.json, sitemap.xml, index.html, privacy-policy/index.html)")

    if args.sync_manifest:
        sync_media_manifest_used_on(outputs)
        print(f"SYNCED media manifest used_on (data/{SLUG}-media-manifest.json)")


if __name__ == "__main__":
    main()
