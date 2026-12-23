#!/usr/bin/env python3
"""Data-driven static generator for the Kaiju Alpha GAME_HUB on monstersurvivors.plus (stdlib-only)."""
import argparse
import datetime as dt
import hashlib
import html
import json
import struct
from pathlib import Path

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
    expired = list(codes_data.get("expired_codes", []))
    review_due = []
    if not codes_data.get("code_system_live", True):
        return [], expired, []
    for item in codes_data.get("active_codes", []):
        added = item.get("added")
        if added and parse_iso(added) > as_of:
            continue
        exp = item.get("expires_at")
        if exp and parse_iso(exp) <= as_of:
            expired.insert(0, {
                "code": item["code"],
                "previous_reward": item["reward_summary"],
                "previous_reward_es": item.get("reward_summary_es", item["reward_summary"]),
                "previous_reward_pt": item.get("reward_summary_pt", item["reward_summary"]),
                "status": "Expired",
                "status_es": "Caducado",
                "status_pt": "Expirado",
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


def dynamic_updates(pages_data: dict, codes_data: dict, active_codes: list[dict], roster_count: int) -> list[dict]:
    if len(active_codes) == 1:
        code_title = "Update 58 Codes Check: 1 Tracked Working Code (EN / ES / PT)"
    elif active_codes:
        code_title = f"Update 58 Codes Check: {len(active_codes)} Working Codes & Playtime Gates"
    else:
        code_title = "Update 58 Codes Check: 0 Active Codes Currently Listed"
    return [
        {"date": codes_data["updated"], "title": code_title, "url": f"/{SLUG}/codes/"},
        {"date": pages_data["updated"], "title": "Tiamat Boss Fight Guide (84,000 HP, Lobby Entry & Interrupt Loop)", "url": f"/{SLUG}/boss-guide/"},
        {"date": pages_data["updated"], "title": "Update Schedule, Patch 58 Full Changelog & Update 59 Leaks", "url": f"/{SLUG}/updates-and-schedule/"},
        {"date": pages_data["updated"], "title": f"Community Tier List Updated to {roster_count} Kaiju (Godzilla 2024 Added)", "url": f"/{SLUG}/tier-list/"},
    ]


def dynamic_hub_faq(active_codes: list[dict], codes_data: dict, roster_count: int) -> list[dict]:
    if len(active_codes) == 1:
        c = active_codes[0]
        q_codes_a = (
            f"1 tracked code is currently listed as of {codes_data['updated']}: {c['code']} ({c['requirement']}). "
            f"Redeem it from the main-menu OPTION > SETTINGS panel inside the official Place 127403135954624 server."
        )
    elif active_codes:
        names = ", ".join(c["code"] for c in active_codes)
        q_codes_a = (
            f"{len(active_codes)} tracked codes are listed as of {codes_data['updated']}: {names}. "
            f"Redeem them via main-menu OPTION > SETTINGS inside the verified SULU OPPA server (Place 127403135954624)."
        )
    else:
        q_codes_a = f"No active codes are currently listed as of {codes_data['updated']}. Check the Codes page for newly released Update 58 promotions."
    return [
        {
            "q": "What happened to Kaiju Alpha on Roblox?",
            "a": "On December 3, 2026, the original Kaiju Alpha experience was set to private during a community-reported Toho DMCA takedown wave. It reopened on December 20, 2026 on Place 127403135954624 with Update 58 (community records note that most saves carried over, though some Level 100–199 slots saw level rollbacks). Public unauthenticated checks on December 23 returned Title-Unavailable / content-restricted, so check live access while logged into Roblox.",
            "link_label": "See full timeline & official vs clone check",
            "link_url": f"/{SLUG}/#what-happened",
        },
        {
            "q": "Does Kaiju Alpha have an update schedule?",
            "a": "No. SULU OPPA does not follow a fixed weekly release calendar; updates drop when ready (often on weekends or milestone dates) and overwrite the official Roblox game description. The latest recorded build is Update 58 (December 20, 2026).",
            "link_label": "Read the Update Schedule & Patch 58 log",
            "link_url": f"/{SLUG}/updates-and-schedule/",
        },
        {
            "q": "How do you fight and beat the Tiamat Boss in Kaiju Alpha?",
            "a": "Click the BOSS (Boss kaiju) button beside SPAWN in the character lobby and hit JOIN. The fight locks you to Godzilla 2024 with unlimited respawns against an 84,000 HP Tiamat—hold the center, use skills 1 and 2, and save 70+ Stamina to leap in with 3 Atomic Leap (30) plus 5 Nuclear Ray (40) during ABSORBING (or walk closer with 40–65 Stamina before firing 5).",
            "link_label": "Open the Tiamat Boss Fight Guide",
            "link_url": f"/{SLUG}/boss-guide/",
        },
        {
            "q": "What Kaiju Alpha codes still work right now?",
            "a": q_codes_a,
            "link_label": "Open the Codes page",
            "link_url": f"/{SLUG}/codes/",
        },
        {
            "q": "What is the strongest kaiju in Kaiju Alpha?",
            "a": f"Across our {roster_count}-kaiju Update 58 community tier list, Destoroyah Final Form leads 1v1 PvP with 8,600 max HP and fast grounded combos, while Godzilla Ultima (up to 9,100 HP) and Space Godzilla dominate ranged beam and trap fights. Update 58's Godzilla 2024 enters S Tier with 5,250 to 7,150 HP and a Level 50 Supercharged form.",
            "link_label": "View the full Kaiju Tier List",
            "link_url": f"/{SLUG}/tier-list/",
        },
        {
            "q": "How do you farm Cells and allocate Skill Points in Update 58?",
            "a": "Join populated servers and tag multi-kaiju brawls with AoE attacks (Biollante or Shin Godzilla) for fast assist payouts. Update 58 expanded Skill Points to 5 stats (Health, Strength, Speed, Regen, Energy, max 10 each) with 40 total points at Level 200 Limit Break.",
            "link_label": "Open the Cells, Leveling & Builds guide",
            "link_url": f"/{SLUG}/cells-and-leveling/",
        },
        {
            "q": "How do you unlock Godzilla 2024 and activate its V Supercharged mode?",
            "a": "Community records list 400,000 Cells plus Level 100 on Godzilla 2014, 2019, and 2021 (50 kills each) and Level 50 Scylla (100 kills) for Godzilla 2024. Once it reaches Level 50, destroy an industrial Thermo Tower and stand near the burning wreckage to absorb Supercharger Energy, then press V with 50 Stamina.",
            "link_label": "See all unlock requirements & Thermo Tower steps",
            "link_url": f"/{SLUG}/unlocks-and-locations/",
        },
    ]


def build_header(pages_data: dict, current_url: str, lang: str = "en") -> str:
    nav_links = []
    for p in pages_data["pages"]:
        if not p.get("nav"):
            continue
        cur = ' aria-current="page"' if p["url"] == current_url else ""
        nav_links.append(f'<a href="{p["url"]}"{cur}>{html.escape(p["short_title"])}</a>')
    if lang == "es":
        sub = "Guía no oficial de Roblox"
        menu_label = "Menú"
        nav_aria = "Navegación de Kaiju Alpha"
    elif lang == "pt-BR":
        sub = "Guia não oficial de Roblox"
        menu_label = "Menu"
        nav_aria = "Navegação de Kaiju Alpha"
    else:
        sub = pages_data["brand_subtitle"]
        menu_label = "Menu"
        nav_aria = "Kaiju Alpha navigation"
    icon_html = img_tag(f"/assets/{SLUG}/promo/icon.webp", "", css_class="ka-brand-icon", eager=True)
    return f"""<header class="ka-header">
  <div class="ka-wrap ka-header-inner">
    <a class="ka-brand" href="{pages_data['hub_url']}">
      {icon_html}
      <span class="ka-brand-text">
        <span class="ka-brand-title">{html.escape(pages_data['game'])}</span>
        <span class="ka-brand-sub">{html.escape(sub)}</span>
      </span>
    </a>
    <button id="ka-menu-btn" class="ka-menu-btn" type="button" aria-expanded="false" aria-controls="ka-nav">{html.escape(menu_label)}</button>
    <nav id="ka-nav" class="ka-nav" aria-label="{html.escape(nav_aria)}">
      {''.join(nav_links)}
    </nav>
  </div>
</header>"""


def build_footer(pages_data: dict, updates: list[dict], lang: str = "en") -> str:
    core_links = "".join(
        f'<li><a href="{p["url"]}">{html.escape(p["short_title"])}</a></li>'
        for p in pages_data["pages"]
        if p.get("footer")
    )
    upd_links = "".join(
        f'<li><a href="{u["url"]}">{html.escape(u["title"])}</a></li>'
        for u in updates
    )
    if lang == "es":
        tagline = "Códigos activos de Update 58, guía del jefe Tiamat, calendario de parches, tier list comunitaria y farmeo de Cells para Kaiju Alpha en Roblox."
        disclaimer = "Guía de fans no oficial alojada en MonsterSurvivors.plus. Sin afiliación con SULU OPPA (SULU KAKA), Toho Company Ltd. ni Roblox Corporation."
        h_core, h_upd, h_off = "Guías Principales", "Actualizaciones Recientes", "Oficial"
        status_txt = "Estado: Update 58 (reabierto 20 dic · revisa acceso oficial)"
        bottom_note = f"&copy; 2026 {html.escape(pages_data['site_name'])} &middot; Guía no oficial de fans"
        info_links = f'<a href="/{SLUG}/about/">Acerca de</a><a href="/{SLUG}/contact/">Contacto</a><a href="/privacy-policy/#{SLUG}">Privacidad</a><a href="/#more-games">Más juegos</a>'
    elif lang == "pt-BR":
        tagline = "Códigos rastreados da Update 58, guia do chefe Tiamat, calendário de atualizações, tier list da comunidade e farm de Cells para Kaiju Alpha no Roblox."
        disclaimer = "Guia não oficial de fãs hospedado em MonsterSurvivors.plus. Sem afiliação com SULU OPPA (SULU KAKA), Toho Company Ltd. ou Roblox Corporation."
        h_core, h_upd, h_off = "Guias Principais", "Atualizações Recentes", "Oficial"
        status_txt = "Status: Update 58 (reabriu 20 dez · confira acesso oficial)"
        bottom_note = f"&copy; 2026 {html.escape(pages_data['site_name'])} &middot; Guia não oficial de fãs"
        info_links = f'<a href="/{SLUG}/about/">Sobre</a><a href="/{SLUG}/contact/">Contato</a><a href="/privacy-policy/#{SLUG}">Privacidade</a><a href="/#more-games">Mais jogos</a>'
    else:
        tagline = pages_data["footer"]["tagline"]
        disclaimer = pages_data["footer"]["disclaimer"]
        h_core, h_upd, h_off = "Core Guides", "Recent Updates", "Official"
        status_txt = f"Status: {pages_data['version_label']}"
        bottom_note = f"&copy; 2026 {html.escape(pages_data['site_name'])} &middot; Unofficial Fan Guide"
        info_links = f'<a href="/{SLUG}/about/">About</a><a href="/{SLUG}/contact/">Contact</a><a href="/privacy-policy/#{SLUG}">Privacy</a><a href="/#more-games">More games</a>'
    return f"""<footer class="site-footer" data-reg="ka">
  <div class="ka-wrap">
    <div class="ka-footer-grid">
      <div class="ka-footer-col">
        <h3>{html.escape(pages_data['game'])}</h3>
        <p>{html.escape(tagline)}</p>
        <p class="ka-footer-note">{html.escape(disclaimer)}</p>
      </div>
      <div class="ka-footer-col">
        <h3>{html.escape(h_core)}</h3>
        <ul>{core_links}</ul>
      </div>
      <div class="ka-footer-col">
        <h3>{html.escape(h_upd)}</h3>
        <ul>{upd_links}</ul>
        <p class="ka-footer-note" style="margin-top:0.5rem;">{html.escape(status_txt)}</p>
      </div>
      <div class="ka-footer-col">
        <h3>{html.escape(h_off)}</h3>
        <ul>
          <li><a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">{html.escape(pages_data['official_group_label'])}</a></li>
        </ul>
      </div>
    </div>
    <div class="ka-footer-bottom">
      <span>{bottom_note}</span>
      <div class="ka-footer-info">{info_links}</div>
    </div>
  </div>
</footer>"""


def build_breadcrumb(pages_data: dict, page_title: str, page_url: str, aria_label: str = "Breadcrumb") -> tuple[str, dict]:
    nav_html = (
        f'<nav class="ka-breadcrumb" aria-label="{html.escape(aria_label)}">'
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


def build_lang_switcher(pages_data: dict, current_url: str, label_prefix: str) -> str:
    items = []
    for entry in pages_data.get("codes_hreflang", []):
        if entry["url"] == current_url:
            items.append(f'<span class="ka-lang-current" aria-current="page">{html.escape(entry["label"])}</span>')
        else:
            items.append(f'<a href="{entry["url"]}" hreflang="{html.escape(entry["lang"])}">{html.escape(entry["label"])}</a>')
    return f'<nav class="ka-lang-bar" aria-label="{html.escape(label_prefix)}"><span>{html.escape(label_prefix)}:</span>{"".join(items)}</nav>'


def build_related(pages_data: dict, related_urls: list[str], heading: str = "Next Steps in Kaiju Alpha", aria_label: str = "Related guides") -> str:
    by_url = {p["url"]: p for p in pages_data["pages"]}
    cards = []
    for u in related_urls:
        p = by_url.get(u)
        if not p:
            continue
        label = p.get("card_title") or (f"{pages_data['game']} Guide Hub" if u == pages_data["hub_url"] else p["short_title"])
        thumb = img_tag(p["thumb"], "", eager=False)
        cards.append(f'<a class="ka-related-card" href="{u}">{thumb}<span>{html.escape(label)}</span></a>')
    return f"""<section class="ka-related" aria-label="{html.escape(aria_label)}">
  <h2>{html.escape(heading)}</h2>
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
    lang: str = "en",
    hreflang_group: list[dict] | None = None,
) -> str:
    canonical = f"https://monstersurvivors.plus{url}"
    og_abs = f"https://monstersurvivors.plus{og_image}"
    css_tags = [f'  <link rel="stylesheet" href="{asset_ver(c)}">' for c in extra_css]
    hreflang_tags = []
    if hreflang_group:
        for h in hreflang_group:
            hreflang_tags.append(
                f'  <link rel="alternate" hreflang="{html.escape(h["lang"])}" href="https://monstersurvivors.plus{h["url"]}">'
            )
        default_url = next((h["url"] for h in hreflang_group if h["lang"] == "en"), hreflang_group[0]["url"])
        hreflang_tags.append(
            f'  <link rel="alternate" hreflang="x-default" href="https://monstersurvivors.plus{default_url}">'
        )
    hreflang_block = ("\n".join(hreflang_tags) + "\n") if hreflang_tags else ""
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
    skip_label = "Ir al contenido principal" if lang == "es" else ("Pular para o conteúdo principal" if lang == "pt-BR" else "Skip to main content")
    js_src = asset_ver(f"/assets/{SLUG}/hub.js")
    doc = f"""<!DOCTYPE html>
<html lang="{html.escape(lang)}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}">
  <link rel="canonical" href="{canonical}">
{hreflang_block}  <meta property="og:type" content="website">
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
  <a class="ka-skip" href="#main-content">{html.escape(skip_label)}</a>
  {build_header(pages_data, url, lang=lang)}
  <main id="main-content" class="ka-main">
    <div class="ka-wrap">
      {main_html}
    </div>
  </main>
  {build_footer(pages_data, updates, lang=lang)}
  <script src="{js_src}" defer></script>
</body>
</html>
"""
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
        codes_preview_table = '<p>No active Kaiju Alpha codes are currently listed. Check the <a href="/kaiju-alpha/codes/">Codes page</a> for newly announced Update 58 drops.</p>'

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
      <span class="ka-pill ka-pill-live">Update 58 (Dec 23 Access Check)</span>
      <span class="ka-pill">Updated {html.escape(pages_data['updated'])}</span>
      <span class="ka-pill">Unofficial</span>
    </div>
    <p class="ka-hero-lead">Tracked Update 58 codes (EN / ES / PT), Tiamat Boss Fight strategy, update schedule &amp; changelog, {len(roster)}-kaiju tier list, 5-stat Skill Points builds, and unlock routes.</p>
    <div class="ka-hero-actions">
      <a class="ka-btn ka-btn-primary" href="/kaiju-alpha/codes/">Check Codes ({len(active_codes)})</a>
      <a class="ka-btn ka-btn-secondary" href="/kaiju-alpha/boss-guide/">Tiamat Boss Guide</a>
    </div>
  </div>
  <figure class="ka-hero-media">{hero_img}</figure>
</section>

<nav class="ka-task-grid" data-hub-entries="true" aria-label="Core Kaiju Alpha tasks">
  {''.join(task_cards)}
</nav>

<section id="what-happened" class="ka-hub-section">
  <h2>What Happened to Kaiju Alpha? Official Status &amp; Timeline (Update 58)</h2>
  <div class="ka-callout">
    <p><strong>Direct Answer ({html.escape(pages_data['updated'])}):</strong> After being set to private on <strong>December 3, 2026</strong> during a community-reported Toho DMCA takedown wave, official Kaiju Alpha (Place <strong>127403135954624</strong>) reopened on <strong>December 20, 2026</strong> with <strong>Update 58</strong> (adding <strong>Godzilla 2024</strong>, the <strong>Tiamat Boss Fight</strong>, a <strong>new UI</strong>, and a <strong>revamped map</strong>; community records note that most saves carried over, though some Level 100–199 slots saw level rollbacks). On <strong>December 23, 2026</strong>, unauthenticated public checks on Roblox returned <code>Title-Unavailable</code> / content-restricted while the verified SULU OPPA group still lists Update 58—open the official place link while logged in to confirm live access in your region. <a href="/kaiju-alpha/updates-and-schedule/">Read the full Update 58 log &amp; update schedule &rarr;</a></p>
  </div>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Date</th><th>Event</th><th>What It Means for Players</th></tr></thead>
      <tbody>
        <tr><td><strong>Dec 3, 2026</strong></td><td>Original server set to Private</td><td>Community records link the privacy pause to a Toho copyright crackdown across Roblox kaiju games.</td></tr>
        <tr><td><strong>Dec 16-18, 2026</strong></td><td>Return previews &amp; clone surge</td><td>Teasers showed map and UI revamps while unverified clones (MSEGI, SEJME) attracted thousands of players searching for the game.</td></tr>
        <tr><td><strong>Dec 20, 2026</strong></td><td>Official Return (Update 58)</td><td>Reopened on official Place <strong>127403135954624</strong> with <strong>Godzilla 2024</strong>, <strong>Tiamat Boss Fight</strong>, new 5-stat UI, and level-bug compensation codes.</td></tr>
        <tr><td><strong>Dec 23, 2026</strong></td><td>Public Access Check (<code>Title-Unavailable</code>)</td><td>Unauthenticated public Roblox page and universe checks returned <code>Title-Unavailable</code> / content-restricted even though SULU OPPA's group listing still displays Update 58; check availability while signed into Roblox.</td></tr>
      </tbody>
    </table>
  </div>
  <h3>Official Server vs Unverified Clones</h3>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Experience</th><th>Creator Group</th><th>Blue Badge</th><th>Place ID</th><th>Action</th></tr></thead>
      <tbody>
        <tr><td><strong>Kaiju Alpha (Official)</strong></td><td>SULU OPPA (Group 706620526)</td><td><strong>Yes (Verified)</strong></td><td><code>127403135954624</code></td><td><a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Play official Roblox page</a></td></tr>
        <tr><td>[Godzilla 2019] Kaiju Alpha</td><td>MSEGI (Group 716241405)</td><td>No</td><td><code>104855309197265</code></td><td>Avoid spending Robux; unofficial reupload</td></tr>
        <tr><td>[GODZILLA IN HELL] KAIJU ALPHA</td><td>SEJME (Group 922942115)</td><td>No</td><td><code>120579043147386</code></td><td>Avoid; unofficial clone server</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section class="ka-hub-section">
  <h2>Latest Tracked Codes (Update 58)</h2>
  <div class="ka-alert">
    <p><strong>Code Status ({html.escape(codes_data['updated'])}):</strong> {html.escape(codes_data['server_status_note'])}</p>
    {review_banner}
  </div>
  {codes_preview_table}
  <p><a href="/kaiju-alpha/codes/">See full redemption steps, November–December working check, and clone checks &rarr;</a> &middot; <a href="/kaiju-alpha/es/codigos/" hreflang="es">Códigos en Español</a> &middot; <a href="/kaiju-alpha/pt/codigos/" hreflang="pt-BR">Códigos em Português</a></p>
</section>

<section class="ka-hub-section">
  <h2>Current S+ Tier Apex Kaiju</h2>
  <p>Community-reported endgame leaders from our <a href="/kaiju-alpha/tier-list/?filter=tier-splus#roster-table">filtered S+ Tier roster</a> (now covering {len(roster)} kaiju including Update 58's <a href="/kaiju-alpha/tier-list/#kaiju-godzilla-2024">Godzilla 2024</a>):</p>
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
      <p>Track active level/Cell boosts, verified playtime gates, and localized code pages in Spanish and Portuguese.</p>
      <ul>
        <li><a href="/kaiju-alpha/codes/">Kaiju Alpha Codes (English)</a></li>
        <li><a href="/kaiju-alpha/es/codigos/" hreflang="es">Códigos de Kaiju Alpha (Español)</a></li>
        <li><a href="/kaiju-alpha/pt/codigos/" hreflang="pt-BR">Códigos de Kaiju Alpha (Português)</a></li>
        <li><a href="/kaiju-alpha/#what-happened">What Happened &amp; Official Place Check</a></li>
      </ul>
    </div>
    <div class="ka-group-card">
      <h3>Update 58, Schedule &amp; Bosses</h3>
      <p>Check patch cadence, full Update 58 changes, Evolved Godzilla teasers, and how to defeat the 84,000 HP Tiamat Boss.</p>
      <ul>
        <li><a href="/kaiju-alpha/updates-and-schedule/">Update Schedule, Patch 58 Log &amp; Leaks</a></li>
        <li><a href="/kaiju-alpha/boss-guide/">Tiamat Boss Fight &amp; Location Guide</a></li>
      </ul>
    </div>
    <div class="ka-group-card">
      <h3>Meta, Cells &amp; 5-Stat Builds</h3>
      <p>Compare all {len(roster)} featured kaiju by Cells, HP, and era, then optimize Update 58's 40-point Skill builds.</p>
      <ul>
        <li><a href="/kaiju-alpha/tier-list/">Kaiju Tier List &amp; Unlock Costs</a></li>
        <li><a href="/kaiju-alpha/cells-and-leveling/">Fast Cells Farming &amp; 5-Stat Skill Builds</a></li>
      </ul>
    </div>
    <div class="ka-group-card">
      <h3>Endgame Unlocks &amp; Official Group</h3>
      <p>Follow exact prerequisites for Godzilla 2024, Thermo Tower Supercharge, Monster Zero skulls, and Ultima Archetypes.</p>
      <ul>
        <li><a href="/kaiju-alpha/unlocks-and-locations/">Endgame Unlocks, Skulls &amp; Thermo Towers</a></li>
        <li><a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">{html.escape(pages_data['official_group_label'])}</a></li>
      </ul>
    </div>
  </div>
</section>

<section class="ka-hub-section">
  <h2>About Kaiju Alpha on Roblox</h2>
  <p>Kaiju Alpha is a Roblox giant-monster arena brawler created by SULU OPPA (formerly SULU KAKA) where players unlock Showa, Heisei, Millennium, Reiwa, MonsterVerse, and comic-era kaiju using Cells, kills, and map collectibles. Combat runs on skills 1 through 5 plus stationary roar (R), moving roar (T), Sprint (Shift), and Godzilla 2024's Level 50 Supercharged mode (V), with Limit Break Level 200 awarding 40 refundable Skill Points across five core stats.</p>
</section>

{faq_html}"""

    code_word = "code" if len(active_codes) == 1 else "codes"
    web_ld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": "Kaiju Alpha Guide & Wiki",
        "url": f"https://monstersurvivors.plus/{SLUG}/",
        "description": f"Kaiju Alpha Update 58 Roblox hub: {len(active_codes)} tracked {code_word}, Tiamat Boss Guide, update schedule, {len(roster)}-kaiju tier list, Cell farming, and unlocks.",
    }
    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Kaiju Alpha Guide & Wiki — Codes, Tier List & Unlocks",
        description=f"Kaiju Alpha Update 58 guide: {len(active_codes)} working {code_word}, Tiamat Boss Fight strategy, update schedule, {len(roster)}-kaiju tier list, and unlocks.",
        url=f"/{SLUG}/",
        og_image=f"/assets/{SLUG}/promo/hero.webp",
        data_format="hub",
        body_classes="ka-theme ka-hub",
        extra_css=[f"/assets/{SLUG}/theme.css", f"/assets/{SLUG}/hub.css"],
        main_html=main_html,
        json_lds=[web_ld, faq_ld],
        include_adsense=True,
        lang="en",
    )


def build_codes_page(pages_data: dict, codes_data: dict, active_codes: list[dict], expired_codes: list[dict], review_due: list[str], updates: list[dict]) -> str:
    bc_html, bc_ld = build_breadcrumb(pages_data, "Codes", f"/{SLUG}/codes/")
    page_meta = next(p for p in pages_data["pages"] if p["slug"] == "codes")
    code_count_word = "code" if len(active_codes) == 1 else "codes"
    status_line = f"{len(active_codes)} tracked {code_count_word} &middot; Update 58 (check official access) &middot; updated {codes_data['updated']}"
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
            '<tbody><tr><td colspan="5">No active codes are currently listed. Check back as SULU OPPA releases new Update 58 milestone codes.</td></tr></tbody>'
            '</table></div>'
        )

    exp_rows = "".join(
        f'<tr><td><span class="ka-code-pill">{html.escape(e["code"])}</span></td><td>{html.escape(e["previous_reward"])}</td><td>{html.escape(e["status"])}</td></tr>'
        for e in expired_codes
    )

    settings_img = img_tag(
        f"/assets/{SLUG}/frames/update58-settings-ui.webp",
        "Kaiju Alpha Update 58 Settings menu showing GUI STYLE Classic and New toggles above the CODE input field and yellow REDEEM button",
        eager=False,
    )

    if len(active_codes) == 1:
        c = active_codes[0]
        troubleshoot_a = (
            f"First verify you launched the official blue-verified SULU OPPA game (Place 127403135954624) rather than an unverified clone like MSEGI or SEJME. "
            f"Inside the official server, open OPTION > SETTINGS from the main menu while out of combat and meet the listed requirement for {c['code']} ({c['requirement']})."
        )
    elif active_codes:
        req_parts = "; ".join(f"{c['code']} ({c['requirement']})" for c in active_codes)
        troubleshoot_a = (
            f"First verify you launched the official blue-verified SULU OPPA game (Place 127403135954624) rather than an unverified clone like MSEGI or SEJME. "
            f"Inside the official server, open OPTION > SETTINGS from the main menu while out of combat and meet each code's playtime gate: {req_parts}."
        )
    else:
        troubleshoot_a = (
            "No active codes are currently listed. When new Update 58 milestone codes release on the official SULU OPPA server (Place 127403135954624), "
            "redeem them via OPTION > SETTINGS from the main menu while out of combat."
        )

    surviving_pre_u58 = [c["code"] for c in active_codes if c.get("added", "") < "2026-12-20"]
    u58_codes = [c["code"] for c in active_codes if c.get("added", "") >= "2026-12-20"]
    if surviving_pre_u58 and u58_codes:
        nov_faq_a = (
            f"Most November and Halloween 2026 codes (such as HAPPYHALLOWEEN, PRIME, and SINGULARITY) are expired. "
            f"However, surviving pre-Update 58 codes ({', '.join(surviving_pre_u58)}) remain tracked alongside Update 58's newer drops ({', '.join(u58_codes)}) as of {codes_data['updated']}."
        )
    elif u58_codes:
        nov_faq_a = (
            f"Older November and Halloween 2026 codes (HAPPYHALLOWEEN, PRIME, SINGULARITY) have expired. "
            f"Use the newer Update 58 codes ({', '.join(u58_codes)}) tracked in the active table above."
        )
    elif surviving_pre_u58:
        nov_faq_a = (
            f"Halloween and early November codes (HAPPYHALLOWEEN, PRIME, SINGULARITY) have expired, while {', '.join(surviving_pre_u58)} remain listed in the active table above."
        )
    else:
        nov_faq_a = "Older November and Halloween 2026 codes (HAPPYHALLOWEEN, PRIME, SINGULARITY) are expired, and no active codes are currently listed."

    if len(u58_codes) == 1:
        u58_faq_a = (
            f"Yes — following the December 20, 2026 Update 58 return (Godzilla 2024, Tiamat Boss, and revamped map), 1 new code is tracked: {u58_codes[0]}. "
            f"Redeem it via OPTION > SETTINGS on Place 127403135954624."
        )
    elif u58_codes:
        u58_names = ", ".join(u58_codes)
        u58_faq_a = (
            f"Yes — following the December 20, 2026 Update 58 return, {len(u58_codes)} new codes are tracked: {u58_names}. "
            f"Redeem them via OPTION > SETTINGS on the verified SULU OPPA server (Place 127403135954624)."
        )
    else:
        u58_faq_a = (
            "Update 58 brought the official SULU OPPA server back online on December 20, 2026 with Godzilla 2024 and the Tiamat Boss Fight. "
            "Watch the verified SULU OPPA Roblox group (1.14M+ members) and the active table above for newly announced milestone drops."
        )

    faq_items = [
        {
            "q": "Which November 2026 Kaiju Alpha codes still work?",
            "a": nov_faq_a,
        },
        {
            "q": "Why are my Kaiju Alpha codes not working?",
            "a": troubleshoot_a,
        },
        {
            "q": "Did Update 58 add new Kaiju Alpha codes?",
            "a": u58_faq_a,
        },
        {
            "q": "Are Kaiju Alpha codes case-sensitive?",
            "a": "Codes are reported as case-insensitive in the Settings code box, but pasting the exact uppercase string avoids extra spaces or typos.",
        },
    ]
    faq_html, faq_ld = build_faq_section(faq_items, "Kaiju Alpha Codes FAQ")
    lang_bar = build_lang_switcher(pages_data, f"/{SLUG}/codes/", "Language")

    if active_codes:
        still_work_summary = (
            f"<strong>November to December Status:</strong> If you are searching for <em>November 2026 codes</em> or <em>codes that still work</em>, "
            f"older Halloween and early November drops (<code>HAPPYHALLOWEEN</code>, <code>PRIME</code>, <code>SINGULARITY</code>, <code>SRRYFORBUGGUYS</code>) are retired. "
            f"Focus on the <strong>{len(active_codes)} active {code_count_word}</strong> in the table above—every active code enforces an in-game session playtime timer (10 to 60 minutes) and displays a red countdown like <em>Play 8 more minutes</em> if entered early."
        )
    else:
        still_work_summary = (
            "<strong>November to December Status:</strong> Older November and Halloween 2026 codes are retired, and no active codes are currently listed."
        )

    main_html = f"""{bc_html}
<article class="ka-article">
  <h1>Kaiju Alpha Codes (December 2026)</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; {status_line}</p>
  {lang_bar}

  <div class="ka-callout">
    <p><strong>Update 58 Status &amp; Clone Warning:</strong> {html.escape(codes_data['server_status_note'])}</p>
  </div>

  {active_table}

  <nav class="ka-toc" aria-label="On this page">
    <a href="#still-working-check">Nov–Dec Working Check</a>
    <a href="#how-to-redeem">How to Redeem (Update 58 UI)</a>
    <a href="#expired-codes">Expired Codes ({len(expired_codes)})</a>
    <a href="#official-channels">Official vs Clone Check</a>
    <a href="#faq">Codes FAQ</a>
  </nav>

  <h2 id="still-working-check">Which Codes Still Work (November &rarr; December 2026)</h2>
  <p>{still_work_summary}</p>
  <p>If your kaiju lost levels during the December 20 Update 58 return bug (affecting some Level 100–199 slots), claim the compensation drops at the top of the table once you hit the required playtime. See the full <a href="/kaiju-alpha/updates-and-schedule/#update-58">Update 58 patch notes &amp; level-bug breakdown</a>.</p>

  <h2 id="how-to-redeem">How to Redeem Codes in the Update 58 Settings Menu</h2>
  <p>Update 58 redesigned the main menu with a new dark-and-gold <strong>SETTINGS</strong> modal and a dedicated yellow <strong>REDEEM</strong> button. Codes still require you to stay on the main menu out of combat.</p>
  <ol class="ka-steps">
    <li><strong>Launch the official game:</strong> Open <a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Official Kaiju Alpha (Place 127403135954624)</a> by the blue-verified <strong>SULU OPPA</strong> group.</li>
    <li><strong>Stay on the Main Menu:</strong> Do not spawn into combat; redemption is locked while fighting.</li>
    <li><strong>Open OPTION &rarr; SETTINGS:</strong> Click the <strong>OPTION</strong> card on the right side of the new Update 58 main menu (or switch <strong>GUI STYLE</strong> to <strong>CLASSIC</strong> if you prefer the old left-sidebar Options panel).</li>
    <li><strong>Paste into CODE:</strong> Scroll to the bottom <strong>CODE</strong> input box beneath Weather and paste an active code from the table above.</li>
    <li><strong>Click REDEEM:</strong> Press the yellow <strong>REDEEM</strong> button (or hit Enter in Classic GUI) to claim your levels, Cells, or boosts.</li>
  </ol>
  <figure class="ka-figure">
    {settings_img}
    <figcaption>The Update 58 SETTINGS menu shows the GUI STYLE toggle (CLASSIC / NEW) directly above Weather and the CODE + REDEEM bar at the bottom.</figcaption>
  </figure>

  <h2 id="expired-codes">Expired Kaiju Alpha Codes</h2>
  <p>These older Halloween, November, and early bug-compensation codes are reported expired on the official build:</p>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Code</th><th>Previous Reward</th><th>Status</th></tr></thead>
      <tbody>{exp_rows}</tbody>
    </table>
  </div>

  <h2 id="official-channels">Official Server vs Fake Clones</h2>
  <p>Official Kaiju Alpha reopened on <strong>December 20, 2026</strong> with <strong>Update 58</strong> (Godzilla 2024, Tiamat Boss Fight, and revamped map), though public unauthenticated Roblox checks on December 23 returned <code>Title-Unavailable</code> / content-restricted. Always verify availability while signed into Roblox on official Place <code>127403135954624</code> rather than switching to unverified copies like <strong>MSEGI</strong> (Place <code>104855309197265</code>) or <strong>SEJME</strong> (Place <code>120579043147386</code>).</p>
  <p>Track future drops on the <a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">{html.escape(pages_data['official_group_label'])}</a>, or check our <a href="/kaiju-alpha/updates-and-schedule/">Update Schedule &amp; Patch 58 Log</a>.</p>

  {faq_html}
  {build_related(pages_data, page_meta['related'])}
</article>"""

    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Kaiju Alpha Codes (December 2026) — Active & Status",
        description=f"Kaiju Alpha Roblox codes that still work (Nov–Dec 2026, Update 58): {len(active_codes)} tracked {code_count_word}, verified 10m–60m playtime gates, and new Settings UI steps.",
        url=f"/{SLUG}/codes/",
        og_image=f"/assets/{SLUG}/frames/update58-settings-ui.webp",
        data_format="codes",
        body_classes="ka-theme ka-guide",
        extra_css=[f"/assets/{SLUG}/theme.css"],
        main_html=main_html,
        json_lds=[bc_ld, faq_ld],
        include_adsense=True,
        lang="en",
        hreflang_group=pages_data.get("codes_hreflang"),
    )


