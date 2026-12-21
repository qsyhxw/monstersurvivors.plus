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
    # PNG
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        w, h = struct.unpack(">II", data[16:24])
        return int(w), int(h)
    # WebP (RIFF....WEBP)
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
        if exp and parse_iso(exp) < as_of:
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


def dynamic_updates(pages_data: dict, active_codes: list[dict], roster_count: int) -> list[dict]:
    if len(active_codes) == 1:
        code_title = "Update 58 Live + 1 Tracked Code & Official Place Check"
    elif active_codes:
        code_title = f"Update 58 Live + {len(active_codes)} Tracked Codes (EN / ES / PT)"
    else:
        code_title = "Update 58 Live — Codes Status Checked (0 Active)"
    return [
        {"date": pages_data["updated"], "title": code_title, "url": f"/{SLUG}/codes/"},
        {"date": pages_data["updated"], "title": "What Happened to Kaiju Alpha & Dec 20 Update 58 Return", "url": f"/{SLUG}/#what-happened"},
        {"date": pages_data["updated"], "title": f"Community Tier List Across {roster_count} Featured Kaiju", "url": f"/{SLUG}/tier-list/"},
    ]


def dynamic_hub_faq(active_codes: list[dict], codes_data: dict, roster_count: int) -> list[dict]:
    if len(active_codes) == 1:
        c = active_codes[0]
        q_codes_a = (
            f"1 tracked code is currently listed for Kaiju Alpha Update 58: {c['code']} ({c['requirement']}). "
            f"Redeem it from the main-menu Options panel inside the official Place 127403135954624 server."
        )
    elif active_codes:
        names = ", ".join(c["code"] for c in active_codes)
        q_codes_a = (
            f"{len(active_codes)} tracked codes are currently listed alongside the December 20 Update 58 return: {names}. "
            f"Redeem them from the main-menu Options panel inside the official SULU OPPA server (Place 127403135954624) and check any playtime requirement."
        )
    else:
        q_codes_a = "No active codes are currently listed for Kaiju Alpha. Check the Codes page for newly released Update 58 promotions."
    return [
        {
            "q": "What happened to Kaiju Alpha on Roblox?",
            "a": "On December 3, 2026, the blue-verified SULU OPPA team set the original Kaiju Alpha experience to private as a precaution during a Toho DMCA copyright takedown wave across Roblox kaiju games. Unverified clones such as MSEGI and SEJME appeared while the original game was offline.",
            "link_label": "See full timeline & official vs clone check",
            "link_url": f"/{SLUG}/#what-happened",
        },
        {
            "q": "When is Kaiju Alpha coming back? Is it back now?",
            "a": "Yes — the official Kaiju Alpha returned to public access on December 20, 2026 under the blue-verified SULU OPPA group (Place ID 127403135954624) with Update 58, adding Godzilla 2024 and a revamped map while keeping existing player progress.",
            "link_label": "Check Update 58 return details",
            "link_url": f"/{SLUG}/#what-happened",
        },
        {
            "q": "What are the latest Kaiju Alpha codes?",
            "a": q_codes_a,
            "link_label": "Open the Codes page",
            "link_url": f"/{SLUG}/codes/",
        },
        {
            "q": "What is the strongest kaiju in Kaiju Alpha?",
            "a": f"Across our {roster_count}-kaiju community tier list, Destoroyah Final Form leads 1v1 PvP with fast grounded combos and 8,600 max HP, while Godzilla Ultima (up to 9,100 HP) and Space Godzilla dominate ranged beam and area burst fights. Update 58's new Godzilla 2024 awaits full meta placement.",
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
        tagline = "Códigos actualizados de Update 58, tier list comunitaria, farmeo de Cells y desbloqueos de Kaiju Alpha en Roblox."
        disclaimer = "Guía de fans no oficial alojada en MonsterSurvivors.plus. Sin afiliación con SULU OPPA (SULU KAKA), Toho Company Ltd. ni Roblox Corporation."
        h_core, h_upd, h_off = "Guías Principales", "Actualizaciones Recientes", "Oficial"
        status_txt = "Estado: Update 58 activa (regreso el 20 dic · Godzilla 2024)"
        bottom_note = f"&copy; 2026 {html.escape(pages_data['site_name'])} &middot; Guía no oficial de fans"
        info_links = f'<a href="/{SLUG}/about/">Acerca de</a><a href="/{SLUG}/contact/">Contacto</a><a href="/privacy-policy/#{SLUG}">Privacidad</a><a href="/#more-games">Más juegos</a>'
    elif lang == "pt-BR":
        tagline = "Códigos rastreados da Update 58, tier list da comunidade, farm de Cells e desbloqueios de Kaiju Alpha no Roblox."
        disclaimer = "Guia não oficial de fãs hospedado em MonsterSurvivors.plus. Sem afiliação com SULU OPPA (SULU KAKA), Toho Company Ltd. ou Roblox Corporation."
        h_core, h_upd, h_off = "Guias Principais", "Atualizações Recentes", "Oficial"
        status_txt = "Status: Update 58 ativa (retorno em 20 dez · Godzilla 2024)"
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
      <span class="ka-pill ka-pill-live">Update 58 Live (Returned Dec 20)</span>
      <span class="ka-pill">Updated {html.escape(pages_data['updated'])}</span>
      <span class="ka-pill">Unofficial</span>
    </div>
    <p class="ka-hero-lead">Official Update 58 return status (Godzilla 2024 &amp; revamped map), tracked codes (EN / ES / PT), {len(roster)}-kaiju community tier list, fast Cell farming, and endgame unlock routes.</p>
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

<section id="what-happened" class="ka-hub-section">
  <h2>What Happened to Kaiju Alpha? Official Return Status (Update 58)</h2>
  <div class="ka-callout">
    <p><strong>Direct Answer ({html.escape(pages_data['updated'])}):</strong> Yes — Kaiju Alpha is <strong>back online on Roblox</strong>. After SULU OPPA set the original experience to private on <strong>December 3, 2026</strong> to avoid a Toho DMCA copyright strike, the official game reopened on <strong>December 20, 2026</strong> with <strong>Update 58</strong> (adding <strong>Godzilla 2024</strong> and a <strong>revamped map</strong>) while preserving player progress.</p>
  </div>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Date</th><th>Event</th><th>What It Means for Players</th></tr></thead>
      <tbody>
        <tr><td><strong>Dec 3, 2026</strong></td><td>Original server set to Private</td><td>SULU OPPA proactively hid the game during a Toho copyright crackdown across Roblox kaiju games so progress would not be deleted.</td></tr>
        <tr><td><strong>Dec 16-18, 2026</strong></td><td>Return previews &amp; clone surge</td><td>Developers teased map/UI revamps while unverified clones (MSEGI, SEJME) attracted thousands of players searching for the game.</td></tr>
        <tr><td><strong>Dec 20, 2026</strong></td><td>Official Return (Update 58 Live)</td><td>Reopened on official Place <strong>127403135954624</strong> with <strong>Godzilla 2024</strong> and a <strong>revamped map</strong>. Existing saves stayed intact.</td></tr>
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
    <p><strong>Code Status ({html.escape(pages_data['updated'])}):</strong> {html.escape(codes_data['server_status_note'])}</p>
    {review_banner}
  </div>
  {codes_preview_table}
  <p><a href="/kaiju-alpha/codes/">See full redemption steps, expired codes, and clone checks &rarr;</a> &middot; <a href="/kaiju-alpha/es/codigos/" hreflang="es">Códigos en Español</a> &middot; <a href="/kaiju-alpha/pt/codigos/" hreflang="pt-BR">Códigos em Português</a></p>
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
      <p>Track active level/Cell boosts, playtime prerequisites, and localized code pages in Spanish and Portuguese.</p>
      <ul>
        <li><a href="/kaiju-alpha/codes/">Kaiju Alpha Codes (English)</a></li>
        <li><a href="/kaiju-alpha/es/codigos/" hreflang="es">Códigos de Kaiju Alpha (Español)</a></li>
        <li><a href="/kaiju-alpha/pt/codigos/" hreflang="pt-BR">Códigos de Kaiju Alpha (Português)</a></li>
        <li><a href="/kaiju-alpha/#what-happened">What Happened &amp; Official Place Check</a></li>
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
      <p>Check Update 58 patch announcements directly from the blue-verified developer group.</p>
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
        "description": f"Kaiju Alpha Update 58 Roblox hub: Dec 20 official return status, {len(active_codes)} tracked {code_word}, {len(roster)}-kaiju tier list, Cell farming, and unlocks.",
    }
    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Kaiju Alpha Guide & Wiki — Codes, Tier List & Unlocks",
        description=f"Kaiju Alpha is back with Update 58 (Dec 20): verified Place ID, {len(active_codes)} tracked {code_word}, {len(roster)}-kaiju tier list, fast Cell farming, and unlock routes.",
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
    status_line = f"{len(active_codes)} tracked {code_count_word} &middot; Update 58 live &middot; updated {pages_data['updated']}"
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

    options_img = img_tag(
        f"/assets/{SLUG}/frames/codes-options-ui.webp",
        "Kaiju Alpha in-game Options menu displaying Camera Shake, Time Of Day, Kill Indicator, and the Code text box at the bottom",
        eager=False,
    )

    if len(active_codes) == 1:
        c = active_codes[0]
        troubleshoot_a = (
            f"First verify you launched the official blue-verified SULU OPPA game (Place 127403135954624) rather than an unverified clone like MSEGI or SEJME. "
            f"Inside the official server, open Options from the main menu while out of combat and meet the listed requirement for {c['code']} ({c['requirement']})."
        )
    elif active_codes:
        req_parts = "; ".join(f"{c['code']} ({c['requirement']})" for c in active_codes)
        troubleshoot_a = (
            f"First verify you launched the official blue-verified SULU OPPA game (Place 127403135954624) rather than an unverified clone like MSEGI or SEJME. "
            f"Inside the official server, open Options from the main menu while out of combat and meet each code's requirement: {req_parts}."
        )
    else:
        troubleshoot_a = (
            "No active codes are currently listed. When new Update 58 milestone codes release on the official SULU OPPA server (Place 127403135954624), "
            "redeem them from the main menu Options panel while out of combat and check any playtime requirement."
        )

    u58_codes = [c["code"] for c in active_codes if c.get("added", "") >= "2026-12-20"]
    if len(u58_codes) == 1:
        u58_faq_a = (
            f"Yes — following the December 20, 2026 Update 58 return (Godzilla 2024 and revamped map), 1 new code is tracked: {u58_codes[0]}. "
            f"Redeem it on the verified SULU OPPA server (Place 127403135954624) and watch the official Roblox group (1.11M+ members) for further drops."
        )
    elif u58_codes:
        u58_names = ", ".join(u58_codes)
        u58_faq_a = (
            f"Yes — following the December 20, 2026 Update 58 return (Godzilla 2024 and revamped map), {len(u58_codes)} new return codes are tracked: {u58_names}. "
            f"Redeem them from the main-menu Options panel on the verified SULU OPPA server (Place 127403135954624)."
        )
    else:
        u58_faq_a = (
            "Update 58 brought the official SULU OPPA server back online on December 20, 2026 with Godzilla 2024 and a revamped map. "
            "Watch the verified SULU OPPA Roblox group (1.11M+ members) and the active table above for newly announced milestone drops."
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
            "q": "Did Update 58 add a new Kaiju Alpha code?",
            "a": u58_faq_a,
        },
    ]
    faq_html, faq_ld = build_faq_section(faq_items, "Kaiju Alpha Codes FAQ")
    lang_bar = build_lang_switcher(pages_data, f"/{SLUG}/codes/", "Language")

    main_html = f"""{bc_html}
<article class="ka-article">
  <h1>Kaiju Alpha Codes (December 2026)</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; {status_line}</p>
  {lang_bar}

  <div class="ka-callout">
    <p><strong>Update 58 Live &amp; Clone Warning:</strong> {html.escape(codes_data['server_status_note'])}</p>
  </div>

  {active_table}

  <nav class="ka-toc" aria-label="On this page">
    <a href="#how-to-redeem">How to Redeem</a>
    <a href="#expired-codes">Expired Codes ({len(expired_codes)})</a>
    <a href="#official-channels">Official vs Clone Check</a>
    <a href="#faq">Codes FAQ</a>
  </nav>

  <h2 id="how-to-redeem">How to Redeem Kaiju Alpha Codes</h2>
  <p>Kaiju Alpha only accepts codes from the main menu while you are out of combat. If you are currently spawned on a map, wait until combat ends or respawn to return to the lobby screen.</p>
  <ol class="ka-steps">
    <li><strong>Launch the official game:</strong> Open <a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Official Kaiju Alpha (Place 127403135954624)</a> by the blue-verified <strong>SULU OPPA</strong> group before entering codes or buying any pass.</li>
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

  <h2 id="official-channels">Official Server vs Fake Clones</h2>
  <p>After the December 3 Toho DMCA privacy pause, the official Kaiju Alpha experience reopened on <strong>December 20, 2026</strong> with <strong>Update 58</strong> (Godzilla 2024 and a revamped map). However, unverified copies such as <strong>MSEGI</strong> (<code>[Godzilla 2019] Kaiju Alpha</code>, Place <code>104855309197265</code>) and <strong>SEJME</strong> (Place <code>120579043147386</code>) still appear in Roblox search results.</p>
  <p>Never buy gamepasses on clone servers or expect save data to transfer. Follow official announcements and new code releases on the <a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">{html.escape(pages_data['official_group_label'])}</a>, or read the full <a href="/kaiju-alpha/#what-happened">December 3–20 return timeline</a>.</p>

  {faq_html}
  {build_related(pages_data, page_meta['related'])}
</article>"""

    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Kaiju Alpha Codes (December 2026) — Active & Status",
        description=f"Kaiju Alpha Roblox codes for Update 58 (December 2026): {len(active_codes)} tracked level & Cell {code_count_word}, playtime rules, Options steps, and official Place ID.",
        url=f"/{SLUG}/codes/",
        og_image=f"/assets/{SLUG}/frames/codes-options-ui.webp",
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
    status_line = f"{len(active_codes)} {count_word} &middot; Update 58 activa &middot; actualizado {pages_data['updated']}"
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

    options_img = img_tag(
        f"/assets/{SLUG}/frames/codes-options-ui.webp",
        "Menú Options dentro de Kaiju Alpha mostrando la casilla Code en la parte inferior debajo de Kill Indicator",
        eager=False,
    )

    if len(active_codes) == 1:
        c = active_codes[0]
        troubleshoot_a = (
            f"Primero comprueba que estás en el servidor oficial del grupo verificado SULU OPPA (Place 127403135954624) y no en un clon como MSEGI o SEJME. "
            f"Dentro del juego oficial, abre Options desde el menú principal fuera de combate y cumple el requisito de {c['code']} ({c.get('requirement_es', c['requirement'])})."
        )
    elif active_codes:
        req_parts = "; ".join(f"{c['code']} ({c.get('requirement_es', c['requirement'])})" for c in active_codes)
        troubleshoot_a = (
            f"Primero comprueba que estás en el servidor oficial del grupo verificado SULU OPPA (Place 127403135954624) y no en una copia falsa como MSEGI o SEJME. "
            f"Abre Options desde el menú principal sin estar en combate y cumple el tiempo mínimo: {req_parts}."
        )
    else:
        troubleshoot_a = (
            "Actualmente no hay códigos activos listados. Cuando SULU OPPA publique nuevos códigos de la Update 58 en Place 127403135954624, "
            "canjéalos desde el botón Options del menú principal fuera de combate."
        )

    faq_items = [
        {
            "q": "¿Por qué no funcionan mis códigos de Kaiju Alpha?",
            "a": troubleshoot_a,
        },
        {
            "q": "¿Qué pasó con Kaiju Alpha y ya volvió a Roblox?",
            "a": "SULU OPPA puso Kaiju Alpha en privado el 3 de diciembre de 2026 por la ola de reclamos DMCA de Toho, pero el juego oficial regresó el 20 de diciembre de 2026 con la Update 58 (Godzilla 2024 y mapa renovado) en el Place 127403135954624 conservando el progreso.",
        },
        {
            "q": "¿Los códigos de Kaiju Alpha distinguen mayúsculas y minúsculas?",
            "a": "La casilla de Options acepta mayúsculas o minúsculas, aunque copiar el texto exacto con el botón Copiar evita espacios sobrantes o errores de escritura.",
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

  <h2 id="como-canjear">Cómo Canjear Códigos en Kaiju Alpha</h2>
  <p>Kaiju Alpha solo permite canjear códigos desde el menú principal cuando no estás en combate. Si ya apareciste en el mapa, espera a salir de combate o regresa a la pantalla inicial.</p>
  <ol class="ka-steps">
    <li><strong>Abre el juego oficial:</strong> Entra en <a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Kaiju Alpha oficial en Roblox (Place 127403135954624)</a> del grupo con insignia azul <strong>SULU OPPA</strong>.</li>
    <li><strong>Quédate en el menú principal:</strong> No aparezcas en el mapa antes de canjear; el cuadro de códigos se bloquea en combate.</li>
    <li><strong>Pulsa Options:</strong> Haz clic en el botón <strong>Options</strong> en el lateral izquierdo del menú principal.</li>
    <li><strong>Escribe o pega el código:</strong> Desplázate hasta la casilla <strong>Code</strong> debajo de Kill Indicator y pega un código de la tabla.</li>
    <li><strong>Pulsa Enter:</strong> Confirma con la tecla Enter (o el botón de confirmar en móvil/consola) para recibir niveles, Cells y potenciadores.</li>
  </ol>
  <figure class="ka-figure">
    {options_img}
    <figcaption>El menú Options dentro del juego muestra el campo Code en la parte inferior, justo debajo de Camera Shake, Time Of Day y Kill Indicator.</figcaption>
  </figure>

  <h2 id="codigos-caducados">Códigos Caducados de Kaiju Alpha</h2>
  <p>Estos códigos antiguos de eventos, Halloween y compensación ya figuran como caducados en la versión oficial:</p>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Código</th><th>Recompensa Anterior</th><th>Estado</th></tr></thead>
      <tbody>{exp_rows}</tbody>
    </table>
  </div>

  <h2 id="servidor-oficial">Servidor Oficial vs Servidores Falsos</h2>
  <p>Tras el cierre privado preventivo del 3 de diciembre de 2026 por avisos de derechos de autor de Toho, Kaiju Alpha volvió de forma oficial el <strong>20 de diciembre de 2026</strong> con la <strong>Update 58</strong> (Godzilla 2024 y mapa renovado). Sin embargo, en el buscador de Roblox siguen apareciendo copias no verificadas como <strong>MSEGI</strong> (Place <code>104855309197265</code>) y <strong>SEJME</strong> (Place <code>120579043147386</code>).</p>
  <p>No compres pases de juego ni esperes recuperar tu progreso en clones. Sigue los avisos reales y futuros códigos directamente en el <a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">{html.escape(pages_data['official_group_label'])}</a> o revisa la <a href="/kaiju-alpha/#what-happened">cronología completa del regreso</a>.</p>

  {faq_html}
  {build_related(pages_data, page_meta['related'], heading="Más Guías de Kaiju Alpha", aria_label="Guías relacionadas")}
</article>"""

    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Códigos de Kaiju Alpha (Diciembre 2026) — Canje y Estado",
        description=f"Códigos de Kaiju Alpha en Roblox (Update 58, dic 2026): {len(active_codes)} {count_word}, requisitos de tiempo, pasos en Options y enlace oficial.",
        url=url,
        og_image=f"/assets/{SLUG}/frames/codes-options-ui.webp",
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
    status_line = f"{len(active_codes)} {count_word} &middot; Update 58 ativa &middot; atualizado em {pages_data['updated']}"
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

    options_img = img_tag(
        f"/assets/{SLUG}/frames/codes-options-ui.webp",
        "Menu Options de Kaiju Alpha exibindo o campo Code na parte inferior abaixo de Kill Indicator",
        eager=False,
    )

    if len(active_codes) == 1:
        c = active_codes[0]
        troubleshoot_a = (
            f"Primeiro confirme que você entrou no servidor oficial do grupo verificado SULU OPPA (Place 127403135954624) e não em clones como MSEGI ou SEJME. "
            f"No jogo oficial, abra Options pelo menu principal fora de combate e cumpra o requisito de {c['code']} ({c.get('requirement_pt', c['requirement'])})."
        )
    elif active_codes:
        req_parts = "; ".join(f"{c['code']} ({c.get('requirement_pt', c['requirement'])})" for c in active_codes)
        troubleshoot_a = (
            f"Primeiro confirme que você entrou no servidor oficial do grupo verificado SULU OPPA (Place 127403135954624) e não em clones como MSEGI ou SEJME. "
            f"Abra Options pelo menu principal fora de combate e cumpra o tempo mínimo: {req_parts}."
        )
    else:
        troubleshoot_a = (
            "Nenhum código ativo está listado no momento. Quando a equipe SULU OPPA lançar novos códigos da Update 58 no Place 127403135954624, "
            "faça o resgate em Options no menu principal fora de combate."
        )

    faq_items = [
        {
            "q": "Por que meus códigos de Kaiju Alpha não estão funcionando?",
            "a": troubleshoot_a,
        },
        {
            "q": "O Kaiju Alpha já voltou no Roblox?",
            "a": "Sim — após ficar privado em 3 de dezembro de 2026 por conta da onda de DMCA da Toho, o Kaiju Alpha oficial voltou em 20 de dezembro de 2026 com a Update 58 (Godzilla 2024 e mapa reformulado) no Place 127403135954624 mantendo o progresso dos jogadores.",
        },
        {
            "q": "Os códigos de Kaiju Alpha diferenciam maiúsculas e minúsculas?",
            "a": "O campo em Options não diferencia maiúsculas de minúsculas, mas usar o botão Copiar evita espaços extras e erros de digitação.",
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

  <h2 id="como-resgatar">Como Resgatar Códigos no Kaiju Alpha</h2>
  <p>O Kaiju Alpha só aceita códigos pelo menu principal enquanto você está fora de combate. Se já estiver no mapa, saia de combate ou volte à tela inicial antes de abrir o painel.</p>
  <ol class="ka-steps">
    <li><strong>Abra o jogo oficial:</strong> Entre no <a href="{pages_data['official_game_url']}" target="_blank" rel="noopener noreferrer">Kaiju Alpha oficial no Roblox (Place 127403135954624)</a> do grupo com selo azul <strong>SULU OPPA</strong>.</li>
    <li><strong>Fique no menu principal:</strong> Não entre em combate antes de resgatar; a caixa de códigos fica bloqueada durante lutas.</li>
    <li><strong>Clique em Options:</strong> Selecione o botão <strong>Options</strong> no lado esquerdo do menu principal.</li>
    <li><strong>Cole o código:</strong> Role até a caixa <strong>Code</strong> abaixo de Kill Indicator e cole um código da tabela acima.</li>
    <li><strong>Pressione Enter:</strong> Confirme com Enter (ou confirme no celular/console) para receber níveis, Cells e boosts.</li>
  </ol>
  <figure class="ka-figure">
    {options_img}
    <figcaption>O menu Options dentro do jogo mostra o campo Code na parte inferior, logo abaixo de Camera Shake, Time Of Day e Kill Indicator.</figcaption>
  </figure>

  <h2 id="codigos-expirados">Códigos Expirados de Kaiju Alpha</h2>
  <p>Estes códigos antigos de atualizações, Halloween e compensação constam como expirados na versão oficial:</p>
  <div class="ka-table-wrap">
    <table class="ka-table">
      <thead><tr><th>Código</th><th>Recompensa Anterior</th><th>Status</th></tr></thead>
      <tbody>{exp_rows}</tbody>
    </table>
  </div>

  <h2 id="servidor-oficial">Servidor Oficial vs Clones Falsos</h2>
  <p>Depois da pausa preventiva em modo privado em 3 de dezembro de 2026 por avisos de DMCA da Toho, o Kaiju Alpha oficial reabriu em <strong>20 de dezembro de 2026</strong> com a <strong>Update 58</strong> (Godzilla 2024 e mapa reformulado). Mesmo assim, cópias sem verificação como <strong>MSEGI</strong> (Place <code>104855309197265</code>) e <strong>SEJME</strong> (Place <code>120579043147386</code>) ainda aparecem na busca do Roblox.</p>
  <p>Evite gastar Robux em clones, pois seus dados não são transferidos para o servidor oficial. Acompanhe anúncios e novos códigos direto no <a href="{pages_data['official_group_url']}" target="_blank" rel="noopener noreferrer">{html.escape(pages_data['official_group_label'])}</a> ou veja a <a href="/kaiju-alpha/#what-happened">linha do tempo do retorno</a>.</p>

  {faq_html}
  {build_related(pages_data, page_meta['related'], heading="Mais Guias de Kaiju Alpha", aria_label="Guias relacionados")}
</article>"""

    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Códigos de Kaiju Alpha (Dezembro 2026) — Resgate",
        description=f"Códigos de Kaiju Alpha no Roblox (Update 58, dez 2026): {len(active_codes)} {count_word}, requisitos de tempo, resgate em Options e link oficial.",
        url=url,
        og_image=f"/assets/{SLUG}/frames/codes-options-ui.webp",
        data_format="codes",
        body_classes="ka-theme ka-guide",
        extra_css=[f"/assets/{SLUG}/theme.css"],
        main_html=main_html,
        json_lds=[bc_ld, faq_ld],
        include_adsense=True,
        lang="pt-BR",
        hreflang_group=pages_data.get("codes_hreflang"),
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
            "a": "Godzilla 2024 arrived with the December 20, 2026 Update 58 return; its final HP ceiling, Cell price, and PvP tier placement will be added once verified post-patch stats settle.",
        },
        {
            "q": "Which kaiju is best if you do not want to buy a Robux gamepass?",
            "a": "Space Godzilla (500,000 Cells) and Shimo (300,000 Cells) offer the strongest Cells-only power spike before committing to Destoroyah Final Form (1.5M) or Godzilla Ultima (2M).",
        },
    ]
    faq_html, faq_ld = build_faq_section(faq_items, "Kaiju Alpha Tier List FAQ")

    main_html = f"""{bc_html}
<article class="ka-article">
  <h1>Kaiju Alpha Tier List — Best Kaiju Ranked</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; Updated {html.escape(pages_data['updated'])} &middot; {html.escape(roster_data['ranking_scope'])} &middot; Ranked for PvP, Crowd Clear &amp; Grinding</p>

  <p>Rankings combine community tier lists, creator PvP showcases, and recorded HP, mobility, and unlock costs across {len(roster)} key kaiju (Update 58's Godzilla 2024 pending placement). Click any icon to jump to its cost row.</p>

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
    <li><strong>Update 58 Return (Dec 20, 2026):</strong> Official servers reopened with <strong>Godzilla 2024</strong> and a revamped map; Godzilla 2024's verified HP and matchup tier will be added once post-launch testing stabilizes.</li>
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
        description=f"Kaiju Alpha Roblox tier list ranking {len(roster)} top kaiju from S+ to C with Cell prices, base-to-max HP, flight status, and Update 58 notes.",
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
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; Updated {html.escape(pages_data['updated'])} &middot; Update 58 Beginner to Level 200 Route</p>

  <div class="ka-callout">
    <p><strong>First 30 Minutes Plan:</strong></p>
    <ol class="ka-steps">
      <li><strong>Join a full official server</strong> (Place 127403135954624) with a free starter (Godzilla 1954 or Junior).</li>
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
        description="Learn how to farm Cells and XP fast in Kaiju Alpha Update 58: assist-tagging strategy, Biollante grinding, Level 200 Skill Points builds, and controls.",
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
  <h1>Kaiju Alpha Unlocks, Monster Zero Skulls &amp; Archetype Locations</h1>
  <p class="ka-meta-line">{html.escape(pages_data['site_name'])} &middot; Updated {html.escape(pages_data['updated'])} &middot; Endgame Chains &amp; Map Landmarks (Update 58 Map Revamp Note)</p>

  <div class="ka-callout">
    <p><strong>Quick Route (Update 58 Note):</strong> Fly Showa Rodan or Mothra across coastal peaks, city ridges, and the Desert arch, then server-hop after each skull or Archetype pickup. Note that <strong>Update 58 (Dec 20, 2026) revamped the map</strong>, so verify landmark positions and live unlock counters inside your in-game panel.</p>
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
        description="Full Kaiju Alpha unlock requirements for Destoroyah, Godzilla Ultima, Space Godzilla, and Monster Zero—plus Update 58 map notes and Secret Arena Island.",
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
  <p>This Kaiju Alpha hub on {html.escape(pages_data['site_name'])} is an unofficial fan reference built to track Update 58 server status, official Place ID verification, active code status (in English, Spanish, and Portuguese), community tier lists, Cell farming strategies, Skill Points builds, and endgame unlock chains for the Roblox game Kaiju Alpha.</p>
  <h2>Editorial Independence</h2>
  <p>We are not affiliated with, endorsed by, or sponsored by SULU OPPA (formerly SULU KAKA), Toho Company Ltd., Legendary Entertainment, or Roblox Corporation. All kaiju names, models, and trademarks belong to their respective owners.</p>
  <h2>How Information Is Compiled</h2>
  <ul>
    <li><strong>Official Roblox Group &amp; Place Verification:</strong> Group ownership, verification badges, and active game entries (Place 127403135954624 under blue-verified Group 706620526) are checked directly against Roblox public APIs to separate the official SULU OPPA game from unofficial reuploads like MSEGI and SEJME.</li>
    <li><strong>Roster Data &amp; Rankings:</strong> Cell costs, base-to-max HP, flight flags, and unlock prerequisites across {len(roster_data['kaiju'])} featured kaiju are compiled from community Wiki records, developer patch notes, and gameplay footage. Entries awaiting confirmation are labeled Unverified rather than estimated.</li>
    <li><strong>Regular Status Reviews:</strong> Code entries carry explicit review dates so expired promotions or patch changes are flagged promptly across all supported languages.</li>
  </ul>
  <h2>Hub Coverage &amp; Corrections</h2>
  <p>This hub covers <a href="/kaiju-alpha/codes/">Codes</a> (<a href="/kaiju-alpha/es/codigos/" hreflang="es">ES</a> / <a href="/kaiju-alpha/pt/codigos/" hreflang="pt-BR">PT</a>), <a href="/kaiju-alpha/tier-list/">Tier List</a>, <a href="/kaiju-alpha/cells-and-leveling/">Cells &amp; Leveling</a>, and <a href="/kaiju-alpha/unlocks-and-locations/">Unlocks &amp; Locations</a>. To report a new code, Godzilla 2024 stats, or map change, reach our team on the <a href="/kaiju-alpha/contact/">Contact page</a>.</p>
</article>"""
    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="About the Kaiju Alpha Guide Hub",
        description="Learn how MonsterSurvivors.plus compiles Kaiju Alpha Update 58 status, codes, server verification alerts, tier lists, and unlock guides.",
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
  <p>Email our editorial team at <a href="mailto:{html.escape(email)}">{html.escape(email)}</a> to report new Kaiju Alpha Update 58 codes, Godzilla 2024 stat values, or map corrections.</p>
  <h2>Topics We Handle</h2>
  <ul>
    <li>Official SULU OPPA server status changes and verified Roblox place updates.</li>
    <li>Newly released or expired Kaiju Alpha promo codes and playtime requirements (EN / ES / PT).</li>
    <li>Balance patches affecting Godzilla 2024, Destoroyah Final Form, Godzilla Ultima, Space Godzilla, Shimo, Monster Zero, or Biollante.</li>
    <li>Updated Monster Zero skull or Archetype spawn spots on the Update 58 revamped map.</li>
    <li>Screenshot attribution or copyright inquiries.</li>
  </ul>
  <p>As an unofficial fan guide, we cannot restore Roblox accounts, refund Robux spent on clone servers, or modify in-game progress. For account or moderation help, contact SULU OPPA or Roblox Support directly.</p>
