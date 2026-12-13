"""Kessoku Companion for Revenants: a console-style menu over the signed-in player's profile.

The left menu switches between Profile, Loadouts, Operators, Armory, Store, Accolades and
Settings. Loadouts reuse the site's 3-row, 5-slot builder, seeded from the player's saved
loadouts, offering only owned and enabled gear, and saving back to PlayerDataStore.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

import streamlit as st

from kessoku_site.asset_picker import operator_image_by_number, weapon_image
from kessoku_site.console_menu import console_menu
from kessoku_site.console_shell import esc, hero, page_css, pips, section_head, sub_head, to_int
from kessoku_site.countries import countries, country_name, flag_url
from kessoku_site.loadout_slots import current_loadout, loadout_row
from kessoku_site.roblox_api import (
    REVENANTS_LEGAL_MOODS,
    REVENANTS_LEGAL_THEMES,
    authored_weapons,
    fetch_operator_catalog,
    fetch_weapon_catalog,
    get_cached_game_profile,
    load_live_catalogs,
    revenants_owns,
    revenants_weapon_legality,
    save_revenants_player_edits,
)

ACCENT = "#F45338"
ROW_COLORS = ("#F45338", "#38BDF8", "#FFB84D")
SLOT_COLORS = {"Main": "#F45338", "Secondary": "#38BDF8", "Special": "#FFB84D"}
SHOP_WINDOW = 6 * 60 * 60
# Builder slot id -> (profile loadout key, weapon slot or "Operator")
LOADOUT_SLOTS = (("op", "Operator", "Operator"), ("main", "Main", "Main"), ("sec", "Secondary", "Secondary"),
                 ("sp1", "Special1", "Special"), ("sp2", "Special2", "Special"))

def _flag_html(code: str, size_class: str = "kc-flag") -> str:
    url = flag_url(code)
    img = f'<img src="{url}" alt="" />' if url else ""
    return f'<span class="{size_class}">{img}{esc(country_name(code))}</span>'


# --------------------------------------------------------------------------- data

def _catalog() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rev = load_live_catalogs().get("revenants", {})
    ops = sorted(rev.get("operators", []), key=lambda o: to_int(o.get("number")))
    return ops, authored_weapons(rev)


def _loadout_defaults(profile: dict[str, Any]) -> list[dict[str, str]]:
    out = []
    for lo in (profile.get("PlayerLoadouts") or [])[:3]:
        picks: dict[str, str] = {}
        if isinstance(lo, dict):
            for sid, pkey, _ in LOADOUT_SLOTS:
                ref = lo.get(pkey)
                if isinstance(ref, dict) and ref.get("category") not in (None, "Empty") and ref.get("id"):
                    picks[sid] = str(ref["id"])
        out.append(picks)
    while len(out) < 3:
        out.append({})
    return out


def _equipped(profile: dict[str, Any]) -> dict[str, int]:
    """{item id: loadout number} for the saved loadouts."""
    eq: dict[str, int] = {}
    for i, picks in enumerate(_loadout_defaults(profile)):
        for item in picks.values():
            eq.setdefault(item, i + 1)
    return eq


# --------------------------------------------------------------------------- page

def render_player_companion(user_info: dict[str, Any]) -> None:
    """Console-style Revenants companion for the signed-in (or demo) player."""
    user_id = str(user_info.get("user_id") or "2725352577").strip() or "2725352577"
    username = user_info.get("username", "KessokuDev")
    display_name = user_info.get("display_name", username)
    avatar_url = user_info.get("avatar_url")
    is_demo = bool(user_info.get("is_demo", False))

    profile, source = get_cached_game_profile("revenants", user_id)
    page_css(ACCENT)
    hero(
        _hero_html(profile or {}, source, username, display_name, avatar_url, is_demo),
        on_refresh=lambda: get_cached_game_profile("revenants", user_id, force_refresh=True),
    )

    if not profile:
        st.error(f"Couldn't read the Revenants profile for user {user_id}.")
        return

    ops, weapons = _catalog()
    owned_ops = sum(1 for o in ops if revenants_owns(profile, "Operator", str(o["number"])))
    owned_w = sum(1 for w in weapons if revenants_owns(profile, "Weapon", w["name"]))
    unlocked = min(3, to_int(profile.get("LoadoutsUnlocked"), 3))
    window = int(time.time() // SHOP_WINDOW)
    left = (window + 1) * SHOP_WINDOW - int(time.time())

    items = [
        {"id": "profile", "label": "Profile", "sub": "Career & identity", "icon": "👤"},
        {"id": "loadouts", "label": "Loadouts", "sub": "Edit & save to the game", "icon": "🎯", "badge": f"{unlocked}/3"},
        {"id": "operators", "label": "Operators", "sub": "Ranks & health", "icon": "🧬", "badge": f"{owned_ops}/{len(ops)}"},
        {"id": "armory", "label": "Armory", "sub": "Weapons & levels", "icon": "🔫", "badge": f"{owned_w}/{len(weapons)}"},
        {"id": "store", "label": "Store", "sub": "Rotates every 6 hours", "icon": "🛒", "badge": f"{left // 3600}h {left % 3600 // 60:02d}m"},
        {"id": "accolades", "label": "Accolades", "sub": "Career medals", "icon": "🎖"},
        {"id": "settings", "label": "Settings", "sub": "Flag, name & audio", "icon": "⚙"},
    ]

    st.space("small")
    menu_col, body_col = st.columns([1, 3.3], gap="medium")
    with menu_col:
        section = console_menu(items, key="kc_menu", title="MAIN MENU", accent=ACCENT)
    with body_col:
        if section == "loadouts":
            _render_loadouts(profile, user_id, ops, weapons, source, is_demo, unlocked)
        elif section == "operators":
            _render_operators(profile, ops)
        elif section == "armory":
            _render_armory(profile, weapons)
        elif section == "store":
            _render_store(profile, window, left)
        elif section == "accolades":
            _render_accolades(profile)
        elif section == "settings":
            _render_settings(profile, user_id, display_name, is_demo)
        else:
            _render_profile(profile)


def _hero_html(profile, source, username, display_name, avatar_url, is_demo) -> str:
    ident = profile.get("PublicIdentity") if isinstance(profile.get("PublicIdentity"), dict) else {}
    clan = profile.get("clanInfo") if isinstance(profile.get("clanInfo"), dict) else {}
    tag = clan.get("Tag") or ident.get("clanTag") or ""
    tag_color = ident.get("clanColor") or "#F86174"
    name = profile.get("displayName") or display_name
    flag = str(profile.get("flag") or "UN").upper()
    live = source == "live"
    src_pill = (
        '<span class="kc-pill" style="color:#34D399">● LIVE</span>' if live
        else '<span class="kc-pill" style="color:#FFB84D">SNAPSHOT</span>'
    )
    mode_pill = (
        '<span class="kc-pill" style="color:#FFB84D">DEMO · READ-ONLY</span>' if is_demo
        else '<span class="kc-pill" style="color:#76F3FF">SIGNED IN</span>'
    )
    avatar = avatar_url or ""
    ava = f'<img class="kc-ava" src="{esc(avatar)}" alt="" />' if avatar else '<div class="kc-ava"></div>'
    tag_html = f'<span class="tag" style="color:{esc(tag_color)}">[{esc(tag)}]</span>' if tag else ""
    career = profile.get("CareerStats") if isinstance(profile.get("CareerStats"), dict) else {}
    secs = to_int(career.get("totalMatchSeconds"))
    hud = [
        ("MATCH TIME", f"{secs // 3600}h {secs // 60 % 60:02d}m"),
        ("XP EARNED", f"{to_int(career.get('xpEarned')):,}"),
        ("WINS", f"{to_int(career.get('matchesWon')):,}"),
        ("KILLS", f"{to_int(career.get('kills')):,}"),
        ("BOUNTY", f"{to_int(career.get('bounty')):,}"),
    ]
    return (
        f"""
        <div class="kc kc-hero">
          <div class="kc-id">
            {ava}
            <div style="min-width:0">
              <div class="kc-kicker">KESSOKU COMPANION · REVENANTS</div>
              <div class="kc-name">{tag_html}{esc(name)}</div>
              <div class="kc-meta">{_flag_html(flag)}<span>@{esc(username)}</span>{src_pill}{mode_pill}</div>
            </div>
          </div>
          <div class="kc-hud">{''.join(f'<div><span>{k}</span><b>{v}</b></div>' for k, v in hud)}</div>
        </div>
        """
    )


# --------------------------------------------------------------------------- sections

def _render_profile(profile: dict[str, Any]) -> None:
    section_head("PROFILE", "Service record", "Your career in Revenants, as the game last saved it.")
    c = profile.get("CareerStats") if isinstance(profile.get("CareerStats"), dict) else {}
    kills, deaths = to_int(c.get("kills")), max(1, to_int(c.get("deaths"), 1))
    played, won = to_int(c.get("matchesPlayed")), to_int(c.get("matchesWon"))
    rank = profile.get("Rank") if isinstance(profile.get("Rank"), dict) else {}
    tiles = [
        ("K / D", f"{kills / deaths:.2f}", f"{to_int(c.get('deaths')):,} deaths", "#F45338"),
        ("ASSISTS", f"{to_int(c.get('assists')):,}", "career", "#F45338"),
        ("WIN RATE", f"{won / max(1, played) * 100:.0f}%", f"{played:,} matches played", "#38BDF8"),
        ("DAMAGE", f"{to_int(c.get('damageDealt')):,}", "total dealt", "#38BDF8"),
        ("RANK", f"{to_int(rank.get('Current')):,}", f"best {to_int(rank.get('Max')):,}", "#FFB84D"),
        ("GOLD", f"{to_int(profile.get('currency')):,}", f"{to_int(c.get('goldEarned')):,} earned in matches", "#FFD76A"),
        ("PARTS", f"{to_int(profile.get('JigsawPieces')):,}", "for Workbench upgrades", "#8CFFAA"),
        ("KEYS", f"{to_int(profile.get('Keys')):,}", f"{to_int(c.get('keysEarned')):,} earned", "#8CFFAA"),
    ]
    st.html(
        '<div class="kc kc-grid" style="--min:160px">'
        + "".join(
            f'<div class="kc-tile" style="--c:{col}"><div class="k">{k}</div><div class="v">{v}</div><div class="s">{esc(s)}</div></div>'
            for k, v, s, col in tiles
        )
        + "</div>"
    )

    ident = profile.get("PublicIdentity") if isinstance(profile.get("PublicIdentity"), dict) else {}
    clan = profile.get("clanInfo") if isinstance(profile.get("clanInfo"), dict) else {}
    flag = str(profile.get("flag") or "UN").upper()
    sub_head("IDENTITY")
    flag_img = f'<img src="{flag_url(flag)}" alt="" />' if flag_url(flag) else ""
    st.html(
        f"""
        <div class="kc kc-grid" style="--min:230px">
          <div class="kc-flagcard">{flag_img}<div><div class="c">COUNTRY · {esc(flag)}</div><div class="n">{esc(country_name(flag))}</div></div></div>
          <div class="kc-tile" style="--c:{esc(ident.get('clanColor') or '#F86174')}"><div class="k">CLAN</div>
            <div class="v" style="font-size:22px">{esc('[' + clan['Tag'] + ']') if clan.get('Tag') else 'No clan'}</div>
            <div class="s">{esc(str(clan.get('rank') or '').replace('ViceCaptain', 'Vice Captain'))}</div></div>
          <div class="kc-tile" style="--c:#AEB7C2"><div class="k">FACTION</div>
            <div class="v" style="font-size:22px">{esc(profile.get('faction') or 'Independent')}</div><div class="s">&nbsp;</div></div>
        </div>
        """
    )

    chests = profile.get("RewardChest") if isinstance(profile.get("RewardChest"), dict) else {}
    history = [h for h in (chests.get("history") or []) if isinstance(h, dict)]
    sub_head(f"RECENT CHESTS · {to_int(chests.get('totalChestsOpened')):,} OPENED")
    if not history:
        st.caption("No chests opened yet.")
        return
    rarity_color = {"Common": "#AEB7C2", "Rare": "#38BDF8", "Epic": "#C084FC", "Legendary": "#FFB84D"}
    rows = []
    for h in sorted(history, key=lambda h: to_int(h.get("openedAt")), reverse=True)[:6]:
        when = datetime.fromtimestamp(to_int(h.get("openedAt")), tz=timezone.utc).strftime("%d %b %Y")
        items = ", ".join(str(i.get("id") or i.get("name") or "") for i in (h.get("itemRewards") or []) if isinstance(i, dict))
        rar = str(h.get("rarity") or "Common")
        rows.append(
            f'<div class="kc-li" style="--c:{rarity_color.get(rar, "#AEB7C2")}"><span class="r">{esc(rar.upper())}</span>'
            f'<span class="d"><b>+{to_int(h.get("goldGranted")):,} gold</b>{" · " + esc(items) if items else ""}</span><span>{when}</span></div>'
        )
    st.html('<div class="kc kc-list">' + "".join(rows) + "</div>")


def _render_loadouts(profile, user_id, ops, weapons, source, is_demo, unlocked) -> None:
    section_head("LOADOUTS", "Loadouts", "Pick a slot to swap gear. Only gear you own shows up, and each item can sit in one loadout at a time.")
    weapons_catalog, w_source = fetch_weapon_catalog()
    operators_catalog, _ = fetch_operator_catalog()
    legal = revenants_weapon_legality(weapons_catalog, w_source)
    weapons = [w for w in weapons if w["name"] in legal] or weapons

    ver = st.session_state.get("kc_lo_ver", 0)
    keys = [f"kc_lo_{user_id}_{i}_v{ver}" for i in range(3)]
    defaults = _loadout_defaults(profile)

    op_meta = {str(o["number"]): o for o in ops}
    w_meta = {w["name"]: w for w in weapons}
    by_sub = lambda ws: sorted(ws, key=lambda w: (str(w.get("sub", "")), w["name"]))

    def _op_opts() -> list[dict[str, Any]]:
        return [
            {"id": str(o["number"]), "title": o["name"], "subtitle": str(o.get("classification") or ""),
             "image": operator_image_by_number(o["number"]),
             **({} if revenants_owns(profile, "Operator", str(o["number"])) else {"disabled": "Locked"})}
            for o in ops
        ]

    def _w_opts(slot: str) -> list[dict[str, Any]]:
        return [
            {"id": w["name"], "title": w["name"], "subtitle": str(w.get("sub") or ""), "image": weapon_image(w["name"]),
             **({} if revenants_owns(profile, "Weapon", w["name"]) else {"disabled": "Locked"})}
            for w in by_sub([w for w in weapons if w.get("slot") == slot])
        ]

    base_slots = [
        {"id": "op", "title": "Operator", "ratio": "3 / 4", "options": _op_opts()},
        {"id": "main", "title": "Main", "ratio": "16 / 9", "options": _w_opts("Main")},
        {"id": "sec", "title": "Secondary", "ratio": "16 / 9", "options": _w_opts("Secondary")},
        {"id": "sp1", "title": "Special 1", "ratio": "4 / 3", "group": "special", "options": _w_opts("Special")},
        {"id": "sp2", "title": "Special 2", "ratio": "4 / 3", "group": "special", "options": _w_opts("Special")},
    ]
    current = [current_loadout(keys[i], base_slots, defaults[i]) for i in range(3)]


    def _summary(picks: dict[str, str]) -> str:
        parts = []
        if picks.get("op") in op_meta:
            o = op_meta[picks["op"]]
            lvl = max(0, to_int((profile.get("OperatorLevels") or {}).get(picks["op"])))
            parts.append(f"❤ {int(o['hp']) + int(o.get('hpPerLevel', 0)) * lvl:,} HP")
        if picks.get("main") in w_meta:
            parts.append(f"💥 {int(w_meta[picks['main']]['dmg']):,} DMG")
        parts.append(f"{len(picks)}/5 SLOTS" if len(picks) < 5 else "READY")
        return "  ·  ".join(parts)

    rows_out: list[dict[str, str]] = []
    for i in range(3):
        if i >= unlocked:
            st.html(f'<div class="kc kc-locked-row">🔒 <b>LOADOUT {i + 1}</b> Locked. Unlock it in the game to edit it here.</div>')
            rows_out.append({})
            continue
        taken = {}
        for j in range(unlocked):
            if j != i:
                for item in current[j].values():
                    taken.setdefault(item, f"Loadout {j + 1}")
        slots = []
        for s in base_slots:
            opts = []
            for o in s["options"]:
                if "disabled" not in o and o["id"] in taken:
                    o = {**o, "disabled": f"In {taken[o['id']]}"}
                opts.append(o)
            slots.append({**s, "options": opts})
        picks = loadout_row(
            f"LOADOUT {i + 1}", slots, key=keys[i], accent=ROW_COLORS[i],
            summary=_summary(current[i]), default=defaults[i],
        )
        rows_out.append(picks)

    sub_head("SAVE")
    changed = [i for i in range(unlocked) if rows_out[i] != defaults[i]]
    incomplete = [i + 1 for i in changed if len(rows_out[i]) < 5]
    status = (
        "No changes yet." if not changed
        else f"Unsaved changes in loadout {', '.join(str(i + 1) for i in changed)}."
        + (f" Fill all five slots in loadout {', '.join(map(str, incomplete))} before saving." if incomplete else "")
    )
    st.caption(status)
    c_save, c_undo, _ = st.columns([1.4, 1, 2.2])
    with c_save:
        save = st.button("SAVE TO ROBLOX", key="kc_save_loadouts", width="stretch",
                         disabled=is_demo or not changed or bool(incomplete))
    with c_undo:
        if st.button("Undo changes", key="kc_undo_loadouts", width="stretch", disabled=not changed):
            st.session_state["kc_lo_ver"] = ver + 1
            st.rerun()
    if is_demo:
        st.caption("Demo profile: saving needs a Roblox sign-in.")
    if save and not is_demo:
        edits = [
            {"slot_index": i, "operator_id": rows_out[i]["op"],
             "Main": rows_out[i]["main"], "Secondary": rows_out[i]["sec"],
             "Special1": rows_out[i]["sp1"], "Special2": rows_out[i]["sp2"]}
            for i in changed
        ]
        ok, msg, _ = save_revenants_player_edits(user_id, {"loadout_edits": edits}, operators_catalog, legal)
        if ok:
            st.session_state["kc_lo_ver"] = ver + 1
            st.toast("Loadouts saved. They load the next time you join a match.")
            st.rerun()
        else:
            st.error(msg)


def _render_operators(profile: dict[str, Any], ops: list[dict[str, Any]]) -> None:
    levels = profile.get("OperatorLevels") if isinstance(profile.get("OperatorLevels"), dict) else {}
    eq = _equipped(profile)
    owned = [o for o in ops if revenants_owns(profile, "Operator", str(o["number"]))]
    section_head("OPERATORS", f"Operators · {len(owned)}/{len(ops)}", "Every operator you've unlocked, with its rank and current health.")
    cards = []
    for o in ops:
        oid = str(o["number"])
        own = revenants_owns(profile, "Operator", oid)
        lvl = max(0, to_int(levels.get(oid)))
        hp = int(o["hp"]) + int(o.get("hpPerLevel", 0)) * lvl
        img = operator_image_by_number(o["number"]) or ""
        badge = (f'<span class="kc-badge eq">LOADOUT {eq[oid]}</span>' if oid in eq
                 else ('' if own else '<span class="kc-badge">🔒 LOCKED</span>'))
        cards.append(
            f'<div class="kc-card {"" if own else "locked"}" style="--c:{esc(o.get("accent") or ACCENT)}">{badge}'
            f'<div class="art"><img src="{esc(img)}" alt="" loading="lazy" /></div>'
            f'<div class="body"><div class="nm">{esc(o["name"])}</div><div class="cl">{esc(o.get("classification") or "")}</div>'
            f'<div class="row"><span>{"RANK " + str(lvl) + "/10" if own else "—"}</span><span>❤ {hp:,}</span></div>'
            f'{pips(lvl if own else 0, esc(o.get("accent") or ACCENT))}</div></div>'
        )
    st.html('<div class="kc kc-grid" style="--min:150px">' + "".join(cards) + "</div>")


def _render_armory(profile: dict[str, Any], weapons: list[dict[str, Any]]) -> None:
    levels = profile.get("WeaponLevels") if isinstance(profile.get("WeaponLevels"), dict) else {}
    eq = _equipped(profile)
    owned_n = sum(1 for w in weapons if revenants_owns(profile, "Weapon", w["name"]))
    section_head("ARMORY", f"Armory · {owned_n}/{len(weapons)}", "Your weapons by slot, with their Workbench level. Locked ones can be bought or found in chests.")
    for slot, label in (("Main", "MAIN WEAPONS"), ("Secondary", "SECONDARY WEAPONS"), ("Special", "SPECIALS")):
        group = sorted((w for w in weapons if w.get("slot") == slot), key=lambda w: (str(w.get("sub", "")), w["name"]))
        n_own = sum(1 for w in group if revenants_owns(profile, "Weapon", w["name"]))
        sub_head(f"{label} · {n_own}/{len(group)}")
        col = SLOT_COLORS[slot]
        cards = []
        for w in group:
            own = revenants_owns(profile, "Weapon", w["name"])
            lvl = max(0, to_int(levels.get(w["name"])))
            badge = (f'<span class="kc-badge eq">LOADOUT {eq[w["name"]]}</span>' if w["name"] in eq
                     else ('' if own else '<span class="kc-badge">🔒 LOCKED</span>'))
            cards.append(
                f'<div class="kc-card {"" if own else "locked"}" style="--c:{col};--ratio:16 / 9">{badge}'
                f'<div class="art"><img src="{esc(weapon_image(w["name"]) or "")}" alt="" loading="lazy" /></div>'
                f'<div class="body"><div class="nm">{esc(w["name"])}</div><div class="cl">{esc(w.get("sub") or "")}</div>'
                f'<div class="row"><span>{"LV " + str(lvl) if own else "—"}</span><span>💥 {to_int(w.get("dmg")):,}</span></div>'
                f'{pips(lvl if own else 0, col)}</div></div>'
            )
        st.html('<div class="kc kc-grid" style="--min:150px">' + "".join(cards) + "</div>")


def _render_store(profile: dict[str, Any], window: int, left: int) -> None:
    shop = profile.get("Shop") if isinstance(profile.get("Shop"), dict) else {}
    offers = [o for o in (shop.get("offers") or []) if isinstance(o, dict)]
    fresh = to_int(shop.get("window"), -1) == window
    section_head(
        "STORE", "Store",
        f"Your personal offers change every 6 hours. Next rotation in {left // 3600} h {left % 3600 // 60:02d} min."
        + ("" if fresh else " These are the offers from your last visit; join the game to roll the new ones."),
    )
    if not offers:
        st.info("No store offers saved on your profile yet. They appear after you open the store in the game.")
        return
    crates = {"crate_mixed": ("Mixed crate", "🎁", "#C084FC"), "crate_keys": ("Key crate", "🗝", "#FFB84D"),
              "crate_jigsaw": ("Parts crate", "🧩", "#8CFFAA")}
    cards = []
    for o in sorted(offers, key=lambda o: not o.get("featured")):
        oid = str(o.get("id") or "")
        kind = str(o.get("kind") or "")
        price, base = to_int(o.get("price")), to_int(o.get("basePrice"))
        if kind == "Crate":
            name, icon, col = crates.get(oid, (oid.replace("crate_", "").replace("_", " ").title() + " crate", "🎁", "#C084FC"))
            art = f'<span style="font-size:54px;filter:drop-shadow(0 6px 14px rgba(0,0,0,.5))">{icon}</span>'
            sub = "CRATE"
        else:
            name, col = oid, SLOT_COLORS.get(str(o.get("slot")), ACCENT)
            img = weapon_image(oid) if kind == "Weapon" else operator_image_by_number(oid)
            art = f'<img src="{esc(img or "")}" alt="" />'
            sub = str(o.get("slot") or kind).upper()
        badge = ('<span class="kc-badge eq">✓ PURCHASED</span>' if o.get("purchased")
                 else ('<span class="kc-badge eq" style="--c:#FFD76A">★ FEATURED</span>' if o.get("featured") else ""))
        was = f'<span class="was">{base:,}</span>' if base > price else ""
        cards.append(
            f'<div class="kc-card kc-offer" style="--c:{col};--ratio:16 / 9">{badge}<div class="art">{art}</div>'
            f'<div class="body"><div class="nm">{esc(name)}</div><div class="cl">{esc(sub)}</div>'
            f'<div class="row"><span class="price">🪙 {price:,}{was}</span></div></div></div>'
        )
    st.html('<div class="kc kc-grid" style="--min:190px">' + "".join(cards) + "</div>")
    st.caption("Buying happens in the game. The site only shows your current offers.")


def _render_accolades(profile: dict[str, Any]) -> None:
    c = profile.get("CareerStats") if isinstance(profile.get("CareerStats"), dict) else {}
    kills, deaths = to_int(c.get("kills")), max(1, to_int(c.get("deaths"), 1))
    won = to_int(c.get("matchesWon"))
    medals = [
        ("ELIMINATOR", "750 kills", kills, 750, "#F45338"),
        ("SHARPSHOOTER", "K/D of 2.50", round(kills / deaths, 2), 2.5, "#F45338"),
        ("VICTOR", "100 match wins", won, 100, "#38BDF8"),
        ("FINANCIER", "10,000,000 gold", to_int(profile.get("currency")), 10_000_000, "#FFD76A"),
        ("ENGINEER", "5,000 parts", to_int(profile.get("JigsawPieces")), 5000, "#8CFFAA"),
        ("KEYMASTER", "50 keys", to_int(profile.get("Keys")), 50, "#FFB84D"),
    ]
    done = sum(1 for m in medals if m[2] >= m[3])
    section_head("ACCOLADES", f"Accolades · {done}/{len(medals)}", "Medals earned from your saved career numbers.")
    cards = []
    for title, need, have, goal, col in medals:
        ok = have >= goal
        pct = min(100, int(have / goal * 100)) if goal else 0
        have_txt = f"{have:,.2f}" if isinstance(have, float) else f"{have:,}"
        cards.append(
            f'<div class="kc-tile" style="--c:{col if ok else "rgba(255,255,255,.15)"}">'
            f'<div class="k">{"★ EARNED" if ok else f"{pct}%"}</div><div class="v" style="font-size:20px">{title}</div>'
            f'<div class="s">{esc(need)} · you have {have_txt}</div>'
            f'<div class="kc-pips" style="--c:{col}"><i class="on" style="flex:{pct}"></i><i style="flex:{100 - pct}"></i></div></div>'
        )
    st.html('<div class="kc kc-grid" style="--min:200px">' + "".join(cards) + "</div>")
    st.html(
        '<div class="kc" style="margin-top:16px"><a href="https://www.roblox.com/games/113021875210494" target="_blank" rel="noopener" '
        'style="display:inline-block;background:#F45338;color:#0B0E12;font-weight:950;letter-spacing:.08em;padding:11px 20px;'
        'border-radius:10px;text-decoration:none">PLAY REVENANTS ON ROBLOX ↗</a></div>'
    )


def _render_settings(profile: dict[str, Any], user_id: str, display_name: str, is_demo: bool) -> None:
    section_head("SETTINGS", "Settings", "Change how you appear in the game. Changes apply the next time you join.")
    settings = profile.get("Settings") if isinstance(profile.get("Settings"), dict) else {}
    acct = settings.get("account") if isinstance(settings.get("account"), dict) else {}
    audio = settings.get("audio") if isinstance(settings.get("audio"), dict) else {}
    k = f"kc_set_{user_id}_"

    sub_head("COUNTRY FLAG")
    cur_flag = str(profile.get("flag") or "US").upper()
    codes = [c for c, _ in countries()]
    if cur_flag not in codes:
        codes.insert(0, cur_flag)
    f_left, f_right = st.columns([1.3, 1])
    with f_left:
        new_flag = st.selectbox(
            "Country", options=codes, index=codes.index(cur_flag), key=k + "flag",
            format_func=lambda c: f"{country_name(c)}  ·  {c}",
        )
        show_flag = st.toggle("Show my flag to other players", value=bool(acct.get("showCountryFlag", True)), key=k + "showflag")
    with f_right:
        img = f'<img src="{flag_url(new_flag)}" alt="" />' if flag_url(new_flag) else ""
        st.html(f'<div class="kc kc-flagcard">{img}<div><div class="c">PREVIEW · {esc(new_flag)}</div><div class="n">{esc(country_name(new_flag))}</div></div></div>')

    sub_head("IDENTITY")
    i1, i2 = st.columns([2, 1])
    with i1:
        new_name = st.text_input("Display name (3–20 characters)", value=str(profile.get("displayName") or display_name), max_chars=20, key=k + "name")
    with i2:
        cur_color = str(acct.get("playerNameColor") or "#FFFFFF")
        new_color = st.color_picker("Name colour", value=cur_color if len(cur_color) == 7 and cur_color.startswith("#") else "#FFFFFF", key=k + "color")
    m1, m2 = st.columns(2)

    def _opt(cur: str, legal: tuple[str, ...]) -> list[str]:
        opts = list(legal)
        if cur and cur not in opts:
            opts.insert(0, cur)
        return opts

    with m1:
        mood_cur = str(acct.get("profileMood") or "FOCUSED").upper()
        moods = _opt(mood_cur, REVENANTS_LEGAL_MOODS)
        new_mood = st.selectbox("Profile mood", moods, index=moods.index(mood_cur), key=k + "mood")
    with m2:
        theme_cur = str(acct.get("themePreset") or "CLASSIC").upper()
        themes = _opt(theme_cur, REVENANTS_LEGAL_THEMES)
        new_theme = st.selectbox("Menu theme", themes, index=themes.index(theme_cur), key=k + "theme")

    sub_head("PRIVACY & ACCESSIBILITY")
    toggles = [
        ("allowClanInvites", "Clan invites", True), ("allowSquadInvites", "Squad invites", True),
        ("showOnlineStatus", "Show online status", True), ("showTitle", "Show title", True),
        ("streamSafeMode", "Stream-safe mode", False), ("inboxPopups", "Inbox pop-ups", True),
        ("reducedMotion", "Reduced motion", False), ("highContrast", "High contrast", False),
    ]
    t_cols = st.columns(2)
    flags = {}
    for n, (field, label, dflt) in enumerate(toggles):
        with t_cols[n % 2]:
            flags[field] = st.toggle(label, value=bool(acct.get(field, dflt)), key=k + field)

    sub_head("AUDIO")
    a1, a2, a3 = st.columns(3)
    with a1:
        master = st.slider("Master", 0, 100, to_int(audio.get("masterVolume"), 90), key=k + "master")
    with a2:
        music = st.slider("Music", 0, 100, to_int(audio.get("musicVolume"), 65), key=k + "music")
    with a3:
        ui = st.slider("Interface", 0, 100, to_int(audio.get("uiVolume"), 80), key=k + "ui")

    st.space("small")
    if st.button("SAVE SETTINGS TO ROBLOX", key="kc_save_settings", disabled=is_demo):
        ok, msg, _ = save_revenants_player_edits(
            user_id,
            {"displayName": new_name, "flag": new_flag, "playerNameColor": new_color, "profileMood": new_mood,
             "themePreset": new_theme, "showCountryFlag": show_flag, **flags,
             "masterVolume": master, "musicVolume": music, "uiVolume": ui},
            fetch_operator_catalog()[0],
            {},
        )
        if ok:
            st.toast("Settings saved.")
            st.rerun()
        else:
            st.error(msg)
    if is_demo:
        st.caption("Demo profile: saving needs a Roblox sign-in.")
