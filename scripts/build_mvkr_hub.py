#!/usr/bin/env python3
"""Data-driven static generator for the Mechs vs Kaiju's Ragdoll GAME_HUB on monstersurvivors.plus."""
import argparse
import datetime as dt
import hashlib
import html
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SLUG = "mechs-vs-kaiju-s-ragdoll"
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
    rel = web_path.lstrip("/")
    p = ROOT / rel
    if not p.exists():
        raise FileNotFoundError(f"Missing referenced image asset: {p}")
    with Image.open(p) as im:
        return im.size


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
    expired = list(codes_data.get("expired_codes", []))
    review_due = []
    if not codes_data.get("code_system_live", True):
        return [], expired, []
    for item in codes_data.get("active_codes", []):
        added = item.get("added")
        if added and parse_iso(added) > as_of:
            continue
        exp = item.get("expires_at")
        if exp and parse_iso(exp) < as_of:
            expired.insert(0, {
                "code": item["code"],
                "previous_reward": item["reward_summary"],
                "status": "Expired",
            })
        else:
            active.append(item)
            rb = item.get("review_by")
            if rb and parse_iso(rb) < as_of:
                review_due.append(rb)
    return active, expired, sorted(set(review_due))


def dynamic_updates(pages_data: dict, active_codes: list[dict]) -> list[dict]:
    code_title = (
        f"{len(active_codes)} Christmas Update Codes Listed (Festive Scrap & Presents)"
        if active_codes
        else "Codes Status Checked (No Active Codes Currently Listed)"
    )
    return [
        {"date": pages_data["updated"], "title": code_title, "url": f"/{SLUG}/codes/"},
        {"date": pages_data["updated"], "title": "Christmas Event Guide: 200 Kills, Krampus & Abominable Snowman", "url": f"/{SLUG}/updates-and-bosses/"},
        {"date": pages_data["updated"], "title": "Community Mech Tier List Updated for Krampus & Buffed Black Alpha", "url": f"/{SLUG}/tier-list/"},
    ]


def dynamic_hub_faq(active_codes: list[dict]) -> list[dict]:
    if active_codes:
        names = ", ".join(c["code"] for c in active_codes)
        q1_a = (
            f"As of our latest check, {len(active_codes)} developer-listed Christmas Update codes are active: "
            f"{names}. Exact code expiration timestamps are not announced by the developer, though the Christmas Event runs until January 9, 2027."
        )
    else:
        q1_a = "No active codes are currently listed for Mechs vs Kaiju's Ragdoll. Check our Codes page after the next developer update on Roblox."
    return [
        {
            "q": "What are the active codes in Mechs vs Kaiju's Ragdoll right now?",
            "a": q1_a,
            "link_label": "Open the Codes page",
            "link_url": f"/{SLUG}/codes/",
        },
        {
            "q": "Why are Mechs vs Kaiju's Ragdoll codes not working?",
            "a": "You must like the game, favorite it, and join the official Mechs vs Kaiju Studios Roblox group before the in-game shop accepts codes. Codes are also case-sensitive, and older codes like JUNGLE or 5MVISITS have expired.",
            "link_label": "See code redemption steps",
            "link_url": f"/{SLUG}/codes/#how-to-redeem",
        },
        {
            "q": "What is the best mech in Mechs vs Kaiju's Ragdoll?",
            "a": "In community-reported rankings, Red Tsunami, Drill Mech, and the limited Krampus Mech lead for boss damage and wave clear, while Hammer Mech is a top F2P pick and Black Alpha rose after its December 16 buff.",
            "link_label": "Open the Mech Tier List",
            "link_url": f"/{SLUG}/tier-list/",
        },
        {
            "q": "How do you unlock the Christmas Event in Mechs vs Kaiju's Ragdoll?",
            "a": "Reach 200 Kaiju kills to join the Christmas Event, which runs until January 9, 2027 according to the official Roblox listing. Veterans also receive 10 minutes of 2x Festive Scrap for every 100 waves beaten.",
            "link_label": "Read the Christmas Event guide",
            "link_url": f"/{SLUG}/updates-and-bosses/",
        },
        {
            "q": "How do you get Secret Mechs in Mechs vs Kaiju's Ragdoll?",
            "a": "Secret rarity mechs drop at very low odds from Mech Packs, Lucky Packs, and seasonal presents. Claim any active developer codes first, then farm waves and Rudolph's 1.5x Scrap bonus to roll in bulk.",
            "link_label": "Check Secret Mech rolling tips",
            "link_url": f"/{SLUG}/beginner-guide/#secret-mechs",
        },
        {
            "q": "Can mobile players customize controls in Mechs vs Kaiju's Ragdoll?",
            "a": "Yes. The December 16, 2026 update added a Settings option that lets phone players move and resize on-screen combat and movement controls.",
            "link_label": "See controls & combat tips",
            "link_url": f"/{SLUG}/beginner-guide/",
        },
    ]


def build_header(pages_data: dict, current_url: str) -> str:
    nav_links = []
    for p in pages_data["pages"]:
        if not p.get("nav"):
            continue
        cur = ' aria-current="page"' if p["url"] == current_url else ""
        nav_links.append(f'<a href="{p["url"]}"{cur}>{html.escape(p["short_title"])}</a>')
    icon_html = img_tag(f"/assets/{SLUG}/promo/icon.webp", "", css_class="mvkr-brand-icon", eager=True)
    return f"""<header class="mvkr-header">
  <div class="mvkr-wrap mvkr-header-inner">
    <a class="mvkr-brand" href="{pages_data['hub_url']}">
      {icon_html}
      <span class="mvkr-brand-text">
        <span class="mvkr-brand-title">{html.escape(pages_data['game'])}</span>
        <span class="mvkr-brand-sub">{html.escape(pages_data['brand_subtitle'])}</span>
      </span>
    </a>
    <button id="mvkr-menu-btn" class="mvkr-menu-btn" type="button" aria-expanded="false" aria-controls="mvkr-nav">Menu</button>
    <nav id="mvkr-nav" class="mvkr-nav" aria-label="Game section navigation">
      {''.join(nav_links)}
    </nav>
  </div>
</header>"""