def build_codes_es_page(pages_data: dict, codes_data: dict, active_codes: list[dict], expired_codes: list[dict], review_due: list[str], updates: list[dict]) -> str:
    url = f"/{SLUG}/es/codigos/"
    bc_html, bc_ld = build_breadcrumb(pages_data, "Códigos (ES)", url, aria_label="Ruta de navegación")
    page_meta = next(p for p in pages_data["pages"] if p["slug"] == "es/codigos")
    count_word = "código rastreado" if len(active_codes) == 1 else "códigos rastreados"
    status_line = f"{len(active_codes)} {count_word} &middot; Update 58 (revisa acceso oficial) &middot; revisado {codes_data['updated']}"
    if review_due:
        status_line += f" &middot; Revisión en juego pendiente desde {review_due[0]}"

    if active_codes:
        rows = []
        for c in active_codes:
            rew = c.get("reward_summary_es", c["reward_summary"])
            req = c.get("requirement_es", c["requirement"])
            rows.append(
                f'<tr>'
                f'<td><span class="ka-code-pill">{html.escape(c["code"])}</span></td>'
                f'<td>{html.escape(rew)}</td>'
                f'<td>{html.escape(req)}</td>'
                f'<td>{html.escape(c["added"])}</td>'
                f'<td><button type="button" class="ka-copy-btn" data-code="{html.escape(c["code"])}" data-copy-label="Copiar" data-copied-label="Copiado" data-manual-label="Copiar manual">Copiar</button></td>'
                f'</tr>'
            )
        active_table = (
            '<div class="ka-table-wrap"><table class="ka-table">'
            '<thead><tr><th>Código</th><th>Recompensa</th><th>Requisito</th><th>Fecha</th><th>Copiar</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>'
        )
    else:
        active_table = (
            '<div class="ka-table-wrap"><table class="ka-table">'
            '<thead><tr><th>Código</th><th>Recompensa</th><th>Requisito</th><th>Fecha</th><th>Copiar</th></tr></thead>'
            '<tbody><tr><td colspan="5">No hay códigos activos listados en este momento. Vuelve tras el próximo anuncio oficial de SULU OPPA.</td></tr></tbody>'
            '</table></div>'
        )

    exp_rows = "".join(
        f'<tr><td><span class="ka-code-pill">{html.escape(e["code"])}</span></td>'
        f'<td>{html.escape(e.get("previous_reward_es", e["previous_reward"]))}</td>'
        f'<td>{html.escape(e.get("status_es", "Caducado"))}</td></tr>'
        for e in expired_codes
    )

    settings_img = img_tag(
        f"/assets/{SLUG}/frames/update58-settings-ui.webp",
        "Menú Settings de la Update 58 en Kaiju Alpha mostrando el selector GUI STYLE y la barra CODE con botón REDEEM",
        eager=False,
    )

    if len(active_codes) == 1:
        c = active_codes[0]
        troubleshoot_a = (
            f"Primero comprueba que estás en el servidor oficial del grupo verificado SULU OPPA (Place 127403135954624) y no en un clon como MSEGI o SEJME. "
            f"Abre OPTION > SETTINGS desde el menú principal fuera de combate y cumple el requisito de {c['code']} ({c.get('requirement_es', c['requirement'])})."
        )
    elif active_codes:
        req_parts = "; ".join(f"{c['code']} ({c.get('requirement_es', c['requirement'])})" for c in active_codes)
        troubleshoot_a = (
            f"Primero comprueba que estás en el servidor oficial del grupo verificado SULU OPPA (Place 127403135954624) y no en una copia falsa como MSEGI o SEJME. "
            f"Abre OPTION > SETTINGS desde el menú principal sin estar en combate y cumple el tiempo mínimo: {req_parts}."
        )
    else:
        troubleshoot_a = (
            "Actualmente no hay códigos activos listados. Cuando SULU OPPA publique nuevos códigos de la Update 58 en Place 127403135954624, "
            "canjéalos desde OPTION > SETTINGS en el menú principal fuera de combate."
        )

    faq_items = [
        {
            "q": "¿Por qué no funcionan mis códigos de Kaiju Alpha?",
            "a": troubleshoot_a,
        },
        {
            "q": "¿Qué códigos de noviembre 2026 siguen funcionando?",
            "a": "Los códigos de Halloween y principios de noviembre como HAPPYHALLOWEEN, PRIME y SINGULARITY ya caducaron; usa únicamente los códigos activos mostrados en la tabla superior tras cumplir sus 10 a 60 minutos de juego.",
        },
        {
            "q": "¿Cómo volver a la interfaz clásica tras la Update 58?",
            "a": "Abre OPTION > SETTINGS en el menú principal, busca la fila GUI STYLE encima de Weather y cambia de NEW a CLASSIC para restaurar el HUD clásico.",
        },
    ]
    faq_html, faq_ld = build_faq_section(faq_items, "Preguntas Frecuentes sobre Códigos")
    lang_bar = build_lang_switcher(pages_data, url, "Idioma")

    main_html = f"""{bc_html}
<article class="ka-article">
  <h1>Códigos de Kaiju Alpha (Diciembre 2026)</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; {status_line}</p>
  {lang_bar}

  <div class="ka-callout">
    <p><strong>Estado Update 58 y Aviso de Clones:</strong> {html.escape(codes_data['server_status_note_es'])}</p>
  </div>

  {active_table}

  <nav class="ka-toc" aria-label="En esta página">
    <a href="#como-canjear">Cómo Canjear</a>
    <a href="#codigos-caducados">Caducados ({len(expired_codes)})</a>
    <a href="#servidor-oficial">Servidor Oficial vs Clones</a>
    <a href="#faq">Preguntas Frecuentes</a>
  </nav>

  <h2 id="como-canjear">Cómo Canjear Códigos en la Update 58</h2>
  <p>La Update 58 estrenó un panel <strong>SETTINGS</strong> con botón amarillo <strong>REDEEM</strong>. Solo puedes canjear códigos desde el menú principal mientras estás fuera de combate.</p>
  <ol class="ka-steps">
    <li><strong>Abre el juego oficial:</strong> Entra en <a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Kaiju Alpha oficial en Roblox (Place 127403135954624)</a> del grupo con insignia azul <strong>SULU OPPA</strong>.</li>
    <li><strong>Quédate en el menú principal:</strong> No aparezcas en el mapa antes de canjear; el cuadro de códigos se bloquea en combate.</li>
    <li><strong>Pulsa OPTION &rarr; SETTINGS:</strong> Haz clic en la tarjeta <strong>OPTION</strong> a la derecha (en <strong>GUI STYLE</strong> puedes cambiar entre NEW y CLASSIC).</li>
    <li><strong>Pega el código en CODE:</strong> Desplázate hasta la barra inferior <strong>CODE</strong> debajo de Weather y pega un código de la tabla.</li>
    <li><strong>Pulsa REDEEM:</strong> Haz clic en el botón amarillo <strong>REDEEM</strong> (o pulsa Enter en el HUD clásico) para recibir niveles, Cells y potenciadores.</li>
  </ol>
  <figure class="ka-figure">
    {settings_img}
    <figcaption>El nuevo menú SETTINGS de la Update 58 muestra el selector GUI STYLE (CLASSIC / NEW) y la barra CODE con botón REDEEM en la parte inferior.</figcaption>
  </figure>

  <h2 id="codigos-caducados">Códigos Caducados de Kaiju Alpha</h2>
  <p>Estos códigos antiguos de eventos, Halloween y noviembre ya figuran como caducados en la versión oficial:</p>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Código</th><th>Recompensa Anterior</th><th>Estado</th></tr></thead>
      <tbody>{exp_rows}</tbody>
    </table>
  </div>

  <h2 id="servidor-oficial">Servidor Oficial vs Servidores Falsos</h2>
  <p>Kaiju Alpha volvió oficialmente el <strong>20 de diciembre de 2026</strong> con la <strong>Update 58</strong> (Godzilla 2024, jefe Tiamat y mapa renovado). Evita copias no verificadas como <strong>MSEGI</strong> (Place <code>104855309197265</code>) y <strong>SEJME</strong> (Place <code>120579043147386</code>).</p>
  <p>Sigue los anuncios reales en el <a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">{html.escape(pages_data['official_group_label'])}</a> o revisa la <a href="/kaiju-alpha/updates-and-schedule/">guía de parches y calendario Update 58</a>.</p>

  {faq_html}
  {build_related(pages_data, page_meta['related'], heading="Más Guías de Kaiju Alpha", aria_label="Guías relacionadas")}
</article>"""

    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Códigos de Kaiju Alpha (Diciembre 2026) — Canje y Estado",
        description=f"Códigos de Kaiju Alpha en Roblox (Update 58, dic 2026): {len(active_codes)} {count_word}, requisitos de tiempo confirmados, pasos en Settings y enlace oficial.",
        url=url,
        og_image=f"/assets/{SLUG}/frames/update58-settings-ui.webp",
        data_format="codes",
        body_classes="ka-theme ka-guide",
        extra_css=[f"/assets/{SLUG}/theme.css"],
        main_html=main_html,
        json_lds=[bc_ld, faq_ld],
        include_adsense=True,
        lang="es",
        hreflang_group=pages_data.get("codes_hreflang"),
    )


