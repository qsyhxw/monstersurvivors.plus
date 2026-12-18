#!/usr/bin/env python3
"""Data-driven static generator for the Kaiju Alpha GAME_HUB on monstersurvivors.plus."""
import argparse
import datetime as dt
import hashlib
import html
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SLUG = "kaiju-alpha"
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


def tier_css_slug(tier: str) -> str:
    return "splus" if tier == "S+" else tier.lower()


def format_hp(item: dict) -> str:
    b = item.get("hp_base")
    m = item.get("hp_max")
    if b is None and m is None:
        return "Unverified"
    if b is not None and m is not None and b != m:
        return f"{b:,} - {m:,}"
    val = b if b is not None else m
    return f"{val:,}"


def format_fly(val) -> str:
    if val is True:
        return "Yes"
    if val is False:
        return "No"
    return "Unverified"


def dynamic_updates(pages_data: dict, active_codes: list[dict], roster_count: int) -> list[dict]:
    if len(active_codes) == 1:
        code_title = "1 Last-Tracked Code + Dec 3 Private Status Report"
    elif active_codes:
        code_title = f"{len(active_codes)} Last-Tracked Codes + Dec 3 Private Status Report"
    else:
        code_title = "Codes Status Checked (No Active Codes Currently Listed)"
    return [
        {"date": pages_data["updated"], "title": code_title, "url": f"/{SLUG}/codes/"},
        {"date": pages_data["updated"], "title": f"Community Tier List Updated Across {roster_count} Featured Kaiju", "url": f"/{SLUG}/tier-list/"},
        {"date": pages_data["updated"], "title": "Monster Zero Skull Landmarks, Ultima Archetypes & Secret Arena Island", "url": f"/{SLUG}/unlocks-and-locations/"},
    ]


def dynamic_hub_faq(active_codes: list[dict], codes_data: dict, roster_count: int) -> list[dict]:
    if len(active_codes) == 1:
        c = active_codes[0]
        q1_a = (
            f"Before community trackers reported the original SULU OPPA server going private on December 3, 2026, "
            f"1 code was tracked as active: {c['code']} ({c['requirement']}). "
            f"It requires fresh in-game verification once the official server reopens."
        )
    elif active_codes:
        names = ", ".join(c["code"] for c in active_codes)
        q1_a = (
            f"Before community trackers reported the original SULU OPPA server going private on December 3, 2026, "
            f"{len(active_codes)} codes were tracked as active: {names}. "
            f"They require playtime thresholds in the official server and fresh in-game verification once the game reopens."
        )
    else:
        q1_a = "No active codes are currently listed for Kaiju Alpha. Check the Codes page once the official SULU OPPA server reopens."
    return [
        {
            "q": "What are the latest Kaiju Alpha codes?",
            "a": q1_a,
            "link_label": "Open the Codes page",
            "link_url": f"/{SLUG}/codes/",
        },
        {
            "q": "Why is the original Kaiju Alpha reported private on Roblox right now?",
            "a": "Community wiki trackers and creators report that the original Kaiju Alpha server by SULU OPPA (formerly SULU KAKA) was set to private on December 3, 2026 amid Toho copyright enforcement. Avoid spending Robux on unverified clones such as MSEGI or SEJME while waiting for the official return.",
            "link_label": "Read server status & code notes",
            "link_url": f"/{SLUG}/codes/#official-channels",
        },
        {
            "q": "What is the strongest kaiju in Kaiju Alpha?",
            "a": f"Across our {roster_count}-kaiju community tier list, Destoroyah Final Form leads 1v1 PvP with fast grounded combos and 8,600 max HP, while Godzilla Ultima (up to 9,100 HP) and Space Godzilla dominate ranged beam and area burst fights.",
            "link_label": "View the full Kaiju Tier List",
            "link_url": f"/{SLUG}/tier-list/",
        },
        {
            "q": "How do you farm Cells fast in Kaiju Alpha?",
            "a": "Join populated servers and use wide area-of-effect or beam attacks to tag multiple players for assist payouts rather than chasing slow solo duels. Biollante (50,000 Cells) is the top early-to-mid grinder thanks to its 360-degree Tendril Whip.",
            "link_label": "Open the Cells & Leveling guide",
            "link_url": f"/{SLUG}/cells-and-leveling/",
        },
        {
            "q": "How do you unlock Monster Zero and Godzilla Ultima?",
            "a": "Community Wiki records list Level 100 Godzilla 2019 and 400,000 Cells for Monster Zero, while video guides also track 10 map skull spawn landmarks. Godzilla Ultima requires 2,000,000 Cells, 10 Archetypes, and Level 100 plus 100 kills each on Aquatilis, Amphibia, Terrestris, and Jet Jaguar Beta.",
            "link_label": "See all unlock requirements",
            "link_url": f"/{SLUG}/unlocks-and-locations/",
        },
        {
            "q": "How do Skill Points and Limit Break work in Kaiju Alpha?",
            "a": "Every 5 levels grants 1 Skill Point that can be allocated into Charge, Regeneration, Damage, or Speed and refunded anytime. Base progression caps at 20 points by Level 100, and spending Cells to Limit Break raises the level cap to 200 so you can max all four stats.",
            "link_label": "Read the Skill Points breakdown",
            "link_url": f"/{SLUG}/cells-and-leveling/#skill-points",
        },
    ]


def build_header(pages_data: dict, current_url: str) -> str:
    nav_links = []
    for p in pages_data["pages"]:
        if not p.get("nav"):
            continue
        cur = ' aria-current="page"' if p["url"] == current_url else ""
        nav_links.append(f'<a href="{p["url"]}"{cur}>{html.escape(p["short_title"])}</a>')
    icon_html = img_tag(f"/assets/{SLUG}/promo/icon.webp", "", css_class="ka-brand-icon", eager=True)
    return f"""<header class="ka-header">
  <div class="ka-wrap ka-header-inner">
    <a class="ka-brand" href="{pages_data['hub_url']}">
      {icon_html}
      <span class="ka-brand-text">
        <span class="ka-brand-title">{html.escape(pages_data['game'])}</span>
        <span class="ka-brand-sub">{html.escape(pages_data['brand_subtitle'])}</span>
      </span>
    </a>
    <button id="ka-menu-btn" class="ka-menu-btn" type="button" aria-expanded="false" aria-controls="ka-nav">Menu</button>
    <nav id="ka-nav" class="ka-nav" aria-label="Kaiju Alpha navigation">
      {''.join(nav_links)}
    </nav>
  </div>
</header>"""


def build_footer(pages_data: dict, updates: list[dict]) -> str:
    core_links = "".join(
        f'<li><a href="{p["url"]}">{html.escape(p["short_title"])}</a></li>'
        for p in pages_data["pages"]
        if p.get("footer")
    )
    upd_links = "".join(
        f'<li><a href="{u["url"]}">{html.escape(u["title"])}</a></li>'
        for u in updates
    )
    return f"""<footer class="site-footer" data-reg="ka">
  <div class="ka-wrap">
    <div class="ka-footer-grid">
      <div class="ka-footer-col">
        <h3>{html.escape(pages_data['game'])}</h3>
        <p>{html.escape(pages_data['footer']['tagline'])}</p>
        <p class="ka-footer-note">{html.escape(pages_data['footer']['disclaimer'])}</p>
      </div>
      <div class="ka-footer-col">
        <h3>Core Guides</h3>
        <ul>{core_links}</ul>
      </div>
      <div class="ka-footer-col">
        <h3>Recent Updates</h3>
        <ul>{upd_links}</ul>
        <p class="ka-footer-note" style="margin-top:0.5rem;">Status: {html.escape(pages_data['version_label'])}</p>
      </div>
      <div class="ka-footer-col">
        <h3>Official</h3>
        <ul>
          <li><a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">{html.escape(pages_data['official_group_label'])}</a></li>
        </ul>
      </div>
    </div>
    <div class="ka-footer-bottom">
      <span>&copy; 2026 {html.escape(pages_data['site_name'])} &middot; Unofficial Fan Guide</span>
      <div class="ka-footer-info"><a href="/{SLUG}/about/">About</a><a href="/{SLUG}/contact/">Contact</a><a href="/privacy-policy/#{SLUG}">Privacy</a><a href="/#more-games">More games</a></div>
    </div>
  </div>
</footer>"""


def build_breadcrumb(pages_data: dict, page_title: str, page_url: str) -> tuple[str, dict]:
    nav_html = (
        f'<nav class="ka-breadcrumb" aria-label="Breadcrumb">'
        f'<a href="{pages_data["hub_url"]}">{html.escape(pages_data["game"])}</a>'
        f' <span aria-hidden="true">&rsaquo;</span> '
        f'<span aria-current="page">{html.escape(page_title)}</span>'
        f'</nav>'
    )
    ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": pages_data["game"], "item": f"https://monstersurvivors.plus{pages_data['hub_url']}"},
            {"@type": "ListItem", "position": 2, "name": page_title, "item": f"https://monstersurvivors.plus{page_url}"},
        ],
    }
    return nav_html, ld