def build_footer(pages_data: dict, updates: list[dict]) -> str:
    f = pages_data["footer"]
    guide_links = [
        f'<li><a href="{p["url"]}">{html.escape(p["short_title"])}</a></li>'
        for p in pages_data["pages"]
        if p.get("footer")
    ]
    update_links = [
        f'<li><a href="{u["url"]}">{html.escape(u["title"])}</a></li>'
        for u in updates
    ]
    official_links = [
        f'<li><a href="{o["url"]}" target="_blank" rel="noopener noreferrer">{html.escape(o["label"])}</a></li>'
        for o in pages_data["official_links"]
    ]
    info_links = [
        f'<a href="{i["url"]}">{html.escape(i["label"])}</a>'
        for i in f["info"]
    ]
    return f"""<footer class="site-footer" data-reg="mvkr">
  <div class="mvkr-wrap">
    <div class="mvkr-footer-grid">
      <div class="mvkr-footer-col">
        <h3>{html.escape(pages_data['game'])}</h3>
        <p>{html.escape(f['tagline'])}</p>
        <p style="font-size:0.82rem;color:#94a3b8;">{html.escape(f['disclaimer'])}</p>
      </div>
      <div class="mvkr-footer-col">
        <h3>Core Guides</h3>
        <ul>{''.join(guide_links)}</ul>
      </div>
      <div class="mvkr-footer-col">
        <h3>Recent Updates</h3>
        <ul>{''.join(update_links)}</ul>
        <p style="font-size:0.82rem;color:#94a3b8;margin-top:0.5rem;">Version: {html.escape(f['version'])}</p>
      </div>
      <div class="mvkr-footer-col">
        <h3>Official</h3>
        <ul>{''.join(official_links)}</ul>
      </div>
    </div>
    <div class="mvkr-footer-bottom">
      <span>&copy; 2026 MonsterSurvivors.plus &middot; Unofficial Fan Guide</span>
      <div class="mvkr-footer-info">{''.join(info_links)}</div>
    </div>
  </div>
</footer>"""


def build_breadcrumb(pages_data: dict, page_title: str, page_url: str) -> tuple[str, dict]:
    hub_full = pages_data["site_base"] + pages_data["hub_url"]
    page_full = pages_data["site_base"] + page_url
    html_block = f"""<nav class="mvkr-crumb" aria-label="Breadcrumb">
  <a href="{pages_data['hub_url']}">{html.escape(pages_data['game'])}</a>
  <span class="mvkr-crumb-sep" aria-hidden="true">/</span>
  <span aria-current="page">{html.escape(page_title)}</span>
</nav>"""
    ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": pages_data["game"], "item": hub_full},
            {"@type": "ListItem", "position": 2, "name": page_title, "item": page_full},
        ],
    }
    return html_block, ld


def build_related(pages_data: dict, related_slugs: list[str]) -> str:
    by_slug = {p["slug"]: p for p in pages_data["pages"]}
    cards = []
    for s in related_slugs:
        p = by_slug.get(s)
        if not p:
            continue
        cards.append(
            f'<a class="mvkr-related-card" href="{p["url"]}">'
            f'<strong>{html.escape(p["short_title"])}</strong>'
            f'<span>{html.escape(p.get("card_desc", p["title"]))}</span></a>'
        )
    cards.append(
        f'<a class="mvkr-related-card" href="{pages_data["hub_url"]}">'
        f'<strong>{html.escape(pages_data["game"])} Hub</strong>'
        f'<span>Return to all guides, live codes, and FAQ.</span></a>'
    )
    return f"""<section class="mvkr-related" aria-labelledby="related-heading">
  <h2 id="related-heading">Related Guides</h2>
  <div class="mvkr-related-grid">{''.join(cards)}</div>
</section>"""


def build_faq_section(faq_items: list[dict], heading: str = "Frequently Asked Questions") -> tuple[str, dict]:
    blocks = []
    entities = []
    for item in faq_items:
        # Strict 1:1 text parity between visible answer <p> and FAQPage JSON-LD (A01)
        answer_text = item["a"]
        link_html = ""
        if item.get("link_url") and item.get("link_label"):
            link_html = f'<div style="margin-top:0.4rem;font-size:0.88rem;"><a href="{item["link_url"]}">{html.escape(item["link_label"])}</a></div>'
        blocks.append(
            f'<details><summary>{html.escape(item["q"])}</summary>'
            f'<p>{html.escape(answer_text)}</p>{link_html}</details>'
        )
        entities.append({
            "@type": "Question",
            "name": item["q"],
            "acceptedAnswer": {"@type": "Answer", "text": answer_text},
        })
    html_block = f"""<section id="faq" class="mvkr-faq" aria-labelledby="faq-heading">
  <h2 id="faq-heading">{html.escape(heading)}</h2>
  {''.join(blocks)}
</section>"""
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": entities}
    return html_block, ld


def render_shell(
    *,
    pages_data: dict,
    updates: list[dict],
    title: str,
    description: str,
    url_path: str,
    og_image: str,
    body_format: str,
    is_hub: bool,
    include_adsense: bool,
    main_html: str,
    json_ld_list: list[dict],
) -> str:
    canonical = pages_data["site_base"] + url_path
    og_full = pages_data["site_base"] + og_image
    theme_css = asset_ver(f"/assets/{SLUG}/theme.css")
    hub_css_tag = f'\n  <link rel="stylesheet" href="{asset_ver(f"/assets/{SLUG}/hub.css")}">' if is_hub else ""
    hub_js = asset_ver(f"/assets/{SLUG}/hub.js")
    adsense_tag = (
        f'\n  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>'
        if include_adsense
        else ""
    )
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{safe_json_ld(obj)}</script>' for obj in json_ld_list
    )
    body_cls = "mvkr-theme mvkr-hub" if is_hub else "mvkr-theme mvkr-guide"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <link rel="canonical" href="{canonical}">
  <link rel="icon" type="image/png" href="/favicon.ico">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(description)}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:type" content="{'website' if is_hub else 'article'}">
  <meta property="og:image" content="{og_full}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(title)}">
  <meta name="twitter:description" content="{html.escape(description)}">
  <meta name="twitter:image" content="{og_full}">
  <link rel="stylesheet" href="{theme_css}">{hub_css_tag}
  <script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
  <script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{GA_ID}');</script>{adsense_tag}
  {ld_scripts}
</head>
<body class="{body_cls}" data-format="{body_format}">
  <a class="mvkr-skip" href="#main-content">Skip to content</a>
  {build_header(pages_data, url_path)}
  <main id="main-content" class="mvkr-main">
    {main_html if is_hub else f'<div class="mvkr-wrap">{main_html}</div>'}
  </main>
  {build_footer(pages_data, updates)}
  <script src="{hub_js}" defer></script>