def build_codes_pt_page(pages_data: dict, codes_data: dict, active_codes: list[dict], expired_codes: list[dict], review_due: list[str], updates: list[dict]) -> str:
    url = f"/{SLUG}/pt/codigos/"
    bc_html, bc_ld = build_breadcrumb(pages_data, "Códigos (PT)", url, aria_label="Navegação estrutural")
    page_meta = next(p for p in pages_data["pages"] if p["slug"] == "pt/codigos")
    count_word = "código rastreado" if len(active_codes) == 1 else "códigos rastreados"
    status_line = f"{len(active_codes)} {count_word} &middot; Update 58 (confira acesso oficial) &middot; conferido em {codes_data['updated']}"
    if review_due:
        status_line += f" &middot; Conferência no jogo pendente desde {review_due[0]}"

    if active_codes:
        rows = []
        for c in active_codes:
            rew = c.get("reward_summary_pt", c["reward_summary"])
            req = c.get("requirement_pt", c["requirement"])
            rows.append(
                f'<tr>'
                f'<td><span class="ka-code-pill">{html.escape(c["code"])}</span></td>'
                f'<td>{html.escape(rew)}</td>'
                f'<td>{html.escape(req)}</td>'
                f'<td>{html.escape(c["added"])}</td>'
                f'<td><button type="button" class="ka-copy-btn" data-code="{html.escape(c["code"])}" data-copy-label="Copiar" data-copied-label="Copiado" data-manual-label="Copiar manualmente">Copiar</button></td>'
                f'</tr>'
            )
        active_table = (
            '<div class="ka-table-wrap"><table class="ka-table">'
            '<thead><tr><th>Código</th><th>Recompensa</th><th>Requisito</th><th>Data</th><th>Copiar</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>'
        )
    else:
        active_table = (
            '<div class="ka-table-wrap"><table class="ka-table">'
            '<thead><tr><th>Código</th><th>Recompensa</th><th>Requisito</th><th>Data</th><th>Copiar</th></tr></thead>'
            '<tbody><tr><td colspan="5">Nenhum código ativo listado no momento. Volte após o próximo anúncio oficial do grupo SULU OPPA.</td></tr></tbody>'
            '</table></div>'
        )

    exp_rows = "".join(
        f'<tr><td><span class="ka-code-pill">{html.escape(e["code"])}</span></td>'
        f'<td>{html.escape(e.get("previous_reward_pt", e["previous_reward"]))}</td>'
        f'<td>{html.escape(e.get("status_pt", "Expirado"))}</td></tr>'
        for e in expired_codes
    )

    settings_img = img_tag(
        f"/assets/{SLUG}/frames/update58-settings-ui.webp",
        "Menu Settings da Update 58 em Kaiju Alpha mostrando o seletor GUI STYLE e o campo CODE com botão REDEEM",
        eager=False,
    )

    if len(active_codes) == 1:
        c = active_codes[0]
        troubleshoot_a = (
            f"Primeiro confirme que você entrou no servidor oficial do grupo verificado SULU OPPA (Place 127403135954624) e não em clones como MSEGI ou SEJME. "
            f"Abra OPTION > SETTINGS no menu principal fora de combate e cumpra o requisito de {c['code']} ({c.get('requirement_pt', c['requirement'])})."
        )
    elif active_codes:
        req_parts = "; ".join(f"{c['code']} ({c.get('requirement_pt', c['requirement'])})" for c in active_codes)
        troubleshoot_a = (
            f"Primeiro confirme que você entrou no servidor oficial do grupo verificado SULU OPPA (Place 127403135954624) e não em clones como MSEGI ou SEJME. "
            f"Abra OPTION > SETTINGS no menu principal fora de combate e cumpra o tempo mínimo: {req_parts}."
        )
    else:
        troubleshoot_a = (
            "Nenhum código ativo está listado no momento. Quando a equipe SULU OPPA lançar novos códigos da Update 58 no Place 127403135954624, "
            "faça o resgate em OPTION > SETTINGS no menu principal fora de combate."
        )

    faq_items = [
        {
            "q": "Por que meus códigos de Kaiju Alpha não estão funcionando?",
            "a": troubleshoot_a,
        },
        {
            "q": "Quais códigos de novembro de 2026 ainda funcionam?",
            "a": "Códigos antigos de Halloween e início de novembro como HAPPYHALLOWEEN, PRIME e SINGULARITY já expiraram; use apenas os códigos ativos da tabela acima após cumprir o tempo mínimo de 10 a 60 minutos.",
        },
        {
            "q": "Como voltar para a interface clássica na Update 58?",
            "a": "Abra OPTION > SETTINGS no menu principal, localize a opção GUI STYLE acima de Weather e alterne de NEW para CLASSIC para restaurar o HUD clássico.",
        },
    ]
    faq_html, faq_ld = build_faq_section(faq_items, "Perguntas Frequentes sobre Códigos")
    lang_bar = build_lang_switcher(pages_data, url, "Idioma")

    main_html = f"""{bc_html}
<article class="ka-article">
  <h1>Códigos de Kaiju Alpha (Dezembro 2026)</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; {status_line}</p>
  {lang_bar}

  <div class="ka-callout">
    <p><strong>Status Update 58 e Aviso de Clones:</strong> {html.escape(codes_data['server_status_note_pt'])}</p>
  </div>

  {active_table}

  <nav class="ka-toc" aria-label="Nesta página">
    <a href="#como-resgatar">Como Resgatar</a>
    <a href="#codigos-expirados">Expirados ({len(expired_codes)})</a>
    <a href="#servidor-oficial">Servidor Oficial vs Clones</a>
    <a href="#faq">Perguntas Frequentes</a>
  </nav>

  <h2 id="como-resgatar">Como Resgatar Códigos na Update 58</h2>
  <p>A Update 58 trouxe o novo painel <strong>SETTINGS</strong> com botão amarelo <strong>REDEEM</strong>. Os códigos só podem ser resgatados pelo menu principal fora de combate.</p>
  <ol class="ka-steps">
    <li><strong>Abra o jogo oficial:</strong> Entre no <a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Kaiju Alpha oficial no Roblox (Place 127403135954624)</a> do grupo com selo azul <strong>SULU OPPA</strong>.</li>
    <li><strong>Fique no menu principal:</strong> Não entre em combate antes de resgatar; a caixa de códigos fica bloqueada durante lutas.</li>
    <li><strong>Clique em OPTION &rarr; SETTINGS:</strong> Selecione o cartão <strong>OPTION</strong> à direita (em <strong>GUI STYLE</strong> você pode voltar ao visual CLASSIC).</li>
    <li><strong>Cole o código em CODE:</strong> Role até a caixa inferior <strong>CODE</strong> abaixo de Weather e cole um código da tabela acima.</li>
    <li><strong>Clique em REDEEM:</strong> Pressione o botão amarelo <strong>REDEEM</strong> (ou Enter no HUD clássico) para receber níveis, Cells e boosts.</li>
  </ol>
  <figure class="ka-figure">
    {settings_img}
    <figcaption>O menu SETTINGS da Update 58 mostra a troca de GUI STYLE (CLASSIC / NEW) e a barra CODE com botão REDEEM na parte inferior.</figcaption>
  </figure>

  <h2 id="codigos-expirados">Códigos Expirados de Kaiju Alpha</h2>
  <p>Estes códigos antigos de atualizações, Halloween e novembro constam como expirados na versão oficial:</p>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Código</th><th>Recompensa Anterior</th><th>Status</th></tr></thead>
      <tbody>{exp_rows}</tbody>
    </table>
  </div>

  <h2 id="servidor-oficial">Servidor Oficial vs Clones Falsos</h2>
  <p>O Kaiju Alpha oficial reabriu em <strong>20 de dezembro de 2026</strong> com a <strong>Update 58</strong> (Godzilla 2024, chefe Tiamat e mapa reformulado). Evite cópias não verificadas como <strong>MSEGI</strong> (Place <code>104855309197265</code>) e <strong>SEJME</strong> (Place <code>120579043147386</code>).</p>
  <p>Acompanhe novidades direto no <a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">{html.escape(pages_data['official_group_label'])}</a> ou veja o <a href="/kaiju-alpha/updates-and-schedule/">registro da Update 58 e calendário</a>.</p>

  {faq_html}
  {build_related(pages_data, page_meta['related'], heading="Mais Guias de Kaiju Alpha", aria_label="Guias relacionados")}
</article>"""

    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Códigos de Kaiju Alpha (Dezembro 2026) — Resgate",
        description=f"Códigos de Kaiju Alpha no Roblox (Update 58, dez 2026): {len(active_codes)} {count_word}, tempo mínimo confirmado, resgate em Settings e link oficial.",
        url=url,
        og_image=f"/assets/{SLUG}/frames/update58-settings-ui.webp",
        data_format="codes",
        body_classes="ka-theme ka-guide",
        extra_css=[f"/assets/{SLUG}/theme.css"],
        main_html=main_html,
        json_lds=[bc_ld, faq_ld],
        include_adsense=True,
        lang="pt-BR",
        hreflang_group=pages_data.get("codes_hreflang"),
    )


