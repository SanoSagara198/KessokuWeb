from __future__ import annotations

import math
import time
from typing import Any

import streamlit as st

from kessoku_site.asset_picker import image_picker, operator_image_by_number, weapon_image
from kessoku_site.auth import logout_user
from kessoku_site.icon_filter import icon_filter
from kessoku_site.roblox_api import (
    MYTH_BANNERS,
    MYTH_ELEMENTS,
    MYTH_FRAMES,
    MYTH_MOTTOS,
    MYTH_NAME_COLORS,
    MYTH_TITLES,
    REVENANTS_LEGAL_FLAGS,
    REVENANTS_LEGAL_MOODS,
    REVENANTS_LEGAL_THEMES,
    fetch_operator_catalog,
    fetch_weapon_catalog,
    get_cached_game_profile,
    myth_level,
    myth_need_text,
    myth_unlocked,
    save_aura_player_deck,
    save_aura_player_edits,
    save_myth_player_edits,
    save_revenants_player_edits,
)


def _hash_seed(user_id_num: int, window: int) -> int:
    """Replicate deterministic ShopService seed generator for the 6-hour window."""
    text = f"shop|{user_id_num}|{window}"
    h = 5381
    for char in text:
        h = ((h * 33) + ord(char)) % 2147483647
    return h