def build_related(pages_data: dict, related_urls: list[str]) -> str:
    by_url = {p["url"]: p for p in pages_data["pages"]}
    cards = []
    for u in related_urls:
        p = by_url.get(u)
        if not p:
            continue
        label = p.get("card_title") or (f"{pages_data['game']} Guide Hub" if u == pages_data["hub_url"] else p["short_title"])
        thumb = img_tag(p["thumb"], "", eager=False)
        cards.append(f'<a class="ka-related-card" href="{u}">{thumb}<span>{html.escape(label)}</span></a>')
    return f"""<section class="ka-related" aria-label="Related guides">
  <h2>Next Steps in Kaiju Alpha</h2>
  <div class="ka-related-grid">{''.join(cards)}</div>
</section>"""


def build_faq_section(faq_items: list[dict], heading: str) -> tuple[str, dict]:
    items_html = []
    entities = []
    for item in faq_items:
        link_block = ""
        if item.get("link_url") and item.get("link_label"):
            link_block = f'<div class="ka-faq-link"><a href="{item["link_url"]}">{html.escape(item["link_label"])} &rarr;</a></div>'
        items_html.append(
            f'<details class="ka-faq-item" open>'
            f'<summary>{html.escape(item["q"])}</summary>'
            f'<p>{html.escape(item["a"])}</p>'
            f'{link_block}'
            f'</details>'
        )
        entities.append({
            "@type": "Question",
            "name": item["q"],
            "acceptedAnswer": {"@type": "Answer", "text": item["a"]},
        })
    sec_html = f'<section id="faq" class="ka-hub-section"><h2>{html.escape(heading)}</h2><div class="ka-faq-list">{"".join(items_html)}</div></section>'
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": entities}
    return sec_html, ld


def render_shell(
    *,
    pages_data: dict,
    updates: list[dict],
    title: str,
    description: str,
    url: str,
    og_image: str,
    data_format: str,
    body_classes: str,
    extra_css: list[str],
    main_html: str,
    json_lds: list[dict],
    include_adsense: bool,
) -> str:
    canonical = f"https://monstersurvivors.plus{url}"
    og_abs = f"https://monstersurvivors.plus{og_image}"
    css_tags = [f'  <link rel="stylesheet" href="{asset_ver(c)}">' for c in extra_css]
    ga_inline = f"window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{GA_ID}');"
    adsense_tag = (
        f'  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>\n'
        if include_adsense
        else ""
    )
    ld_tags = "\n".join(
        f'  <script type="application/ld+json">{safe_json_ld(ld)}</script>'
        for ld in json_lds
    )
    js_src = asset_ver(f"/assets/{SLUG}/hub.js")
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}">
  <link rel="canonical" href="{canonical}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(description)}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{og_abs}">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="/favicon.ico">
  <script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
  <script>{ga_inline}</script>
{adsense_tag}{chr(10).join(css_tags)}
{ld_tags}
</head>
<body class="{body_classes}" data-format="{data_format}">
  <a class="ka-skip" href="#main-content">Skip to main content</a>
  {build_header(pages_data, url)}
  <main id="main-content" class="ka-main">
    <div class="ka-wrap">
      {main_html}
    </div>
  </main>
  {build_footer(pages_data, updates)}
  <script src="{js_src}" defer></script>
</body>
</html>
"""
    # Normalize LF and strip trailing whitespace on every line
    lines = [line.rstrip() for line in doc.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines)


def build_hub_page(pages_data: dict, codes_data: dict, roster_data: dict, active_codes: list[dict], review_due: list[str], updates: list[dict]) -> str:
    roster = roster_data["kaiju"]
    splus = [k for k in roster if k["tier"] == "S+"]
    cards_data = sorted([p for p in pages_data["pages"] if p.get("card")], key=lambda x: x.get("card_order", 99))
    task_cards = []
    for p in cards_data:
        task_cards.append(
            f'<a class="ka-task-card" href="{p["url"]}">'
            f'{img_tag(p["thumb"], "", eager=True)}'
            f'<span class="ka-task-card-body">'
            f'<span class="ka-task-card-title">{html.escape(p["card_title"])}</span>'
            f'<span class="ka-task-card-desc">{html.escape(p["card_desc"])}</span>'
            f'</span></a>'
        )
    for ex in pages_data.get("extra_hub_cards", []):
        task_cards.append(
            f'<a class="ka-task-card" href="{ex["url"]}">'
            f'{img_tag(ex["thumb"], "", eager=True)}'
            f'<span class="ka-task-card-body">'
            f'<span class="ka-task-card-title">{html.escape(ex["title"])}</span>'
            f'<span class="ka-task-card-desc">{html.escape(ex["desc"])}</span>'
            f'</span></a>'
        )

    hero_img = img_tag(f"/assets/{SLUG}/promo/hero.webp", "Kaiju Alpha key art featuring Burning Godzilla", eager=True)

    # Active codes preview rows
    if active_codes:
        code_rows = []
        for c in active_codes:
            code_rows.append(
                f'<tr>'
                f'<td><span class="ka-code-pill">{html.escape(c["code"])}</span></td>'
                f'<td>{html.escape(c["reward_summary"])}</td>'
                f'<td>{html.escape(c["requirement"])}</td>'
                f'<td><button type="button" class="ka-copy-btn" data-code="{html.escape(c["code"])}">Copy</button></td>'
                f'</tr>'
            )
        codes_preview_table = (
            '<div class="ka-table-wrap"><table class="ka-table">'
            '<thead><tr><th>Code</th><th>Reward</th><th>Requirement</th><th>Copy</th></tr></thead>'
            f'<tbody>{"".join(code_rows)}</tbody></table></div>'
        )
    else:
        codes_preview_table = '<p>No active Kaiju Alpha codes are currently listed. Check the <a href="/kaiju-alpha/codes/">Codes page</a> after the official server reopens.</p>'

    review_banner = (
        f'<p><strong>Review notice:</strong> Code list passed its {review_due[0]} review checkpoint and awaits fresh in-game confirmation.</p>'
        if review_due
        else ""
    )

    splus_cards = []
    for k in splus:
        splus_cards.append(
            f'<div class="ka-profile-card">'
            f'{img_tag(k["icon"], "", eager=False)}'
            f'<div class="ka-profile-body">'
            f'<h3><a href="/kaiju-alpha/tier-list/#kaiju-{k["id"]}">{html.escape(k["name"])}</a> <span class="ka-badge ka-badge-splus">S+</span></h3>'
            f'<p><strong>{html.escape(k["cost_display"])}</strong> &middot; Max HP {html.escape(format_hp(k))} &middot; {html.escape(k["best_role"])}</p>'
            f'</div></div>'
        )

    upd_lis = "".join(
        f'<li><span class="ka-update-date">{html.escape(u["date"])}</span><a href="{u["url"]}">{html.escape(u["title"])}</a></li>'
        for u in updates
    )

    faq_items = dynamic_hub_faq(active_codes, codes_data, len(roster))
    faq_html, faq_ld = build_faq_section(faq_items, "Kaiju Alpha FAQ")

    main_html = f"""<section class="ka-hero" aria-label="Kaiju Alpha overview">
  <div class="ka-hero-copy">
    <h1>Kaiju Alpha Guide &amp; Wiki</h1>
    <div class="ka-status-bar">
      <span class="ka-pill">Roblox &middot; Free-to-Play</span>
      <span class="ka-pill ka-pill-alert">Reported Private Since Dec 3</span>
      <span class="ka-pill">Updated {html.escape(pages_data['updated'])}</span>
      <span class="ka-pill">Unofficial</span>
    </div>
    <p class="ka-hero-lead">Tracked code status, {len(roster)}-kaiju community tier list, fast Cell assist farming, Level 200 Skill Points builds, and Monster Zero / Ultima unlock routes.</p>
    <div class="ka-hero-actions">
      <a class="ka-btn ka-btn-primary" href="/kaiju-alpha/codes/">Check Codes ({len(active_codes)})</a>
      <a class="ka-btn ka-btn-secondary" href="/kaiju-alpha/tier-list/">Open Tier List ({len(roster)})</a>
    </div>
  </div>
  <figure class="ka-hero-media">{hero_img}</figure>
</section>

<nav class="ka-task-grid" aria-label="Core Kaiju Alpha tasks">
  {''.join(task_cards)}
</nav>

<section class="ka-hub-section">
  <h2>Community-Reported Server Status &amp; Latest Codes</h2>
  <div class="ka-alert">
    <p><strong>Community-Reported Status ({html.escape(pages_data['updated'])}):</strong> {html.escape(codes_data['server_status_note'])}</p>
    {review_banner}
  </div>
  {codes_preview_table}
  <p><a href="/kaiju-alpha/codes/">See full redemption steps, expired codes, and fake server checks &rarr;</a></p>
</section>