</body>
</html>
"""


def build_hub_page(pages_data: dict, codes_data: dict, active_codes: list[dict], updates: list[dict], review_due: list[str] | None = None) -> str:
    p = pages_data["pages"][0]
    hero_bg = img_tag(
        f"/assets/{SLUG}/promo/hero.webp",
        "Mechs vs Kaiju's Ragdoll official Christmas Update artwork showing the giant snowman boss and holiday mechs",
        css_class="mvkr-hangar-bg",
        eager=True,
    )
    bay_units = [
        ("Red Tsunami", "S-Tier Boss DPS", f"/assets/{SLUG}/icons/mech-red-tsunami.webp"),
        ("Drill Mech", "S-Tier Wave Clear", f"/assets/{SLUG}/icons/mech-drill.webp"),
        ("Krampus Mech", "S-Tier Limited", f"/assets/{SLUG}/icons/mech-krampus.webp"),
        ("Hammer Mech", "Top F2P Starter", f"/assets/{SLUG}/icons/mech-hammer.webp"),
    ]
    bay_html = "".join(
        f'<a class="mvkr-bay-unit" href="/{SLUG}/tier-list/">'
        f'{img_tag(ic, "", eager=True)}'
        f'<span><strong>{name}</strong><small>{role}</small></span></a>'
        for name, role, ic in bay_units
    )
    task_cards = []
    for item in pages_data["pages"]:
        if item.get("card_order"):
            thumb = img_tag(item["thumb"], "", css_class="mvkr-task-thumb", eager=True)
            task_cards.append(
                f'<a class="mvkr-task-card" href="{item["url"]}">{thumb}'
                f'<span class="mvkr-task-body"><span class="mvkr-task-title">{html.escape(item["short_title"])}</span>'
                f'<span class="mvkr-task-desc">{html.escape(item["card_desc"])}</span></span></a>'
            )
    for extra in pages_data["hub_extra_cards"]:
        thumb = img_tag(extra["thumb"], "", css_class="mvkr-task-thumb", eager=True)
        task_cards.append(
            f'<a class="mvkr-task-card" href="{extra["url"]}">{thumb}'
            f'<span class="mvkr-task-body"><span class="mvkr-task-title">{html.escape(extra["title"])}</span>'
            f'<span class="mvkr-task-desc">{html.escape(extra["desc"])}</span></span></a>'
        )

    total_scrap = sum(c["festive_scrap"] for c in active_codes)
    total_presents = sum(c["christmas_presents"] + c["lucky_christmas_presents"] for c in active_codes)
    if active_codes:
        cta_codes = f"Claim {len(active_codes)} Codes"
        preview_cards = "".join(
            f'<div class="mvkr-mini-code"><strong>{html.escape(c["code"])}</strong>'
            f'<span>{html.escape(c["reward_summary"])}</span></div>'
            for c in active_codes
        )
        review_suffix = f"; pending re-verification after {review_due[0]}" if review_due else ""
        preview_status = (
            f"{len(active_codes)} developer-listed Christmas Update codes ({total_scrap} Festive Scrap + "
            f"{total_presents} Presents total; listed Dec 16, 2026; exact expiration not announced{review_suffix})"
        )
        hub_desc = (
            f"Mechs vs Kaiju's Ragdoll guide & wiki: {len(active_codes)} developer-listed Christmas Update codes, "
            "community mech tier list, Secret Mech rolling, and Ravager boss tactics."
        )
    else:
        cta_codes = "Check Code Status"
        preview_cards = '<div class="mvkr-mini-code"><strong>No active codes right now</strong><span>Check back when the next Roblox update drops.</span></div>'
        preview_status = "No active codes currently listed by the developer."
        hub_desc = (
            "Mechs vs Kaiju's Ragdoll guide & wiki: latest code status, community mech tier list, "
            "Secret Mech rolling tips, and Ravager boss tactics."
        )

    updates_html = "".join(
        f'<li><span class="mvkr-update-date">{html.escape(u["date"])}</span>'
        f'<a href="{u["url"]}">{html.escape(u["title"])}</a></li>'
        for u in updates
    )
    faq_html, faq_ld = build_faq_section(dynamic_hub_faq(active_codes))

    main_html = f"""<section class="mvkr-hangar">
  {hero_bg}
  <div class="mvkr-wrap mvkr-hangar-in">
    <div>
      <p class="mvkr-hud-tag"><span class="mvkr-hud-pill">KAIJU ALERT // ROBLOX</span><span>Unofficial Fan Guide &middot; {html.escape(pages_data['patch'])}</span></p>
      <h1>Mechs vs Kaiju's Ragdoll Guide &amp; Wiki</h1>
      <p class="mvkr-status-bar">Platform: Roblox (PC / Mobile / Console) &middot; Free to Play &middot; Updated <span style="white-space:nowrap;">{html.escape(pages_data['updated'])}</span></p>
      <div class="mvkr-hero-actions">
        <a class="mvkr-btn" href="/mechs-vs-kaiju-s-ragdoll/codes/">{html.escape(cta_codes)}</a>
        <a class="mvkr-btn-secondary" href="/mechs-vs-kaiju-s-ragdoll/tier-list/">Mech Tier List</a>
      </div>
    </div>
    <div class="mvkr-mech-bay" aria-label="Top deployed S-tier and starter mechs">
      <div class="mvkr-bay-head"><span>MECH BAY // TOP UNITS</span><span>{len(active_codes)} CODES LIVE</span></div>
      <div class="mvkr-bay-grid">{bay_html}</div>
    </div>
  </div>
  <div class="mvkr-alert-strip" aria-hidden="true"></div>
</section>

<div class="mvkr-wrap">
<section class="mvkr-command-split" data-hub-entries aria-label="Active codes terminal and tactical guides">
  <div class="mvkr-codes-terminal" aria-labelledby="codes-preview-h">
    <div class="mvkr-terminal-head">
      <h2 id="codes-preview-h">Active Christmas Codes</h2>
      <a href="/mechs-vs-kaiju-s-ragdoll/codes/">Copy table &rarr;</a>
    </div>
    <p class="mvkr-meta-line" style="margin:0 0 8px;">{html.escape(preview_status)}</p>
    <div class="mvkr-terminal-codes">{preview_cards}</div>
  </div>
  <div class="mvkr-tactical-grid" aria-label="Core game guides">{''.join(task_cards)}</div>
</section>

<section aria-labelledby="latest-updates-h">
  <h2 id="latest-updates-h">Latest Updates</h2>
  <ul class="mvkr-update-list">{updates_html}</ul>
</section>

<section class="mvkr-prose" aria-labelledby="about-game-h">
  <h2 id="about-game-h">About Mechs vs Kaiju's Ragdoll</h2>
  <p>Mechs vs Kaiju's Ragdoll is a physics-driven Roblox action experience created by Mechs vs Kaiju Studios (Jadyboy467 &amp; EZMON107). You pilot giant ragdoll mechs to defend coastal cities and jungle arenas against waves of sea monsters, earning Scrap to roll higher-rarity mechs from Common Scouts up to Mythic, Secret, and limited holiday units like Krampus.</p>
  <p>Play the official Roblox experience directly on <a href="{codes_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Roblox</a>, then use the guides above to check active codes, pick the strongest mech for Ravager and Abominable Snowman bosses, and customize mobile controls.</p>
</section>

