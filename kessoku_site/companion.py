from __future__ import annotations

from typing import Any

import streamlit as st

from kessoku_site.auth import logout_user
from kessoku_site.rev_companion import render_player_companion  # noqa: F401  (re-exported for app.py)
from kessoku_site.roblox_api import (
    MYTH_BANNERS,
    MYTH_ELEMENTS,
    MYTH_FRAMES,
    MYTH_MOTTOS,
    MYTH_NAME_COLORS,
    MYTH_TITLES,
    get_cached_game_profile,
    myth_level,
    myth_need_text,
    myth_unlocked,
    save_aura_player_deck,
    save_aura_player_edits,
    save_myth_player_edits,
)


def render_aura_companion(user_info: dict[str, Any], accent: str = "#F43F5E") -> None:
    """Render the Kessoku Companion for Aura! TCG with live DataStore sync & legal editing."""
    raw_uid = str(user_info.get("user_id", "2725352577")).strip()
    user_id = raw_uid if raw_uid else "2725352577"
    username = user_info.get("username", "KessokuDev")
    display_name = user_info.get("display_name", username)
    avatar_url = user_info.get("avatar_url")
    is_demo = bool(user_info.get("is_demo", False))

    bundle, source = get_cached_game_profile("aura_tcg", user_id)
    prof = bundle.get("profile", {}) if isinstance(bundle, dict) else {}
    col = bundle.get("collection", {}) if isinstance(bundle, dict) else {}
    decks = bundle.get("decks", {}) if isinstance(bundle, dict) else {}

    badge_color = "#76F3FF" if source == "live" else "#FFB84D"
    badge_label = (
        "🟢 LIVE ROBLOX DATASTORE"
        if source == "live"
        else ("⚡ VERIFIED PRODUCTION SNAPSHOT" if source == "snapshot" else "🔗 OAUTH CONNECTED • NEW PLAYER")
    )

    avatar_html = (
        f'<img src="{avatar_url}" style="width:56px;height:56px;border-radius:50%;border:2px solid {accent};object-fit:cover;" alt="{username}"/>'
        if avatar_url
        else f'<div style="width:56px;height:56px;border-radius:50%;border:2px solid {accent};display:grid;place-items:center;font-weight:900;color:#F5F3EE;background:rgba(255,255,255,0.06);">{username[:2].upper()}</div>'
    )

    in_game_name = prof.get("displayName") or display_name
    owned_cards = col.get("cards", {}) if isinstance(col.get("cards"), dict) else {}
    total_copies = sum(int(v) for v in owned_cards.values() if isinstance(v, (int, float)))
    packs_map = col.get("packs", {}) if isinstance(col.get("packs"), dict) else {}
    total_packs = sum(int(v) for v in packs_map.values() if isinstance(v, (int, float)))
    wildcards = col.get("wildcards", {}) if isinstance(col.get("wildcards"), dict) else {}

    c1, c2 = st.columns([4, 1.1])
    with c1:
        st.markdown(
            f"""
            <div style="background:rgba(255,255,255,0.025);border:1px solid rgba(244,63,94,0.28);border-left:4px solid {accent};border-radius:14px;padding:18px 20px;margin-bottom:14px;display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;">
              <div style="display:flex;align-items:center;gap:14px;">
                {avatar_html}
                <div>
                  <div style="font-size:10.5px;font-weight:900;letter-spacing:.14em;color:{accent};">KESSOKU COMPANION &bull; AURA! TCG</div>
                  <div style="font-size:22px;font-weight:950;color:#F5F3EE;line-height:1.2;">{in_game_name} <span style="font-size:12px;color:#9AA4B2;font-weight:700;">@{username} &bull; ID {user_id}</span></div>
                  <div style="margin-top:6px;display:flex;gap:8px;flex-wrap:wrap;">
                    <span style="font-size:11px;color:{badge_color};font-weight:800;">{badge_label}</span>
                    <span style="font-size:11px;color:#9AA4B2;font-weight:700;">&bull; SESSION CACHED</span>
                    {'<span style="font-size:11px;color:#FFB84D;font-weight:800;">&bull; DEMO PREVIEW (READ-ONLY)</span>' if is_demo else '<span style="font-size:11px;color:#34D399;font-weight:800;">&bull; OAUTH VERIFIED &bull; EDITABLE</span>'}
                  </div>
                </div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        if st.button("🔄 Refresh Sync", key=f"refresh_aura_{user_id}", width="stretch"):
            get_cached_game_profile("aura_tcg", user_id, force_refresh=True)
            st.rerun()
        if st.button("Sign Out", key=f"logout_aura_{user_id}", width="stretch"):
            logout_user()

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("UNIQUE CARDS OWNED", f"{len(owned_cards):,}", f"{total_copies:,} total copies", border=True)
    m2.metric("UNOPENED PACKS", f"{total_packs:,}", ", ".join(f"{k}: {v}" for k, v in packs_map.items()) or "None queued", border=True)
    m3.metric(
        "WILDCARDS",
        f"{sum(int(v) for v in wildcards.values()):,}",
        f"C:{wildcards.get('common', 0)} · U:{wildcards.get('uncommon', 0)} · R:{wildcards.get('rare', 0)}",
        border=True,
    )
    m4.metric("SAVED ROBLOX DECKS", f"{len(decks):,}", "Synced with AuraDecks_v1", border=True)

    a_tabs = st.tabs(["📚 Saved Roblox Decks", "🃏 Collection Summary", "✏️ Edit Profile & Sync Deck"])
    with a_tabs[0]:
        if decks:
            for d_key, d_obj in decks.items():
                if not isinstance(d_obj, dict):
                    continue
                d_name = d_obj.get("name", d_key)
                d_cards = d_obj.get("cards", {}) if isinstance(d_obj.get("cards"), dict) else {}
                d_total = sum(int(v) for v in d_cards.values() if isinstance(v, (int, float)))
                d_legal = bool(d_obj.get("legal", False))
                dc1, dc2 = st.columns([4, 1.3])
                with dc1:
                    st.markdown(
                        f"""
                        <div style="background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.1);border-left:3px solid {'#34D399' if d_legal else '#FFB84D'};border-radius:10px;padding:12px 14px;margin-bottom:8px;">
                          <div style="font-size:15px;font-weight:900;color:#F5F3EE;">{d_name}</div>
                          <div style="font-size:12px;color:#9AA4B2;">{d_total} cards ({len(d_cards)} unique) &bull; {'✅ Legal Deck' if d_legal else '⚠️ Draft'}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with dc2:
                    if st.button("Load in Builder", key=f"aura_load_deck_{user_id}_{d_key}", width="stretch"):
                        # The web Deck Builder (aura_tcg.render_aura_tcg) reads deck_cards / deck_name.
                        st.session_state["deck_cards"] = {str(k): int(v) for k, v in d_cards.items() if int(v) > 0}
                        st.session_state["deck_name"] = str(d_name)
                        st.session_state["deck_view_mode"] = "🃏 My Deck Gallery"
                        st.success(f"Loaded '{d_name}' into the Aura! TCG Deck Builder below.")
        else:
            st.info("No saved decks found in Roblox yet. Build a legal 40–200 card deck below and sync it!")

    with a_tabs[1]:
        opened = col.get("opened", {}) if isinstance(col.get("opened"), dict) else {}
        if opened:
            st.caption("Packs opened by set: " + " · ".join(f"{k.upper()}: {v}" for k, v in opened.items()))
        if owned_cards:
            top_items = sorted(owned_cards.items(), key=lambda kv: (-int(kv[1]), str(kv[0])))[:24]
            chips = " ".join(
                f'<span class="k-chip" style="margin:3px;display:inline-block;">{cid} &times;{cnt}</span>'
                for cid, cnt in top_items
            )
            st.markdown(f"<div style='margin-top:6px;'>{chips}</div>", unsafe_allow_html=True)
            if len(owned_cards) > 24:
                st.caption(f"Showing 24 of {len(owned_cards)} unique owned cards.")
        else:
            st.info("No cards synced in `AuraCollection_v1` yet.")

    with a_tabs[2]:
        if is_demo:
            st.info("Demo Preview Mode — sign in with official Roblox OAuth 2.0 to save profile or deck changes to Roblox DataStore.")
        with st.form(key=f"aura_profile_edit_{user_id}"):
            st.markdown("##### Aura! TCG In-Game Profile (`AuraPlayerProfile_v1`)")
            new_aura_name = st.text_input(
                "In-Game Display Name (3–20 chars, no < >)",
                value=str(prof.get("displayName") or display_name),
                max_chars=20,
            )
            ac1, ac2 = st.columns(2)
            with ac1:
                new_simple_turns = st.checkbox("Simple Turn Prompts", value=bool(prof.get("simpleTurns", True)))
            with ac2:
                new_slang = st.checkbox("Street Slang Flavor", value=bool(prof.get("slang", False)))
            submit_aura_prof = st.form_submit_button(
                "💾 Save Aura! TCG Profile to Roblox DataStore",
                disabled=is_demo,
                width="stretch",
            )
            if submit_aura_prof and not is_demo:
                ok, msg, _ = save_aura_player_edits(
                    user_id,
                    {"displayName": new_aura_name, "simpleTurns": new_simple_turns, "slang": new_slang},
                )
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

        # Save current web Deck Builder deck to AuraDecks_v1 (strictly validated against owned collection)
        cur_builder_deck = st.session_state.get("deck_cards", {})
        if isinstance(cur_builder_deck, dict) and cur_builder_deck:
            st.divider()
            st.markdown("##### Sync Current Web Deck Builder List to Roblox (`AuraDecks_v1`)")
            deck_count = sum(int(v) for v in cur_builder_deck.values() if int(v) > 0)
            st.caption(
                f"Active web builder deck has {deck_count} cards. Only decks with 40–200 cards, max 4 copies per non-basic card, "
                "and cards you own in `AuraCollection_v1` can be saved."
            )
            sync_deck_name = st.text_input(
                "Target Deck Name (1–32 chars)",
                value=str(st.session_state.get("deck_name", "Kessoku Web Deck")),
                max_chars=32,
                key=f"aura_sync_deck_name_{user_id}",
            )
            if st.button("🚀 Save Legal Deck to Roblox DataStore", key=f"aura_sync_deck_btn_{user_id}", disabled=is_demo):
                from kessoku_site.aura_tcg import load_cards
                df_cards = load_cards()
                valid_ids = set(df_cards["id"].astype(str).tolist())
                ok, msg, _ = save_aura_player_deck(user_id, sync_deck_name, cur_builder_deck, valid_ids)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)