<section class="ka-hub-section">
  <h2>Current S+ Tier Apex Kaiju</h2>
  <p>Community-reported endgame leaders from our <a href="/kaiju-alpha/tier-list/?filter=tier-splus#roster-table">filtered S+ Tier roster</a>:</p>
  <div class="ka-profile-grid">{''.join(splus_cards)}</div>
</section>

<section class="ka-hub-section">
  <h2>Latest Hub Updates</h2>
  <ul class="ka-update-list">{upd_lis}</ul>
</section>

<section class="ka-hub-section">
  <h2>Browse Guides by Task</h2>
  <div class="ka-group-grid">
    <div class="ka-group-card">
      <h3>Codes &amp; Server Safety</h3>
      <p>Track active level/Cell boosts, playtime prerequisites, and how to identify the verified SULU OPPA group.</p>
      <ul>
        <li><a href="/kaiju-alpha/codes/">Kaiju Alpha Codes &amp; Redeem Steps</a></li>
        <li><a href="/kaiju-alpha/codes/#official-channels">Fake Server Warning (MSEGI / SEJME)</a></li>
      </ul>
    </div>
    <div class="ka-group-card">
      <h3>Meta &amp; Progression</h3>
      <p>Compare all {len(roster)} featured kaiju by Cells, HP, and era, then grind faster with assist farming and Skill Points.</p>
      <ul>
        <li><a href="/kaiju-alpha/tier-list/">Kaiju Tier List &amp; Unlock Costs</a></li>
        <li><a href="/kaiju-alpha/cells-and-leveling/">Fast Cells Farming &amp; Skill Points</a></li>
      </ul>
    </div>
    <div class="ka-group-card">
      <h3>Endgame Unlocks &amp; Map Secrets</h3>
      <p>Follow exact level, kill, skull, and Archetype requirements for endgame titans and hidden islands.</p>
      <ul>
        <li><a href="/kaiju-alpha/unlocks-and-locations/">Endgame Unlock Requirements Table</a></li>
        <li><a href="/kaiju-alpha/unlocks-and-locations/#secret-arena-island">Secret Arena Island &amp; Skull Routes</a></li>
      </ul>
    </div>
    <div class="ka-group-card">
      <h3>Official Community</h3>
      <p>Monitor official return announcements from the verified developer group rather than unofficial reuploads.</p>
      <ul>
        <li><a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">{html.escape(pages_data['official_group_label'])}</a></li>
      </ul>
    </div>
  </div>
</section>

<section class="ka-hub-section">
  <h2>About Kaiju Alpha on Roblox</h2>
  <p>Kaiju Alpha is a Roblox giant-monster arena brawler created by SULU OPPA (formerly SULU KAKA) where players unlock Showa, Heisei, Millennium, Reiwa, MonsterVerse, and comic-era kaiju using Cells, kills, and map collectibles. Combat runs on skills 1 through 5 plus stationary roar (R), moving roar (T), and block (F), with every 5 levels awarding a refundable Skill Point up to Limit Break Level 200.</p>
</section>

{faq_html}"""

    code_word = "code" if len(active_codes) == 1 else "codes"
    web_ld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": "Kaiju Alpha Guide & Wiki",
        "url": f"https://monstersurvivors.plus/{SLUG}/",
        "description": f"Kaiju Alpha Roblox guide hub with {len(active_codes)} last-tracked {code_word}, {len(roster)}-kaiju tier list, Cell farming, and Monster Zero skull landmarks.",
    }
    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Kaiju Alpha Guide & Wiki — Codes, Tier List & Unlocks",
        description=f"Kaiju Alpha Roblox guide hub: {len(active_codes)} last-tracked {code_word}, Dec 3 private reports, {len(roster)}-kaiju tier list, fast Cell farming, and endgame unlock routes.",
        url=f"/{SLUG}/",
        og_image=f"/assets/{SLUG}/promo/hero.webp",
        data_format="hub",
        body_classes="ka-theme ka-hub",
        extra_css=[f"/assets/{SLUG}/theme.css", f"/assets/{SLUG}/hub.css"],
        main_html=main_html,
        json_lds=[web_ld, faq_ld],
        include_adsense=True,
    )


def build_codes_page(pages_data: dict, codes_data: dict, active_codes: list[dict], expired_codes: list[dict], review_due: list[str], updates: list[dict]) -> str:
    bc_html, bc_ld = build_breadcrumb(pages_data, "Codes", f"/{SLUG}/codes/")
    page_meta = next(p for p in pages_data["pages"] if p["slug"] == "codes")
    code_count_word = "code" if len(active_codes) == 1 else "codes"
    status_line = f"{len(active_codes)} last-tracked {code_count_word} &middot; updated {pages_data['updated']}"
    if review_due:
        status_line += f" &middot; Pending live re-check after {review_due[0]}"

    if active_codes:
        rows = []
        for c in active_codes:
            rows.append(
                f'<tr>'
                f'<td><span class="ka-code-pill">{html.escape(c["code"])}</span></td>'
                f'<td>{html.escape(c["reward_summary"])}</td>'
                f'<td>{html.escape(c["requirement"])}</td>'
                f'<td>{html.escape(c["added"])}</td>'
                f'<td><button type="button" class="ka-copy-btn" data-code="{html.escape(c["code"])}">Copy</button></td>'
                f'</tr>'
            )
        active_table = (
            '<div class="ka-table-wrap"><table class="ka-table">'
            '<thead><tr><th>Code</th><th>Reward</th><th>Requirement</th><th>Tracked</th><th>Copy</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>'
        )
    else:
        active_table = (
            '<div class="ka-table-wrap"><table class="ka-table">'
            '<thead><tr><th>Code</th><th>Reward</th><th>Requirement</th><th>Tracked</th><th>Copy</th></tr></thead>'
            '<tbody><tr><td colspan="5">No active codes are currently listed. Check back once SULU OPPA reopens the official server.</td></tr></tbody>'
            '</table></div>'
        )

    exp_rows = "".join(
        f'<tr><td><span class="ka-code-pill">{html.escape(e["code"])}</span></td><td>{html.escape(e["previous_reward"])}</td><td>{html.escape(e["status"])}</td></tr>'
        for e in expired_codes
    )

    options_img = img_tag(
        f"/assets/{SLUG}/frames/codes-options-ui.webp",
        "Kaiju Alpha in-game Options menu displaying Camera Shake, Time Of Day, Kill Indicator, and the Code text box at the bottom",
        eager=False,
    )

    if len(active_codes) == 1:
        c = active_codes[0]
        troubleshoot_a = (
            f"First verify you are not inside an unverified clone server like MSEGI or SEJME. "
            f"Inside the official server, open Options from the main menu while out of combat and meet the listed requirement for {c['code']} ({c['requirement']})."
        )
    elif active_codes:
        req_parts = "; ".join(f"{c['code']} ({c['requirement']})" for c in active_codes)
        troubleshoot_a = (
            f"First verify you are not inside an unverified clone server like MSEGI or SEJME. "
            f"Inside the official server, open Options from the main menu while out of combat and meet each code's requirement: {req_parts}."
        )
    else:
        troubleshoot_a = (
            "No active codes are currently listed. When new codes drop after the official SULU OPPA server reopens, "
            "redeem them from the main menu Options panel while out of combat and check any playtime requirement."
        )

    faq_items = [
        {
            "q": "Why are my Kaiju Alpha codes not working?",
            "a": troubleshoot_a,
        },
        {
            "q": "Are Kaiju Alpha codes case-sensitive?",
            "a": "Codes are reported as case-insensitive in the Options menu box, but pasting the exact uppercase string avoids extra spaces or typos.",
        },
        {
            "q": "When will new Kaiju Alpha codes release?",
            "a": "New milestone and compensation codes typically drop alongside major updates or after emergency shutdowns. Watch the verified SULU OPPA Roblox group (1.1M+ members) once the reported December 3 privacy lock lifts.",
        },
    ]
    faq_html, faq_ld = build_faq_section(faq_items, "Kaiju Alpha Codes FAQ")

    main_html = f"""{bc_html}