def build_updates_page(pages_data: dict, codes_data: dict, active_codes: list[dict], updates: list[dict]) -> str:
    url = f"/{SLUG}/updates-and-schedule/"
    bc_html, bc_ld = build_breadcrumb(pages_data, "Updates & Schedule", url)
    page_meta = next(p for p in pages_data["pages"] if p["slug"] == "updates-and-schedule")

    settings_img = img_tag(
        f"/assets/{SLUG}/frames/update58-settings-ui.webp",
        "Kaiju Alpha Update 58 redesigned Settings menu displaying Fast Mode, GUI Style Classic and New toggles, Weather selector, and Code Redeem bar",
        eager=True,
    )
    stats_img = img_tag(
        f"/assets/{SLUG}/frames/godzilla-2024-stats-ui.webp",
        "Kaiju Alpha Update 58 character lobby showing Godzilla 2024, five-stat Skill Points panel, Limit Break pricing, and BOSS, SPAWN, and RANK buttons",
        eager=False,
    )

    code_names = ", ".join(c["code"] for c in active_codes) if active_codes else "none currently listed"
    faq_items = [
        {
            "q": "Does Kaiju Alpha have a fixed update schedule?",
            "a": "No. SULU OPPA releases updates whenever content and testing are ready rather than on a fixed weekly timer. Major patches frequently land on weekends (such as Update 58 on Sunday, December 20, 2026).",
        },
        {
            "q": "Is there a Kaiju Alpha update today?",
            "a": f"As of {pages_data['updated']}, no Update 59 has launched; the latest recorded build on SULU OPPA's group listing is Update 58 (released December 20, 2026). Note that public unauthenticated Roblox checks on December 23 returned Title-Unavailable / content-restricted, so confirm live server access while signed into Roblox.",
        },
        {
            "q": "When is Evolved Godzilla or Update 59 coming out?",
            "a": "No official release date has been published for Update 59 or Evolved Godzilla. Update 58 added pre-evolved Godzilla 2024 (with a Level 50 Supercharged form) and the open-ended Tiamat Boss Fight while community teasers continue to point toward Evolved Godzilla in a future patch.",
        },
        {
            "q": "How do you switch back to the Classic UI after Update 58?",
            "a": "Open OPTION > SETTINGS from the main menu, find the GUI STYLE row above Weather, and click CLASSIC to switch away from the new Update 58 HUD.",
        },
    ]
    faq_html, faq_ld = build_faq_section(faq_items, "Update Schedule & Leaks FAQ")

    main_html = f"""{bc_html}
<article class="ka-article">
  <h1>Kaiju Alpha Update Schedule, Patch 58 Log &amp; Leaks</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; Updated {html.escape(pages_data['updated'])} &middot; Latest Build: Update 58 (Place 127403135954624 &middot; Dec 23 Access Check)</p>

  <div class="ka-callout">
    <p><strong>Quick Answer ({html.escape(pages_data['updated'])}):</strong> Kaiju Alpha has <strong>no fixed weekly update schedule</strong>—SULU OPPA drops patches on irregular milestone windows (often weekends) and overwrites the official Roblox description when live. The latest recorded patch is <strong>Update 58</strong> (December 20, 2026), adding <strong>Godzilla 2024</strong>, the <strong>Tiamat Boss Fight</strong>, a revamped map, and a 5-stat UI overhaul. Public unauthenticated Roblox checks on December 23 returned <code>Title-Unavailable</code> / content-restricted, so check live access while logged into Roblox.</p>
  </div>

  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Tracker Field</th><th>Observed Status ({html.escape(pages_data['updated'])})</th></tr></thead>
      <tbody>
        <tr><td><strong>Latest Recorded Patch</strong></td><td>Update 58 (Reopened December 20, 2026; no Update 59 posted)</td></tr>
        <tr><td><strong>Official Place Access</strong></td><td>Public unauthenticated checks returned <code>Title-Unavailable</code> / content-restricted on Dec 23 while SULU OPPA's group still lists Update 58; verify while logged into Roblox</td></tr>
        <tr><td><strong>Update Schedule</strong></td><td>Unscheduled / irregular; major drops often land on weekends or holiday events</td></tr>
        <tr><td><strong>Official Experience</strong></td><td><a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Kaiju Alpha (Place 127403135954624)</a> &middot; SULU OPPA (1.14M+ members)</td></tr>
        <tr><td><strong>Tracked Working Codes</strong></td><td>{len(active_codes)} active as of {html.escape(codes_data['updated'])} ({html.escape(code_names)}) &mdash; <a href="/kaiju-alpha/codes/">copy &amp; check timers</a></td></tr>
        <tr><td><strong>Next Patch (Update 59)</strong></td><td>Release date unannounced; community teasers focus on Evolved Godzilla &amp; kaiju remodels</td></tr>
      </tbody>
    </table>
  </div>

  <nav class="ka-toc" aria-label="On this page">
    <a href="#update-58">Update 58 Patch Notes</a>
    <a href="#update-schedule">Update Schedule &amp; Tracking</a>
    <a href="#update-log">Recent Update History</a>
    <a href="#leaks-and-next">Update 59 &amp; Evolved Godzilla Leaks</a>
    <a href="#faq">Updates FAQ</a>
  </nav>

  <h2 id="update-58">Update 58 Full Changes (December 20, 2026)</h2>
  <p>Update 58 followed the December 3 privacy pause (attributed in community records to a Toho DMCA wave) and introduced the largest mechanical and visual refresh since the May 2026 relaunch:</p>
  <ul>
    <li><strong>Godzilla 2024 Added:</strong> MonsterVerse titan with 5,250 to 7,150 HP, 14–17 Speed, 750,000 Cells (or 400 Robux) Limit Break, and a Level 50 <strong>V Supercharged</strong> mode charged at destroyed industrial Thermo Towers. <a href="/kaiju-alpha/unlocks-and-locations/#godzilla-2024-supercharged">See unlock &amp; Thermo Tower steps &rarr;</a></li>
    <li><strong>Tiamat Boss Fight:</strong> Open-ended lobby boss event (<code>Event Ends: UNLIMITED</code>, no listed end timer) accessed via the <strong>BOSS (Boss kaiju)</strong> button beside SPAWN. Features an 84,000 HP Tiamat encounter locked to Godzilla 2024 with unlimited respawns. <a href="/kaiju-alpha/boss-guide/">Read the full Tiamat Boss strategy &rarr;</a></li>
    <li><strong>Revamped Map &amp; New UI:</strong> Overhauled lobby, Settings modal (with a direct <strong>REDEEM</strong> button and <strong>GUI STYLE: CLASSIC / NEW</strong> toggle), and updated coastal/industrial zones.</li>
    <li><strong>5-Stat Skill Points Overhaul:</strong> Expanded character upgrades from 4 bars to 5 stats (<strong>Health, Strength, Speed, Regen, Energy</strong>, max Lv.10 each). Level 200 Limit Break grants 40 total Skill Points, requiring deliberate builds. <a href="/kaiju-alpha/cells-and-leveling/#skill-points">See 40-point build presets &rarr;</a></li>
    <li><strong>Return Level-Loss Bug &amp; Compensation:</strong> Several players saw Level 100–199 kaiju drop back to Level 100 on reopening (Level 200 slots stayed intact); developers issued level compensation codes on the <a href="/kaiju-alpha/codes/">Codes page</a>.</li>
  </ul>
  <figure class="ka-figure">
    {settings_img}
    <figcaption>Update 58's redesigned SETTINGS panel adds the GUI STYLE toggle (CLASSIC / NEW) so returning players can restore the classic HUD anytime.</figcaption>
  </figure>

  <h2 id="update-schedule">Kaiju Alpha Update Schedule: When Do Updates Drop?</h2>
  <p>Unlike weekly simulator games with countdown timers, <strong>SULU OPPA does not publish a fixed update calendar</strong>. Instead, patches follow three observable patterns:</p>
  <ol class="ka-steps">
    <li><strong>Weekend &amp; Holiday Windows:</strong> Major content drops—including the October Halloween event and the December 20 Update 58 comeback—typically go live on Friday–Sunday windows when Roblox player concurrency peaks.</li>
    <li><strong>Live Description Overwrites:</strong> Because the developer edits the Roblox game description in place (currently reading <code>Update 58 / Added Godzilla 2024 / Revamp map</code>), checking the official place page is the fastest way to confirm whether a patch shipped today.</li>
    <li><strong>Official Group Announcements:</strong> Watch the <a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">{html.escape(pages_data['official_group_label'])}</a> for verified server notices—never trust countdown timers on clone servers like MSEGI or SEJME.</li>
  </ol>
  <figure class="ka-figure">
    {stats_img}
    <figcaption>The Update 58 lobby places the BOSS, SPAWN, and RANK launch buttons below the kaiju preview alongside the new five-stat upgrade panel.</figcaption>
  </figure>

  <h2 id="update-log">Recent Kaiju Alpha Update Log</h2>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Date</th><th>Milestone / Patch</th><th>Key Recorded Changes</th></tr></thead>
      <tbody>
        <tr><td><strong>Dec 23, 2026</strong></td><td>Public Access Check</td><td>Unauthenticated public Roblox page and universe checks returned <code>Title-Unavailable</code> / content-restricted while SULU OPPA's group listing still shows Update 58.</td></tr>
        <tr><td><strong>Dec 20, 2026</strong></td><td><strong>Update 58 (Return)</strong></td><td>Reopened public access on Place 127403135954624; added Godzilla 2024, Tiamat Boss Fight, revamped map, 5-stat UI, and Classic GUI toggle.</td></tr>
        <tr><td><strong>Dec 3, 2026</strong></td><td>Privacy Pause (Community-Reported DMCA)</td><td>Temporarily set to private during a community-reported Toho copyright wave across Roblox kaiju games.</td></tr>
        <tr><td><strong>Oct–Nov 2026</strong></td><td>Halloween Event</td><td>Introduced Godzilla in Hell (Lv.100 Battlepass), Shin Eva Godzilla (3,000 Tokens), and the limited-time Shin Eva Boss.</td></tr>
        <tr><td><strong>Oct 15–17, 2026</strong></td><td>Balance Tuning</td><td>Buffed Godzilla Ultima beam output; tuned Godzilla in Hell's Immortal Apocalypse passive to a single ~1,000 HP revive after community vote.</td></tr>
        <tr><td><strong>May 27, 2026</strong></td><td>Modern Relaunch</td><td>Re-released under the current SULU OPPA framework that powers the modern Showa through MonsterVerse eras.</td></tr>
      </tbody>
    </table>
  </div>

  <h2 id="leaks-and-next">Update 59 &amp; Evolved Godzilla Leaks: Confirmed vs Unconfirmed</h2>
  <p>Players searching for <em>Kaiju Alpha update leaks</em> mostly want to know when <strong>Evolved Godzilla</strong> (pink dorsal form) and upcoming remodels arrive. Separate confirmed in-game signals from unverified rumors before grinding:</p>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Topic</th><th>Current Status</th><th>What to Prep Now</th></tr></thead>
      <tbody>
        <tr><td><strong>Evolved Godzilla</strong></td><td>Community-teased next step after Update 58's pre-evolved Godzilla 2024 &amp; Tiamat Boss</td><td>Unlock Godzilla 2024, level it to 50+ (or 100), and clear Tiamat once so you are ready if a kill flag carries over.</td></tr>
        <tr><td><strong>Kaiju Remodels &amp; Resounds</strong></td><td>Ongoing rollouts (e.g., Showa/MonsterVerse roar updates and visual refreshes previewed in Dec 2026)</td><td>Expect cosmetic and audio upgrades without resetting owned kaiju unlocks.</td></tr>
        <tr><td><strong>Exact Update 59 Date</strong></td><td>Unannounced (no official countdown or fixed release date)</td><td>Ignore third-party countdown timers; verify directly on Place 127403135954624 or the verified SULU OPPA group.</td></tr>
      </tbody>
    </table>
  </div>

  {faq_html}
  {build_related(pages_data, page_meta['related'])}
</article>"""

    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Kaiju Alpha Update Schedule, Update 58 Log & Leaks",
        description="Kaiju Alpha update schedule and Update 58 patch log (Dec 2026): Godzilla 2024, Tiamat Boss, Classic UI toggle, level-bug fixes, and Update 59 leaks.",
        url=url,
        og_image=f"/assets/{SLUG}/frames/update58-settings-ui.webp",
        data_format="other",
        body_classes="ka-theme ka-guide",
        extra_css=[f"/assets/{SLUG}/theme.css"],
        main_html=main_html,
        json_lds=[bc_ld, faq_ld],
        include_adsense=True,
        lang="en",
    )