{faq_html}
</div>"""

    web_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": p["title"],
        "description": hub_desc,
        "url": pages_data["site_base"] + p["url"],
    }
    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title=p["title"],
        description=hub_desc,
        url_path=p["url"],
        og_image=f"/assets/{SLUG}/promo/hero.webp",
        body_format="hub",
        is_hub=True,
        include_adsense=True,
        main_html=main_html,
        json_ld_list=[web_ld, faq_ld],
    )


def build_codes_page(pages_data: dict, codes_data: dict, active_codes: list[dict], expired_codes: list[dict], updates: list[dict], review_due: list[str] | None = None) -> str:
    p = next(x for x in pages_data["pages"] if x["slug"] == "codes")
    crumb_html, crumb_ld = build_breadcrumb(pages_data, "Codes", p["url"])

    total_scrap = sum(c["festive_scrap"] for c in active_codes)
    total_presents = sum(c["christmas_presents"] + c["lucky_christmas_presents"] for c in active_codes)

    rows = []
    for c in active_codes:
        rows.append(
            f'<tr>'
            f'<td><span class="mvkr-code-pill">{html.escape(c["code"])}</span></td>'
            f'<td>{html.escape(c["reward_summary"])}</td>'
            f'<td>{html.escape(c["added"])}</td>'
            f'<td><button type="button" class="mvkr-copy-btn" data-code="{html.escape(c["code"])}">Copy</button></td>'
            f'</tr>'
        )
    if not rows:
        rows.append('<tr><td colspan="4">No active codes currently listed by the developer.</td></tr>')

    exp_rows = "".join(
        f'<tr><td><span class="mvkr-code-pill">{html.escape(c["code"])}</span></td>'
        f'<td>{html.escape(c["previous_reward"])}</td><td>{html.escape(c["status"])}</td></tr>'
        for c in expired_codes
    )

    shop_fig = img_tag(
        f"/assets/{SLUG}/frames/codes-shop-ui.webp",
        "In-game Mechs vs Kaiju's Ragdoll lobby screen showing the green ROBUX SHOP button in the top-right corner",
        eager=False,
    )
    faq_items = [
        {
            "q": "Why does the code box reject active Christmas codes?",
            "a": "Mechs vs Kaiju's Ragdoll requires three prerequisites before codes unlock: like the game, favorite the game on Roblox, and join the official Mechs vs Kaiju Studios group. Rejoin a fresh server if you just joined the group.",
        },
        {
            "q": "When do the Christmas Update codes expire?",
            "a": "The official Roblox listing states the Christmas Event runs until January 9, 2027, but the developer has not announced an exact expiration timestamp for individual codes. Redeem active codes promptly before the event rotates out.",
        },
        {
            "q": "Are Drill Update or early release codes still active?",
            "a": "No. Older codes including JUNGLE, NEWMAP, KAIJUS, SECRET, 5MVISITS, and 9KACTIVE have expired and were replaced by the December Christmas rotation.",
        },
    ]
    faq_html, faq_ld = build_faq_section(faq_items, "Codes FAQ")
    related_html = build_related(pages_data, p["related"])

    if active_codes:
        review_suffix = f"; pending re-verification after {review_due[0]}" if review_due else ""
        status_banner = (
            f"{len(active_codes)} active codes · {total_scrap} Festive Scrap + {total_presents} Presents · "
            f"listed by the developer on Dec 16, 2026 (Christmas Event runs until Jan 9, 2027; exact code expiration unannounced{review_suffix})"
        )
        codes_desc = (
            f"All {len(active_codes)} developer-listed Mechs vs Kaiju's Ragdoll codes for Dec 2026: "
            f"{total_scrap} Festive Scrap and {total_presents} Presents, plus group unlock steps and expired codes."
        )
    else:
        status_banner = "No active codes currently listed by the developer."
        codes_desc = "Latest Mechs vs Kaiju's Ragdoll code status, Roblox group redemption steps, and archived expired codes."

    main_html = f"""{crumb_html}
<h1>Mechs vs Kaiju's Ragdoll Codes ({html.escape(pages_data['patch'])})</h1>
<p class="mvkr-meta-line">MonsterSurvivors.plus &middot; Updated {html.escape(codes_data['updated'])} &middot; {html.escape(status_banner)}</p>

<div class="mvkr-table-wrap">
  <table class="mvkr-table">
    <thead>
      <tr><th>Code</th><th>Reward</th><th>Added</th><th>Action</th></tr>
    </thead>
    <tbody>
      {''.join(rows)}
    </tbody>
  </table>
</div>

<nav class="mvkr-toc" aria-label="On this page">
  <a href="#how-to-redeem">How to Redeem</a>
  <a href="#expired-codes">Expired Codes</a>
  <a href="#new-codes">Where New Codes Drop</a>
  <a href="#faq">Codes FAQ</a>
</nav>

<section id="how-to-redeem" class="mvkr-prose">
  <h2>How to Redeem Codes</h2>
  <p>Complete these three developer prerequisites on Roblox first, or the shop will not accept your code:</p>
  <ul>
    <li>Like <strong>Mechs vs Kaiju's Ragdoll</strong> on its official Roblox page.</li>
    <li>Favorite the experience on Roblox.</li>
    <li>Join the official <strong>Mechs vs Kaiju Studios</strong> Roblox group.</li>
  </ul>
  <ol class="mvkr-step-list">
    <li>Launch <a href="{codes_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Mechs vs Kaiju's Ragdoll on Roblox</a>.</li>
    <li>Click or tap the green <strong>ROBUX SHOP</strong> button in the top-right corner of the lobby screen.</li>
    <li>Scroll past the Scrap packs until you see the <strong>CODES</strong> input box.</li>
    <li>Paste an active code above (all caps, no trailing spaces) and press <strong>Redeem / Enter</strong>.</li>
  </ol>
  <figure class="mvkr-figure">
    {shop_fig}
    <figcaption>In-game lobby showing the green ROBUX SHOP button (top right) where the Codes input box is located.</figcaption>
  </figure>
</section>

<section id="expired-codes">
  <h2>Expired Codes</h2>
  <p>These older milestone, Jungle, and early-release codes no longer grant rewards:</p>
  <div class="mvkr-table-wrap">
    <table class="mvkr-table">
      <thead>
        <tr><th>Code</th><th>Previous Reward</th><th>Status</th></tr>
      </thead>
      <tbody>{exp_rows}</tbody>
    </table>
  </div>
</section>

<section id="new-codes" class="mvkr-prose">
  <h2>Where New Codes Are Posted</h2>
  <p>Developers Jadyboy467 and EZMON107 publish every new code directly in the official <a href="{codes_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Roblox experience description</a> whenever a major update, map drop, or visit milestone launches. Check the <a href="/mechs-vs-kaiju-s-ragdoll/tier-list/">Mech Tier List</a> right after claiming your rewards so you know which rolls to keep.</p>
</section>