<article class="ka-article">
  <h1>Kaiju Alpha Codes (December 2026)</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; {status_line}</p>

  <div class="ka-alert">
    <p><strong>Community-Reported Private Status &amp; Clone Warning:</strong> {html.escape(codes_data['server_status_note'])}</p>
  </div>

  {active_table}

  <nav class="ka-toc" aria-label="On this page">
    <a href="#how-to-redeem">How to Redeem</a>
    <a href="#expired-codes">Expired Codes ({len(expired_codes)})</a>
    <a href="#official-channels">Fake Server Check</a>
    <a href="#faq">Codes FAQ</a>
  </nav>

  <h2 id="how-to-redeem">How to Redeem Kaiju Alpha Codes</h2>
  <p>Kaiju Alpha only accepts codes from the main menu while you are out of combat. If you are currently spawned on a map, wait until combat ends or respawn to return to the lobby screen.</p>
  <ol class="ka-steps">
    <li><strong>Verify the official game:</strong> Confirm the developer group is the blue-verified <strong>SULU OPPA</strong> group before entering codes or buying any pass.</li>
    <li><strong>Stay on the Main Menu:</strong> Do not spawn into an active fight; code redemption is locked during combat.</li>
    <li><strong>Open Options:</strong> Click the <strong>Options</strong> button on the left side of the main menu.</li>
    <li><strong>Enter the code:</strong> Scroll to the <strong>Code</strong> input bar beneath Kill Indicator and paste an active code.</li>
    <li><strong>Press Enter:</strong> Hit Enter on your keyboard (or confirm on mobile/console) to claim levels, Cells, and boosts.</li>
  </ol>
  <figure class="ka-figure">
    {options_img}
    <figcaption>The in-game Options menu shows the Code input field at the bottom beneath Camera Shake, Time Of Day, and Kill Indicator.</figcaption>
  </figure>

  <h2 id="expired-codes">Expired Kaiju Alpha Codes</h2>
  <p>These older update, Halloween, and bug-compensation codes are reported expired on the official build:</p>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Code</th><th>Previous Reward</th><th>Status</th></tr></thead>
      <tbody>{exp_rows}</tbody>
    </table>
  </div>

  <h2 id="official-channels">Official Channels &amp; Fake Server Warning</h2>
  <p>Community wiki pages and creators report that the original Kaiju Alpha was set to private on December 3, 2026 amid Toho copyright takedowns across Roblox Godzilla games, while multiple third-party reuploads appeared in Roblox search results. Clones published under unverified groups such as <strong>MSEGI</strong> (formerly Borderline Citizenship) and <strong>SEJME</strong> are not owned by the blue-verified <strong>SULU OPPA</strong> group (Group ID 706620526).</p>
  <p>Do not buy gamepasses or expect official save data transfer on clone servers. Track reopening announcements directly on the <a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">{html.escape(pages_data['official_group_label'])}</a>.</p>

  {faq_html}
  {build_related(pages_data, page_meta['related'])}
</article>"""

    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Kaiju Alpha Codes (December 2026) — Active & Status",
        description=f"Kaiju Alpha Roblox codes for December 2026: {len(active_codes)} last-tracked level & Cell {code_count_word}, playtime rules, Options redeem steps, and Dec 3 private status reports.",
        url=f"/{SLUG}/codes/",
        og_image=f"/assets/{SLUG}/frames/codes-options-ui.webp",
        data_format="codes",
        body_classes="ka-theme ka-guide",
        extra_css=[f"/assets/{SLUG}/theme.css"],
        main_html=main_html,
        json_lds=[bc_ld, faq_ld],
        include_adsense=True,
    )


def build_tier_list_page(pages_data: dict, roster_data: dict, updates: list[dict]) -> str:
    bc_html, bc_ld = build_breadcrumb(pages_data, "Tier List", f"/{SLUG}/tier-list/")
    page_meta = next(p for p in pages_data["pages"] if p["slug"] == "tier-list")
    roster = roster_data["kaiju"]

    # Tier Grid (S+ to C) above first H2
    tier_rows = []
    for t in roster_data["tiers"]:
        t_id = t["id"]
        t_slug = tier_css_slug(t_id)
        members = [k for k in roster if k["tier"] == t_id]
        chips = "".join(
            f'<a class="ka-tier-chip" href="#kaiju-{k["id"]}">'
            f'{img_tag(k["icon"], "", eager=True)}'
            f'<span>{html.escape(k["name"])}</span></a>'
            for k in members
        )
        tier_rows.append(
            f'<div class="ka-tier-row">'
            f'<div class="ka-tier-badge ka-tier-{t_slug}">{html.escape(t_id)}</div>'
            f'<div class="ka-tier-items">{chips}</div>'
            f'</div>'
        )
    tier_grid_html = f'<div class="tier-grid" aria-label="Kaiju Alpha tier grid">{"".join(tier_rows)}</div>'

    # Full filterable roster table (links point to #profile-{id}, never self-looping to tr#kaiju-{id})
    table_rows = []
    for k in roster:
        t_slug = tier_css_slug(k["tier"])
        tags_str = " ".join(k["tags"])
        fly_label = format_fly(k.get("can_fly"))
        table_rows.append(
            f'<tr id="kaiju-{k["id"]}" data-kaiju-row data-tags="{html.escape(tags_str)}">'
            f'<td><div class="ka-entity-cell">{img_tag(k["icon"], "", css_class="ka-cell-icon", eager=False)}'
            f'<a href="#profile-{k["id"]}"><strong>{html.escape(k["name"])}</strong></a></div></td>'
            f'<td><span class="ka-badge ka-badge-{t_slug}">{html.escape(k["tier"])}</span></td>'
            f'<td>{html.escape(k["era"])}</td>'
            f'<td>{html.escape(k["cost_display"])}</td>'
            f'<td>{html.escape(format_hp(k))}</td>'
            f'<td>{fly_label}</td>'
            f'<td>{html.escape(k["unlock_req"])}</td>'
            f'</tr>'
        )

    # Profile cards by tier
    profile_blocks = []
    for t in roster_data["tiers"]:
        t_id = t["id"]
        t_slug = tier_css_slug(t_id)
        members = [k for k in roster if k["tier"] == t_id]
        cards = []
        for k in members:
            cards.append(
                f'<div id="profile-{k["id"]}" class="ka-profile-card">'
                f'{img_tag(k["icon"], k["name"] + " in-game model", eager=False)}'
                f'<div class="ka-profile-body">'
                f'<h3>{html.escape(k["name"])} <span class="ka-badge ka-badge-{t_slug}">{html.escape(t_id)}</span></h3>'
                f'<p><strong>{html.escape(k["best_role"])}</strong> &middot; {html.escape(k["cost_display"])} &middot; HP: {html.escape(format_hp(k))}</p>'
                f'<p>{html.escape(k["summary"])}</p>'
                f'</div></div>'
            )
        profile_blocks.append(f'<h3>{html.escape(t["label"])} — {html.escape(t["desc"])}</h3><div class="ka-profile-grid">{"".join(cards)}</div>')

    combat_img = img_tag(
        f"/assets/{SLUG}/frames/endgame-combat-hud.webp",
        "Kaiju Alpha combat scene showing a large red spear, nearby kaiju, and status icons along the left edge",
        eager=False,
    )

    faq_items = [
        {
            "q": "Who is the number one kaiju in Kaiju Alpha?",
            "a": "Destoroyah Final Form is widely placed first for 1v1 PvP because its grounded Devil's Combo and Satanic Whip execute faster than competing endgames while backing up 8,600 max HP with Oxygen Destroyer.",
        },
        {
            "q": "Which kaiju is best if you do not want to buy a Robux gamepass?",
            "a": "Space Godzilla (500,000 Cells) and Shimo (300,000 Cells) offer the strongest Cells-only power spike before committing to Destoroyah Final Form (1.5M) or Godzilla Ultima (2M).",
        },
        {
            "q": "Why do stats vary between two players using the same kaiju?",
            "a": "Kaiju Alpha lets players allocate refundable Skill Points into Charge, Regeneration, Damage, and Speed every 5 levels up to Limit Break Level 200, so a Level 200 build greatly outperforms a base Level 100 unlock.",
        },
    ]
    faq_html, faq_ld = build_faq_section(faq_items, "Kaiju Alpha Tier List FAQ")

    main_html = f"""{bc_html}