def build_boss_guide_page(pages_data: dict, updates: list[dict]) -> str:
    url = f"/{SLUG}/boss-guide/"
    bc_html, bc_ld = build_breadcrumb(pages_data, "Boss Guide", url)
    page_meta = next(p for p in pages_data["pages"] if p["slug"] == "boss-guide")

    tiamat_img = img_tag(
        f"/assets/{SLUG}/frames/tiamat-boss-fight.webp",
        "Kaiju Alpha Tiamat Boss Fight HUD showing BOSS TIAMAT at 82,620 of 84,000 HP, Godzilla 2024 at 5,250 HP, and full skills 1 through 5",
        eager=True,
    )
    lobby_img = img_tag(
        f"/assets/{SLUG}/frames/godzilla-2024-stats-ui.webp",
        "Kaiju Alpha lobby screen showing the BOSS (Boss kaiju) button positioned to the left of the golden SPAWN button",
        eager=False,
    )
    red_img = img_tag(
        f"/assets/{SLUG}/frames/tiamat-red-circle.webp",
        "Tiamat Boss arena showing the wide glowing red attack zone across the harbor while Godzilla 2024 deals 275 damage during the ATTACKING phase",
        eager=False,
    )
    absorb_img = img_tag(
        f"/assets/{SLUG}/frames/tiamat-absorbing-interrupt.webp",
        "Godzilla 2024 firing 5 Nuclear Ray into lightning-wrapped Tiamat during the ABSORBING heal phase to stun and cancel health recovery",
        eager=False,
    )

    faq_items = [
        {
            "q": "Where is the boss portal or boss location in Kaiju Alpha?",
            "a": "You do not need to hunt for an open-world portal for Tiamat. Open the character selection lobby, click the BOSS (Boss kaiju) button immediately left of SPAWN, and press JOIN on the TIAMAT: Boss Fight banner.",
        },
        {
            "q": "Can you use your own Level 200 kaiju in the Tiamat Boss Fight?",
            "a": "No. Entering the Tiamat Boss Fight forces you to play as Godzilla 2024 (default base 5,250 HP) regardless of which kaiju you own, and grants unlimited respawns so you can finish solo.",
        },
        {
            "q": "How do you stop Tiamat from healing in Kaiju Alpha?",
            "a": "Keep at least 70 Stamina if you plan to close distance with 3 Atomic Leap (30 Stamina) and immediately fire 5 Nuclear Ray (40 Stamina) when her bar switches to ABSORBING. If you only have 40–65 Stamina, skip the leap, reposition on foot or wait briefly, and fire 5 Nuclear Ray directly so you do not run dry before stunning her.",
        },
    ]
    faq_html, faq_ld = build_faq_section(faq_items, "Kaiju Alpha Boss Fight FAQ")

    main_html = f"""{bc_html}
<article class="ka-article">
  <h1>Kaiju Alpha Tiamat Boss Fight &amp; Location Guide</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; Updated {html.escape(pages_data['updated'])} &middot; Update 58 Open-Ended Boss Event (84,000 HP &middot; Event Ends: UNLIMITED)</p>

  <div class="ka-callout">
    <p><strong>Quick Loop:</strong> Click <strong>BOSS (Boss kaiju)</strong> beside SPAWN in the lobby and hit <strong>JOIN</strong>. You play as <strong>Godzilla 2024</strong> with unlimited respawns against an <strong>84,000 HP Tiamat</strong>—hold center, spam skills <strong>1 &amp; 2</strong>, and save <strong>70+ Stamina</strong> for <strong>3 Atomic Leap (30)</strong> + <strong>5 Nuclear Ray (40)</strong> (or close in on foot with <strong>40+ Stamina</strong>) to stun her <strong>ABSORBING</strong> heal.</p>
  </div>

  <figure class="ka-figure">
    {tiamat_img}
    <figcaption>The Tiamat Boss Fight displays an 84,000 HP boss bar at the top and equips you with Godzilla 2024's full moveset (skills 1–5) on the bottom left.</figcaption>
  </figure>

  <h2 id="boss-location">Where to Find the Boss Fight (No Map Portal Needed)</h2>
  <nav class="ka-toc" aria-label="On this page">
    <a href="#boss-location">Boss Location &amp; Entry</a>
    <a href="#tiamat-moveset">G24 Stamina Costs &amp; Boss Phases</a>
    <a href="#how-to-beat-tiamat">6-Step Winning Strategy</a>
    <a href="#rewards-and-past-bosses">Rewards &amp; Past Bosses</a>
    <a href="#faq">Boss FAQ</a>
  </nav>
  <p>Older event guides required searching the open map for boss portals, but Update 58 moved the <strong>Tiamat Boss Fight</strong> directly into the lobby launch bar with an <code>Event Ends: UNLIMITED</code> duration:</p>
  <ol class="ka-steps">
    <li><strong>Join the official server:</strong> Launch <a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Official Kaiju Alpha (Place 127403135954624)</a> and click <strong>PLAY</strong> from the main menu.</li>
    <li><strong>Click BOSS (Boss kaiju):</strong> At the bottom center of the character selection lobby, click the <strong>BOSS</strong> button immediately to the left of the gold <strong>SPAWN</strong> button.</li>
    <li><strong>Press JOIN:</strong> On the <em>TIAMAT: Boss Fight</em> event screen, click <strong>JOIN</strong> to teleport directly into the harbor boss arena.</li>
  </ol>
  <figure class="ka-figure">
    {lobby_img}
    <figcaption>Select BOSS (Boss kaiju) directly beside SPAWN in the Update 58 lobby to open the Tiamat Boss Fight screen.</figcaption>
  </figure>

  <h2 id="tiamat-moveset">Godzilla 2024 Boss Moveset &amp; Stamina Costs</h2>
  <p>You cannot swap kaiju inside the arena—every player fights as <strong>Godzilla 2024</strong> (5,250 base HP, 100 Stamina). Managing Stamina is the entire fight because letting Stamina drop below 40 prevents you from interrupting Tiamat's heal:</p>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Key</th><th>Skill Name</th><th>Stamina Cost</th><th>Role in Tiamat Boss Fight</th></tr></thead>
      <tbody>
        <tr><td><strong>1</strong></td><td>Monarch's Claws</td><td><strong>5 STA</strong></td><td>Primary spam attack; ultra-low cost keeps your Stamina above 40 while chipping HP steadily.</td></tr>
        <tr><td><strong>2</strong></td><td>Apex Tail Slam</td><td><strong>15 STA</strong></td><td>Secondary melee damage paired with skill 1 whenever Tiamat surfaces near you.</td></tr>
        <tr><td><strong>3</strong></td><td>Atomic Leap</td><td><strong>30 STA</strong></td><td>Gap closer and ledge hop—essential for climbing onto harbor walls or rushing Tiamat when she teleports to heal.</td></tr>
        <tr><td><strong>4</strong></td><td>Titan's Whip</td><td><strong>25 STA</strong></td><td>Save for moments right before an intentional death reset; avoid spamming while healthy.</td></tr>
        <tr><td><strong>5</strong></td><td>Nuclear Ray</td><td><strong>40 STA</strong></td><td><strong>Mandatory heal interrupt.</strong> Fire at close-to-mid range during <code>ABSORBING</code> to stun Tiamat and cancel healing.</td></tr>
      </tbody>
    </table>
  </div>

  <h2 id="how-to-beat-tiamat">How to Beat Tiamat Boss Fast (6-Step Strategy)</h2>
  <p>Even with clean execution, solo creator runs through Tiamat's <strong>84,000 HP</strong> pool typically take roughly <strong>10 to 20 minutes</strong> depending on heal-interrupt timing. Follow this exact loop to avoid missed stuns:</p>
  <ol class="ka-steps">
    <li><strong>Hold the center of the harbor:</strong> Never chase Tiamat to the far map edges. Tiamat automatically teleports back to your position during <code>ATTACKING</code>, and staying centered cuts travel time to every random heal spot.</li>
    <li><strong>Stick to skills 1 and 2 during normal combat:</strong> Spam <strong>1 Monarch's Claws (5 STA)</strong> and weave in <strong>2 Apex Tail Slam (15 STA)</strong> so your Stamina stays near <strong>70+</strong> (enough for both a 30-STA leap and a 40-STA beam) or at least <strong>40+</strong> if you plan to beam without leaping.</li>
    <li><strong>Attack inside the red circle immediately:</strong> When the glowing red danger zone appears across the harbor, start swinging right away—hits register on Tiamat even before her model fully surfaces.</li>
    <li><strong>Watch for the 80% HP heal trigger (<code>ABSORBING</code>):</strong> Starting around 80% HP, Tiamat teleports to a random edge energy node and her top status bar flips to <strong>ABSORBING</strong>.</li>
    <li><strong>Check Stamina before leaping and firing 5 Nuclear Ray:</strong> With <strong>70+ Stamina</strong>, use <strong>3 Atomic Leap (30 STA)</strong> to close distance and immediately fire <strong>5 Nuclear Ray (40 STA)</strong> to stun Tiamat. If you only have <strong>40–65 Stamina</strong>, walk or lightly reposition first instead of leaping so you still have 40 Stamina left to fire the beam at close-to-mid range.</li>
    <li><strong>Use unlimited respawns to reset Stamina and position:</strong> If your HP is low or your Stamina is drained right after interrupting a heal, dump skills 3–4 and let Tiamat finish you. Respawning instantly restores full 5,250 HP, full 100 Stamina, and centers your position for the next cycle.</li>
  </ol>
  <figure class="ka-figure">
    {red_img}
    <figcaption>During the ATTACKING phase, melee attacks still connect on Tiamat inside the glowing red harbor radius.</figcaption>
  </figure>
  <figure class="ka-figure">
    {absorb_img}
    <figcaption>When the top boss status changes to ABSORBING, dash closer and hit Tiamat with 5 Nuclear Ray to stun her and stop health regeneration.</figcaption>
  </figure>

  <h2 id="rewards-and-past-bosses">Tiamat Boss Rewards &amp; Past Event Bosses</h2>
  <ul>
    <li><strong>Tiamat Clear Outcome (Update 58 Launch Footage):</strong> In Update 58 launch gameplay clears, defeating Tiamat drops her into the harbor and returns the player to the main game without a separate kaiju unlock popup. Community discussions expect the boss to tie into future <strong>Evolved Godzilla</strong> progression, but check your in-game reward screen for any post-patch changes.</li>
    <li><strong>Previous Event Bosses (Shin Eva / Halloween):</strong> Older search terms like <em>Shin Eva boss</em> and <em>Halloween boss</em> refer to the limited-time October–November 2026 Halloween event (which paired with the 3,000-Token Shin Eva Godzilla shop unlock and Lv.100 Godzilla in Hell Battlepass). That event boss is no longer active in Update 58.</li>
  </ul>

  {faq_html}
  {build_related(pages_data, page_meta['related'])}
</article>"""

    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Kaiju Alpha Boss Guide — How to Beat Tiamat Boss",
        description="Beat the 84,000 HP Tiamat Boss in Kaiju Alpha Update 58: lobby BOSS button entry, Godzilla 2024 stamina costs, ABSORBING heal interrupt, and fast solo loop.",
        url=url,
        og_image=f"/assets/{SLUG}/frames/tiamat-boss-fight.webp",
        data_format="location",
        body_classes="ka-theme ka-guide",
        extra_css=[f"/assets/{SLUG}/theme.css"],
        main_html=main_html,
        json_lds=[bc_ld, faq_ld],
        include_adsense=True,
        lang="en",
    )