{faq_html}
{related_html}"""

    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title=p["title"],
        description=codes_desc,
        url_path=p["url"],
        og_image=f"/assets/{SLUG}/frames/codes-shop-ui.webp",
        body_format="codes",
        is_hub=False,
        include_adsense=True,
        main_html=main_html,
        json_ld_list=[crumb_ld, faq_ld],
    )


def build_tier_list_page(pages_data: dict, mechs_data: dict, updates: list[dict]) -> str:
    p = next(x for x in pages_data["pages"] if x["slug"] == "tier-list")
    crumb_html, crumb_ld = build_breadcrumb(pages_data, "Tier List", p["url"])
    mechs = mechs_data["mechs"]

    tier_rows = []
    for t, cls in [("S", "mvkr-tier-s"), ("A", "mvkr-tier-a"), ("B", "mvkr-tier-b"), ("C", "mvkr-tier-c")]:
        chips = []
        for m in mechs:
            if m["tier"] != t:
                continue
            ic = img_tag(m["icon"], "", eager=(t == "S"))
            chips.append(
                f'<a class="mvkr-tier-chip" href="#mech-{m["id"]}">{ic}<span>{html.escape(m["name"])}</span></a>'
            )
        tier_rows.append(
            f'<div class="mvkr-tier-row"><div class="mvkr-tier-label {cls}">{t}</div>'
            f'<div class="mvkr-tier-items">{"".join(chips)}</div></div>'
        )

    table_rows = []
    for m in mechs:
        tags = [f"tier-{m['tier'].lower()}"]
        cat_low = m["category"].lower()
        if "christmas" in cat_low:
            tags.append("christmas")
        if "f2p" in cat_low or "starter" in cat_low or "standard" in cat_low:
            tags.append("f2p")
        ic = img_tag(m["icon"], "", css_class="mvkr-mech-thumb")
        table_rows.append(
            f'<tr id="mech-{m["id"]}" data-mech-row data-tags="{" ".join(tags)}">'
            f'<td><div style="display:flex;align-items:center;gap:0.6rem;">{ic}'
            f'<div><strong>{html.escape(m["name"])}</strong><br><span style="font-size:0.82rem;color:#94a3b8;">{html.escape(m["category"])}</span></div></div></td>'
            f'<td><strong>{html.escape(m["tier"])}-Tier</strong></td>'
            f'<td>{html.escape(m["role"])}</td>'
            f'<td>{html.escape(m["why"])} <em>Trade-off:</em> {html.escape(m["tradeoff"])}</td>'
            f'</tr>'
        )

    movers_html = "".join(
        f'<tr><td><strong>{html.escape(mv["mech"])}</strong></td>'
        f'<td>{html.escape(mv["direction"])}</td><td>{html.escape(mv["note"])}</td></tr>'
        for mv in mechs_data["patch_movers"]
    )

    main_html = f"""{crumb_html}
<h1>Mechs vs Kaiju's Ragdoll Tier List: Best Mechs Ranked</h1>
<p class="mvkr-meta-line">MonsterSurvivors.plus &middot; Updated {html.escape(mechs_data['updated'])} &middot; {html.escape(mechs_data['patch'])} &middot; <strong>Community-Reported Rankings</strong> ({len(mechs)} verified in-game units)</p>

<div class="tier-grid" aria-label="Community-reported mech tier grid">
  {''.join(tier_rows)}
</div>

<nav class="mvkr-toc" aria-label="On this page">
  <a href="#best-by-goal">Best Picks by Goal</a>
  <a href="#full-breakdown">Full Mech Breakdown</a>
  <a href="#patch-changes">Christmas Patch Changes</a>
</nav>

<section id="best-by-goal">
  <h2>Best Mechs by Goal (Community-Reported)</h2>
  <p class="mvkr-meta-line">{html.escape(mechs_data['ranking_basis'])}</p>
  <div class="mvkr-table-wrap">
    <table class="mvkr-table">
      <thead>
        <tr><th>Goal</th><th>Best Picks</th><th>Why They Win</th><th>Trade-off</th></tr>
      </thead>
      <tbody>
        <tr><td><strong>Boss Melting (Ravager / Snowman)</strong></td><td>Red Tsunami, Krampus Mech, Drill Mech</td><td>Fast leg-stripping bursts or sustained armor-piercing DPS end high-HP boss phases before Pit Crew repairs run dry.</td><td>High-tier pack odds or limited Christmas Event farming required.</td></tr>
        <tr><td><strong>Best F2P Progression</strong></td><td>Hammer Mech, Black Alpha, Shielder</td><td>Accessible through standard Scrap packs; Hammer headshots hit heavy crits and buffed Black Alpha tanks hard boss slams.</td><td>Hammer needs head-aim precision; Shielder has lower late-boss burst.</td></tr>
        <tr><td><strong>Fast Christmas Event Start</strong></td><td>Santa Mech (+ Mystery Present rolls)</td><td>Rolled directly from Christmas Presents (alongside Candy Cane, Gingerbread, and Frostbite), letting new accounts skip Scout immediately.</td><td>Outscaled in late endless waves by S-tier boss shredders.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section id="full-breakdown">
  <h2>Full Mech Breakdown ({len(mechs)} Units)</h2>
  <div class="mvkr-filter-bar" role="group" aria-label="Filter mechs">
    <button type="button" class="mvkr-filter-btn" data-filter="all" aria-pressed="true">All ({len(mechs)})</button>
    <button type="button" class="mvkr-filter-btn" data-filter="tier-s" aria-pressed="false">S-Tier</button>
    <button type="button" class="mvkr-filter-btn" data-filter="tier-a" aria-pressed="false">A-Tier</button>
    <button type="button" class="mvkr-filter-btn" data-filter="christmas" aria-pressed="false">Christmas Event</button>
    <button type="button" class="mvkr-filter-btn" data-filter="f2p" aria-pressed="false">F2P / Standard</button>
    <span id="mvkr-filter-count" class="mvkr-filter-count" aria-live="polite">Showing {len(mechs)} of {len(mechs)} mechs</span>
  </div>
  <div class="mvkr-table-wrap">
    <table class="mvkr-table">
      <thead>
        <tr><th>Mech</th><th>Tier</th><th>Role</th><th>Strengths &amp; Trade-off</th></tr>
      </thead>
      <tbody>
        {''.join(table_rows)}
        <tr id="mvkr-empty-row" hidden><td colspan="4">No mechs match this filter. Select All to view every ranked unit.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section id="patch-changes">
  <h2>December 16, 2026 Patch Movers</h2>
  <div class="mvkr-table-wrap">
    <table class="mvkr-table">
      <thead>
        <tr><th>Mech</th><th>Movement</th><th>Patch Impact</th></tr>
      </thead>
      <tbody>{movers_html}</tbody>
    </table>
  </div>
  <p>Need Festive Scrap to roll Krampus or Santa Mech while the Christmas Event is live? Check current rewards on our <a href="/mechs-vs-kaiju-s-ragdoll/codes/">Codes page</a>, or see boss counters in the <a href="/mechs-vs-kaiju-s-ragdoll/updates-and-bosses/">Updates &amp; Bosses Guide</a>.</p>
</section>