<article class="ka-article">
  <h1>Kaiju Alpha Tier List — Best Kaiju Ranked</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; Updated {html.escape(pages_data['updated'])} &middot; {html.escape(roster_data['ranking_scope'])} &middot; Ranked for PvP, Crowd Clear &amp; Grinding</p>

  <p>Rankings combine community tier lists, creator PvP showcases, and recorded HP, mobility, and unlock costs across {len(roster)} key kaiju. Click any icon in the grid to jump straight to its cost and unlock row.</p>

  {tier_grid_html}

  <h2 id="best-by-goal">Best Kaiju by Goal</h2>
  <nav class="ka-toc" aria-label="On this page">
    <a href="#best-by-goal">Best by Goal</a>
    <a href="#roster-table">Full Roster ({len(roster)})</a>
    <a href="#tier-breakdown">Tier Breakdown</a>
    <a href="#faq">Tier List FAQ</a>
  </nav>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Goal</th><th>Best Picks</th><th>Why They Win</th><th>Main Trade-off</th></tr></thead>
      <tbody>
        <tr><td><strong>1v1 PvP Duels</strong></td><td>Destoroyah Final Form, Godzilla in Hell</td><td>Fast grounded melee chains, strong burst beams, and high kill conversion</td><td>Destoroyah requires 1.5M Cells + two Lv.100 forms; GIH is event-locked</td></tr>
        <tr><td><strong>Ranged Beam &amp; Traps</strong></td><td>Godzilla Ultima, Space Godzilla</td><td>9,100 max HP beam DPS (Ultima) or 4,650 Detonate Crystal Garden traps (SpaceG)</td><td>Ultima has slow 5-10 movement; SpaceG loses Photon Shield during Garden</td></tr>
        <tr><td><strong>Fast Cell Grinding</strong></td><td>Biollante, Shin Godzilla</td><td>Biollante's 360-degree Tendril Whip and Shin's Back Beams farm assists effortlessly</td><td>Biollante moves slowly on land (6 run speed) if focused by fliers</td></tr>
        <tr><td><strong>Aerial Harassment</strong></td><td>Monster Zero, Space Godzilla</td><td>Monster Zero hits 32-40 fly speed with 7-8% regen scaling for hit-and-run fights</td><td>Requires Lv.100 Godzilla 2019 and 400k Cells (community guides also note skull collection)</td></tr>
        <tr><td><strong>Free Starter</strong></td><td>Godzilla 1954, Godzilla Junior</td><td>Zero Cell cost and feeds directly into Godzilla Minus One or Heisei Godzilla</td><td>Outscaled quickly once servers fill with Level 150-200 endgames</td></tr>
      </tbody>
    </table>
  </div>

  <h2 id="roster-table">Full Roster Costs, HP &amp; Unlock Requirements</h2>
  <p>Filter the {len(roster)} ranked kaiju by tier, flight, or grinding value. Clicking any Tier chip above automatically clears conflicting filters so the target row stays visible. Values marked <em>Unverified</em> reflect pending Wiki entries rather than zero stats.</p>

  <div class="ka-filter-bar" role="region" aria-label="Filter kaiju roster">
    <button type="button" class="ka-filter-btn" data-filter="all" aria-pressed="true">All ({len(roster)})</button>
    <button type="button" class="ka-filter-btn" data-filter="tier-splus" aria-pressed="false">S+ Tier</button>
    <button type="button" class="ka-filter-btn" data-filter="tier-s" aria-pressed="false">S Tier</button>
    <button type="button" class="ka-filter-btn" data-filter="tier-a" aria-pressed="false">A Tier</button>
    <button type="button" class="ka-filter-btn" data-filter="tier-b" aria-pressed="false">B Tier</button>
    <button type="button" class="ka-filter-btn" data-filter="fly" aria-pressed="false">Fliers</button>
    <button type="button" class="ka-filter-btn" data-filter="grinder" aria-pressed="false">Grinders</button>
    <input id="ka-roster-search" class="ka-search-input" type="search" placeholder="Search kaiju, era, or unlock..." aria-label="Search kaiju roster">
  </div>
  <p id="ka-filter-count" class="ka-filter-count" aria-live="polite">Showing {len(roster)} of {len(roster)} kaiju</p>

  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead>
        <tr><th>Kaiju</th><th>Tier</th><th>Era</th><th>Cost</th><th>HP (Base-Max)</th><th>Can Fly</th><th>Unlock Requirements</th></tr>
      </thead>
      <tbody>
        {''.join(table_rows)}
        <tr id="ka-empty-row" hidden><td colspan="7">No kaiju match the current filter. Select <strong>All</strong> or clear your search term.</td></tr>
      </tbody>
    </table>
  </div>

  <figure class="ka-figure">
    {combat_img}
    <figcaption>In-game arena fight showing Shin Eva Godzilla wielding a red spear against nearby kaiju in an open coastal zone.</figcaption>
  </figure>

  <h2 id="tier-breakdown">Kaiju Breakdown by Tier</h2>
  {''.join(profile_blocks)}

  <h2 id="meta-notes">Recent Meta Shifts to Know</h2>
  <ul>
    <li><strong>Godzilla Ultima Buff (Oct 15, 2026):</strong> Boosted Ultima's already top-end beam DPS, keeping it right behind Destoroyah Final Form for raw endgame impact.</li>
    <li><strong>Godzilla in Hell Tuning (Oct 15-17, 2026):</strong> Broad damage nerfs were reverted after community voting, but the Immortal Apocalypse revive remained capped at one ~1,000 HP trigger instead of two.</li>
    <li><strong>Burning Godzilla Meltdown Adjustment:</strong> Removing healing during Meltdown stopped solo server-wiping loops, though Burning remains firmly in S Tier.</li>
  </ul>

  {faq_html}
  {build_related(pages_data, page_meta['related'])}
</article>"""

    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Kaiju Alpha Tier List — Best Kaiju & Unlock Costs",
        description=f"Kaiju Alpha Roblox tier list ranking {len(roster)} top kaiju from S+ to C with Cell prices, base-to-max HP, flight status, and endgame unlock requirements.",
        url=f"/{SLUG}/tier-list/",
        og_image=f"/assets/{SLUG}/icons/destoroyah-final-form.webp",
        data_format="tier",
        body_classes="ka-theme ka-guide",
        extra_css=[f"/assets/{SLUG}/theme.css"],
        main_html=main_html,
        json_lds=[bc_ld, faq_ld],
        include_adsense=True,
    )


def build_cells_page(pages_data: dict, roster_data: dict, updates: list[dict]) -> str:
    bc_html, bc_ld = build_breadcrumb(pages_data, "Cells & Leveling", f"/{SLUG}/cells-and-leveling/")
    page_meta = next(p for p in pages_data["pages"] if p["slug"] == "cells-and-leveling")
    by_id = {k["id"]: k for k in roster_data["kaiju"]}

    quests_img = img_tag(
        f"/assets/{SLUG}/frames/daily-quests-hud.webp",
        "Kaiju Alpha gameplay screen showing the Daily Quests panel on the right, bottom level progress bar, and skills 1 through 5",
        eager=True,
    )
    sp_img = img_tag(
        f"/assets/{SLUG}/frames/skill-points-ui.webp",
        "Kaiju Alpha Skill Points upgrade screen displaying four stat bars with plus and minus controls and a 20-point base cap note",
        eager=False,
    )
    combat_img = img_tag(
        f"/assets/{SLUG}/frames/endgame-combat-hud.webp",
        "Kaiju Alpha combat scene showing a large red spear, nearby kaiju, and status icons along the left edge",
        eager=False,
    )

    grinder_ids = ["biollante", "shin-godzilla", "godzilla-1954", "space-godzilla"]
    grinder_cards = []
    for gid in grinder_ids:
        k = by_id[gid]
        grinder_cards.append(
            f'<div class="ka-profile-card">'
            f'{img_tag(k["icon"], k["name"] + " icon", eager=False)}'
            f'<div class="ka-profile-body">'
            f'<h3><a href="/kaiju-alpha/tier-list/#kaiju-{k["id"]}">{html.escape(k["name"])}</a></h3>'
            f'<p><strong>{html.escape(k["cost_display"])}</strong> &middot; {html.escape(k["best_role"])}</p>'
            f'<p>{html.escape(k["summary"])}</p>'
            f'</div></div>'
        )

    faq_items = [
        {
            "q": "What is the fastest way to get Cells in Kaiju Alpha?",
            "a": "Join a high-population server and hit multiple fighting kaiju with AoE or beam attacks to stack assist rewards, while completing Daily Quests and redeeming active Cell boost codes.",
        },
        {
            "q": "Can you reset Skill Points in Kaiju Alpha?",
            "a": "Yes. You can retract and reallocate your Skill Points between Charge, Regeneration, Damage, and Speed at any time from the Skill Points menu.",
        },
        {
            "q": "How do you level a kaiju past Level 100?",
            "a": "Use Cells to Limit Break the kaiju, raising its level cap from 100 to 200. Past Level 100, every 5 levels still awards 1 Skill Point until all four stats are maxed.",
        },
    ]
    faq_html, faq_ld = build_faq_section(faq_items, "Cells & Leveling FAQ")

    main_html = f"""{bc_html}