def build_tier_list_page(pages_data: dict, roster_data: dict, updates: list[dict]) -> str:
    bc_html, bc_ld = build_breadcrumb(pages_data, "Tier List", f"/{SLUG}/tier-list/")
    page_meta = next(p for p in pages_data["pages"] if p["slug"] == "tier-list")
    roster = roster_data["kaiju"]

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
            "q": "Where does Update 58's Godzilla 2024 rank?",
            "a": "Godzilla 2024 enters S Tier in Update 58 with 5,250 to 7,150 HP, 14–17 Speed, 100–200 Energy, 2%–7%/s Regen, and a Level 50 Supercharged V mode powered by destroyed industrial Thermo Towers.",
        },
        {
            "q": "Which kaiju is best if you do not want to buy a Robux gamepass?",
            "a": "Space Godzilla (500,000 Cells), Godzilla 2024 (400,000 Cells), and Shimo (300,000 Cells) offer the strongest Cells-only power spikes before committing to Destoroyah Final Form (1.5M) or Godzilla Ultima (2M).",
        },
    ]
    faq_html, faq_ld = build_faq_section(faq_items, "Kaiju Alpha Tier List FAQ")

    main_html = f"""{bc_html}
<article class="ka-article">
  <h1>Kaiju Alpha Tier List — Best Kaiju Ranked</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; Updated {html.escape(pages_data['updated'])} &middot; {html.escape(roster_data['ranking_scope'])} &middot; {len(roster)} Featured Kaiju</p>

  <p>Rankings combine community tier lists, creator PvP showcases, and recorded HP, mobility, and unlock costs across {len(roster)} key kaiju—now updated with <strong>Update 58's Godzilla 2024</strong>. Click any icon to jump to its cost row.</p>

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
        <tr><td><strong>Update 58 All-Rounder</strong></td><td>Godzilla 2024</td><td>5,250–7,150 HP, 14–17 Speed, fast 5-STA claw combos, and Level 50 Supercharged V burst</td><td>Requires destroying an industrial Thermo Tower to charge Supercharged mode</td></tr>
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
    <li><strong>Update 58 Return (Dec 20, 2026):</strong> Added <strong>Godzilla 2024</strong> (5,250–7,150 HP, 14–17 Speed, 750,000 Cells Limit Break, Level 50 Supercharged V mode), the open-ended <a href="/kaiju-alpha/boss-guide/">Tiamat Boss Fight</a>, and a 5-stat Skill Points system (40 points at Level 200).</li>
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
        description=f"Kaiju Alpha Roblox tier list ranking {len(roster)} top kaiju from S+ to C—including Update 58 Godzilla 2024—with Cell prices, HP, and unlock chains.",
        url=f"/{SLUG}/tier-list/",
        og_image=f"/assets/{SLUG}/icons/destoroyah-final-form.webp",
        data_format="tier",
        body_classes="ka-theme ka-guide",
        extra_css=[f"/assets/{SLUG}/theme.css"],
        main_html=main_html,
        json_lds=[bc_ld, faq_ld],
        include_adsense=True,
        lang="en",
    )


def build_cells_page(pages_data: dict, roster_data: dict, updates: list[dict]) -> str:
    bc_html, bc_ld = build_breadcrumb(pages_data, "Cells & Builds", f"/{SLUG}/cells-and-leveling/")
    page_meta = next(p for p in pages_data["pages"] if p["slug"] == "cells-and-leveling")
    by_id = {k["id"]: k for k in roster_data["kaiju"]}

    quests_img = img_tag(
        f"/assets/{SLUG}/frames/daily-quests-hud.webp",
        "Kaiju Alpha gameplay screen showing the Daily Quests panel on the right, bottom level progress bar, and skills 1 through 5",
        eager=True,
    )
    stats_img = img_tag(
        f"/assets/{SLUG}/frames/godzilla-2024-stats-ui.webp",
        "Kaiju Alpha Update 58 Skill Points panel showing five upgradeable stats (Health, Strength, Speed, Regen, Energy) up to level 10 each and Limit Break options",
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
            "q": "Can you max all five stats at Level 200 in Update 58?",
            "a": "No. Update 58 expanded the STATS panel to 5 attributes (Health, Strength, Speed, Regen, Energy) with 10 levels each (50 total slots), while Level 200 Limit Break grants 40 Skill Points—so you max 4 stats or split points by playstyle.",
        },
        {
            "q": "How much does Limit Break cost and can you reset Skill Points?",
            "a": "Limit Break raises your kaiju cap from Level 100 to 200 (for example, Godzilla 2024 costs 750,000 Cells or 400 Robux to Limit Break). You can retract and reallocate Skill Points anytime using the minus controls in the STATS panel.",
        },
    ]
    faq_html, faq_ld = build_faq_section(faq_items, "Cells, Builds & Leveling FAQ")

    main_html = f"""{bc_html}
