"""Search Engine Optimization (SEO) metadata, canonical URLs, and Schema.org JSON-LD.

Provides per-route titles, meta descriptions, Open Graph / Twitter cards,
canonical links, and structured data for all public Kessoku Games views, plus
noindex protection for private admin pages.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode, urlparse

DEFAULT_SITE_URL = "https://k-games.streamlit.app"
ROBLOX_COMMUNITY_URL = "https://www.roblox.com/communities/35351759/Kessoku-Games"
GITHUB_REPO_URL = "https://github.com/SanoSagara198/kessokuweb"
REVENANTS_ROBLOX_URL = "https://www.roblox.com/games/113021875210494"
AURA_ROBLOX_URL = "https://www.roblox.com/games/109976441791380/Aura-TCG"
MYTH_ROBLOX_URL = "https://www.roblox.com/games/102297758969472"

PUBLIC_ROUTES: tuple[str, ...] = (
    "Home",
    "Revenants",
    "Heist City",
    "Aura TCG",
    "Myths & Legends",
    "Privacy",
    "Terms",
)

_ROUTE_ALIASES: dict[str, str] = {
    "home": "Home",
    "index": "Home",
    "revenants": "Revenants",
    "super soldiers": "Revenants",
    "super-soldiers": "Revenants",
    "battle builds": "Revenants",
    "battle-builds": "Revenants",
    "kessoku companion": "Revenants",
    "kessoku-companion": "Revenants",
    "heist city": "Heist City",
    "heist-city": "Heist City",
    "heist_city": "Heist City",
    "heistcity": "Heist City",
    "aura tcg": "Aura TCG",
    "aura! tcg": "Aura TCG",
    "aura-tcg": "Aura TCG",
    "aura_tcg": "Aura TCG",
    "aura": "Aura TCG",
    "myths & legends": "Myths & Legends",
    "myths and legends": "Myths & Legends",
    "myths-and-legends": "Myths & Legends",
    "myths-legends": "Myths & Legends",
    "myth_tcg": "Myths & Legends",
    "myth-tcg": "Myths & Legends",
    "myths": "Myths & Legends",
    "privacy": "Privacy",
    "privacy-policy": "Privacy",
    "terms": "Terms",
    "terms-of-use": "Terms",
    "terms-of-service": "Terms",
}


@dataclass(frozen=True)
class PageSEO:
    route: str
    title: str
    description: str
    keywords: str
    canonical_url: str
    og_type: str
    og_image: str
    og_image_alt: str
    accent_color: str
    breadcrumb_label: str
    jsonld: dict[str, Any]


def site_base_url() -> str:
    """Return canonical HTTPS origin for the deployed site without trailing slash."""
    try:
        from kessoku_site.roblox_api import _get_secrets

        sec = _get_secrets()
        raw = str(sec.get("site_base_url") or sec.get("roblox_redirect_uri") or "").strip()
    except Exception:
        raw = ""
    if raw:
        parsed = urlparse(raw)
        if parsed.scheme in {"https", "http"} and parsed.netloc and "localhost" not in parsed.netloc and "127.0.0.1" not in parsed.netloc:
            return f"{parsed.scheme}://{parsed.netloc}".rstrip("/")
    return DEFAULT_SITE_URL


def resolve_route(raw: str | None) -> str:
    """Resolve raw ?view= query value (including legacy names and slugs) to a canonical route."""
    if not raw:
        return "Home"
    cleaned = re.sub(r"\s+", " ", str(raw).strip())
    if cleaned in PUBLIC_ROUTES:
        return cleaned
    return _ROUTE_ALIASES.get(cleaned.lower(), "Home")


def route_href(route: str) -> str:
    """Return relative href for internal crawlable <a> links."""
    canonical = resolve_route(route)
    if canonical == "Home":
        return "./"
    return f"?{urlencode({'view': canonical})}"


def canonical_url(route: str, base_url: str | None = None) -> str:
    """Return absolute canonical URL for a public route."""
    origin = (base_url or site_base_url()).rstrip("/")
    canonical = resolve_route(route)
    if canonical == "Home":
        return f"{origin}/"
    return f"{origin}/?{urlencode({'view': canonical})}"


def _organization_schema(origin: str) -> dict[str, Any]:
    return {
        "@type": "Organization",
        "@id": f"{origin}/#organization",
        "name": "Kessoku Games",
        "url": f"{origin}/",
        "logo": {
            "@type": "ImageObject",
            "url": f"{origin}/app/static/seo/kessoku-logo.png",
            "width": 512,
            "height": 512,
        },
        "foundingDate": "2022",
        "description": (
            "Roblox game development studio building Revenants, "
            "Heist City, Aura! TCG, Myths & Legends TCG, and Kessoku Companion."
        ),
        "sameAs": [ROBLOX_COMMUNITY_URL, GITHUB_REPO_URL],
    }


def _website_schema(origin: str) -> dict[str, Any]:
    return {
        "@type": "WebSite",
        "@id": f"{origin}/#website",
        "url": f"{origin}/",
        "name": "Kessoku Games",
        "description": (
            "Official portfolio, interactive catalogs, card viewers, and Roblox OAuth 2.0 "
            "Web Companion for Kessoku Games."
        ),
        "inLanguage": "en",
        "publisher": {"@id": f"{origin}/#organization"},
    }


def _breadcrumb_schema(origin: str, route: str, label: str) -> dict[str, Any]:
    items: list[dict[str, Any]] = [
        {
            "@type": "ListItem",
            "position": 1,
            "name": "Home",
            "item": f"{origin}/",
        }
    ]
    if route != "Home":
        items.append(
            {
                "@type": "ListItem",
                "position": 2,
                "name": label,
                "item": canonical_url(route, origin),
            }
        )
    return {
        "@type": "BreadcrumbList",
        "@id": f"{canonical_url(route, origin)}#breadcrumb",
        "itemListElement": items,
    }


def _video_game_schema(
    origin: str,
    *,
    route: str,
    name: str,
    description: str,
    genres: list[str],
    play_modes: list[str],
    platforms: list[str],
    same_as: str | None = None,
    image_url: str,
) -> dict[str, Any]:
    url = canonical_url(route, origin)
    node: dict[str, Any] = {
        "@type": "VideoGame",
        "@id": f"{url}#game",
        "name": name,
        "url": url,
        "description": description,
        "genre": genres,
        "playMode": play_modes,
        "gamePlatform": platforms,
        "applicationCategory": "Game",
        "operatingSystem": "Roblox (PC, Mobile, Console, VR)",
        "inLanguage": "en",
        "image": image_url,
        "author": {"@id": f"{origin}/#organization"},
        "publisher": {"@id": f"{origin}/#organization"},
        "offers": {
            "@type": "Offer",
            "price": "0",
            "priceCurrency": "USD",
            "availability": "https://schema.org/InStock",
        },
    }
    if same_as:
        node["sameAs"] = same_as
    return node


def get_page_seo(
    route: str,
    stats: dict[str, int] | None = None,
    base_url: str | None = None,
) -> PageSEO:
    """Build complete SEO metadata and Schema.org JSON-LD for a public route."""
    resolved = resolve_route(route)
    origin = (base_url or site_base_url()).rstrip("/")
    counts = stats or {}

    n_ops = int(counts.get("rev_operators", 15) or 15)
    n_weps = int(counts.get("rev_weapons", 45) or 45)
    n_cars = int(counts.get("hc_vehicles", 71) or 71)
    n_skills = int(counts.get("hc_skills", 24) or 24)
    n_martial = int(counts.get("hc_martial", 6) or 6)
    aura_total = int(counts.get("aura_total", 1115) or 1115)
    myth_total = int(counts.get("myth_total", 1095) or 1095)
    myth_civs = int(counts.get("myth_civs", 4) or 4)

    og_image = f"{origin}/app/static/seo/og-kessoku.png"
    page_url = canonical_url(resolved, origin)

    org = _organization_schema(origin)
    website = _website_schema(origin)

    rev_desc = (
        f"Play Revenants on Roblox: 4-minute 5v5 top-down tactical battles, {n_ops} operators, "
        f"{n_weps} authored weapons, 3 adaptive loadouts, Zombie Descent co-op, and Kessoku Companion sync."
    )
    hc_desc = (
        f"Explore Heist City by Kessoku Games: {n_cars} authored vehicles, 3 gang factions "
        f"(Dark Eye, Blindsight, Obsessives), {n_martial} martial arts disciplines, and {n_skills} skills."
    )
    aura_desc = (
        f"Browse {aura_total:,} full-art cards across Alpha, Beta, and Delta sets in Aura! TCG on Roblox. "
        "Build 40–200 card decks, simulate opening hands, open trial packs, and export Luau decks."
    )
    myth_desc = (
        f"Command deities, heroes, and relics across {myth_total:,} illustrated cards and {myth_civs} "
        "playable civilizations in Myths & Legends TCG on Roblox with booster trials and deck viewer."
    )

    rev_game = _video_game_schema(
        origin,
        route="Revenants",
        name="Revenants [5v5] [PVP]",
        description=rev_desc,
        genres=["Tactical Shooter", "5v5 PVP", "Action"],
        play_modes=["MultiPlayer", "CoOp", "SinglePlayer"],
        platforms=["Roblox", "PC", "Mobile", "Console", "VR"],
        same_as=REVENANTS_ROBLOX_URL,
        image_url=og_image,
    )
    hc_game = _video_game_schema(
        origin,
        route="Heist City",
        name="Heist City",
        description=hc_desc,
        genres=["Open World", "Action Sandbox", "Driving"],
        play_modes=["MultiPlayer"],
        platforms=["Roblox", "PC", "Mobile", "Console", "VR"],
        image_url=og_image,
    )
    aura_game = _video_game_schema(
        origin,
        route="Aura TCG",
        name="Aura! TCG",
        description=aura_desc,
        genres=["Trading Card Game", "Strategy", "Collectible Card Game"],
        play_modes=["MultiPlayer", "SinglePlayer"],
        platforms=["Roblox", "PC", "Mobile", "Console", "VR"],
        same_as=AURA_ROBLOX_URL,
        image_url=og_image,
    )
    myth_game = _video_game_schema(
        origin,
        route="Myths & Legends",
        name="Myths & Legends TCG",
        description=myth_desc,
        genres=["Trading Card Game", "Tactical Card Battler", "Strategy"],
        play_modes=["MultiPlayer", "SinglePlayer"],
        platforms=["Roblox", "PC", "Mobile", "Console", "VR"],
        same_as=MYTH_ROBLOX_URL,
        image_url=og_image,
    )

    if resolved == "Revenants":
        title = "Revenants [5v5 PVP] — Tactical Roblox Shooter | Kessoku Games"
        desc = rev_desc
        keywords = (
            "Revenants Roblox, 5v5 tactical shooter Roblox, top-down shooter Roblox, "
            "Kessoku Games Revenants, Zombie Descent co-op, Revenants operators weapons loadouts, Kessoku Companion"
        )
        accent = "#F45338"
        crumb = "Revenants"
        og_alt = "Revenants 5v5 tactical shooter by Kessoku Games on Roblox"
        graph = [
            org,
            website,
            {
                "@type": "WebPage",
                "@id": f"{page_url}#webpage",
                "url": page_url,
                "name": title,
                "description": desc,
                "isPartOf": {"@id": f"{origin}/#website"},
                "about": {"@id": f"{page_url}#game"},
                "breadcrumb": {"@id": f"{page_url}#breadcrumb"},
                "inLanguage": "en",
            },
            rev_game,
            _breadcrumb_schema(origin, resolved, crumb),
        ]
    elif resolved == "Heist City":
        title = "Heist City — Open-World Roblox Action Sandbox | Kessoku Games"
        desc = hc_desc
        keywords = (
            "Heist City Roblox, open world Roblox game, Kessoku Games Heist City, "
            "Dark Eye Blindsight Obsessives, Roblox vehicle showroom, martial arts sandbox Roblox"
        )
        accent = "#FFB84D"
        crumb = "Heist City"
        og_alt = "Heist City open-world urban sandbox by Kessoku Games on Roblox"
        graph = [
            org,
            website,
            {
                "@type": "WebPage",
                "@id": f"{page_url}#webpage",
                "url": page_url,
                "name": title,
                "description": desc,
                "isPartOf": {"@id": f"{origin}/#website"},
                "about": {"@id": f"{page_url}#game"},
                "breadcrumb": {"@id": f"{page_url}#breadcrumb"},
                "inLanguage": "en",
            },
            hc_game,
            _breadcrumb_schema(origin, resolved, crumb),
        ]
    elif resolved == "Aura TCG":
        title = "Aura! TCG — Comic Trading Card Game on Roblox | Kessoku Games"
        desc = aura_desc
        keywords = (
            "Aura TCG, Aura! TCG Roblox, Roblox trading card game, Aura TCG card database, "
            "Aura TCG deck builder, Alpha Beta Delta sets, Kessoku Games"
        )
        accent = "#F43F5E"
        crumb = "Aura! TCG"
        og_alt = "Aura! TCG comic trading card game and deck builder by Kessoku Games"
        graph = [
            org,
            website,
            {
                "@type": "WebPage",
                "@id": f"{page_url}#webpage",
                "url": page_url,
                "name": title,
                "description": desc,
                "isPartOf": {"@id": f"{origin}/#website"},
                "about": {"@id": f"{page_url}#game"},
                "breadcrumb": {"@id": f"{page_url}#breadcrumb"},
                "inLanguage": "en",
            },
            aura_game,
            _breadcrumb_schema(origin, resolved, crumb),
        ]
    elif resolved == "Myths & Legends":
        title = "Myths & Legends TCG — Mythological Card Battler | Kessoku Games"
        desc = myth_desc
        keywords = (
            "Myths and Legends TCG, Myths & Legends TCG Roblox, mythological card game Roblox, "
            "Grecia Roma Persia Mesopotamia cards, Kessoku Games card battler"
        )
        accent = "#F59E0B"
        crumb = "Myths & Legends TCG"
        og_alt = "Myths & Legends TCG mythological tactical card battler by Kessoku Games"
        graph = [
            org,
            website,
            {
                "@type": "WebPage",
                "@id": f"{page_url}#webpage",
                "url": page_url,
                "name": title,
                "description": desc,
                "isPartOf": {"@id": f"{origin}/#website"},
                "about": {"@id": f"{page_url}#game"},
                "breadcrumb": {"@id": f"{page_url}#breadcrumb"},
                "inLanguage": "en",
            },
            myth_game,
            _breadcrumb_schema(origin, resolved, crumb),
        ]
    elif resolved == "Privacy":
        title = "Privacy Policy | Kessoku Games"
        desc = (
            "Kessoku Games Privacy Policy covering official Roblox OAuth 2.0 authentication, "
            "session-only data handling, Open Cloud DataStore sync, and COPPA compliance."
        )
        keywords = "Kessoku Games privacy policy, Roblox OAuth privacy, Kessoku Companion data policy"
        accent = "#38BDF8"
        crumb = "Privacy Policy"
        og_alt = "Kessoku Games Privacy Policy"
        graph = [
            org,
            website,
            {
                "@type": "WebPage",
                "@id": f"{page_url}#webpage",
                "url": page_url,
                "name": title,
                "description": desc,
                "isPartOf": {"@id": f"{origin}/#website"},
                "breadcrumb": {"@id": f"{page_url}#breadcrumb"},
                "inLanguage": "en",
            },
            _breadcrumb_schema(origin, resolved, crumb),
        ]
    elif resolved == "Terms":
        title = "Terms of Use | Kessoku Games"
        desc = (
            "Terms of Use for Kessoku Games portfolio, interactive game catalogs, and "
            "Kessoku Companion across Revenants, Heist City, Aura! TCG, and Myths & Legends TCG."
        )
        keywords = "Kessoku Games terms of use, Kessoku Games terms of service, Roblox companion terms"
        accent = "#38BDF8"
        crumb = "Terms of Use"
        og_alt = "Kessoku Games Terms of Use"
        graph = [
            org,
            website,
            {
                "@type": "WebPage",
                "@id": f"{page_url}#webpage",
                "url": page_url,
                "name": title,
                "description": desc,
                "isPartOf": {"@id": f"{origin}/#website"},
                "breadcrumb": {"@id": f"{page_url}#breadcrumb"},
                "inLanguage": "en",
            },
            _breadcrumb_schema(origin, resolved, crumb),
        ]
    else:
        title = "Kessoku Games — Roblox Games & Web Companion"
        desc = (
            "Official hub for Kessoku Games on Roblox: explore Revenants (5v5 tactical shooter), "
            "Heist City, Aura! TCG, and Myths & Legends TCG, plus Kessoku Companion OAuth sync."
        )
        keywords = (
            "Kessoku Games, Roblox game studio, Revenants Roblox, Heist City Roblox, "
            "Aura TCG, Myths and Legends TCG, Kessoku Companion, Roblox games"
        )
        accent = "#F45338"
        crumb = "Home"
        og_alt = "Kessoku Games — Roblox Games featuring Revenants, Heist City, Aura! TCG, and Myths & Legends TCG"
        game_list = {
            "@type": "ItemList",
            "@id": f"{origin}/#games",
            "name": "Kessoku Games Portfolio",
            "numberOfItems": 4,
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "item": rev_game},
                {"@type": "ListItem", "position": 2, "item": hc_game},
                {"@type": "ListItem", "position": 3, "item": aura_game},
                {"@type": "ListItem", "position": 4, "item": myth_game},
            ],
        }
        graph = [
            org,
            website,
            {
                "@type": "CollectionPage",
                "@id": f"{page_url}#webpage",
                "url": page_url,
                "name": title,
                "description": desc,
                "isPartOf": {"@id": f"{origin}/#website"},
                "about": {"@id": f"{origin}/#organization"},
                "mainEntity": {"@id": f"{origin}/#games"},
                "inLanguage": "en",
            },
            game_list,
        ]

    return PageSEO(
        route=resolved,
        title=title,
        description=desc,
        keywords=keywords,
        canonical_url=page_url,
        og_type="website",
        og_image=og_image,
        og_image_alt=og_alt,
        accent_color=accent,
        breadcrumb_label=crumb,
        jsonld={"@context": "https://schema.org", "@graph": graph},
    )


def _safe_json_for_script(payload: Any) -> str:
    """Serialize JSON safely for inline <script> contexts (escape '</' sequences)."""
    return json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")


def inject_seo_head(
    seo: PageSEO,
    *,
    robots: str = "index, follow, max-image-preview:large, max-snippet:-1",
) -> None:
    """Sync document <head> SEO tags, Open Graph, canonical link, and JSON-LD."""
    import streamlit as st

    origin = site_base_url()
    payload = {
        "title": seo.title,
        "description": seo.description,
        "keywords": seo.keywords,
        "robots": robots,
        "canonical": seo.canonical_url,
        "themeColor": "#0B0E12",
        "ogType": seo.og_type,
        "ogImage": seo.og_image,
        "ogImageAlt": seo.og_image_alt,
        "sitemap": f"{origin}/app/static/sitemap.xml",
        "llms": f"{origin}/app/static/llms.txt",
        "jsonld": seo.jsonld,
    }
    serialized = _safe_json_for_script(payload)
    # Include the canonical URL in a comment so Streamlit re-executes on every route change.
    st.html(
        f"""<script>/* kessoku-seo:{seo.route} */