<article class="ka-article">
  <h1>Kaiju Alpha Cells Farming, Leveling &amp; Skill Points Guide</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; Updated {html.escape(pages_data['updated'])} &middot; Beginner to Level 200 Route</p>

  <div class="ka-callout">
    <p><strong>First 30 Minutes Plan:</strong></p>
    <ol class="ka-steps">
      <li><strong>Join a full server</strong> with a free starter (Godzilla 1954 or Junior).</li>
      <li><strong>Clear Daily Quests</strong> (building sweeps and timed survival) for early XP.</li>
      <li><strong>Tag brawls for assists</strong>—multi-target damage outpays slow 1v1 duels.</li>
      <li><strong>Unlock Shin Godzilla (13.75k) or Biollante (50k)</strong> for fast AoE farming.</li>
      <li><strong>Redeem playtime codes</strong> at 30 and 60 minutes via main-menu Options.</li>
      <li><strong>Invest Skill Points</strong> into Damage and Charge every 5 levels.</li>
    </ol>
  </div>

  <h2 id="cells-farming">Fastest Ways to Farm Cells &amp; EXP</h2>
  <nav class="ka-toc" aria-label="On this page">
    <a href="#cells-farming">Fast Cell Farming</a>
    <a href="#best-grinders">Best Grinding Kaiju</a>
    <a href="#skill-points">Skill Points &amp; Limit Break</a>
    <a href="#controls">Controls Reference</a>
  </nav>
  <figure class="ka-figure">
    {quests_img}
    <figcaption>Check the Daily Quests tracker on the right side of the HUD while demolishing city blocks and tagging nearby brawls to stack early XP.</figcaption>
  </figure>
  <p>Cells are the core currency used to unlock non-gamepass kaiju and Limit Break characters to Level 200. Payouts come from three actions: destroying city buildings, dealing damage to players, and scoring player kills or assists.</p>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Method</th><th>Best When</th><th>How to Execute</th></tr></thead>
      <tbody>
        <tr><td><strong>Crowded Server Assist Tagging</strong></td><td>You own any AoE or beam kaiju</td><td>Join near-full servers, wait for a central brawl, sweep wide attacks across 3+ kaiju, then disengage to stay alive while assists pay out.</td></tr>
        <tr><td><strong>Daily Quests + Building Sweeps</strong></td><td>Fresh account / low-level prereq kaiju</td><td>Combine city destruction quests with beam/melee damage quests so building sweeps fund your first 50,000 Cells without feeding endgame players.</td></tr>
        <tr><td><strong>Double Weekend &amp; Code Boosts</strong></td><td>Grinding 100-kill or Lv.100 prereqs</td><td>Save multi-hour EXP and Cell boosts (such as 1MILLIONMEMBERS) for heavy prerequisites like Destoroyah Aggregate, Heisei Godzilla, or Godzilla 2019.</td></tr>
      </tbody>
    </table>
  </div>

  <h2 id="best-grinders">Best Starter &amp; Grinding Kaiju</h2>
  <p>Cheaper kaiju need less XP per level, making early milestones fast before you pivot into high-output AoE farmers:</p>
  <div class="ka-profile-grid">{''.join(grinder_cards)}</div>

  <figure class="ka-figure">
    {combat_img}
    <figcaption>Open coastal brawls are where wide-radius attacks can tag multiple opponents before disengaging.</figcaption>
  </figure>

  <h2 id="skill-points">Skill Points &amp; Level 200 Limit Break</h2>
  <p>Every 5 levels awards 1 Skill Point (20 points at Level 100). Spending Cells to <strong>Limit Break</strong> lifts the cap to Level 200 and continues awarding 1 Skill Point every 5 levels so a Level 200 kaiju can max every stat bar. Points can be retracted and reassigned anytime.</p>
  <figure class="ka-figure">
    {sp_img}
    <figcaption>The Skill Points panel upgrades Charge, Regeneration, Damage, and Speed using the plus and minus controls, with full free respecs.</figcaption>
  </figure>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Playstyle</th><th>Priority Order (Level 1-100)</th><th>Why It Works</th></tr></thead>
      <tbody>
        <tr><td><strong>Cells &amp; XP Farming (Biollante / Shin)</strong></td><td>Damage &rarr; Charge &rarr; Regeneration &rarr; Speed</td><td>Higher Damage and faster Energy Charge maximize beam and AoE uptime during crowded fights.</td></tr>
        <tr><td><strong>PvP Brawlers (Destoroyah / Burning)</strong></td><td>Damage &rarr; Regeneration &rarr; Speed &rarr; Charge</td><td>Sustained trades and quick gap-closing matter more than spamming long-cooldown beams.</td></tr>
        <tr><td><strong>Aerial Skirmishers (Monster Zero / SpaceG)</strong></td><td>Speed &rarr; Charge &rarr; Damage &rarr; Regeneration</td><td>Controls engagement distance and lets you escape grounded burst combos cleanly.</td></tr>
      </tbody>
    </table>
  </div>

  <h2 id="controls">Controls Reference (PC &amp; Mobile)</h2>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Input (PC)</th><th>Action</th><th>Combat Rule</th></tr></thead>
      <tbody>
        <tr><td><strong>1, 2, 3, 4</strong></td><td>Skills / Attacks 1 through 4</td><td>Tap on-screen bottom buttons on mobile; combine short cooldown melee before beam finishers.</td></tr>
        <tr><td><strong>5</strong></td><td>Ultimate Ability / Special</td><td>High energy drain or gauge requirement (for example, Ultima's 200-gauge Red Mist storm or SpaceG's Crystal Garden swap).</td></tr>
        <tr><td><strong>R / T</strong></td><td>Roar 1 (Stationary) / Roar 2 (Moving)</td><td><strong>Attacks are locked during a roar animation</strong>—avoid roaring mid-duel.</td></tr>
        <tr><td><strong>F</strong></td><td>Block</td><td>Mitigates telegraphed burst hits when you cannot sprint or fly out of range.</td></tr>
      </tbody>
    </table>
  </div>

  {faq_html}
  {build_related(pages_data, page_meta['related'])}
</article>"""

    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Kaiju Alpha Cells Farming, Leveling & Skill Points",
        description="Learn how to farm Cells and XP fast in Kaiju Alpha: assist-tagging strategy, Biollante grinding, Level 200 Limit Break Skill Points builds, and combat controls.",
        url=f"/{SLUG}/cells-and-leveling/",
        og_image=f"/assets/{SLUG}/frames/daily-quests-hud.webp",
        data_format="beginner",
        body_classes="ka-theme ka-guide",
        extra_css=[f"/assets/{SLUG}/theme.css"],
        main_html=main_html,
        json_lds=[bc_ld, faq_ld],
        include_adsense=True,
    )


def build_unlocks_page(pages_data: dict, roster_data: dict, updates: list[dict]) -> str:
    bc_html, bc_ld = build_breadcrumb(pages_data, "Unlocks & Locations", f"/{SLUG}/unlocks-and-locations/")
    page_meta = next(p for p in pages_data["pages"] if p["slug"] == "unlocks-and-locations")
    by_id = {k["id"]: k for k in roster_data["kaiju"]}

    desert_img = img_tag(
        f"/assets/{SLUG}/frames/desert-skull-route.webp",
        "Flying kaiju patrolling the Desert stone arch landmark during a Monster Zero skull location run in Kaiju Alpha",
        eager=True,
    )
    shore_img = img_tag(
        f"/assets/{SLUG}/frames/secret-sign-volcano.webp",
        "Mothra hovering over the Volcano Island shoreline with a wooden left-pointing directional sign visible on the sandy ridge beside the water",
        eager=False,
    )
    arena_img = img_tag(
        f"/assets/{SLUG}/frames/secret-arena-island.webp",
        "Secret Arena Island showing two giant kaiju statues overlooking a stone battle platform with two smaller statues flanking the entrance",
        eager=False,
    )

    unlock_rows_data = [
        ("destoroyah-final-form", "1,500,000 Cells", "Lv.100 Destoroyah Aggregate (100 kills) + Lv.100 Destoroyah Flying Form (100 kills)"),
        ("godzilla-ultima", "2,000,000 Cells", "Lv.100 & 100 kills each on Aquatilis, Amphibia, Terrestris, Jet Jaguar Beta + 10 Archetypes"),
        ("space-godzilla", "500,000 Cells", "Lv.100 Heisei Godzilla + Lv.75 Biollante + Lv.25 Godzilla Junior"),
        ("heisei-godzilla", "655,000 Cells", "Lv.100 Godzilla Junior + 15 Heisei Godzilla kills"),
        ("monster-zero", "400,000 Cells", "Lv.100 Godzilla 2019 (plus community-reported Monster Zero skull collection across 10 spawn landmarks)"),
        ("mechagodzilla-2021", "350,000 Cells", "Lv.45 Godzilla 2021 (25 kills) + Lv.45 Kong 2021 (25 kills)"),
        ("shimo", "300,000 Cells", "Lv.50 Skar King + Lv.50 Suko"),
        ("godzilla-2019", "150,000 Cells", "Lv.50 Godzilla 2014 + 50 kills"),
        ("godzilla-minus-one", "55,500 Cells", "Lv.100 Godzilla 1954 + 20 kills"),
        ("godzilla-in-hell", "Event Exclusive", "Halloween 2026 Battlepass Level 100 (Shin Eva Godzilla cost 3,000 Event Tokens)"),
    ]
    u_rows = []
    for kid, cost, req in unlock_rows_data:
        k = by_id[kid]
        u_rows.append(
            f'<tr>'
            f'<td><div class="ka-entity-cell">{img_tag(k["icon"], "", css_class="ka-cell-icon", eager=False)}'
            f'<a href="/kaiju-alpha/tier-list/#kaiju-{k["id"]}"><strong>{html.escape(k["name"])}</strong></a></div></td>'
            f'<td>{html.escape(cost)}</td>'
            f'<td>{html.escape(req)}</td>'
            f'</tr>'
        )

    faq_items = [
        {
            "q": "How many Monster Zero skull spawn spots exist on the map?",
            "a": "Community-reported maps track 10 recurring landmark spawn spots across coastal, city, and desert zones. If a server only spawns one active skull at a time, running a flying loop and server hopping is the fastest way to check landmarks; confirm exact skull pickup counts on your in-game Monster Zero unlock panel alongside Level 100 Godzilla 2019 and 400,000 Cells.",
        },
        {
            "q": "How many Archetypes do you need for Godzilla Ultima?",
            "a": "Community Wiki records list 10 Archetypes alongside 2,000,000 Cells and Level 100 plus 100 kills on Godzilla Aquatilis, Godzilla Amphibia, Godzilla Terrestris, and Jet Jaguar Beta.",
        },
        {
            "q": "Does Secret Arena Island unlock a secret kaiju?",
            "a": "As of the pre-December 3 build, Secret Arena Island has no confirmed exclusive unlock or drop mechanic; it serves as a hidden scenic arena featuring two giant statues and a central stone platform.",
        },
    ]
    faq_html, faq_ld = build_faq_section(faq_items, "Unlocks & Locations FAQ")

    main_html = f"""{bc_html}