<article class="ka-article">
  <h1>Kaiju Alpha Cells Farming, Leveling &amp; Skill Points Builds</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; Updated {html.escape(pages_data['updated'])} &middot; Update 58 Beginner to Level 200 5-Stat Build Route</p>

  <div class="ka-callout">
    <p><strong>First 30 Minutes Plan:</strong></p>
    <ol class="ka-steps">
      <li><strong>Join a full official server</strong> (Place 127403135954624) with a free starter (Godzilla 1954 or Junior).</li>
      <li><strong>Clear Daily Quests</strong> (building sweeps and timed survival) for early XP.</li>
      <li><strong>Tag brawls for assists</strong>—multi-target damage outpays slow 1v1 duels.</li>
      <li><strong>Unlock Shin Godzilla (13.75k) or Biollante (50k)</strong> for fast AoE farming.</li>
      <li><strong>Redeem playtime codes</strong> at 10, 30, and 60 minutes via main-menu OPTION &rarr; SETTINGS.</li>
      <li><strong>Allocate Skill Points</strong> into Health, Strength, and Regen every 5 levels in the Update 58 STATS panel.</li>
    </ol>
  </div>

  <h2 id="cells-farming">Fastest Ways to Farm Cells &amp; EXP</h2>
  <nav class="ka-toc" aria-label="On this page">
    <a href="#cells-farming">Fast Cell Farming</a>
    <a href="#best-grinders">Best Grinding Kaiju</a>
    <a href="#skill-points">5-Stat Skill Builds (Lv.200)</a>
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
        <tr><td><strong>Double Weekend &amp; Code Boosts</strong></td><td>Grinding 100-kill or Lv.100 prereqs</td><td>Save multi-hour EXP and Cell boosts (such as 1MILLIONMEMBERS) for heavy prerequisites like Destoroyah Aggregate, Scylla, or Godzilla 2019.</td></tr>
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

  <h2 id="skill-points">Update 58 5-Stat Skill Points Builds &amp; Limit Break</h2>
  <p>Update 58 rebuilt the character <strong>STATS</strong> panel around <strong>5 upgradeable stats</strong> (<code>HEALTH</code>, <code>STRENGTH</code>, <code>SPEED</code>, <code>REGEN</code>, <code>ENERGY</code>), each capped at <strong>LV 10 / 10</strong> (50 total upgrade slots). Because every 5 levels awards 1 Skill Point (<strong>20 points at Level 100</strong>; <strong>40 points at Level 200 Limit Break</strong>—for example, Godzilla 2024 Limit Break costs 750,000 Cells or 400 Robux), you cannot max all five bars at once. Points can be freely retracted and reallocated anytime with the minus buttons.</p>
  <figure class="ka-figure">
    {stats_img}
    <figcaption>The Update 58 STATS tab displays all five stat tracks (Health, Strength, Speed, Regen, Energy) up to LV 10/10 plus Limit Break costs in Cells or Robux.</figcaption>
  </figure>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Build / Kaiju Archetype</th><th>Level 100 (20 pts)</th><th>Level 200 Limit Break (40 pts)</th><th>Why This Split Wins</th></tr></thead>
      <tbody>
        <tr><td><strong>PvP Bruisers (Godzilla 2024 / Destoroyah / Burning)</strong></td><td>10 Health, 10 Strength</td><td>10 Health, 10 Strength, 10 Regen, 10 Speed (0 Energy)</td><td>Maximizes duel survivability (e.g., 7,150 HP &amp; 7%/s Regen on G24) while low-cost melee combos keep Energy pressure manageable.</td></tr>
        <tr><td><strong>Beam &amp; AoE Grinders (Biollante / Shin / Ultima)</strong></td><td>10 Strength, 10 Energy</td><td>10 Strength, 10 Energy, 10 Health, 10 Regen (0 Speed)</td><td>Larger Energy pools fuel constant Tendril Whip, Back Beam, and Atomic Breath uptime during crowded server brawls.</td></tr>
        <tr><td><strong>Aerial Skirmishers (Monster Zero / Space Godzilla)</strong></td><td>10 Speed, 10 Strength</td><td>10 Speed, 10 Strength, 10 Energy, 10 Regen (0 Health)</td><td>Dictates engagement distance in the air while faster Regen and Energy sustain hit-and-run beam pressure.</td></tr>
      </tbody>
    </table>
  </div>

  <h2 id="controls">Controls Reference (PC &amp; Mobile)</h2>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Input (PC)</th><th>Action</th><th>Combat Rule</th></tr></thead>
      <tbody>
        <tr><td><strong>1, 2, 3, 4</strong></td><td>Skills / Attacks 1 through 4</td><td>Tap on-screen bottom buttons on mobile; weave low-cost skills 1–2 before heavy finishers.</td></tr>
        <tr><td><strong>5</strong></td><td>Ultimate / Beam Ability</td><td>High stamina or gauge cost (e.g., Godzilla 2024's 40-STA Nuclear Ray, Ultima's Red Mist storm, or SpaceG's Crystal Garden).</td></tr>
        <tr><td><strong>V</strong></td><td>Supercharged Mode (Godzilla 2024, Lv.50+)</td><td>Costs 50 Stamina after destroying an industrial Thermo Tower and absorbing energy near the wreckage. <a href="/kaiju-alpha/unlocks-and-locations/#godzilla-2024-supercharged">See Thermo Tower steps</a>.</td></tr>
        <tr><td><strong>Shift</strong></td><td>Sprint</td><td>Repositions quickly on land or water; avoid burning all Stamina before a beam interrupt.</td></tr>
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
        description="Learn how to farm Cells fast in Kaiju Alpha Update 58: assist tagging, Biollante grinding, 5-stat 40-point Skill builds, Limit Break, and V controls.",
        url=f"/{SLUG}/cells-and-leveling/",
        og_image=f"/assets/{SLUG}/frames/daily-quests-hud.webp",
        data_format="beginner",
        body_classes="ka-theme ka-guide",
        extra_css=[f"/assets/{SLUG}/theme.css"],
        main_html=main_html,
        json_lds=[bc_ld, faq_ld],
        include_adsense=True,
        lang="en",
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
    thermo_img = img_tag(
        f"/assets/{SLUG}/frames/thermo-tower-supercharge.webp",
        "Godzilla 2024 standing beside burning destroyed industrial Thermo Towers with glowing absorption icons floating above the wreckage",
        eager=False,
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
        ("godzilla-2024", "400,000 Cells", "Community-reported: Lv.100 Godzilla 2014, 2019 & 2021 (50 kills each) + Lv.50 Scylla (100 kills)"),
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
            "q": "How do you activate Godzilla 2024's V Supercharged mode?",
            "a": "Level Godzilla 2024 to at least Level 50, walk into an industrial area on the map, destroy a Thermo Tower, and stand beside the burning wreckage when the floating power icon appears. Press V with at least 50 Stamina to absorb energy and trigger Supercharged mode.",
        },
        {
            "q": "How many Monster Zero skull spawn spots exist on the map?",
            "a": "Pre-Update 58 community maps track 10 recurring landmark spawn spots across coastal, city, and desert zones. Because Update 58 revamped the map on December 20, 2026, use a flying loop and server-hop while checking your live Monster Zero unlock panel.",
        },
        {
            "q": "How many Archetypes do you need for Godzilla Ultima?",
            "a": "Community Wiki records list 10 Archetypes alongside 2,000,000 Cells and Level 100 plus 100 kills on Godzilla Aquatilis, Godzilla Amphibia, Godzilla Terrestris, and Jet Jaguar Beta.",
        },
        {
            "q": "Does Secret Arena Island unlock a secret kaiju?",
            "a": "No exclusive unlock or drop mechanic has been confirmed on Secret Arena Island; it serves as a hidden scenic arena featuring two giant statues and a central stone platform.",
        },
    ]
    faq_html, faq_ld = build_faq_section(faq_items, "Unlocks & Locations FAQ")

    main_html = f"""{bc_html}
<article class="ka-article">
  <h1>Kaiju Alpha Unlocks, Godzilla 2024 &amp; Map Locations</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; Updated {html.escape(pages_data['updated'])} &middot; Update 58 Endgame Chains, Thermo Towers &amp; Landmarks</p>

  <div class="ka-callout">
    <p><strong>Quick Route (Update 58):</strong> Fly Showa Rodan or Mothra across coastal peaks, city ridges, and the Desert arch for skulls and Archetypes, or head to industrial Thermo Towers to charge <strong>Godzilla 2024's Level 50 Supercharged (V)</strong> form. Looking for the <strong>Tiamat Boss</strong>? Enter directly from the lobby via our <a href="/kaiju-alpha/boss-guide/">Tiamat Boss Guide</a>.</p>
  </div>

  <figure class="ka-figure">
    {desert_img}
    <figcaption>Aerial sweep over the Desert stone arch landmark during a Monster Zero skull run.</figcaption>
  </figure>

  <h2 id="endgame-unlocks">Endgame Kaiju Unlock Requirements</h2>
  <nav class="ka-toc" aria-label="On this page">
    <a href="#endgame-unlocks">Endgame Unlock Table</a>
    <a href="#godzilla-2024-supercharged">Godzilla 2024 &amp; Thermo Towers</a>
    <a href="#monster-zero-skulls">Monster Zero Skulls</a>
    <a href="#ultima-archetypes">Ultima Archetypes</a>
    <a href="#secret-arena-island">Secret Arena Island</a>
  </nav>
  <p>Plan prerequisite chains before spending Cells so you avoid leveling dead-end picks. Space Godzilla, Shimo, and Godzilla 2024 deliver fast endgame value, while Destoroyah Final Form and Godzilla Ultima require multi-character Level 100 and 100-kill grinds.</p>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Kaiju</th><th>Cell / Event Cost</th><th>Prerequisites (Community-Reported)</th></tr></thead>
      <tbody>{''.join(u_rows)}</tbody>
    </table>
  </div>

  <h2 id="godzilla-2024-supercharged">Godzilla 2024 Unlock &amp; Thermo Tower Supercharged (V)</h2>
  <p>Community Wiki entries list <strong>400,000 Cells</strong> plus <strong>Level 100 Godzilla 2014, 2019, and 2021 (50 kills each)</strong> and <strong>Level 50 Scylla (100 kills)</strong> for Update 58's <strong>Godzilla 2024</strong> (veteran accounts with maxed MonsterVerse trees may find it immediately unlocked). Reaching <strong>Level 50</strong> unlocks the <strong>V Supercharged</strong> transformation, which cannot be pressed randomly—attempting it displays the system prompt <em>Destroy a Thermo tower and stand near its wreckage to absorb power</em>:</p>
  <ol class="ka-steps">
    <li><strong>Reach Level 50 on Godzilla 2024:</strong> Use active <a href="/kaiju-alpha/codes/">level codes</a> or crowded server assist tagging to clear Level 50 quickly.</li>
    <li><strong>Head to an industrial zone:</strong> Look for tall cylindrical power/Thermo Towers clustered among factory buildings on the revamped map.</li>
    <li><strong>Destroy the Thermo Tower:</strong> Smash the tower structure until flames and glowing circular energy icons appear above the burning rubble.</li>
    <li><strong>Stand near the wreckage &amp; press V (50 Stamina):</strong> Absorb energy into your Supercharger Energy gauge (up to 350) to enter Supercharged mode with enhanced nuclear-pulse burst.</li>
  </ol>
  <figure class="ka-figure">
    {thermo_img}
    <figcaption>Stand beside destroyed industrial Thermo Towers when the glowing energy icons appear above the flames, then press V (Level 50+, 50 Stamina) to charge Supercharged mode.</figcaption>
  </figure>

  <h2 id="monster-zero-skulls">Monster Zero Skull Spawn Landmarks &amp; Server Hopping</h2>
  <p>Community Wiki entries list <strong>400,000 Cells</strong> and <strong>Level 100 Godzilla 2019</strong> for <strong>Monster Zero (King Ghidorah)</strong>, while community-reported landmark routes also track <strong>10 recurring skull spawn spots</strong> across coastal ruins, mountain ridges, and desert stone arches (10 is the count of recurring spawn landmarks rather than a confirmed 10-skull pickup total—verify the live requirement on your in-game unlock panel in Update 58).</p>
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
        description="Full Kaiju Alpha unlock requirements for Godzilla 2024 (plus Thermo Tower Supercharged V), Destoroyah, Ultima, and Monster Zero—plus Secret Arena Island.",
        url=f"/{SLUG}/unlocks-and-locations/",
        og_image=f"/assets/{SLUG}/frames/secret-arena-island.webp",
        data_format="location",
        body_classes="ka-theme ka-guide",
        extra_css=[f"/assets/{SLUG}/theme.css"],
        main_html=main_html,
        json_lds=[bc_ld, faq_ld],
        include_adsense=True,
        lang="en",
    )


def build_about_page(pages_data: dict, roster_data: dict, updates: list[dict]) -> str:
    main_html = f"""<article class="ka-article">
  <h1>About the Kaiju Alpha Guide Hub</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; Updated {html.escape(pages_data['updated'])}</p>
  <p>This Kaiju Alpha hub on {html.escape(pages_data['site_name'])} is an unofficial fan reference built to track Update 58 server status, official Place ID verification, active code status (in English, Spanish, and Portuguese), Tiamat Boss Fight strategy, update schedules, community tier lists, Cell farming, 5-stat Skill Points builds, and endgame unlock chains for the Roblox game Kaiju Alpha.</p>
  <h2>Editorial Independence</h2>
  <p>We are not affiliated with, endorsed by, or sponsored by SULU OPPA (formerly SULU KAKA), Toho Company Ltd., Legendary Entertainment, or Roblox Corporation. All kaiju names, models, and trademarks belong to their respective owners.</p>
  <h2>How Information Is Compiled</h2>
  <ul>
    <li><strong>Official Roblox Group &amp; Place Verification:</strong> Group ownership, verification badges, and active game entries (Place 127403135954624 under blue-verified Group 706620526) are checked directly against Roblox public APIs to separate the official SULU OPPA game from unofficial reuploads like MSEGI and SEJME.</li>
    <li><strong>Roster Data &amp; Boss Mechanics:</strong> Cell costs, base-to-max HP, stamina costs, 5-stat upgrades, and unlock prerequisites across {len(roster_data['kaiju'])} featured kaiju are compiled from in-game HUD captures, community Wiki records, and gameplay showcases. Entries awaiting confirmation are labeled Unverified rather than estimated.</li>
    <li><strong>Regular Status Reviews:</strong> Code entries carry explicit review dates so expired promotions or patch changes are flagged promptly across all supported languages.</li>
  </ul>
  <h2>Hub Coverage &amp; Corrections</h2>
  <p>This hub covers <a href="/kaiju-alpha/codes/">Codes</a> (<a href="/kaiju-alpha/es/codigos/" hreflang="es">ES</a> / <a href="/kaiju-alpha/pt/codigos/" hreflang="pt-BR">PT</a>), <a href="/kaiju-alpha/tier-list/">Tier List</a>, <a href="/kaiju-alpha/boss-guide/">Tiamat Boss Guide</a>, <a href="/kaiju-alpha/updates-and-schedule/">Updates &amp; Schedule</a>, <a href="/kaiju-alpha/cells-and-leveling/">Cells &amp; Builds</a>, and <a href="/kaiju-alpha/unlocks-and-locations/">Unlocks &amp; Locations</a>. To report a new code, balance shift, or map change, reach our team on the <a href="/kaiju-alpha/contact/">Contact page</a>.</p>