def render_myth_companion(user_info: dict[str, Any], accent: str = "#F59E0B") -> None:
    """Render the Kessoku Companion for Myths & Legends with live banner preview & ProfileOptions editor."""
    raw_uid = str(user_info.get("user_id", "2725352577")).strip()
    user_id = raw_uid if raw_uid else "2725352577"
    username = user_info.get("username", "KessokuDev")
    display_name = user_info.get("display_name", username)
    avatar_url = user_info.get("avatar_url")
    is_demo = bool(user_info.get("is_demo", False))

    profile, source = get_cached_game_profile("myth_tcg", user_id)
    stats = profile.get("stats", {}) if isinstance(profile.get("stats"), dict) else {}
    look = profile.get("look", {}) if isinstance(profile.get("look"), dict) else {}
    settings_obj = profile.get("settings", {}) if isinstance(profile.get("settings"), dict) else {}
    civ_cards = profile.get("civCards", {}) if isinstance(profile.get("civCards"), dict) else {}
    civ_decks = profile.get("civDecks", []) if isinstance(profile.get("civDecks"), list) else []

    lvl, xp = myth_level(stats)

    banner_obj = next((b for b in MYTH_BANNERS if b["id"] == look.get("banner")), MYTH_BANNERS[0])
    frame_obj = next((f for f in MYTH_FRAMES if f["id"] == look.get("frame")), MYTH_FRAMES[0])
    title_obj = next((t for t in MYTH_TITLES if t["id"] == look.get("title")), MYTH_TITLES[0])
    motto_obj = next((m for m in MYTH_MOTTOS if m["id"] == look.get("motto")), MYTH_MOTTOS[0])
    color_obj = next((c for c in MYTH_NAME_COLORS if c["id"] == look.get("nameColor")), MYTH_NAME_COLORS[0])
    elem_name = look.get("element", "Fuego")

    badge_color = "#76F3FF" if source == "live" else "#FFB84D"
    badge_label = (
        "🟢 LIVE ROBLOX DATASTORE"
        if source == "live"
        else ("⚡ VERIFIED PRODUCTION SNAPSHOT" if source == "snapshot" else "🔗 OAUTH CONNECTED • NEW DUELIST")
    )

    avatar_html = (
        f'<img src="{avatar_url}" style="width:62px;height:62px;border-radius:50%;border:{frame_obj["thick"]}px solid #{frame_obj["color"]};object-fit:cover;" alt="{username}"/>'
        if avatar_url
        else f'<div style="width:62px;height:62px;border-radius:50%;border:{frame_obj["thick"]}px solid #{frame_obj["color"]};display:grid;place-items:center;font-weight:900;color:#F5F3EE;background:rgba(0,0,0,0.35);">{username[:2].upper()}</div>'
    )

    c1, c2 = st.columns([4, 1.1])
    with c1:
        st.markdown(
            f"""
            <div style="background:linear-gradient(120deg, #{banner_obj['a']} 0%, #{banner_obj['b']} 100%);border:{frame_obj['thick']}px solid #{frame_obj['color']};border-radius:16px;padding:20px 22px;margin-bottom:14px;box-shadow:0 16px 38px rgba(0,0,0,.45);display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;">
              <div style="display:flex;align-items:center;gap:16px;">
                {avatar_html}
                <div>
                  <div style="font-size:10.5px;font-weight:900;letter-spacing:.14em;color:#F59E0B;text-shadow:0 1px 4px rgba(0,0,0,.7);">KESSOKU COMPANION &bull; MYTHS &amp; LEGENDS &bull; LV.{lvl} ({xp:,} XP)</div>
                  <div style="font-size:23px;font-weight:950;color:#{color_obj['color']};line-height:1.15;text-shadow:0 2px 6px rgba(0,0,0,.6);">{display_name} <span style="font-size:12px;color:#E2E8F0;font-weight:700;">&bull; {title_obj['name']}</span></div>
                  <div style="font-size:12.5px;color:#E2E8F0;font-style:italic;margin-top:3px;text-shadow:0 1px 4px rgba(0,0,0,.65);">“{motto_obj['text']}”</div>
                  <div style="margin-top:6px;display:flex;gap:8px;flex-wrap:wrap;">
                    <span style="background:rgba(0,0,0,0.45);color:{badge_color};border:1px solid {badge_color};border-radius:6px;padding:2px 8px;font-size:10.5px;font-weight:800;">{badge_label}</span>
                    <span style="background:rgba(0,0,0,0.45);color:#F5F3EE;border:1px solid rgba(255,255,255,0.2);border-radius:6px;padding:2px 8px;font-size:10.5px;font-weight:800;">ELEMENT: {elem_name.upper()}</span>
                    {'<span style="background:rgba(0,0,0,0.5);color:#FFB84D;border:1px solid #FFB84D;border-radius:6px;padding:2px 8px;font-size:10.5px;font-weight:800;">DEMO PREVIEW (READ-ONLY)</span>' if is_demo else '<span style="background:rgba(0,0,0,0.5);color:#34D399;border:1px solid #34D399;border-radius:6px;padding:2px 8px;font-size:10.5px;font-weight:800;">OAUTH VERIFIED &bull; EDITABLE</span>'}
                  </div>
                </div>
              </div>
              <div style="text-align:right;background:rgba(0,0,0,0.38);padding:10px 14px;border-radius:10px;border:1px solid rgba(255,255,255,0.14);">
                <div style="font-size:10px;color:#CBD5E1;font-weight:800;letter-spacing:.08em;">CIVILIZACIONES COLLECTION</div>
                <div style="font-size:20px;font-weight:950;color:#F5F3EE;">{len(civ_cards):,} <span style="font-size:11px;color:#F59E0B;">UNIQUE CARDS</span></div>
                <div style="font-size:11px;color:#CBD5E1;">{int(profile.get('civPacks', 0))} unopened packs</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        if st.button("🔄 Refresh Sync", key=f"refresh_myth_{user_id}", width="stretch"):
            get_cached_game_profile("myth_tcg", user_id, force_refresh=True)
            st.rerun()
        if st.button("Sign Out", key=f"logout_myth_{user_id}", width="stretch"):
            logout_user()

    m_tabs = st.tabs(["🏛️ Duel Telemetry & Collection", "✏️ Customize Profile (Unlocked Legal Targets)"])
    with m_tabs[0]:
        s1, s2, s3, s4 = st.columns(4)
        s1.metric("MATCHES PLAYED", f"{int(stats.get('played', 0)):,}", f"{int(stats.get('wins', 0))}W / {int(stats.get('losses', 0))}L", border=True)
        s2.metric("CREATURES DEFEATED", f"{int(stats.get('kos', 0)):,}", f"Best Streak: {int(stats.get('bestStreak', 0))}", border=True)
        s3.metric("TOTAL DAMAGE", f"{int(stats.get('damage', 0)):,}", f"{int(stats.get('turns', 0))} turns played", border=True)
        s4.metric("SAVED CIV DECKS", f"{len(civ_decks):,}", f"{int(profile.get('civPacks', 0))} Civ Packs ready", border=True)

    with m_tabs[1]:
        if is_demo:
            st.info(
                "Demo Preview Mode — you can preview unlocked cosmetics below, but saving directly to `MythPlayer_v1` "
                "requires signing in with official Roblox OAuth 2.0."
            )
        else:
            st.caption(
                "Only titles, banners, frames, mottos, and colors unlocked by your real match stats — plus emblems and showcase "
                "cards you own in `civCards` — can be saved to `MythPlayer_v1`."
            )

        unlocked_titles = [t for t in MYTH_TITLES if myth_unlocked(t, stats)]
        unlocked_banners = [b for b in MYTH_BANNERS if myth_unlocked(b, stats)]
        unlocked_frames = [f for f in MYTH_FRAMES if myth_unlocked(f, stats)]
        unlocked_mottos = [m for m in MYTH_MOTTOS if myth_unlocked(m, stats)]
        unlocked_colors = [c for c in MYTH_NAME_COLORS if myth_unlocked(c, stats)]

        owned_card_ids = sorted([str(cid) for cid, cnt in civ_cards.items() if int(cnt) > 0])
        card_select_opts = [""] + owned_card_ids

        with st.form(key=f"myth_profile_edit_{user_id}"):
            mc1, mc2, mc3 = st.columns(3)
            with mc1:
                t_ids = [t["id"] for t in unlocked_titles]
                t_map = {t["id"]: t["name"] for t in unlocked_titles}
                cur_t = look.get("title") if look.get("title") in t_ids else t_ids[0]
                sel_title = st.selectbox("Unlocked Title", options=t_ids, index=t_ids.index(cur_t), format_func=lambda x: t_map[x])

                b_ids = [b["id"] for b in unlocked_banners]
                b_map = {b["id"]: b["name"] for b in unlocked_banners}
                cur_b = look.get("banner") if look.get("banner") in b_ids else b_ids[0]
                sel_banner = st.selectbox("Unlocked Banner", options=b_ids, index=b_ids.index(cur_b), format_func=lambda x: b_map[x])
            with mc2:
                f_ids = [f["id"] for f in unlocked_frames]
                f_map = {f["id"]: f["name"] for f in unlocked_frames}
                cur_f = look.get("frame") if look.get("frame") in f_ids else f_ids[0]
                sel_frame = st.selectbox("Unlocked Frame", options=f_ids, index=f_ids.index(cur_f), format_func=lambda x: f_map[x])

                c_ids = [c["id"] for c in unlocked_colors]
                c_map = {c["id"]: c["name"] for c in unlocked_colors}
                cur_c = look.get("nameColor") if look.get("nameColor") in c_ids else c_ids[0]
                sel_color = st.selectbox("Unlocked Name Color", options=c_ids, index=c_ids.index(cur_c), format_func=lambda x: c_map[x])
            with mc3:
                m_ids = [m["id"] for m in unlocked_mottos]
                m_map = {m["id"]: m["text"] for m in unlocked_mottos}
                cur_m = look.get("motto") if look.get("motto") in m_ids else m_ids[0]
                sel_motto = st.selectbox("Unlocked Motto", options=m_ids, index=m_ids.index(cur_m), format_func=lambda x: m_map[x])

                cur_el = elem_name if elem_name in MYTH_ELEMENTS else MYTH_ELEMENTS[0]
                sel_elem = st.selectbox("Favorite Element", options=list(MYTH_ELEMENTS), index=list(MYTH_ELEMENTS).index(cur_el))

            st.markdown("##### Emblem & Showcase Cards (Owned Civilizaciones Cards Only)")
            cur_emblem = str(look.get("emblem") or "")
            if cur_emblem not in card_select_opts:
                cur_emblem = ""
            cur_show = look.get("showcase") if isinstance(look.get("showcase"), list) else []
            sc_cols = st.columns(4)
            with sc_cols[0]:
                sel_emblem = st.selectbox(
                    "Profile Emblem",
                    options=card_select_opts,
                    index=card_select_opts.index(cur_emblem),
                    format_func=lambda x: "(None)" if not x else x,
                )
            sel_showcase: list[str] = []
            for idx in range(3):
                raw_s = cur_show[idx] if idx < len(cur_show) and isinstance(cur_show[idx], str) else ""
                if raw_s not in card_select_opts:
                    raw_s = ""
                with sc_cols[idx + 1]:
                    val_s = st.selectbox(
                        f"Showcase Slot {idx + 1}",
                        options=card_select_opts,
                        index=card_select_opts.index(raw_s),
                        format_func=lambda x: "(Empty)" if not x else x,
                    )
                    sel_showcase.append(val_s)

            st.markdown("##### Audio Settings")
            as1, as2, as3 = st.columns([2, 2, 1])
            with as1:
                sel_sfx = st.slider("SFX Volume", 0.0, 1.0, float(settings_obj.get("sfx", 1.0)), 0.05)
            with as2:
                sel_music = st.slider("Music Volume", 0.0, 1.0, float(settings_obj.get("music", 0.7)), 0.05)
            with as3:
                sel_muted = st.checkbox("Muted", value=bool(settings_obj.get("muted", False)))

            submit_myth = st.form_submit_button(
                "💾 Save Myths & Legends Profile to Roblox DataStore",
                disabled=is_demo,
                width="stretch",
            )
            if submit_myth and not is_demo:
                ok, msg, _ = save_myth_player_edits(
                    user_id,
                    {
                        "title": sel_title,
                        "banner": sel_banner,
                        "frame": sel_frame,
                        "motto": sel_motto,
                        "nameColor": sel_color,
                        "element": sel_elem,
                        "emblem": sel_emblem or None,
                        "showcase": [x or False for x in sel_showcase],
                    },
                    {"sfx": sel_sfx, "music": sel_music, "muted": sel_muted},
                )
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

        locked_preview = [
            f"• **{t['name']}** — requires {myth_need_text(t)}"
            for t in MYTH_TITLES if not myth_unlocked(t, stats)
        ]
        if locked_preview:
            with st.expander(f"Locked Titles ({len(locked_preview)} remaining)", expanded=False):
                st.markdown("\n".join(locked_preview))


def render_tcg_companion(user_info: dict[str, Any], game_key: str, game_title: str, accent: str) -> None:
    """Dispatch to the dedicated Aura! TCG or Myths & Legends Kessoku Companion."""
    del game_title
    if game_key == "aura_tcg":
        render_aura_companion(user_info, accent)
    else:
        render_myth_companion(user_info, accent)