<article class="ka-article">
  <h1>Kaiju Alpha Unlocks, Monster Zero Skulls &amp; Archetype Locations</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; Updated {html.escape(pages_data['updated'])} &middot; Endgame Chains &amp; Map Landmarks</p>

  <div class="ka-callout">
    <p><strong>Quick Route:</strong> Fly Showa Rodan or Mothra across coastal peaks, Hong Kong ridges, and the Desert arch, then server-hop after each skull or Archetype pickup. Reach Secret Arena Island by flying straight past the Volcano Island directional sign.</p>
  </div>

  <figure class="ka-figure">
    {desert_img}
    <figcaption>Aerial sweep over the Desert stone arch landmark during a Monster Zero skull run.</figcaption>
  </figure>

  <h2 id="endgame-unlocks">Endgame Kaiju Unlock Requirements</h2>
  <nav class="ka-toc" aria-label="On this page">
    <a href="#endgame-unlocks">Endgame Unlock Table</a>
    <a href="#monster-zero-skulls">Monster Zero Skulls</a>
    <a href="#ultima-archetypes">Ultima Archetypes</a>
    <a href="#secret-arena-island">Secret Arena Island</a>
  </nav>
  <p>Plan prerequisite chains before spending Cells so you avoid leveling dead-end picks. Space Godzilla and Shimo provide the fastest endgame payoff per hour, while Destoroyah Final Form and Godzilla Ultima require multi-character Level 100 and 100-kill grinds.</p>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Kaiju</th><th>Cell / Event Cost</th><th>Prerequisites (Community-Reported)</th></tr></thead>
      <tbody>{''.join(u_rows)}</tbody>
    </table>
  </div>

  <h2 id="monster-zero-skulls">Monster Zero Skull Spawn Landmarks &amp; Server Hopping</h2>
  <p>Community Wiki entries list <strong>400,000 Cells</strong> and <strong>Level 100 Godzilla 2019</strong> for <strong>Monster Zero (King Ghidorah)</strong>, while community-reported landmark routes also track <strong>10 recurring skull spawn spots</strong> across coastal ruins, Hong Kong mountain ridges, and desert stone arches (10 is the count of recurring spawn landmarks rather than a confirmed 10-skull pickup total—verify the live requirement on your in-game unlock panel when the server reopens).</p>
  <ol class="ka-steps">
    <li><strong>Pick a cheap fast flier:</strong> Showa Rodan (2,250 Cells) or Showa Mothra (3,500 Cells) lets you sweep elevated terrain and islands without getting bogged down in ground PvP.</li>
    <li><strong>Run a fixed landmark loop:</strong> Sweep high-visibility spots in one clockwise loop—start near coastal ruins and city peaks, cross the central wasteland, and finish over the Desert stone arch.</li>
    <li><strong>Hop servers after checking spots:</strong> When only one skull spawns per server, switching to a fresh low-population lobby lets you re-check landmarks faster than waiting on a timer.</li>
    <li><strong>Finish Godzilla 2019 in parallel:</strong> Use Double EXP weekends or code boosts on Godzilla 2014 (Lv.50 + 50 kills) and Godzilla 2019 (Lv.100) so prerequisite levels are ready.</li>
  </ol>

  <h2 id="ultima-archetypes">Godzilla Ultima Archetype Requirements</h2>
  <p><strong>Godzilla Ultima</strong> carries the steepest grind in Kaiju Alpha: <strong>2,000,000 Cells</strong>, <strong>10 Archetypes</strong>, and four separate Level 100 + 100-kill prerequisites (Godzilla Aquatilis, Godzilla Amphibia, Godzilla Terrestris, and Jet Jaguar Beta).</p>
  <ol class="ka-steps">
    <li><strong>Collect Archetypes on quiet servers:</strong> Fly between map landmarks using the same server-hop pattern as Monster Zero skulls to avoid getting ambushed while exploring.</li>
    <li><strong>Batch your 100-kill grinds in crowded lobbies:</strong> Tag low-health targets during central brawls with Aquatilis, Amphibia, Terrestris, and Jet Jaguar Beta to secure finishing blows efficiently.</li>
    <li><strong>Farm the 2,000,000 Cells with Biollante or Space Godzilla:</strong> Do not grind raw Cells on low-damage prerequisite forms once their 100 kills and Level 100 caps are done.</li>
  </ol>

  <h2 id="secret-arena-island">Secret Arena Island Location</h2>
  <p><strong>Secret Arena Island</strong> is a hidden landmark located off the main map past Volcano Island. While it has no confirmed exclusive unlock drop yet, players visit it for private 1v1 duels and map exploration.</p>
  <ol class="ka-steps">
    <li><strong>Spawn a flying kaiju</strong> (Mothra or Rodan) so you can cross long stretches of open ocean quickly.</li>
    <li><strong>Travel to Volcano Island</strong> and locate the directional sign near the shore pointing out toward the sea horizon.</li>
    <li><strong>Fly straight along the sign heading</strong> across the water until the stone arena platform and twin giant statues render ahead.</li>
  </ol>
  <figure class="ka-figure">
    {shore_img}
    <figcaption>Locate the wooden left-pointing directional sign along the Volcano Island shoreline and fly out along that heading across open water.</figcaption>
  </figure>
  <figure class="ka-figure">
    {arena_img}
    <figcaption>Secret Arena Island features an open combat platform flanked by twin giant statues with two smaller statues guarding the entrance.</figcaption>
  </figure>

  {faq_html}
  {build_related(pages_data, page_meta['related'])}
</article>"""

    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Kaiju Alpha Unlocks, Monster Zero Skulls & Archetypes",
        description="Full Kaiju Alpha unlock requirements for Destoroyah, Godzilla Ultima, Space Godzilla, and Monster Zero—plus skull server-hopping routes and Secret Arena Island.",
        url=f"/{SLUG}/unlocks-and-locations/",
        og_image=f"/assets/{SLUG}/frames/secret-arena-island.webp",
        data_format="location",
        body_classes="ka-theme ka-guide",
        extra_css=[f"/assets/{SLUG}/theme.css"],
        main_html=main_html,
        json_lds=[bc_ld, faq_ld],
        include_adsense=True,
    )


def build_about_page(pages_data: dict, roster_data: dict, updates: list[dict]) -> str:
    main_html = f"""<article class="ka-article">
  <h1>About the Kaiju Alpha Guide Hub</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; Updated {html.escape(pages_data['updated'])}</p>
  <p>This Kaiju Alpha hub on {html.escape(pages_data['site_name'])} is an unofficial fan reference built to track active code status, fake-server warnings, community tier lists, Cell farming strategies, Skill Points builds, and endgame unlock chains for the Roblox game Kaiju Alpha.</p>
  <h2>Editorial Independence</h2>
  <p>We are not affiliated with, endorsed by, or sponsored by SULU OPPA (formerly SULU KAKA), Toho Company Ltd., Legendary Entertainment, or Roblox Corporation. All kaiju names, models, and trademarks belong to their respective owners.</p>
  <h2>How Information Is Compiled</h2>
  <ul>
    <li><strong>Official Roblox Group Verification:</strong> Group ownership, verification badges, and member counts are checked directly against Roblox public APIs to separate the official blue-verified SULU OPPA group from unofficial reuploads like MSEGI and SEJME.</li>
    <li><strong>Roster Data &amp; Rankings:</strong> Cell costs, base-to-max HP, flight flags, and unlock prerequisites across {len(roster_data['kaiju'])} featured kaiju are compiled from community Wiki records, developer patch notes, and gameplay footage. Entries awaiting official confirmation are labeled Unverified rather than estimated.</li>
    <li><strong>Regular Status Reviews:</strong> Code entries carry explicit review dates so expired promotions or server lockouts are flagged promptly.</li>
  </ul>
  <h2>Hub Coverage &amp; Corrections</h2>
  <p>This hub covers <a href="/kaiju-alpha/codes/">Codes</a>, <a href="/kaiju-alpha/tier-list/">Tier List</a>, <a href="/kaiju-alpha/cells-and-leveling/">Cells &amp; Leveling</a>, and <a href="/kaiju-alpha/unlocks-and-locations/">Unlocks &amp; Locations</a>. To report a reopening date, new code, or balance change, reach our team on the <a href="/kaiju-alpha/contact/">Contact page</a>.</p>