(() => {{
  const data = {serialized};
  const head = document.head;
  if (!head) return;
  document.documentElement.lang = "en";
  document.title = data.title;

  const setMeta = (attr, key, content) => {{
    let el = head.querySelector(`meta[${{attr}}="${{key}}"]`);
    if (!el) {{
      el = document.createElement("meta");
      el.setAttribute(attr, key);
      el.setAttribute("data-kessoku-seo", "1");
      head.appendChild(el);
    }}
    el.setAttribute("content", content);
  }};

  const setLink = (rel, href, extra = {{}}) => {{
    const selector = extra.type
      ? `link[rel="${{rel}}"][type="${{extra.type}}"]`
      : `link[rel="${{rel}}"]`;
    let el = head.querySelector(selector);
    if (!el) {{
      el = document.createElement("link");
      el.setAttribute("rel", rel);
      el.setAttribute("data-kessoku-seo", "1");
      head.appendChild(el);
    }}
    el.setAttribute("href", href);
    Object.entries(extra).forEach(([k, v]) => el.setAttribute(k, v));
  }};

  setMeta("name", "description", data.description);
  setMeta("name", "keywords", data.keywords);
  setMeta("name", "author", "Kessoku Games");
  setMeta("name", "robots", data.robots);
  setMeta("name", "theme-color", data.themeColor);

  setMeta("property", "og:site_name", "Kessoku Games");
  setMeta("property", "og:locale", "en_US");
  setMeta("property", "og:type", data.ogType);
  setMeta("property", "og:title", data.title);
  setMeta("property", "og:description", data.description);
  setMeta("property", "og:url", data.canonical);
  setMeta("property", "og:image", data.ogImage);
  setMeta("property", "og:image:width", "1200");
  setMeta("property", "og:image:height", "630");
  setMeta("property", "og:image:alt", data.ogImageAlt);

  setMeta("name", "twitter:card", "summary_large_image");
  setMeta("name", "twitter:title", data.title);
  setMeta("name", "twitter:description", data.description);
  setMeta("name", "twitter:image", data.ogImage);
  setMeta("name", "twitter:image:alt", data.ogImageAlt);

  setLink("canonical", data.canonical);
  setLink("sitemap", data.sitemap, {{ type: "application/xml", title: "Sitemap" }});
  setLink("alternate", data.llms, {{ type: "text/plain", title: "LLMs Summary" }});

  let ld = document.getElementById("kessoku-jsonld");
  if (!ld) {{
    ld = document.createElement("script");
    ld.id = "kessoku-jsonld";
    ld.type = "application/ld+json";
    ld.setAttribute("data-kessoku-seo", "1");
    head.appendChild(ld);
  }}
  ld.textContent = JSON.stringify(data.jsonld);
}})();
</script>""",
        unsafe_allow_javascript=True,
    )


def inject_noindex_head(title: str) -> None:
    """Explicitly prevent search engines from indexing private admin/internal pages."""
    import streamlit as st

    safe_title = _safe_json_for_script(title)
    st.html(
        f"""<script>/* kessoku-seo:noindex */
(() => {{
  const head = document.head;
  if (!head) return;
  document.title = {safe_title};
  let el = head.querySelector('meta[name="robots"]');
  if (!el) {{
    el = document.createElement("meta");
    el.setAttribute("name", "robots");
    head.appendChild(el);
  }}
  el.setAttribute("content", "noindex, nofollow, noarchive");
}})();
</script>""",
        unsafe_allow_javascript=True,
    )