</article>"""
    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="About the Kaiju Alpha Guide Hub",
        description="Learn how MonsterSurvivors.plus compiles Kaiju Alpha Update 58 status, codes, Tiamat Boss strategy, tier lists, and unlock guides.",
        url=f"/{SLUG}/about/",
        og_image=f"/assets/{SLUG}/promo/hero.webp",
        data_format="other",
        body_classes="ka-theme ka-guide",
        extra_css=[f"/assets/{SLUG}/theme.css"],
        main_html=main_html,
        json_lds=[],
        include_adsense=False,
        lang="en",
    )


def build_contact_page(pages_data: dict, updates: list[dict]) -> str:
    email = pages_data["contact_email"]
    main_html = f"""<article class="ka-article">
  <h1>Contact the Kaiju Alpha Guide Team</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; Updated {html.escape(pages_data['updated'])}</p>
  <p>Email our editorial team at <a href="mailto:{html.escape(email)}">{html.escape(email)}</a> to report new Kaiju Alpha Update 58/59 codes, Tiamat Boss reward updates, Godzilla 2024 balance tweaks, or map corrections.</p>
  <h2>Topics We Handle</h2>
  <ul>
    <li>Official SULU OPPA server status changes, Update 59 patch notes, and verified Roblox place updates.</li>
    <li>Newly released or expired Kaiju Alpha promo codes and playtime requirements (EN / ES / PT).</li>
    <li>Tiamat Boss Fight reward changes, Evolved Godzilla unlocks, and 5-stat Skill Point balancing.</li>
    <li>Updated Monster Zero skull, Archetype, or Thermo Tower locations on the Update 58 revamped map.</li>
    <li>Screenshot attribution or copyright inquiries.</li>
  </ul>
  <p>As an unofficial fan guide, we cannot restore Roblox accounts, refund Robux spent on clone servers, or modify in-game progress. For account or moderation help, contact SULU OPPA or Roblox Support directly.</p>
</article>"""
    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Contact the Kaiju Alpha Guide Team",
        description="Contact MonsterSurvivors.plus to report Kaiju Alpha codes, Update 58/59 patch changes, Tiamat Boss updates, or corrections.",
        url=f"/{SLUG}/contact/",
        og_image=f"/assets/{SLUG}/promo/hero.webp",
        data_format="other",
        body_classes="ka-theme ka-guide",
        extra_css=[f"/assets/{SLUG}/theme.css"],
        main_html=main_html,
        json_lds=[],
        include_adsense=False,
        lang="en",
    )


def run_self_tests(pages_data: dict, codes_data: dict, roster_data: dict) -> None:
    """Explicit runtime assertions covering EN/ES/PT 0/1/2/3 codes, exact expiry, review_by, live=False, date decoupling, hreflang, and new pages."""
    def make_code(name: str, added: str = "2026-12-10", expires_at=None, review_by="2026-12-30"):
        return {
            "code": name,
            "reward_summary": "10x Levels",
            "reward_summary_es": "10 niveles",
            "reward_summary_pt": "10 níveis",
            "levels_bonus": 10,
            "cells_bonus": 0,
            "boost_hours": 0,
            "requirement": f"Play 15m for {name}",
            "requirement_es": f"Jugar 15m para {name}",
            "requirement_pt": f"Jogar 15m para {name}",
            "added": added,
            "expires_at": expires_at,
            "review_by": review_by,
        }

    # 1. Historical replay before codes added -> 0 active codes + zero stale code names in EN/ES/PT
    act_hist, exp_hist, rev_hist = filter_active_codes(codes_data, parse_iso("2026-11-01T00:00:00Z"))
    if len(act_hist) != 0:
        raise RuntimeError(f"Historical replay test failed: expected 0, got {len(act_hist)}")
    upd_0 = dynamic_updates(pages_data, codes_data, act_hist, len(roster_data["kaiju"]))
    for builder, label in [(build_codes_page, "EN"), (build_codes_es_page, "ES"), (build_codes_pt_page, "PT")]:
        z_html = builder(pages_data, codes_data, act_hist, exp_hist, rev_hist, upd_0)
        for c in codes_data.get("active_codes", []):
            if c["code"] in z_html:
                raise RuntimeError(f"Stale code {c['code']} leaked into 0-code {label} HTML")

    # 2. Single active code -> singular grammar across EN/ES/PT + no removed code leaked
    one_data = dict(codes_data, active_codes=[make_code("SOLOCODE1")])
    act_1, exp_1, rev_1 = filter_active_codes(one_data, parse_iso("2026-12-23T12:00:00Z"))
    if len(act_1) != 1:
        raise RuntimeError(f"1-code test failed: got {len(act_1)}")
    upd_1 = dynamic_updates(pages_data, one_data, act_1, len(roster_data["kaiju"]))
    hub_1 = build_hub_page(pages_data, one_data, roster_data, act_1, rev_1, upd_1)
    codes_1 = build_codes_page(pages_data, one_data, act_1, exp_1, rev_1, upd_1)
    es_1 = build_codes_es_page(pages_data, one_data, act_1, exp_1, rev_1, upd_1)
    pt_1 = build_codes_pt_page(pages_data, one_data, act_1, exp_1, rev_1, upd_1)
    if "1 codes" in hub_1 or "1 tracked codes" in hub_1 or "1 tracked codes" in codes_1 or "1 active codes" in codes_1:
        raise RuntimeError("1-code singular grammar regression in EN Hub/Codes HTML")
    if "1 códigos rastreados" in es_1 or "1 códigos rastreados" in pt_1:
        raise RuntimeError("1-code singular grammar regression in ES/PT Codes HTML")
    for h_doc, tag in [(codes_1, "EN"), (es_1, "ES"), (pt_1, "PT")]:
        if "SOLOCODE1" not in h_doc:
            raise RuntimeError(f"1-code {tag} failed to render SOLOCODE1 dynamically")
        for c in codes_data.get("active_codes", []):
            if c["code"] in h_doc:
                raise RuntimeError(f"1-code {tag} leaked stale code {c['code']}")

    # 2b. Mid-timeline replay (2026-12-18) -> keeps pre-U58 codes only
    act_mid, _, _ = filter_active_codes(codes_data, parse_iso("2026-12-18T12:00:00Z"))
    mid_names = {c["code"] for c in act_mid}
    for c in codes_data.get("active_codes", []):
        if c.get("added", "") > "2026-12-18" and c["code"] in mid_names:
            raise RuntimeError(f"Mid-timeline replay leaked future code {c['code']}")

    # 3. Exact boundary expiry (expires_at == as_of -> expired immediately)
    three_data = dict(codes_data, active_codes=[
        make_code("CODE_A"),
        make_code("CODE_B"),
        make_code("CODE_EXP", expires_at="2026-12-20T00:00:00Z"),
    ])
    act_exact, exp_exact, _ = filter_active_codes(three_data, parse_iso("2026-12-20T00:00:00Z"))
    if len(act_exact) != 2 or not any(e["code"] == "CODE_EXP" for e in exp_exact):
        raise RuntimeError(f"Exact-boundary expiry test failed: active={len(act_exact)}")
    all3_act, _, _ = filter_active_codes(three_data, parse_iso("2026-12-19T23:59:59Z"))
    if len(all3_act) != 3:
        raise RuntimeError(f"Pre-expiry 3-code test failed: expected 3, got {len(all3_act)}")

    # 4. Past review_by -> triggers review_due warning while retaining active count
    rev_fixture = dict(codes_data, active_codes=[make_code("REV_TEST", review_by="2026-12-30")])
    act_rev, _, rev_due = filter_active_codes(rev_fixture, parse_iso("2027-01-02T00:00:00Z"))
    if len(act_rev) != 1 or "2026-12-30" not in rev_due:
        raise RuntimeError(f"Review_by test failed: active={len(act_rev)}, rev_due={rev_due}")

    # 5. code_system_live = False -> 0 active codes + fallback copy + zero stale leakage
    off_data = dict(codes_data, code_system_live=False)
    act_off, exp_off, rev_off = filter_active_codes(off_data, parse_iso("2026-12-23T12:00:00Z"))
    if len(act_off) != 0:
        raise RuntimeError(f"code_system_live=False test failed: got {len(act_off)}")
    upd_off = dynamic_updates(pages_data, off_data, act_off, len(roster_data["kaiju"]))
    for builder, expect, tag in [
        (build_codes_page, "No active codes are currently listed", "EN"),
        (build_codes_es_page, "No hay códigos activos listados", "ES"),
        (build_codes_pt_page, "Nenhum código ativo listado", "PT"),
    ]:
        off_html = builder(pages_data, off_data, act_off, exp_off, rev_off, upd_off)
        if expect not in off_html:
            raise RuntimeError(f"Zero-active-codes fallback missing in {tag}")
        for c in codes_data.get("active_codes", []):
            if c["code"] in off_html:
                raise RuntimeError(f"Stale code {c['code']} leaked into {tag} when code_system_live=False")

    # 6. Date decoupling: codes_data.updated differs from pages_data.updated
    decoupled_codes = dict(codes_data, updated="2026-12-29")
    upd_dec = dynamic_updates(pages_data, decoupled_codes, act_1, len(roster_data["kaiju"]))
    c_dec = build_codes_page(pages_data, decoupled_codes, act_1, exp_1, rev_1, upd_dec)
    u_dec = build_updates_page(pages_data, decoupled_codes, act_1, upd_dec)
    if "updated 2026-12-29" not in c_dec or "as of 2026-12-29" not in u_dec:
        raise RuntimeError("Date decoupling test failed: codes check date did not track codes_data.updated")

    # 7. Bidirectional hreflang check across EN / ES / PT codes pages
    for h_doc, expected_lang in [(codes_1, 'lang="en"'), (es_1, 'lang="es"'), (pt_1, 'lang="pt-BR"')]:
        if expected_lang not in h_doc:
            raise RuntimeError(f"Missing html {expected_lang}")
        for req_href in [
            'hreflang="en" href="https://monstersurvivors.plus/kaiju-alpha/codes/"',
            'hreflang="es" href="https://monstersurvivors.plus/kaiju-alpha/es/codigos/"',
            'hreflang="pt-BR" href="https://monstersurvivors.plus/kaiju-alpha/pt/codigos/"',
            'hreflang="x-default" href="https://monstersurvivors.plus/kaiju-alpha/codes/"',
        ]:
            if req_href not in h_doc:
                raise RuntimeError(f"Missing bidirectional hreflang {req_href} in {expected_lang}")

    # 8. Roster integrity & new pages smoke assertions
    if len(roster_data["kaiju"]) < 19 or not any(k["id"] == "godzilla-2024" for k in roster_data["kaiju"]):
        raise RuntimeError("Roster must include Godzilla 2024 (19+ kaiju)")
    boss_html = build_boss_guide_page(pages_data, upd_1)
    if "84,000" not in boss_html or "ABSORBING" not in boss_html or "Monarch's Claws" not in boss_html:
        raise RuntimeError("Boss guide missing verified Tiamat/G24 combat data")

    print("SELF_TEST: PASS (EN/ES/PT 0/1/2/3 codes, exact-boundary expiry, review_by, live=False, date decoupling, hreflang triad, 19-kaiju roster, boss & updates pages)")


def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", default=None, help="ISO timestamp for code filtering")
    ap.add_argument("--as-of-updated", action="store_true", help="Anchor clock to data updated date (CI zero-drift)")
    ap.add_argument("--self-test", action="store_true", help="Run memory regression tests")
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
    updates = dynamic_updates(pages_data, codes_data, active_codes, len(roster_data["kaiju"]))

    outputs = {
        HUB_DIR / "index.html": build_hub_page(pages_data, codes_data, roster_data, active_codes, review_due, updates),
        HUB_DIR / "codes" / "index.html": build_codes_page(pages_data, codes_data, active_codes, expired_codes, review_due, updates),
        HUB_DIR / "es" / "codigos" / "index.html": build_codes_es_page(pages_data, codes_data, active_codes, expired_codes, review_due, updates),
        HUB_DIR / "pt" / "codigos" / "index.html": build_codes_pt_page(pages_data, codes_data, active_codes, expired_codes, review_due, updates),
        HUB_DIR / "updates-and-schedule" / "index.html": build_updates_page(pages_data, codes_data, active_codes, updates),
        HUB_DIR / "boss-guide" / "index.html": build_boss_guide_page(pages_data, updates),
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