</article>"""
    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="About the Kaiju Alpha Guide Hub",
        description="Learn how MonsterSurvivors.plus compiles Kaiju Alpha codes, server verification alerts, community tier lists, and unlock guides.",
        url=f"/{SLUG}/about/",
        og_image=f"/assets/{SLUG}/promo/hero.webp",
        data_format="other",
        body_classes="ka-theme ka-guide",
        extra_css=[f"/assets/{SLUG}/theme.css"],
        main_html=main_html,
        json_lds=[],
        include_adsense=False,
    )


def build_contact_page(pages_data: dict, updates: list[dict]) -> str:
    email = pages_data["contact_email"]
    main_html = f"""<article class="ka-article">
  <h1>Contact the Kaiju Alpha Guide Team</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; Updated {html.escape(pages_data['updated'])}</p>
  <p>Email our editorial team at <a href="mailto:{html.escape(email)}">{html.escape(email)}</a> to report new Kaiju Alpha reopening links, code changes, or stat updates.</p>
  <h2>Topics We Handle</h2>
  <ul>
    <li>Official SULU OPPA server reopening confirmation and verified new Roblox place links.</li>
    <li>Newly released or expired Kaiju Alpha promo codes and playtime requirements.</li>
    <li>Balance patches affecting Destoroyah Final Form, Godzilla Ultima, Space Godzilla, Shimo, Monster Zero, or Biollante.</li>
    <li>Updated Monster Zero skull or Archetype spawn spots after a map revamp.</li>
    <li>Screenshot attribution or copyright inquiries.</li>
  </ul>
  <p>As an unofficial fan guide, we cannot restore Roblox accounts, refund Robux spent on clone servers, or modify in-game progress. For account or moderation help, contact SULU OPPA or Roblox Support directly.</p>
</article>"""
    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Contact the Kaiju Alpha Guide Team",
        description="Contact MonsterSurvivors.plus to report Kaiju Alpha reopening updates, code expirations, tier list balance changes, or corrections.",
        url=f"/{SLUG}/contact/",
        og_image=f"/assets/{SLUG}/promo/hero.webp",
        data_format="other",
        body_classes="ka-theme ka-guide",
        extra_css=[f"/assets/{SLUG}/theme.css"],
        main_html=main_html,
        json_lds=[],
        include_adsense=False,
    )


def run_self_tests(pages_data: dict, codes_data: dict, roster_data: dict) -> None:
    """Explicit runtime assertions covering 0/1/2/3 codes, single expiry, review_by, and live-flag off."""
    def make_code(name: str, added: str = "2026-12-10", expires_at=None, review_by="2026-12-25"):
        return {
            "code": name,
            "reward_summary": "10x Levels",
            "levels_bonus": 10,
            "cells_bonus": 0,
            "boost_hours": 0,
            "requirement": f"Play 15m for {name}",
            "added": added,
            "expires_at": expires_at,
            "review_by": review_by,
        }

    # 1. Historical replay before codes added -> 0 active codes + zero stale code names in FAQ/JSON-LD
    act_hist, exp_hist, rev_hist = filter_active_codes(codes_data, parse_iso("2026-11-01T00:00:00Z"))
    if len(act_hist) != 0:
        raise RuntimeError(f"Historical replay test failed: expected 0, got {len(act_hist)}")
    zero_codes_html = build_codes_page(pages_data, codes_data, act_hist, exp_hist, rev_hist, dynamic_updates(pages_data, act_hist, len(roster_data["kaiju"])))
    for c in codes_data.get("active_codes", []):
        if c["code"] in zero_codes_html:
            raise RuntimeError(f"Stale code {c['code']} leaked into 0-code page/FAQ HTML")

    # 2. Single active code -> singular grammar, no "Both", no removed code leaked
    one_data = dict(codes_data, active_codes=[make_code("SOLOCODE1")])
    act_1, exp_1, rev_1 = filter_active_codes(one_data, parse_iso("2026-12-18T12:00:00Z"))
    if len(act_1) != 1:
        raise RuntimeError(f"1-code test failed: got {len(act_1)}")
    hub_1 = build_hub_page(pages_data, one_data, roster_data, act_1, rev_1, dynamic_updates(pages_data, act_1, len(roster_data["kaiju"])))
    codes_1 = build_codes_page(pages_data, one_data, act_1, exp_1, rev_1, dynamic_updates(pages_data, act_1, len(roster_data["kaiju"])))
    if "1 codes" in hub_1 or "1 last-tracked codes" in hub_1 or "Both require" in hub_1:
        raise RuntimeError("1-code singular grammar regression in Hub HTML/meta/JSON-LD")
    if "1 last-tracked level &amp; Cell codes" in codes_1 or "1 last-tracked codes" in codes_1 or "1 codes" in codes_1:
        raise RuntimeError("1-code singular grammar regression in Codes HTML/meta/OG")
    if "SOLOCODE1" not in codes_1 or "1MILLIONMEMBERS" in codes_1 or "NOLIMITTOTHELARVA" in codes_1:
        raise RuntimeError("1-code Codes FAQ failed to render dynamically or leaked stale code names")

    # 3. 3 active codes + single expires_at -> exactly 2 remain active, 1 moves to expired
    three_data = dict(codes_data, active_codes=[
        make_code("CODE_A"),
        make_code("CODE_B"),
        make_code("CODE_EXP", expires_at="2026-12-17T00:00:00Z"),
    ])
    act_3, exp_3, _ = filter_active_codes(three_data, parse_iso("2026-12-18T12:00:00Z"))
    if len(act_3) != 2 or not any(e["code"] == "CODE_EXP" for e in exp_3):
        raise RuntimeError(f"3-code single-expiry test failed: active={len(act_3)}")
    all3_act, _, _ = filter_active_codes(three_data, parse_iso("2026-12-16T00:00:00Z"))
    if len(all3_act) != 3:
        raise RuntimeError(f"3-code pre-expiry test failed: expected 3, got {len(all3_act)}")

    # 4. Past review_by -> triggers review_due warning while retaining active fixture count
    rev_fixture = dict(codes_data, active_codes=[make_code("REV_TEST", review_by="2026-12-25")])
    act_rev, _, rev_due = filter_active_codes(rev_fixture, parse_iso("2026-12-28T00:00:00Z"))
    if len(act_rev) != 1 or "2026-12-25" not in rev_due:
        raise RuntimeError(f"Review_by test failed: active={len(act_rev)}, rev_due={rev_due}")

    # 5. code_system_live = False -> 0 active codes + fallback copy + zero stale code leakage
    off_data = dict(codes_data, code_system_live=False)
    act_off, exp_off, rev_off = filter_active_codes(off_data, parse_iso("2026-12-18T12:00:00Z"))
    if len(act_off) != 0:
        raise RuntimeError(f"code_system_live=False test failed: got {len(act_off)}")
    off_html = build_codes_page(pages_data, off_data, act_off, exp_off, rev_off, dynamic_updates(pages_data, act_off, len(roster_data["kaiju"])))
    if "No active codes are currently listed" not in off_html:
        raise RuntimeError("Zero-active-codes HTML fallback text missing")
    for c in codes_data.get("active_codes", []):
        if c["code"] in off_html:
            raise RuntimeError(f"Stale code {c['code']} leaked when code_system_live=False")

    # 6. Roster count single-source integrity
    if len(roster_data["kaiju"]) < 10:
        raise RuntimeError("Tier list roster must have at least 10 kaiju")
    print("SELF_TEST: PASS (0/1/2/3 codes, single expiry, review_by alert, live=False, zero FAQ/JSON-LD leak, roster integrity)")


def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", default=None, help="ISO timestamp for code filtering")
    ap.add_argument("--as-of-updated", action="store_true", help="Anchor clock to data updated date (CI zero-drift)")
    ap.add_argument("--self-test", action="store_true", help="Run 3-tier memory regression tests")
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
        HUB_DIR / "tier-list" / "index.html": build_tier_list_page(pages_data, roster_data, updates),
        HUB_DIR / "cells-and-leveling" / "index.html": build_cells_page(pages_data, roster_data, updates),
        HUB_DIR / "unlocks-and-locations" / "index.html": build_unlocks_page(pages_data, roster_data, updates),
        HUB_DIR / "about" / "index.html": build_about_page(pages_data, roster_data, updates),
        HUB_DIR / "contact" / "index.html": build_contact_page(pages_data, updates),
    }

    for out_path, content in outputs.items():
        write_lf(out_path, content)
        print(f"WROTE {out_path.relative_to(ROOT).as_posix()} ({len(content)} chars)")


if __name__ == "__main__":
    main()
