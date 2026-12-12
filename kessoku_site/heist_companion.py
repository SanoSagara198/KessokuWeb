from __future__ import annotations

from typing import Any

import streamlit as st

from kessoku_site.asset_picker import image_picker, vehicle_image
from kessoku_site.auth import logout_user
from kessoku_site.roblox_api import (
    HEIST_LEGAL_ACCENTS,
    HEIST_LEGAL_GANGS,
    get_cached_game_profile,
    save_heist_player_edits,
)
from kessoku_site.vehicles import HEIST_VEHICLES


def render_heist_companion(user_info: dict[str, Any]) -> None:
    """Render the Heist City Kessoku Companion with live PlayerProgress_v1 telemetry & editor."""
    raw_uid = str(user_info.get("user_id", "2725352577")).strip()
    user_id = raw_uid if raw_uid else "2725352577"
    username = user_info.get("username", "KessokuDev")
    display_name = user_info.get("display_name", username)
    avatar_url = user_info.get("avatar_url")
    is_demo = bool(user_info.get("is_demo", False))

    profile_data, source = get_cached_game_profile("heist_city", user_id)

    # Detect live PlayerProgress_v1 schema vs legacy snapshot schema
    is_live_schema = isinstance(profile_data, dict) and ("profile" in profile_data or "money" in profile_data)

    if is_live_schema:
        prof = profile_data.get("profile", {}) if isinstance(profile_data.get("profile"), dict) else {}
        ident = prof.get("identity", {}) if isinstance(prof.get("identity"), dict) else {}
        occ = prof.get("occupation", {}) if isinstance(prof.get("occupation"), dict) else {}
        rec = prof.get("record", {}) if isinstance(prof.get("record"), dict) else {}
        veh = prof.get("vehicles", {}) if isinstance(prof.get("vehicles"), dict) else {}
        settings_obj = prof.get("settings", {}) if isinstance(prof.get("settings"), dict) else {}
        fines_obj = prof.get("trafficFines", {}) if isinstance(prof.get("trafficFines"), dict) else {}

        money = int(profile_data.get("money", 0))
        active_gang = str(profile_data.get("activeGang", "DARK_EYE")).upper()
        dark_eye_rep = int(profile_data.get("darkEyeRep", 0))
        blindsight_rep = int(profile_data.get("blindsightRep", 0))
        obsessives_rep = int(profile_data.get("obsessivesRep", 0))
        alias = str(ident.get("alias") or "").strip()
        accent_name = str(ident.get("accent") or "gold")
        highest_wanted = int(rec.get("highestWanted", 0))
        total_earnings = int(rec.get("totalJobEarnings", occ.get("totalEarnings", 0)))
        jobs_done = int(occ.get("completed", rec.get("courierCompleted", 0)))
        current_occ = str(occ.get("current", "Freelancer"))
        owned_vehicles_live = veh.get("owned", []) if isinstance(veh.get("owned"), list) else []
        active_vehicle_id = str(veh.get("activeVehicleId") or "")
        garage_slots = int(veh.get("garageSlots", max(2, len(owned_vehicles_live))))
        unpaid_fines_count = int(fines_obj.get("count", 0))
        fine_receipts = fines_obj.get("recentReceipts", []) if isinstance(fines_obj.get("recentReceipts"), list) else []
    else:
        progress = profile_data.get("Progress", {}) if isinstance(profile_data, dict) else {}
        money = int(progress.get("Money", 0))
        active_gang = str(progress.get("CurrentAlignment", "DARK_EYE")).upper()
        rep = progress.get("Reputation", {})
        dark_eye_rep = int(rep.get("Criminal", 0))
        blindsight_rep = int(rep.get("Police", 0))
        obsessives_rep = int(rep.get("Vigilante", 0))
        alias = ""
        accent_name = "gold"
        highest_wanted = int(progress.get("WantedLevel", 0))
        total_earnings = int(progress.get("BankBalance", 0))
        jobs_done = len(progress.get("CompletedJobs", []))
        current_occ = "Syndicate Runner"
        owned_vehicles_live = [
            {"id": v, "model": v, "class": "GARAGE", "condition": 100, "state": "stored", "storedLocation": "Main Garage", "value": 0}
            for v in progress.get("VehiclesOwned", [])
        ]
        active_vehicle_id = str(progress.get("ActiveVehicle") or "")
        garage_slots = max(2, len(owned_vehicles_live))
        unpaid_fines_count = len(progress.get("TrafficFines", []))
        fine_receipts = progress.get("TrafficFines", [])
        settings_obj = {}
        rec = {}
        occ = {}

    badge_color = "#76F3FF" if source == "live" else "#FFB84D"
    badge_label = "🟢 LIVE ROBLOX DATASTORE" if source == "live" else "⚡ VERIFIED PRODUCTION SNAPSHOT"

    avatar_html = (
        f'<img src="{avatar_url}" style="width:58px;height:58px;border-radius:50%;border:2px solid #FFB84D;object-fit:cover;" alt="{username}"/>'
        if avatar_url
        else f'<div style="width:58px;height:58px;border-radius:50%;border:2px solid #FFB84D;display:grid;place-items:center;font-weight:900;color:#F5F3EE;background:rgba(255,255,255,0.06);">{username[:2].upper()}</div>'
    )

    c1, c2 = st.columns([4, 1.1])
    with c1:
        st.markdown(
            f"""
            <div style="background:rgba(255,255,255,0.025);border:1px solid rgba(255,184,77,0.3);border-left:4px solid #FFB84D;border-radius:14px;padding:20px;margin-bottom:14px;">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">
                    <div style="display:flex;align-items:center;gap:14px;">
                        {avatar_html}
                        <div>
                            <div style="font-size:10.5px;font-weight:900;letter-spacing:.14em;color:#FFB84D;">KESSOKU COMPANION &bull; HEIST CITY</div>
                            <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
                                <span style="font-size:22px;font-weight:950;color:#F4F2EB;">{alias or display_name}</span>
                                <span style="background:rgba(255,184,77,0.16);color:#FFB84D;font-size:11px;font-weight:800;padding:3px 10px;border-radius:6px;border:1px solid #FFB84D;">
                                    GANG: {active_gang.replace('_', ' ')}
                                </span>
                            </div>
                            <div style="font-size:12px;color:#AEB4BC;margin-top:4px;font-family:monospace;">
                                @{username} &bull; ID {user_id} &bull; Accent: {accent_name.upper()} &bull; {current_occ}
                            </div>
                            <div style="margin-top:6px;display:flex;gap:8px;flex-wrap:wrap;">
                                <span style="font-size:11px;font-weight:800;color:{badge_color};">{badge_label}</span>
                                <span style="font-size:11px;color:#9AA4B2;font-weight:700;">&bull; SESSION CACHED</span>
                                {'<span style="font-size:11px;color:#FFB84D;font-weight:800;">&bull; DEMO PREVIEW (READ-ONLY)</span>' if is_demo else '<span style="font-size:11px;color:#34D399;font-weight:800;">&bull; OAUTH VERIFIED &bull; EDITABLE</span>'}
                            </div>
                        </div>
                    </div>
                    <div style="text-align:right;">
                        <div style="font-size:10px;color:#AEB4BC;font-weight:800;letter-spacing:.08em;">PEAK WANTED HEAT</div>
                        <div style="font-size:18px;font-weight:900;color:#FF5252;">
                            {'★' * min(5, highest_wanted)}{'☆' * max(0, 5 - highest_wanted)}
                        </div>
                    </div>
                </div>
                <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(170px, 1fr));gap:10px;margin-top:16px;">
                    <div style="background:rgba(255,255,255,0.025);padding:12px;border-radius:10px;border:1px solid rgba(255,255,255,0.08);">
                        <div style="font-size:10.5px;color:#AEB4BC;font-weight:700;">CITY WALLET</div>
                        <div style="font-size:22px;font-weight:950;color:#76F3FF;margin-top:2px;">${money:,}</div>
                        <div style="font-size:10px;color:#AEB4BC;">Live cash balance</div>
                    </div>
                    <div style="background:rgba(255,255,255,0.025);padding:12px;border-radius:10px;border:1px solid rgba(255,255,255,0.08);">
                        <div style="font-size:10.5px;color:#AEB4BC;font-weight:700;">JOB EARNINGS</div>
                        <div style="font-size:22px;font-weight:950;color:#8CFFAA;margin-top:2px;">${total_earnings:,}</div>
                        <div style="font-size:10px;color:#AEB4BC;">{jobs_done} completed jobs</div>
                    </div>
                    <div style="background:rgba(255,255,255,0.025);padding:12px;border-radius:10px;border:1px solid rgba(255,255,255,0.08);">
                        <div style="font-size:10.5px;color:#AEB4BC;font-weight:700;">OWNED FLEET</div>
                        <div style="font-size:22px;font-weight:950;color:#FFB84D;margin-top:2px;">{len(owned_vehicles_live)} / {garage_slots}</div>
                        <div style="font-size:10px;color:#AEB4BC;">Garage slots used</div>
                    </div>
                    <div style="background:rgba(255,255,255,0.025);padding:12px;border-radius:10px;border:1px solid rgba(255,255,255,0.08);">
                        <div style="font-size:10.5px;color:#AEB4BC;font-weight:700;">TRAFFIC FINES</div>
                        <div style="font-size:22px;font-weight:950;color:#FF764D;margin-top:2px;">{unpaid_fines_count}</div>
                        <div style="font-size:10px;color:#AEB4BC;">Active unpaid citations</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        if st.button("🔄 Refresh Sync", key=f"refresh_heist_{user_id}", width="stretch"):
            get_cached_game_profile("heist_city", user_id, force_refresh=True)
            st.rerun()
        if st.button("Sign Out", key=f"logout_heist_{user_id}", width="stretch"):
            logout_user()

    h_tabs = st.tabs(
        [
            "🏢 Gang Standing & Record",
            "🚗 Owned Garage",
            "✏️ Edit Profile & Garage",
            "📋 Fine Receipts",
        ]
    )

    with h_tabs[0]:
        st.markdown("#### Gang Reputation & Career Record")
        f1, f2, f3 = st.columns(3)
        f1.metric("DARK EYE REP", f"{dark_eye_rep:,}", "Active" if active_gang == "DARK_EYE" else "Standby", border=True)
        f2.metric("BLINDSIGHT REP", f"{blindsight_rep:,}", "Active" if active_gang == "BLINDSIGHT" else "Standby", border=True)
        f3.metric("OBSESSIVES REP", f"{obsessives_rep:,}", "Active" if active_gang == "OBSESSIVES" else "Standby", border=True)

        if rec:
            r1, r2, r3, r4 = st.columns(4)
            r1.metric("COURIER JOBS", f"{int(rec.get('courierCompleted', 0))}", f"Rank {int(occ.get('courierRank', 1))}", border=True)
            r2.metric("ERRANDS / RIDES", f"{int(rec.get('errandsCompleted', 0)) + int(rec.get('ridesCompleted', 0))}", "City contracts", border=True)
            r3.metric("BUSTS", f"{int(rec.get('busts', 0))}", f"Peak Wanted: {highest_wanted}★", border=True)
            r4.metric("BEST STREAK", f"{int(occ.get('bestStreak', 0))}", f"{int(rec.get('jobsFailed', 0))} failed", border=True)

    with h_tabs[1]:
        st.markdown("#### Owned Vehicles in Garage")
        if owned_vehicles_live:
            veh_lookup = {}
            for v in HEIST_VEHICLES:
                veh_lookup[v.name.lower()] = v
                veh_lookup[v.id.lower()] = v
            for v in owned_vehicles_live:
                if not isinstance(v, dict):
                    continue
                vid = str(v.get("id", ""))
                model = str(v.get("model", "Vehicle"))
                vclass = str(v.get("class", "STREET"))
                cond = int(v.get("condition", 100))
                ins = str(v.get("insurance", "Basic"))
                loc = str(v.get("storedLocation", "Garage"))
                val = int(v.get("value", 0))
                is_active = vid == active_vehicle_id
                is_impounded = bool(v.get("impounded", False))
                extra = veh_lookup.get(model.lower())
                extra_txt = f" · {extra.max_speed} studs/s" if extra else ""
                thumb = vehicle_image(extra.id) if extra else vehicle_image(model)
                st.markdown(
                    f"""
                    <div style="background:rgba(255,255,255,0.03);border:1px solid {'#FFB84D' if is_active else 'rgba(255,255,255,0.1)'};border-radius:10px;padding:14px;margin-bottom:10px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
                        <div style="display:flex;align-items:center;gap:12px;">{f'<img src="{thumb}" alt="" style="width:110px;height:64px;object-fit:contain;filter:drop-shadow(0 4px 6px rgba(0,0,0,.5));">' if thumb else ''}<div>
                            <div style="font-size:15px;font-weight:900;color:#F4F2EB;">{model} <span style="font-size:11px;color:#FFB84D;">[{vclass}]</span></div>
                            <div style="font-size:12px;color:#AEB4BC;">Condition: {cond}% &bull; Insurance: {ins} &bull; {loc}{extra_txt}</div>
                        </div></div>
                        <div style="text-align:right;">
                            <div style="font-size:13px;font-weight:900;color:#8CFFAA;">${val:,}</div>
                            <div style="font-size:11px;font-weight:800;color:{'#FF5252' if is_impounded else ('#FFB84D' if is_active else '#9AA4B2')};">
                                {'IMPOUNDED' if is_impounded else ('ACTIVE VEHICLE' if is_active else 'STORED')}
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.info("No owned vehicles synced yet.")

    with h_tabs[2]:
        st.markdown("#### Edit Heist City Profile & Garage (`PlayerProgress_v1`)")
        if is_demo:
            st.info(
                "Demo Preview Mode — you can preview the legal-target editor below, but saving directly to "
                "`PlayerProgress_v1` requires signing in with your official Roblox OAuth 2.0 account."
            )
        else:
            st.caption(
                "Only legal gang factions, owned non-impounded vehicles, identity settings, and client preferences "
                "can be updated here."
            )

        eligible_vehicles = [
            v for v in owned_vehicles_live
            if isinstance(v, dict) and v.get("id") and not v.get("impounded", False)
        ]

        # Active vehicle is picked from photos above the form (clickable pickers can't live in a form).
        new_active_vid = None
        if eligible_vehicles:
            spec_by_key = {}
            for spec in HEIST_VEHICLES:
                spec_by_key[spec.name.lower()] = spec
                spec_by_key[spec.id.lower()] = spec
            v_tiles = []
            for v in eligible_vehicles:
                spec = spec_by_key.get(str(v.get("model", "")).lower()) or spec_by_key.get(str(v["id"]).lower())
                v_tiles.append(
                    {
                        "id": str(v["id"]),
                        "title": str(v.get("model", "Vehicle")),
                        "subtitle": f"{v.get('class', 'STREET')} • {v.get('condition', 100)}%",
                        # Catalog cars are keyed by HC id; other owned cars (starters) by model name.
                        "image": vehicle_image(spec.id) if spec else vehicle_image(str(v.get("model", ""))),
                    }
                )
            new_active_vid = image_picker(
                "Active Garage Vehicle (Owned & Non-Impounded)",
                v_tiles,
                default=active_vehicle_id,
                key=f"heist_active_vehicle_{user_id}",
                layout="strip",
                tile=150,
                ratio="16 / 10",
                accent="#FFB84D",
            )

        with st.form(key=f"heist_profile_edit_{user_id}"):
            hc1, hc2, hc3 = st.columns(3)
            with hc1:
                new_alias = st.text_input("Street Alias (blank or 2–20 chars)", value=alias, max_chars=20)
            with hc2:
                accent_opts = list(HEIST_LEGAL_ACCENTS)
                if accent_name.lower() not in accent_opts:
                    accent_opts.insert(0, accent_name.lower())
                new_accent = st.selectbox("Profile Accent", options=accent_opts, index=accent_opts.index(accent_name.lower()))
            with hc3:
                gang_opts = list(HEIST_LEGAL_GANGS)
                cur_g = active_gang if active_gang in gang_opts else gang_opts[0]
                new_gang = st.selectbox(
                    "Active Gang Allegiance",
                    options=gang_opts,
                    index=gang_opts.index(cur_g),
                    format_func=lambda g: g.replace("_", " ").title(),
                )

            st.markdown("##### Driving & Visual Preferences")
            sc1, sc2 = st.columns(2)
            with sc1:
                eff_vol = st.slider("Effects Volume", 0, 100, int(settings_obj.get("effectsVolume", 80)))
            with sc2:
                drive_sens = st.slider("Driving Mouse Sensitivity", 20, 200, int(settings_obj.get("drivingMouseSensitivity", 110)))

            g1, g2, g3, g4 = st.columns(4)
            with g1:
                gfx_bloom = st.checkbox("Bloom", value=bool(settings_obj.get("graphicsBloom", True)))
            with g2:
                gfx_outlines = st.checkbox("Outlines", value=bool(settings_obj.get("graphicsOutlines", True)))
            with g3:
                gfx_lighting = st.checkbox("Enhanced Lighting", value=bool(settings_obj.get("graphicsLighting", True)))
            with g4:
                gfx_dof = st.checkbox("Depth of Field", value=bool(settings_obj.get("graphicsDepthOfField", True)))

            submit_heist = st.form_submit_button(
                "💾 Save Heist City Profile to Roblox DataStore",
                disabled=is_demo,
                width="stretch",
            )
            if submit_heist and not is_demo:
                payload: dict[str, Any] = {
                    "alias": new_alias,
                    "accent": new_accent,
                    "activeGang": new_gang,
                    "effectsVolume": eff_vol,
                    "drivingMouseSensitivity": drive_sens,
                    "graphicsBloom": gfx_bloom,
                    "graphicsOutlines": gfx_outlines,
                    "graphicsLighting": gfx_lighting,
                    "graphicsDepthOfField": gfx_dof,
                }
                if new_active_vid:
                    payload["activeVehicleId"] = new_active_vid
                ok, msg, _ = save_heist_player_edits(user_id, payload)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    with h_tabs[3]:
        st.markdown("#### Recent Traffic Fine Receipts")
        if fine_receipts:
            for item in fine_receipts[:10]:
                if not isinstance(item, dict):
                    continue
                amount = int(item.get("amount", item.get("fine", 0)))
                label = item.get("violation") or item.get("id") or item.get("citation") or "Citation"
                status = item.get("status", "RECORDED")
                st.markdown(
                    f"""
                    <div style="background:rgba(255,82,82,0.05);border:1px solid rgba(255,82,82,0.28);border-radius:8px;padding:10px 14px;margin-bottom:8px;display:flex;justify-content:space-between;align-items:center;">
                        <span style="color:#E2E8F0;font-size:12.5px;">{label}</span>
                        <span style="font-weight:900;color:#FF764D;">${amount:,} &bull; {status}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.info("Clean record — no traffic fine receipts.")