{build_related(pages_data, p["related"])}"""

    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title=p["title"],
        description="Community-reported Mechs vs Kaiju's Ragdoll Tier List for the Christmas Update: Red Tsunami, Krampus, Drill, buffed Black Alpha, and F2P mechs ranked S to C.",
        url_path=p["url"],
        og_image=f"/assets/{SLUG}/icons/mech-drill.webp",
        body_format="tier",
        is_hub=False,
        include_adsense=True,
        main_html=main_html,
        json_ld_list=[crumb_ld],
    )


def build_beginner_page(pages_data: dict, active_codes: list[dict], updates: list[dict]) -> str:
    p = next(x for x in pages_data["pages"] if x["slug"] == "beginner-guide")
    crumb_html, crumb_ld = build_breadcrumb(pages_data, "Beginner Guide", p["url"])

    fig_combat = img_tag(
        f"/assets/{SLUG}/frames/combat-basics.webp",
        "In-game city street view in Mechs vs Kaiju's Ragdoll showing a mech facing an approaching sea monster",
        eager=True,
    )
    fig_move = img_tag(
        f"/assets/{SLUG}/frames/movement-tips.webp",
        "In-game ragdoll grab and building slam maneuver in Mechs vs Kaiju's Ragdoll",
    )
    fig_secret = img_tag(
        f"/assets/{SLUG}/frames/secret-packs.webp",
        "In-game Mystery Presents rolling screen in Mechs vs Kaiju's Ragdoll",
    )

    total_scrap = sum(c["festive_scrap"] for c in active_codes)
    total_presents = sum(c["christmas_presents"] + c["lucky_christmas_presents"] for c in active_codes)
    code_step = (
        f'Redeem all {len(active_codes)} active codes on the <a href="/mechs-vs-kaiju-s-ragdoll/codes/">Codes page</a> for {total_scrap} Festive Scrap and {total_presents} Presents.'
        if active_codes
        else 'Check the <a href="/mechs-vs-kaiju-s-ragdoll/codes/">Codes page</a> for any newly listed developer rewards before spending Scrap.'
    )

    main_html = f"""{crumb_html}
<h1>Mechs vs Kaiju's Ragdoll Beginner Guide: Combat &amp; Secret Mechs</h1>
<p class="mvkr-meta-line">MonsterSurvivors.plus &middot; Updated {html.escape(pages_data['updated'])} &middot; {html.escape(pages_data['patch'])}</p>

<div class="mvkr-answer-box">
  <p><strong>First 30 Minutes Checklist:</strong></p>
  <ol class="mvkr-step-list">
    <li>Like, favorite, and join the <strong>Mechs vs Kaiju Studios</strong> group on Roblox so codes unlock immediately.</li>
    <li>{code_step}</li>
    <li>Open free Presents or early Scrap packs right away to replace starter Scout with a stronger frame.</li>
    <li>Lean your camera forward into every punch to add ragdoll physics momentum and bonus damage.</li>
    <li>Grab smaller Kaiju and smash them into buildings or other monsters for free area damage.</li>
    <li>Farm 200 total Kaiju kills to unlock the Christmas Event arena before January 9, 2027.</li>
  </ol>
</div>

<nav class="mvkr-toc" aria-label="On this page">
  <a href="#combat-loop">Core Combat Loop</a>
  <a href="#mobile-controls">Controls &amp; Mobile Setup</a>
  <a href="#secret-mechs">How to Get Secret Mechs</a>
  <a href="#common-mistakes">Common Mistakes</a>
</nav>

<section id="combat-loop" class="mvkr-prose">
  <h2>Core Combat Loop &amp; Ragdoll Physics</h2>
  <p>Unlike standard Roblox clicker brawlers, Mechs vs Kaiju's Ragdoll calculates hit impact from your mech's physical momentum and limb speed. Standing still and tapping basic attacks leaves half your damage on the table.</p>
  <ul>
    <li><strong>Camera-Lean Punches:</strong> Tilt and push your camera forward as your fist connects so your mech's torso drives through the target.</li>
    <li><strong>Grab &amp; Throw:</strong> Grabbing a Kaiju and hurling it through city buildings or into a wave cluster clears multiple threats without draining your HP.</li>
    <li><strong>Aerial &amp; Stomp Chains:</strong> Jump attacks, dropkicks, and stomps counter agile or flying enemies like Reindeer Bats.</li>
    <li><strong>Pit Crew Repairs:</strong> Save repairs for boss waves (Ravager and Abominable Snowman) rather than topping off chip damage on wave 1.</li>
  </ul>
  <figure class="mvkr-figure">
    {fig_combat}
    <figcaption>In-game city wave view: position your mech cleanly before charging an incoming Kaiju.</figcaption>
  </figure>
</section>

<section id="mobile-controls" class="mvkr-prose">
  <h2>Controls &amp; Mobile Button Layout</h2>
  <p>PC players move with WASD and swing/grab with mouse and action keys, while phone players can now open the in-game <strong>Settings</strong> menu (added December 16, 2026) to move and resize touch buttons. Enlarge your punch and grab buttons slightly so you can chain building slams smoothly during heavy boss waves.</p>
  <figure class="mvkr-figure">
    {fig_move}
    <figcaption>In-game grab and building throw: slamming Kaiju into structures exposes them to follow-up damage.</figcaption>
  </figure>
</section>

<section id="secret-mechs" class="mvkr-prose">
  <h2>How to Get Secret Mechs &amp; Farm Scrap Fast</h2>
  <p><strong>Secret</strong> rarity mechs sit at the very top of the pack drop table alongside Mythic units. There is no hidden map button that hands out a free Secret mech; you unlock them by rolling high volumes of Mech Packs, Lucky Packs, and seasonal Christmas Presents.</p>
  <div class="mvkr-card-grid">
    <div class="mvkr-card">
      <h3>1. Stack Free Rolls First</h3>
      <p>Claim any active developer codes before spending Scrap so your first wave clear uses a stronger frame.</p>
    </div>
    <div class="mvkr-card">
      <h3>2. Hunt Rudolph for 1.5x Scrap</h3>
      <p>During the Christmas Event, spot Rudolph among the holiday spawns to activate a 1.5x Scrap multiplier.</p>
    </div>
    <div class="mvkr-card">
      <h3>3. Veteran 2x Festive Bonus</h3>
      <p>Every 100 waves beaten grants 10 minutes of 2x Festive Scrap, speeding up Krampus and Lucky Present rolls.</p>
    </div>
  </div>
  <figure class="mvkr-figure">
    {fig_secret}
    <figcaption>In-game Mystery Presents screen: spend Festive Scrap and code rewards here to upgrade past starter frames.</figcaption>
  </figure>
</section>

<section id="common-mistakes" class="mvkr-prose">
  <h2>Common Beginner Mistakes to Avoid</h2>
  <ul>
    <li><strong>Holding onto Starter Scout too long:</strong> Opening early Presents or Scrap packs immediately jumps your HP and clear speed.</li>
    <li><strong>Ignoring group prerequisites:</strong> Codes will not redeem until you join Mechs vs Kaiju Studios, like, and favorite the game.</li>
    <li><strong>Trading hits blindly with Ravager:</strong> Slow heavy weapons can get punished; switch to quick punches or buffed Black Alpha armor when Ravager retaliates.</li>
    <li><strong>Skipping mobile layout tuning:</strong> Default small touch buttons cause missed grabs on smaller phone screens.</li>
  </ul>
</section>