</article>"""
    return render_shell(
        pages_data=pages_data,
        updates=updates,
        title="Contact the Kaiju Alpha Guide Team",
        description="Contact MonsterSurvivors.plus to report Kaiju Alpha Update 58 codes, tier list balance changes, map shifts, or corrections.",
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
    """Explicit runtime assertions covering EN/ES/PT 0/1/2/3 codes, single expiry, review_by, live=False, and hreflang."""
    def make_code(name: str, added: str = "2026-12-10", expires_at=None, review_by="2026-12-25"):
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

    # 1. Historical replay before codes added -> 0 active codes + zero stale code names in EN/ES/PT FAQ/JSON-LD
    act_hist, exp_hist, rev_hist = filter_active_codes(codes_data, parse_iso("2026-11-01T00:00:00Z"))
    if len(act_hist) != 0:
        raise RuntimeError(f"Historical replay test failed: expected 0, got {len(act_hist)}")
    upd_0 = dynamic_updates(pages_data, act_hist, len(roster_data["kaiju"]))
    for builder, label in [(build_codes_page, "EN"), (build_codes_es_page, "ES"), (build_codes_pt_page, "PT")]:
        z_html = builder(pages_data, codes_data, act_hist, exp_hist, rev_hist, upd_0)
        for c in codes_data.get("active_codes", []):
            if c["code"] in z_html:
                raise RuntimeError(f"Stale code {c['code']} leaked into 0-code {label} HTML")

    # 2. Single active code -> singular grammar across EN/ES/PT + no removed code leaked
    one_data = dict(codes_data, active_codes=[make_code("SOLOCODE1")])
    act_1, exp_1, rev_1 = filter_active_codes(one_data, parse_iso("2026-12-21T12:00:00Z"))
    if len(act_1) != 1:
        raise RuntimeError(f"1-code test failed: got {len(act_1)}")
    upd_1 = dynamic_updates(pages_data, act_1, len(roster_data["kaiju"]))
    hub_1 = build_hub_page(pages_data, one_data, roster_data, act_1, rev_1, upd_1)
    codes_1 = build_codes_page(pages_data, one_data, act_1, exp_1, rev_1, upd_1)
    es_1 = build_codes_es_page(pages_data, one_data, act_1, exp_1, rev_1, upd_1)
    pt_1 = build_codes_pt_page(pages_data, one_data, act_1, exp_1, rev_1, upd_1)
    if "1 codes" in hub_1 or "1 tracked codes" in hub_1 or "1 tracked codes" in codes_1:
        raise RuntimeError("1-code singular grammar regression in EN Hub/Codes HTML")
    if "1 códigos rastreados" in es_1 or "1 códigos rastreados" in pt_1:
        raise RuntimeError("1-code singular grammar regression in ES/PT Codes HTML")
    for h_doc, tag in [(codes_1, "EN"), (es_1, "ES"), (pt_1, "PT")]:
        if "SOLOCODE1" not in h_doc:
            raise RuntimeError(f"1-code {tag} failed to render SOLOCODE1 dynamically")
        for c in codes_data.get("active_codes", []):
            if c["code"] in h_doc:
                raise RuntimeError(f"1-code {tag} leaked stale code {c['code']}")

    # 2b. Mid-timeline replay (2026-12-18) -> keeps pre-U58 codes only, must not leak 2026-12-21 return codes
    act_mid, _, _ = filter_active_codes(codes_data, parse_iso("2026-12-18T12:00:00Z"))
    mid_names = {c["code"] for c in act_mid}
    for c in codes_data.get("active_codes", []):
        if c.get("added", "") > "2026-12-18" and c["code"] in mid_names:
            raise RuntimeError(f"Mid-timeline replay leaked future code {c['code']}")

    # 3. 3 active codes + single expires_at -> exactly 2 remain active, 1 moves to expired
    three_data = dict(codes_data, active_codes=[
        make_code("CODE_A"),
        make_code("CODE_B"),
        make_code("CODE_EXP", expires_at="2026-12-20T00:00:00Z"),
    ])
    act_3, exp_3, _ = filter_active_codes(three_data, parse_iso("2026-12-21T12:00:00Z"))
    if len(act_3) != 2 or not any(e["code"] == "CODE_EXP" for e in exp_3):
        raise RuntimeError(f"3-code single-expiry test failed: active={len(act_3)}")
    all3_act, _, _ = filter_active_codes(three_data, parse_iso("2026-12-19T00:00:00Z"))
    if len(all3_act) != 3:
        raise RuntimeError(f"3-code pre-expiry test failed: expected 3, got {len(all3_act)}")

    # 4. Past review_by -> triggers review_due warning while retaining active fixture count
    rev_fixture = dict(codes_data, active_codes=[make_code("REV_TEST", review_by="2026-12-25")])
    act_rev, _, rev_due = filter_active_codes(rev_fixture, parse_iso("2026-12-28T00:00:00Z"))
    if len(act_rev) != 1 or "2026-12-25" not in rev_due:
        raise RuntimeError(f"Review_by test failed: active={len(act_rev)}, rev_due={rev_due}")

    # 5. code_system_live = False -> 0 active codes + fallback copy + zero stale code leakage across EN/ES/PT
    off_data = dict(codes_data, code_system_live=False)
    act_off, exp_off, rev_off = filter_active_codes(off_data, parse_iso("2026-12-21T12:00:00Z"))
    if len(act_off) != 0:
        raise RuntimeError(f"code_system_live=False test failed: got {len(act_off)}")
    upd_off = dynamic_updates(pages_data, act_off, len(roster_data["kaiju"]))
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

    # 6. Bidirectional hreflang check across EN / ES / PT codes pages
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

    # 7. Roster count single-source integrity
    if len(roster_data["kaiju"]) < 10:
        raise RuntimeError("Tier list roster must have at least 10 kaiju")
    print("SELF_TEST: PASS (EN/ES/PT 0/1/2/3 codes, single expiry, review_by alert, live=False, hreflang triad, stdlib img_dims, roster integrity)")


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
        HUB_DIR / "es" / "codigos" / "index.html": build_codes_es_page(pages_data, codes_data, active_codes, expired_codes, review_due, updates),
        HUB_DIR / "pt" / "codigos" / "index.html": build_codes_pt_page(pages_data, codes_data, active_codes, expired_codes, review_due, updates),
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