def render_player_companion(user_info: dict[str, Any]) -> None:
    """Render the comprehensive, tactical offline companion dashboard."""
    raw_uid = str(user_info.get("user_id", "2725352577")).strip()
    user_id = raw_uid if raw_uid else "2725352577"
    username = user_info.get("username", "KessokuDev")
    display_name = user_info.get("display_name", username)
    avatar_url = user_info.get("avatar_url")
    is_demo = user_info.get("is_demo", False)

    # 1. Fetch player profile from session cache / API or verified local fallback
    profile, source = get_cached_game_profile("revenants", user_id)
    weapons_catalog, _ = fetch_weapon_catalog()
    operators_catalog, _ = fetch_operator_catalog()

    # Header Profile Card
    badge_color = "#76F3FF" if source == "live" else "#FFB84D"
    badge_label = (
        "🟢 LIVE ROBLOX DATASTORE"
        if source == "live"
        else "⚡ VERIFIED PRODUCTION SNAPSHOT"
    )

    st.markdown(
        f"""
        <div style="background:rgba(255,255,255,0.025);border:1px solid rgba(118,243,255,0.25);border-left:4px solid #F45338;border-radius:14px;padding:22px;margin-bottom:14px;">
            <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:16px;">
                <div style="display:flex;align-items:center;gap:18px;">
                    <img src="{avatar_url or 'https://tr.rbxcdn.com/30DAY-AvatarHeadshot-placeholder/150/150/AvatarHeadshot/Webp/noFilter'}" style="width:76px;height:76px;border-radius:50%;border:2px solid {badge_color};" />
                    <div>
                        <div style="font-size:10.5px;font-weight:900;letter-spacing:.14em;color:#F45338;margin-bottom:3px;">KESSOKU COMPANION &bull; REVENANTS</div>
                        <div style="font-size:24px;font-weight:900;color:#F4F2EB;letter-spacing:0.02em;">{profile.get('displayName') or display_name}</div>
                        <div style="font-size:13px;color:#AEB4BC;font-family:monospace;">@{username} &bull; Roblox ID: {user_id} &bull; Flag: {profile.get('flag', 'UN')}</div>
                        <div style="margin-top:6px;display:flex;gap:8px;flex-wrap:wrap;">
                            <span style="background:rgba(118,243,255,0.12);color:{badge_color};border:1px solid {badge_color};border-radius:6px;padding:3px 10px;font-size:11px;font-weight:800;letter-spacing:0.05em;">
                                {badge_label}
                            </span>
                            <span style="background:rgba(255,255,255,0.05);color:#AEB4BC;border:1px solid rgba(255,255,255,0.12);border-radius:6px;padding:3px 10px;font-size:11px;font-weight:700;">SESSION CACHED</span>
                            {'<span style="background:rgba(255,184,77,0.12);color:#FFB84D;border:1px solid rgba(255,184,77,0.4);border-radius:6px;padding:3px 10px;font-size:11px;font-weight:700;">DEMO PROFILE (READ-ONLY)</span>' if is_demo else '<span style="background:rgba(52,211,153,0.12);color:#34D399;border:1px solid rgba(52,211,153,0.4);border-radius:6px;padding:3px 10px;font-size:11px;font-weight:700;">OAUTH VERIFIED &bull; EDITABLE</span>'}
                        </div>
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_hdr_left, col_hdr_ref, col_hdr_right = st.columns([4, 1.1, 1])
    with col_hdr_ref:
        if st.button("🔄 Refresh Sync", key="comp_refresh_btn", width="stretch"):
            get_cached_game_profile("revenants", user_id, force_refresh=True)
            st.rerun()
    with col_hdr_right:
        if st.button("Sign Out", key="comp_logout_btn", width="stretch"):
            logout_user()

    if not profile:
        st.error(
            f"Unable to read profile for User ID {user_id}. Please verify the universe ID or Open Cloud permissions."
        )
        return

    # 2. Tactical Currencies Strip
    credits_bal = profile.get("currency", 0)
    jigsaw_bal = profile.get("JigsawPieces", 0)
    keys_bal = profile.get("Keys", 0)

    cur_c1, cur_c2, cur_c3 = st.columns(3)
    with cur_c1:
        st.metric(
            label="CREDITS BALANCE",
            value=f"{credits_bal:,}",
            help="Liquid operational currency for store items and tier upgrades.",
        )
    with cur_c2:
        st.metric(
            label="JIGSAW PIECES",
            value=f"{jigsaw_bal:,}",
            help="Mastery currency earned through high-tier matches and Zombie Descent.",
        )
    with cur_c3:
        st.metric(
            label="OPERATIONAL KEYS",
            value=f"{keys_bal:,}",
            help="Encrypted keys used for unlocking armory vaults.",
        )

    st.space("small")

    # 3. Companion Sub-Navigation Tabs
    comp_tabs = st.tabs(
        [
            "📊 Career Telemetry",
            "🎯 Active Loadouts",
            "✏️ Edit Profile & Loadouts",
            "🧬 Operator Roster (15)",
            "🔧 Gunsmith Bench (56)",
            "⏱️ 6-Hour Shop Radar",
            "🎖️ Accolades & Loadout Exporter",
        ]
    )

    # TAB 1: CAREER TELEMETRY
    with comp_tabs[0]:
        career = profile.get("CareerStats", {})
        if career:
            kills = career.get("kills", 0)
            deaths = max(1, career.get("deaths", 1))
            kd_ratio = kills / deaths
            matches_played = career.get("matchesPlayed", 0)
            matches_won = career.get("matchesWon", 0)
            win_rate = (matches_won / max(1, matches_played)) * 100
            assists = career.get("assists", 0)
            damage = career.get("damageDealt", 0)
            bounty = career.get("bounty", 1000)

            st.markdown("#### Operational Combat Record")
            stat_c1, stat_c2, stat_c3, stat_c4 = st.columns(4)
            stat_c1.metric("CONFIRMED KILLS", f"{kills:,}")
            stat_c2.metric("K / D RATIO", f"{kd_ratio:.2f}")
            stat_c3.metric("VICTORY RATE", f"{win_rate:.1f}%", f"{matches_won} Wins")
            stat_c4.metric("TACTICAL ASSISTS", f"{assists:,}")

            stat_c5, stat_c6, stat_c7, stat_c8 = st.columns(4)
            stat_c5.metric("TOTAL DAMAGE DEALT", f"{damage:,}")
            stat_c6.metric("TOTAL MATCHES", f"{matches_played:,}")
            stat_c7.metric("ACTIVE BOUNTY", f"${bounty:,}")
            stat_c8.metric(
                "COMBAT TIME", f"{career.get('totalMatchSeconds', 0) // 60:,} Min"
            )
        else:
            st.info("No recorded career matches yet.")

    # TAB 2: ACTIVE LOADOUTS
    with comp_tabs[1]:
        st.markdown("#### Primary Battle Loadouts")
        st.caption(
            "Tri-slot tactical configurations synchronized with your in-game profile."
        )
        loadouts = profile.get("PlayerLoadouts", [])
        if loadouts:
            l_tabs = st.tabs([f"Loadout #{i+1}" for i in range(len(loadouts))])
            for idx, l_tab in enumerate(l_tabs):
                with l_tab:
                    lo = loadouts[idx]
                    op_data = lo.get("Operator", {})
                    main_w = lo.get("Main", {})
                    sec_w = lo.get("Secondary", {})
                    sp1 = lo.get("Special1", {})
                    sp2 = lo.get("Special2", {})

                    l_col1, l_col2, l_col3, l_col4 = st.columns(4)
                    with l_col1:
                        st.markdown("**OPERATIVE ARCHETYPE**")
                        st.success(
                            f"🧬 {op_data.get('TitleName', 'Operator')} ({op_data.get('id', 'N/A')})"
                        )
                    with l_col2:
                        st.markdown("**PRIMARY FIREARM**")
                        st.info(f"🔫 {main_w.get('id', 'Empty')}")
                    with l_col3:
                        st.markdown("**SECONDARY WEAPON**")
                        st.warning(f"🗡️ {sec_w.get('id', 'Empty')}")
                    with l_col4:
                        st.markdown("**TACTICAL SPECIALS**")
                        st.code(
                            f"1: {sp1.get('id', 'Empty')}\n2: {sp2.get('id', 'Empty')}"
                        )
        else:
            st.info("No loadout slots populated.")

    # TAB 3: EDIT PROFILE & LOADOUTS (VALIDATED LIVE DATASTORE WRITE)
    with comp_tabs[2]:
        st.markdown("#### Edit Revenants Profile & Loadouts")
        if is_demo:
            st.info(
                "Demo Preview Mode — you can test the legal-target editor below, but saving to Roblox DataStore "
                "requires signing in with your official Roblox OAuth 2.0 account."
            )
        else:
            st.caption(
                "Changes are validated against your unlocked operators, unlocked slot-legal weapons, and account rules "
                "before saving directly to Roblox `PlayerDataStore`."
            )

        settings_obj = profile.get("Settings", {}) if isinstance(profile.get("Settings"), dict) else {}
        acct_obj = settings_obj.get("account", {}) if isinstance(settings_obj.get("account"), dict) else {}
        audio_obj = settings_obj.get("audio", {}) if isinstance(settings_obj.get("audio"), dict) else {}

        with st.form(key=f"rev_profile_edit_form_{user_id}"):
            st.markdown("##### Identity & Preferences")
            e1, e2, e3 = st.columns(3)
            with e1:
                new_dname = st.text_input(
                    "Display Name (3–20 chars)",
                    value=str(profile.get("displayName") or display_name),
                    max_chars=20,
                )
            with e2:
                cur_flag = str(profile.get("flag", "UN")).upper()
                flag_opts = list(REVENANTS_LEGAL_FLAGS)
                if cur_flag and cur_flag not in flag_opts:
                    flag_opts.insert(0, cur_flag)
                new_flag = st.selectbox("Country Flag", options=flag_opts, index=flag_opts.index(cur_flag))
            with e3:
                cur_color = str(acct_obj.get("playerNameColor", "#FFFFFF"))
                if len(cur_color) != 7 or not cur_color.startswith("#"):
                    cur_color = "#FFFFFF"
                new_color = st.color_picker("Name Color", value=cur_color)

            p1, p2 = st.columns(2)
            with p1:
                cur_mood = str(acct_obj.get("profileMood", "FOCUSED")).upper()
                mood_opts = list(REVENANTS_LEGAL_MOODS)
                if cur_mood and cur_mood not in mood_opts:
                    mood_opts.insert(0, cur_mood)
                new_mood = st.selectbox("Profile Mood", options=mood_opts, index=mood_opts.index(cur_mood))
            with p2:
                cur_theme = str(acct_obj.get("themePreset", "CLASSIC")).upper()
                theme_opts = list(REVENANTS_LEGAL_THEMES)
                if cur_theme and cur_theme not in theme_opts:
                    theme_opts.insert(0, cur_theme)
                new_theme = st.selectbox("In-Game Theme Preset", options=theme_opts, index=theme_opts.index(cur_theme))

            t1, t2, t3 = st.columns(3)
            with t1:
                allow_clan = st.checkbox("Allow Clan Invites", value=bool(acct_obj.get("allowClanInvites", True)))
                allow_squad = st.checkbox("Allow Squad Invites", value=bool(acct_obj.get("allowSquadInvites", True)))
                show_flag = st.checkbox("Show Country Flag", value=bool(acct_obj.get("showCountryFlag", True)))
            with t2:
                show_online = st.checkbox("Show Online Status", value=bool(acct_obj.get("showOnlineStatus", True)))
                show_title = st.checkbox("Show Title", value=bool(acct_obj.get("showTitle", True)))
                stream_safe = st.checkbox("Stream-Safe Mode", value=bool(acct_obj.get("streamSafeMode", False)))
            with t3:
                reduced_motion = st.checkbox("Reduced Motion", value=bool(acct_obj.get("reducedMotion", False)))
                high_contrast = st.checkbox("High Contrast", value=bool(acct_obj.get("highContrast", False)))
                inbox_popups = st.checkbox("Inbox Popups", value=bool(acct_obj.get("inboxPopups", True)))

            a1, a2, a3 = st.columns(3)
            with a1:
                master_vol = st.slider("Master Volume", 0, 100, int(audio_obj.get("masterVolume", 90)))
            with a2:
                music_vol = st.slider("Music Volume", 0, 100, int(audio_obj.get("musicVolume", 65)))
            with a3:
                ui_vol = st.slider("UI Volume", 0, 100, int(audio_obj.get("uiVolume", 80)))

            save_prof_btn = st.form_submit_button(
                "💾 Save Profile Settings to Roblox DataStore",
                disabled=is_demo,
                width="stretch",
            )
            if save_prof_btn and not is_demo:
                ok, msg, _ = save_revenants_player_edits(
                    user_id,
                    {
                        "displayName": new_dname,
                        "flag": new_flag,
                        "playerNameColor": new_color,
                        "profileMood": new_mood,
                        "themePreset": new_theme,
                        "allowClanInvites": allow_clan,
                        "allowSquadInvites": allow_squad,
                        "showCountryFlag": show_flag,
                        "showOnlineStatus": show_online,
                        "showTitle": show_title,
                        "streamSafeMode": stream_safe,
                        "reducedMotion": reduced_motion,
                        "highContrast": high_contrast,
                        "inboxPopups": inbox_popups,
                        "masterVolume": master_vol,
                        "musicVolume": music_vol,
                        "uiVolume": ui_vol,
                    },
                    operators_catalog,
                    weapons_catalog,
                )
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

        st.divider()
        st.markdown("##### Edit Active Loadout Slot (Unlocked Gear Only)")
        loadouts_list = profile.get("PlayerLoadouts", [])
        unlocked_slots = int(profile.get("LoadoutsUnlocked", len(loadouts_list)))
        op_levels = profile.get("OperatorLevels", {}) if isinstance(profile.get("OperatorLevels"), dict) else {}
        wep_levels = profile.get("WeaponLevels", {}) if isinstance(profile.get("WeaponLevels"), dict) else {}

        ops_all = operators_catalog.get("operators", []) if isinstance(operators_catalog, dict) else []
        unlocked_ops = [
            o for o in ops_all
            if isinstance(o, dict) and int(op_levels.get(str(o.get("id")), 0)) >= 1
        ]

        def _unlocked_weapons_for(cat: str) -> list[str]:
            if not isinstance(weapons_catalog, dict):
                return []
            out = []
            for wn, w_meta in sorted(weapons_catalog.items()):
                if not isinstance(w_meta, dict) or str(w_meta.get("Slot", "")) != cat:
                    continue
                lvl = wep_levels.get(wn) or wep_levels.get(f"{cat}:{wn}") or 0
                if int(lvl) >= 1:
                    out.append(wn)
            return out

        main_opts = _unlocked_weapons_for("Main")
        sec_opts = _unlocked_weapons_for("Secondary")
        spec_opts = _unlocked_weapons_for("Special")

        if loadouts_list and unlocked_slots > 0 and unlocked_ops and main_opts and sec_opts and len(spec_opts) >= 2:
            slot_count = min(len(loadouts_list), unlocked_slots)
            slot_idx = st.selectbox(
                "Select Loadout Slot to Edit",
                options=list(range(slot_count)),
                format_func=lambda idx: f"Slot #{idx + 1} — {loadouts_list[idx].get('DisplayName', f'Loadout {idx + 1}')}",
                key=f"rev_edit_slot_{user_id}",
            )
            cur_lo = loadouts_list[slot_idx]
            op_ids = [str(o["id"]) for o in unlocked_ops]
            op_labels = {
                str(o["id"]): f"{o.get('titleName') or o.get('name') or o.get('TitleName') or o['id']} (Lv.{int(op_levels.get(str(o['id']), 1))})"
                for o in unlocked_ops
            }
            cur_op_id = str((cur_lo.get("Operator") or {}).get("id", op_ids[0]))
            cur_main = str((cur_lo.get("Main") or {}).get("id", main_opts[0]))
            cur_sec = str((cur_lo.get("Secondary") or {}).get("id", sec_opts[0]))
            cur_sp1 = str((cur_lo.get("Special1") or {}).get("id", spec_opts[0]))
            cur_sp2 = str((cur_lo.get("Special2") or {}).get("id", spec_opts[1]))

            def _weapon_tiles(names: list[str]) -> list[dict]:
                return [
                    {
                        "id": wn,
                        "title": wn,
                        "subtitle": str((weapons_catalog.get(wn) or {}).get("Subcategory") or ""),
                        "image": weapon_image(wn),
                    }
                    for wn in names
                ]

            pick_key = f"{user_id}_{slot_idx}"
            new_op_id = image_picker(
                "Unlocked Operator",
                [
                    {
                        "id": str(o["id"]),
                        "title": op_labels[str(o["id"])],
                        "subtitle": str(o.get("classification") or ""),
                        "image": operator_image_by_number(o.get("number")),
                    }
                    for o in unlocked_ops
                ],
                default=cur_op_id,
                key=f"rev_lo_op_{pick_key}",
                layout="strip",
                tile=96,
                ratio="3 / 4",
            )
            new_main = image_picker("Primary Weapon (Main)", _weapon_tiles(main_opts), default=cur_main, key=f"rev_lo_main_{pick_key}", layout="strip", tile=124, ratio="16 / 9")
            new_sec = image_picker("Secondary Weapon", _weapon_tiles(sec_opts), default=cur_sec, key=f"rev_lo_sec_{pick_key}", layout="strip", tile=124, ratio="16 / 9")
            lc1, lc2 = st.columns(2)
            with lc1:
                new_sp1 = image_picker("Special Slot 1", _weapon_tiles(spec_opts), default=cur_sp1, key=f"rev_lo_sp1_{pick_key}", layout="strip", tile=100, ratio="4 / 3")
            with lc2:
                # Slot 2 never offers Slot 1's pick, so the two specials always differ.
                spec_opts_2 = [w for w in spec_opts if w != new_sp1] or spec_opts
                sp2_default = cur_sp2 if cur_sp2 in spec_opts_2 else spec_opts_2[0]
                new_sp2 = image_picker("Special Slot 2 (must differ from Slot 1)", _weapon_tiles(spec_opts_2), default=sp2_default, key=f"rev_lo_sp2_{pick_key}", layout="strip", tile=100, ratio="4 / 3")

            with st.form(key=f"rev_loadout_edit_form_{user_id}_{slot_idx}"):
                new_lo_name = st.text_input(
                    "Loadout Name (1–24 chars)",
                    value=str(cur_lo.get("DisplayName") or f"Loadout {slot_idx + 1}"),
                    max_chars=24,
                )

                save_lo_btn = st.form_submit_button(
                    f"🎯 Save Loadout #{slot_idx + 1} to Roblox DataStore",
                    disabled=is_demo,
                    width="stretch",
                )
                if save_lo_btn and not is_demo:
                    ok, msg, _ = save_revenants_player_edits(
                        user_id,
                        {
                            "loadout_edit": {
                                "slot_index": slot_idx,
                                "DisplayName": new_lo_name,
                                "operator_id": new_op_id,
                                "Main": new_main,
                                "Secondary": new_sec,
                                "Special1": new_sp1,
                                "Special2": new_sp2,
                            }
                        },
                        operators_catalog,
                        weapons_catalog,
                    )
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)
        else:
            st.info("Unlock at least one operator and loadout gear in-game to configure loadouts here.")

    # TAB 4: OPERATOR ROSTER
    with comp_tabs[3]:
        st.markdown("#### Authored Operative Roster")
        st.caption(
            "15 biologically distinct operatives across the Mortals and Monsters divisions."
        )

        all_ops = operators_catalog.get("operators", [])
        player_levels = profile.get("OperatorLevels", {})

        # Categorize
        mortals = [op for op in all_ops if op.get("category") == "MORTALS"]
        monsters = [op for op in all_ops if op.get("category") == "MONSTERS"]

        st.markdown("##### 🎖️ Division: MORTALS (Military, Mercenary & Martial)")
        m_cols = st.columns(3)
        for i, op in enumerate(mortals):
            op_id = op.get("id", "")
            title = op.get("titleName", op_id)
            hp = op.get("hp", 4000)
            hp_per_lvl = op.get("hpPerLevel", 100)
            user_lvl = player_levels.get(op_id, 0)
            maxed = user_lvl >= 10

            with m_cols[i % 3]:
                st.markdown(
                    f"""
                    <div style="background:rgba(255,255,255,0.02);border:1px solid {'#76F3FF' if maxed else 'rgba(255,255,255,0.1)'};border-radius:10px;padding:14px;margin-bottom:14px;">
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <div style="font-size:16px;font-weight:800;color:#F4F2EB;">{title}</div>
                            <span style="font-size:11px;font-weight:700;color:{'#76F3FF' if maxed else '#AEB4BC'};background:rgba(255,255,255,0.05);padding:2px 6px;border-radius:4px;">
                                {'★ MAX RANK' if maxed else f'LVL {user_lvl}/10'}
                            </span>
                        </div>
                        <div style="font-size:12px;color:#AEB4BC;margin-top:4px;">ID: <code>{op_id}</code></div>
                        <div style="font-size:13px;color:#76F3FF;margin-top:6px;font-weight:700;">Base HP: {hp:,} <span style="color:#AEB4BC;font-size:11px;font-weight:400;">(+{hp_per_lvl}/lvl)</span></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.markdown("##### 🧬 Division: MONSTERS (Biological, Mutated & Apex)")
        n_cols = st.columns(3)
        for i, op in enumerate(monsters):
            op_id = op.get("id", "")
            title = op.get("titleName", op_id)
            hp = op.get("hp", 5000)
            hp_per_lvl = op.get("hpPerLevel", 150)
            user_lvl = player_levels.get(op_id, 0)
            maxed = user_lvl >= 10

            with n_cols[i % 3]:
                st.markdown(
                    f"""
                    <div style="background:rgba(255,255,255,0.02);border:1px solid {'#FF764D' if maxed else 'rgba(255,255,255,0.1)'};border-radius:10px;padding:14px;margin-bottom:14px;">
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <div style="font-size:16px;font-weight:800;color:#F4F2EB;">{title}</div>
                            <span style="font-size:11px;font-weight:700;color:{'#FF764D' if maxed else '#AEB4BC'};background:rgba(255,255,255,0.05);padding:2px 6px;border-radius:4px;">
                                {'★ APEX TIER' if maxed else f'LVL {user_lvl}/10'}
                            </span>
                        </div>
                        <div style="font-size:12px;color:#AEB4BC;margin-top:4px;">ID: <code>{op_id}</code></div>
                        <div style="font-size:13px;color:#FF764D;margin-top:6px;font-weight:700;">Base HP: {hp:,} <span style="color:#AEB4BC;font-size:11px;font-weight:400;">(+{hp_per_lvl}/lvl)</span></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    # TAB 4: GUNSMITH BENCH
    with comp_tabs[4]:
        st.markdown("#### Authored Gunsmith & Ballistics Laboratory")
        st.caption(
            "Inspect live combat telemetry, cadence, and upgrade curves across all 56 authored weapons."
        )

        all_weapons = sorted([k for k in weapons_catalog.keys() if not k.startswith("__")])
        if all_weapons:
            # Category filter
            categories = sorted(
                list(
                    {
                        weapons_catalog[w].get("Subcategory")
                        or weapons_catalog[w].get("BaseCategory")
                        or weapons_catalog[w].get("Slot", "Main")
                        for w in all_weapons
                    }
                )
            )
            def _w_cat(w: str) -> str:
                d = weapons_catalog[w]
                return d.get("Subcategory") or d.get("BaseCategory") or d.get("Slot", "Main")

            cat_first: dict[str, str] = {}
            for w in all_weapons:
                cat_first.setdefault(_w_cat(w), w)
            sel_cats = icon_filter(
                "Weapon Category",
                [
                    {"id": c, "title": c, "image": weapon_image(cat_first[c]), "photo": True, "count": sum(1 for w in all_weapons if _w_cat(w) == c)}
                    for c in categories
                ],
                key="comp_cat_icons",
            )
            if True:
                filtered_weapons = [w for w in all_weapons if not sel_cats or _w_cat(w) in sel_cats] or all_weapons
                sel_weapon = image_picker(
                    "Select Firearm / Equipment",
                    [
                        {
                            "id": wn,
                            "title": wn,
                            "subtitle": str(weapons_catalog[wn].get("Subcategory") or weapons_catalog[wn].get("Slot") or ""),
                            "image": weapon_image(wn),
                        }
                        for wn in filtered_weapons
                    ],
                    key="comp_weap_pick",
                    tile=124,
                    ratio="16 / 9",
                )

            weap_spec = weapons_catalog.get(sel_weapon, {})
            if weap_spec:
                hit_dmg = weap_spec.get("HitDamage", 300)
                cooldown = weap_spec.get("ShotCooldown", 0.1)
                rpm = int(60 / cooldown) if cooldown > 0 else 0
                ammo_cap = weap_spec.get("AmmoCapacity", 30)
                reload_t = weap_spec.get("ReloadTime", 2.0)
                aim_cone = weap_spec.get("AimConeAngleDeg", 60)
                max_dist = weap_spec.get("MaxDistance", 100)
                melee_dmg = weap_spec.get("MeleeDamage", 1500)

                stat_w1, stat_w2, stat_w3, stat_w4 = st.columns(4)
                stat_w1.metric("BASE HIT DAMAGE", f"{hit_dmg:,}")
                stat_w2.metric("CYCLIC CADENCE", f"{rpm} RPM", f"{cooldown}s per shot")
                stat_w3.metric("MAGAZINE CAPACITY", f"{ammo_cap} Rounds")
                stat_w4.metric("RELOAD DOWNTIME", f"{reload_t}s")

                stat_w5, stat_w6, stat_w7, stat_w8 = st.columns(4)
                stat_w5.metric("AIM ACQUISITION CONE", f"{aim_cone}°")
                stat_w6.metric("EFFECTIVE DISTANCE", f"{max_dist} Studs")
                stat_w7.metric("MELEE BASH DAMAGE", f"{melee_dmg:,}")
                stat_w8.metric(
                    "KIND / SLOT",
                    f"{weap_spec.get('Kind', 'Firearm')} ({weap_spec.get('Slot', 'Main')})",
                )

                st.markdown("##### 10-Tier Upgrade Cost & TTK Projection")
                upg_lvl = st.slider(
                    "Target Upgrade Level", min_value=0, max_value=10, value=5, key="comp_upg_lvl"
                )
                req_credits = weap_spec.get(f"level{upg_lvl}Currency", upg_lvl * 250)
                req_jigsaw = weap_spec.get(f"level{upg_lvl}Jigsaw", upg_lvl * 3)
                dmg_boost_pct = upg_lvl * weap_spec.get("DamagePerLevelPercent", 5)
                projected_dmg = hit_dmg * (1 + (dmg_boost_pct / 100.0))

                uc1, uc2, uc3 = st.columns(3)
                uc1.metric("UPGRADE CREDITS", f"{req_credits:,}")
                uc2.metric("UPGRADE JIGSAW", f"{req_jigsaw:,}")
                uc3.metric(
                    "PROJECTED HIT DAMAGE",
                    f"{projected_dmg:.1f}",
                    f"+{dmg_boost_pct}% Lethality",
                )

    # TAB 5: 6-HOUR SHOP ROTATION RADAR
    with comp_tabs[5]:
        st.markdown("#### Deterministic 6-Hour Shop Rotation Radar")
        st.caption(
            "Every 6 hours, your personalized armory rotation regenerates deterministically based on your Roblox User ID."
        )

        try:
            uid_num = int(user_id) if user_id.isdigit() else 2725352577
        except Exception:
            uid_num = 2725352577

        current_window = int(time.time() // 21600)
        seed = _hash_seed(uid_num, current_window)
        hours_remaining = int(6 - ((time.time() % 21600) / 3600))
        minutes_remaining = int(60 - ((time.time() % 3600) / 60))

        st.info(
            f"Active Shop Window: #{current_window} &bull; Resets in approximately **{hours_remaining}h {minutes_remaining}m**"
        )

        all_w_keys = sorted([k for k in weapons_catalog.keys() if not k.startswith("__")])
        if all_w_keys:
            feat_idx = seed % len(all_w_keys)
            reg1_idx = (seed + 7) % len(all_w_keys)
            reg2_idx = (seed + 13) % len(all_w_keys)
            reg3_idx = (seed + 29) % len(all_w_keys)

            sh_c1, sh_c2, sh_c3, sh_c4 = st.columns(4)
            with sh_c1:
                st.markdown(
                    f"""
                    <div style="background:rgba(118,243,255,0.06);border:2px solid #76F3FF;border-radius:12px;padding:16px;">
                        <span style="background:#76F3FF;color:#090A0C;font-weight:900;font-size:10px;padding:2px 8px;border-radius:4px;">FEATURED DEAL</span>
                        <div style="font-size:18px;font-weight:800;color:#F4F2EB;margin-top:8px;">{all_w_keys[feat_idx]}</div>
                        <div style="font-size:12px;color:#76F3FF;margin-top:4px;">35% OFF CREDITS</div>
                        <div style="font-size:11px;color:#AEB4BC;margin-top:8px;">In-Game Credits Store</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with sh_c2:
                st.markdown(
                    f"""
                    <div style="background:rgba(255,255,255,0.02);border:1px solid rgba(255,255,255,0.1);border-radius:12px;padding:16px;">
                        <span style="background:rgba(255,255,255,0.1);color:#AEB4BC;font-weight:700;font-size:10px;padding:2px 8px;border-radius:4px;">SLOT 02</span>
                        <div style="font-size:18px;font-weight:800;color:#F4F2EB;margin-top:8px;">{all_w_keys[reg1_idx]}</div>
                        <div style="font-size:12px;color:#AEB4BC;margin-top:4px;">STANDARD OFFER</div>
                        <div style="font-size:11px;color:#AEB4BC;margin-top:8px;">In-Game Credits Store</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with sh_c3:
                st.markdown(
                    f"""
                    <div style="background:rgba(255,255,255,0.02);border:1px solid rgba(255,255,255,0.1);border-radius:12px;padding:16px;">
                        <span style="background:rgba(255,255,255,0.1);color:#AEB4BC;font-weight:700;font-size:10px;padding:2px 8px;border-radius:4px;">SLOT 03</span>
                        <div style="font-size:18px;font-weight:800;color:#F4F2EB;margin-top:8px;">{all_w_keys[reg2_idx]}</div>
                        <div style="font-size:12px;color:#AEB4BC;margin-top:4px;">STANDARD OFFER</div>
                        <div style="font-size:11px;color:#AEB4BC;margin-top:8px;">In-Game Credits Store</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with sh_c4:
                st.markdown(
                    f"""
                    <div style="background:rgba(255,255,255,0.02);border:1px solid rgba(255,255,255,0.1);border-radius:12px;padding:16px;">
                        <span style="background:rgba(255,255,255,0.1);color:#AEB4BC;font-weight:700;font-size:10px;padding:2px 8px;border-radius:4px;">SLOT 04</span>
                        <div style="font-size:18px;font-weight:800;color:#F4F2EB;margin-top:8px;">{all_w_keys[reg3_idx]}</div>
                        <div style="font-size:12px;color:#AEB4BC;margin-top:4px;">STANDARD OFFER</div>
                        <div style="font-size:11px;color:#AEB4BC;margin-top:8px;">In-Game Credits Store</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    # TAB 6: ACCOLADES & LOADOUT EXPORTER
    with comp_tabs[6]:
        st.markdown("#### Career Accolades & Tactical Badges")
        st.caption("Milestone medals unlocked via live gameplay telemetry.")

        career = profile.get("CareerStats", {})
        kills = career.get("kills", 0)
        deaths = max(1, career.get("deaths", 1))
        kd = kills / deaths
        wallet = profile.get("PlayerCurrencies", {})
        credits = wallet.get("credits", 0)
        jigsaw = wallet.get("jigsaw", 0)
        keys = wallet.get("keys", 0)

        medals = [
            ("APEX ELIMINATOR", f"{kills:,} Kills (Req: 750)", kills >= 750, "#76F3FF", "★ GOLD TIER"),
            ("COMBAT EFFICIENCY", f"{kd:.2f} K/D Ratio (Req: 2.50)", kd >= 2.5, "#8CFFAA", "★ LETHAL"),
            ("SYNDICATE FINANCIER", f"${credits:,} Credits (Req: 10M)", credits >= 10000000, "#FFB84D", "★ HIGH ROLLER"),
            ("JIGSAW CRYPTOGRAPHER", f"{jigsaw:,} Jigsaw (Req: 5,000)", jigsaw >= 5000, "#76F3FF", "★ MASTER"),
            ("VAULT KEYMASTER", f"{keys} Keys (Req: 50)", keys >= 50, "#FF764D", "★ ANCIENT"),
            ("DESCENT CONQUEROR", "Floor 10 Extraction", False, "#AEB4BC", "IN PROGRESS"),
        ]

        m_cols = st.columns(3)
        for i, (m_title, m_desc, unlocked, color, tier) in enumerate(medals):
            with m_cols[i % 3]:
                st.markdown(
                    f'''
                    <div style="background:rgba(255,255,255,0.02);border:1px solid {'rgba(118,243,255,0.4)' if unlocked else 'rgba(255,255,255,0.06)'};border-top:3px solid {color if unlocked else 'rgba(255,255,255,0.1)'};border-radius:10px;padding:14px;margin-bottom:12px;">
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <span style="font-size:14px;font-weight:900;color:#F4F2EB;">{m_title}</span>
                            <span style="font-size:9px;font-weight:800;color:{color if unlocked else '#AEB4BC'};background:rgba(255,255,255,0.05);padding:2px 6px;border-radius:4px;">{tier}</span>
                        </div>
                        <div style="font-size:12px;color:{'#D9DCE1' if unlocked else '#71767E'};margin-top:6px;">{m_desc}</div>
                        <div style="font-size:10px;font-weight:800;color:{'#8CFFAA' if unlocked else '#AEB4BC'};margin-top:8px;">
                            {'[UNLOCKED & VERIFIED]' if unlocked else '[LOCKED]'}
                        </div>
                    </div>
                    ''',
                    unsafe_allow_html=True,
                )

        st.markdown("#### Shareable Loadout String Codes")
        st.caption("Generate copyable build strings to share tri-slot configurations with teammates.")
        
        loadouts = profile.get("PlayerLoadouts", [])
        if loadouts:
            for i, lo in enumerate(loadouts, 1):
                op_name = lo.get("Operator", {}).get("TitleName", "SOLDIER")
                pw = lo.get("Main", {}).get("id", "M416")
                sw = lo.get("Secondary", {}).get("id", "Katana")
                s1 = lo.get("Special1", {}).get("id", "C4")
                s2 = lo.get("Special2", {}).get("id", "Flashbang")
                code_str = f"KESSOKU-V1:OP_{op_name.upper()}|PRI_{pw.upper()}|SEC_{sw.upper()}|SP1_{s1.upper()}|SP2_{s2.upper()}"
                st.text_input(f"Loadout #{i} ({op_name} • {pw})", value=code_str, key=f"code_lo_{i}", disabled=True)
        else:
            st.info("No loadout profiles found to export.")

        st.markdown("#### Quick Launch Direct Connect")
        st.markdown(
            f'''
            <div style="background:rgba(118,243,255,0.03);border:1px solid rgba(118,243,255,0.2);border-radius:10px;padding:16px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
                <div>
                    <div style="font-size:16px;font-weight:900;color:#F4F2EB;">LAUNCH REVENANTS ON ROBLOX</div>
                    <div style="font-size:12px;color:#AEB4BC;">REVENANTS [5v5] &bull; Direct deep link to Roblox experience.</div>
                </div>
                <a href="https://www.roblox.com/games/113021875210494" target="_blank" style="background:#F45338;color:#0B0E12;font-weight:900;font-size:13px;padding:10px 20px;border-radius:10px;text-decoration:none;letter-spacing:0.06em;">
                    OPEN IN ROBLOX &rarr;
                </a>
            </div>
            ''',
            unsafe_allow_html=True,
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