{build_related(pages_data, p["related"])}"""

    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title=p["title"],
        description="Mechs vs Kaiju's Ragdoll beginner guide: first 30 minutes checklist, ragdoll punch and throw combat tips, mobile control settings, and Secret Mech rolling.",
        url_path=p["url"],
        og_image=f"/assets/{SLUG}/frames/combat-basics.webp",
        body_format="beginner",
        is_hub=False,
        include_adsense=True,
        main_html=main_html,
        json_ld_list=[crumb_ld],
    )


def build_updates_bosses_page(pages_data: dict, active_codes: list[dict], updates: list[dict]) -> str:
    p = next(x for x in pages_data["pages"] if x["slug"] == "updates-and-bosses")
    crumb_html, crumb_ld = build_breadcrumb(pages_data, "Updates & Bosses", p["url"])

    fig_snowman = img_tag(
        f"/assets/{SLUG}/frames/boss-snowman.webp",
        "In-game Abominable Snowman Phase 4/4 enraged boss battle in Mechs vs Kaiju's Ragdoll",
        eager=True,
    )
    fig_drill = img_tag(
        f"/assets/{SLUG}/frames/drill-update.webp",
        "In-game Drill Mech standing in the city arena with Spiral Energy gauge active",
    )
    fig_alpha = img_tag(
        f"/assets/{SLUG}/frames/heavy-brawler-combat.webp",
        "In-game heavy brawler mech combat showing Sprint, Hydro Fist, and Piston Grab abilities",
    )

    total_scrap = sum(c["festive_scrap"] for c in active_codes)
    total_presents = sum(c["christmas_presents"] + c["lucky_christmas_presents"] for c in active_codes)
    code_li = (
        f'<strong>Claim Active Event Codes:</strong> Visit our <a href="/mechs-vs-kaiju-s-ragdoll/codes/">Codes page</a> for {total_scrap} Festive Scrap and {total_presents} Presents before grinding.'
        if active_codes
        else '<strong>Check Code Availability:</strong> Visit our <a href="/mechs-vs-kaiju-s-ragdoll/codes/">Codes page</a> for the latest developer code status before grinding.'
    )

    main_html = f"""{crumb_html}
<h1>Christmas Event, Drill Update &amp; Ravager Boss Guide</h1>
<p class="mvkr-meta-line">MonsterSurvivors.plus &middot; Updated {html.escape(pages_data['updated'])} &middot; {html.escape(pages_data['patch'])}</p>

<div class="mvkr-answer-box">
  <p><strong>Quick Route:</strong> Reach <strong>200 Kaiju kills</strong> to enter the Christmas Event (live until <strong>January 9, 2027</strong>), hunt <strong>Rudolph</strong> for 1.5x Scrap, and bring S-tier boss shredders or newly buffed <strong>Black Alpha</strong> against the stronger Ravager Boss and Abominable Snowman.</p>
</div>
<figure class="mvkr-figure">
  {fig_snowman}
  <figcaption>In-game Phase 4/4 enraged Abominable Snowman boss fight during the Christmas Event.</figcaption>
</figure>

<nav class="mvkr-toc" aria-label="On this page">
  <a href="#christmas-event">Christmas Event (200 Kills)</a>
  <a href="#ravager-boss">Ravager &amp; Snowman Bosses</a>
  <a href="#drill-and-buffs">Drill Update &amp; Black Alpha Buff</a>
</nav>

<section id="christmas-event" class="mvkr-prose">
  <h2>How to Unlock &amp; Farm the Christmas Event</h2>
  <ol class="mvkr-step-list">
    <li><strong>Clear 200 Kaiju Kills:</strong> Farm normal coastal or jungle waves until your kill counter hits 200 to unlock Christmas Event entry.</li>
    <li>{code_li}</li>
    <li><strong>Prioritize Rudolph Spawns:</strong> Watch for Rudolph during holiday waves to trigger a <strong>1.5x Scrap</strong> boost.</li>
    <li><strong>Use Veteran Wave Bonuses:</strong> Players receive 10 minutes of <strong>2x Festive Scrap</strong> for every 100 waves beaten.</li>
    <li><strong>Target Limited Krampus Mech:</strong> Spend Festive Scrap (or direct shop purchase) to lock in Krampus before January 9, 2027, and open Mystery Presents for Santa, Candy Cane, Gingerbread, and Frostbite.</li>
  </ol>
</section>

<section id="ravager-boss" class="mvkr-prose">
  <h2>Ravager Boss &amp; Abominable Snowman Strategy</h2>
  <p>The December 16 patch explicitly made the <strong>Ravager Boss</strong> significantly stronger and added the <strong>Abominable Snowman</strong> boss plus flying Reindeer Bats.</p>
  <div class="mvkr-table-wrap">
    <table class="mvkr-table">
      <thead>
        <tr><th>Boss / Threat</th><th>Key Danger</th><th>Recommended Counter</th></tr>
      </thead>
      <tbody>
        <tr><td><strong>Ravager Boss (Buffed)</strong></td><td>High retaliation damage that punishes slow weapon wind-ups.</td><td>Bring Red Tsunami, Krampus, Drill Mech, or buffed Black Alpha; if using Hammer attachments and getting countered, switch to fast hand-to-hand punches.</td></tr>
        <tr><td><strong>Abominable Snowman</strong></td><td>Multi-phase enraged HP pool (Phase 4/4) with Reindeer Bats adds.</td><td>Clear Reindeer Bats with jump attacks first, save Pit Crew repairs for late phases, and lean punches into weak points.</td></tr>
      </tbody>
    </table>
  </div>
  <figure class="mvkr-figure">
    {fig_alpha}
    <figcaption>Heavy armored mech gameplay: Black Alpha's Dec 16 buff added turbine flames, tesla fists, and heavy armor.</figcaption>
  </figure>
</section>

<section id="drill-and-buffs" class="mvkr-prose">
  <h2>Drill Update Highlights &amp; Black Alpha Buffs</h2>
  <p>Players searching for the <strong>Drill Update</strong> and recent major patches should note two major meta shifts that still carry straight into the Christmas Event:</p>
  <ul>
    <li><strong>Drill Mech Progression:</strong> Drill Mech remains one of the best sustained-DPS boss killers thanks to piercing damage, Spiral Energy scaling, and the Jungle Skin mastery builds.</li>
    <li><strong>Black Alpha Overhaul (Dec 16):</strong> Added turbine flames, tesla fists, and heavy armor, lifting Black Alpha into A-tier on our <a href="/mechs-vs-kaiju-s-ragdoll/tier-list/">Mech Tier List</a>.</li>
    <li><strong>Jungle Map &amp; QOL:</strong> Christmas lights now decorate the Jungle arena, and mobile players can resize and reposition combat buttons inside Settings.</li>
  </ul>
  <figure class="mvkr-figure">
    {fig_drill}
    <figcaption>In-game Drill Mech standing in the city map with its Spiral Energy meter ready for armored waves.</figcaption>
  </figure>
</section>

{build_related(pages_data, p["related"])}"""

    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title=p["title"],
        description="Mechs vs Kaiju's Ragdoll Christmas Event & Boss guide: 200 kills unlock, buffed Ravager Boss & Abominable Snowman counters, Rudolph 1.5x Scrap, and Drill Update.",
        url_path=p["url"],
        og_image=f"/assets/{SLUG}/frames/boss-snowman.webp",
        body_format="location",
        is_hub=False,
        include_adsense=True,
        main_html=main_html,
        json_ld_list=[crumb_ld],
    )


def build_about_page(pages_data: dict, updates: list[dict]) -> str:
    p = next(x for x in pages_data["pages"] if x["slug"] == "about")
    main_html = f"""<article class="mvkr-prose">
  <h1>About Our Mechs vs Kaiju's Ragdoll Guide Hub</h1>
  <p class="mvkr-meta-line">Hosted on MonsterSurvivors.plus &middot; Updated {html.escape(pages_data['updated'])} &middot; Current patch tracked: {html.escape(pages_data['patch'])}</p>
  <p>This hub is an independent, unofficial fan resource dedicated to <strong>Mechs vs Kaiju's Ragdoll</strong> on Roblox. We are not affiliated with, endorsed by, or sponsored by Mechs vs Kaiju Studios, developers Jadyboy467 and EZMON107, or Roblox Corporation.</p>
  <h2>What This Hub Covers</h2>
  <ul>
    <li><strong>Active &amp; Expired Codes:</strong> Tracked directly against the official Roblox experience listing with group prerequisites and copy buttons.</li>
    <li><strong>Mech Tier List:</strong> Community-reported rankings covering S-to-C units, F2P standouts, and holiday event mechs.</li>
    <li><strong>Beginner Combat &amp; Secret Mechs:</strong> Physics punch/throw tips, mobile button customization, and Scrap rolling routes.</li>
    <li><strong>Updates &amp; Bosses:</strong> Patch highlights for the Christmas Event, Drill Update, Black Alpha buffs, Ravager Boss, and Abominable Snowman.</li>
  </ul>
  <h2>How Information Is Compiled</h2>
  <p>Core release details, active event deadlines, and official developer codes are verified against the live Roblox experience page and official API metadata. Gameplay tips, tier placements, and boss counters synthesize multiple recent gameplay showcases and community guides, clearly separating official patch notes from community-reported rankings.</p>
  <h2>Corrections and Feedback</h2>
  <p>If a code expires early, a balance patch shifts mech tiers, or an event deadline changes, reach out on our <a href="/mechs-vs-kaiju-s-ragdoll/contact/">Contact page</a> so we can update the affected guide.</p>
</article>"""
    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title=p["title"],
        description="About the unofficial Mechs vs Kaiju's Ragdoll guide hub on MonsterSurvivors.plus: editorial scope, official Roblox fact checks, and update policy.",
        url_path=p["url"],
        og_image=f"/assets/{SLUG}/promo/hero.webp",
        body_format="other",
        is_hub=False,
        include_adsense=False,
        main_html=main_html,
        json_ld_list=[],
    )


def build_contact_page(pages_data: dict, updates: list[dict]) -> str:
    p = next(x for x in pages_data["pages"] if x["slug"] == "contact")
    email = pages_data["contact_email"]
    main_html = f"""<article class="mvkr-prose">
  <h1>Contact the Mechs vs Kaiju's Ragdoll Guide Team</h1>
  <p class="mvkr-meta-line">MonsterSurvivors.plus &middot; Updated {html.escape(pages_data['updated'])}</p>
  <p>Reach out to our editorial team at <a href="mailto:{html.escape(email)}">{html.escape(email)}</a> for corrections, expired code alerts, or game update tips.</p>
  <h2>What You Can Report</h2>
  <ul>
    <li>Expired or newly released Mechs vs Kaiju's Ragdoll developer codes.</li>
    <li>Balance changes affecting Red Tsunami, Krampus, Drill Mech, Black Alpha, or Hammer Mech.</li>
    <li>New boss mechanics, map events, or broken links inside this hub.</li>
    <li>Copyright or attribution inquiries regarding gameplay screenshots.</li>
  </ul>
  <p>Please note that we are an unofficial fan guide and cannot assist with Roblox account bans, Robux refunds, or in-game item recovery. For game-side support, contact Mechs vs Kaiju Studios directly through Roblox.</p>
</article>"""
    ld = {
        "@context": "https://schema.org",
        "@type": "ContactPage",
        "name": p["title"],
        "url": pages_data["site_base"] + p["url"],
        "publisher": {"@type": "Organization", "name": "MonsterSurvivors.plus", "email": email},
    }
    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title=p["title"],
        description="Contact the MonsterSurvivors.plus editorial team to report expired Mechs vs Kaiju's Ragdoll codes, patch changes, or guide corrections.",
        url_path=p["url"],
        og_image=f"/assets/{SLUG}/promo/hero.webp",
        body_format="other",
        is_hub=False,
        include_adsense=False,
        main_html=main_html,
        json_ld_list=[ld],
    )


def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clean_lines = [ln.rstrip() for ln in text.replace("\r\n", "\n").split("\n")]
    clean = "\n".join(clean_lines)
    if not clean.endswith("\n"):
        clean += "\n"
    path.write_bytes(clean.encode("utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--as-of", default=None, help="ISO timestamp for deterministic code filtering")
    parser.add_argument("--as-of-updated", action="store_true", help="Anchor clock to codes JSON updated date")
    args = parser.parse_args()

    pages_data = load_json(f"{SLUG}-pages.json")
    codes_data = load_json(f"{SLUG}-codes.json")
    mechs_data = load_json(f"{SLUG}-mechs.json")

    if args.as_of_updated:
        as_of = parse_iso(f"{codes_data['updated']}T12:00:00Z")
    elif args.as_of:
        as_of = parse_iso(args.as_of)
    else:
        as_of = dt.datetime.now(dt.timezone.utc)

    active_codes, expired_codes, review_due = filter_active_codes(codes_data, as_of)
    updates = dynamic_updates(pages_data, active_codes)

    outputs = {
        HUB_DIR / "index.html": build_hub_page(pages_data, codes_data, active_codes, updates, review_due),
        HUB_DIR / "codes" / "index.html": build_codes_page(pages_data, codes_data, active_codes, expired_codes, updates, review_due),
        HUB_DIR / "tier-list" / "index.html": build_tier_list_page(pages_data, mechs_data, updates),
        HUB_DIR / "beginner-guide" / "index.html": build_beginner_page(pages_data, active_codes, updates),
        HUB_DIR / "updates-and-bosses" / "index.html": build_updates_bosses_page(pages_data, active_codes, updates),
        HUB_DIR / "about" / "index.html": build_about_page(pages_data, updates),
        HUB_DIR / "contact" / "index.html": build_contact_page(pages_data, updates),
    }
    for out_path, content in outputs.items():
        write_lf(out_path, content)
        print(f"WROTE {out_path.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
