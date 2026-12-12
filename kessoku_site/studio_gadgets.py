from __future__ import annotations

import math
from typing import Any

import plotly.graph_objects as go
import streamlit as st

from kessoku_site.asset_picker import image_picker, operator_image, operator_options, weapon_image, weapon_options
from kessoku_site.icon_filter import icon_filter
from kessoku_site.roblox_api import load_live_catalogs


def _html(markup: str) -> None:
    st.markdown("".join(line.strip() for line in markup.splitlines()), unsafe_allow_html=True)


def _bar_html(label: str, value: str, pct: float, color: str) -> str:
    p = max(2, min(100, int(pct)))
    return (
        f'<div style="margin-bottom:10px;">'
        f'<div style="display:flex;justify-content:space-between;font-size:11px;font-weight:850;letter-spacing:.08em;color:#D6DEE8;">'
        f'<span>{label}</span><span style="color:{color};">{value}</span></div>'
        f'<div class="k-bar-track"><div class="k-bar-fill" style="width:{p}%;background:{color};"></div></div>'
        f'</div>'
    )


# ==================== REVENANTS: 15 OPERATORS ====================

def render_revenants_operators_gadget(accent: str = "#F45338") -> None:
    ops = load_live_catalogs().get("revenants", {}).get("operators", [])
    if not ops:
        st.info("Operator catalog unavailable.")
        return

    default_op = ops[6]["name"] if len(ops) > 6 else ops[0]["name"]
    sel_name = image_picker(
        "Inspect Operator",
        operator_options(ops),
        default=default_op,
        key="rev_op_pick",
        tile=104,
        ratio="3 / 4",
        accent=accent,
    )
    rank_lvl = st.slider("Operator Rank Level", 1, 10, 1, key="rev_op_lvl")

    op = next((o for o in ops if o["name"] == sel_name), ops[0])
    op_img = operator_image(op["name"])
    op_accent = op.get("accent") or accent
    cur_hp = int(op["hp"]) + int(op["hpPerLevel"]) * (rank_lvl - 1)
    max_hp = int(op["hp"]) + int(op["hpPerLevel"]) * 9

    left, right = st.columns([0.95, 1.35], gap="large")
    with left:
        _html(
            f"""
            <div class="k-gadget" style="border-top:4px solid {op_accent};">
              <div style="display:flex;justify-content:space-between;align-items:center;">
                <span style="font-size:11px;font-weight:900;letter-spacing:.14em;color:{op_accent};">OPERATOR #{op['number']:02d}</span>
                <span class="k-chip" style="border-color:{op_accent};color:{op_accent};">LVL {rank_lvl} / 10</span>
              </div>
              <div style="display:flex;gap:16px;align-items:center;margin:8px 0 18px;">
                {f'<img src="{op_img}" alt="{op["name"]}" style="width:112px;aspect-ratio:3/4;object-fit:contain;filter:drop-shadow(0 6px 10px rgba(0,0,0,.5));">' if op_img else ''}
                <div>
                  <h2 style="margin:0 0 2px;font-size:36px;font-weight:950;color:#F5F3EE;line-height:1;">{op['name'].upper()}</h2>
                  <div style="font-size:13px;font-weight:850;letter-spacing:.12em;color:#9AA4B2;">{op['classification']}</div>
                </div>
              </div>
              {_bar_html("HEALTH (CURRENT RANK)", f"{cur_hp:,} HP", (cur_hp / 16500) * 100, op_accent)}
              {_bar_html("BASE HEALTH (LVL 1)", f"{op['hp']:,} HP", (op['hp'] / 7500) * 100, "#38BDF8")}
              {_bar_html("PASSIVE RECOVERY", f"{op['hpRecoveryPerSecond']} HP/s", (op['hpRecoveryPerSecond'] / 188) * 100, "#34D399")}
              {_bar_html("SCALING PER RANK", f"+{op['hpPerLevel']:,} HP / LVL", 100, "#FFB84D")}
              <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:14px;">
                <span class="k-chip">MAX HP: {max_hp:,}</span>
                <span class="k-chip">EVASION: {op.get('dodgeAbility', 'dodge').upper()}</span>
                <span class="k-chip">NO RARITY TIERS</span>
              </div>
            </div>
            """
        )

    with right:
        sorted_ops = sorted(ops, key=lambda o: o["hp"])
        names = [o["name"] for o in sorted_ops]
        base_hps = [o["hp"] for o in sorted_ops]
        lvl_hps = [o["hp"] + o["hpPerLevel"] * (rank_lvl - 1) for o in sorted_ops]
        colors = [op_accent if o["name"] == op["name"] else "rgba(244, 83, 56, 0.35)" for o in sorted_ops]

        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                y=names,
                x=lvl_hps,
                orientation="h",
                marker=dict(color=colors, line=dict(color="rgba(255,255,255,0.18)", width=1)),
                text=[f"{v:,} HP" for v in lvl_hps],
                textposition="outside",
                textfont=dict(color="#E6ECF3", size=11),
                hovertemplate="<b>%{y}</b><br>Rank HP: %{x:,}<extra></extra>",
            )
        )
        fig.update_layout(
            title=dict(text=f"ALL 15 OPERATORS — HEALTH AT RANK {rank_lvl}", font=dict(size=12, color="#9AA4B2")),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(12,16,22,0.45)",
            xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.06)", range=[0, max(lvl_hps) * 1.18], tickfont=dict(color="#9AA4B2")),
            yaxis=dict(tickfont=dict(color="#F5F3EE", size=12)),
            margin=dict(l=90, r=55, t=36, b=24),
            height=430,
        )
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


# ==================== REVENANTS: 60 WEAPONS & 3-LOADOUT BUILDER ====================

def render_revenants_armory_and_loadouts(accent: str = "#F45338") -> None:
    rev = load_live_catalogs().get("revenants", {})
    weapons = rev.get("weapons", [])
    ops = rev.get("operators", [])
    abilities = rev.get("abilities", [])
    if not weapons:
        st.info("Weapon catalog unavailable.")
        return

    tab_armory, tab_loadouts = st.tabs(["🔫 60-WEAPON ARMORY", "🎒 3-LOADOUT ADAPTIVE BUILDER"])

    with tab_armory:
        slots = ["Main", "Secondary", "Special"]
        slot_icon = {"Main": "M416", "Secondary": "Katana", "Special": "Frag Grenade"}
        c1, c2 = st.columns([1.0, 2.6], gap="medium")
        with c1:
            sel_slots = icon_filter(
                "Slot",
                [
                    {"id": s, "title": s, "image": weapon_image(slot_icon[s]), "photo": True, "count": sum(1 for w in weapons if w.get("slot") == s)}
                    for s in slots
                ],
                key="rev_wep_slots",
                default=["Main"],
                accent=accent,
            )
        slot_weps = [w for w in weapons if not sel_slots or w.get("slot") in sel_slots]
        subs = sorted({str(w.get("sub", "")) for w in slot_weps if w.get("sub")})
        with c2:
            sub_first = {}
            for w in slot_weps:
                sub_first.setdefault(str(w.get("sub", "")), w["name"])
            sel_subs = icon_filter(
                "Category",
                [
                    {"id": sb, "title": sb, "image": weapon_image(sub_first[sb]), "photo": True, "count": sum(1 for w in slot_weps if w.get("sub") == sb)}
                    for sb in subs
                ],
                key="rev_wep_subs",
                accent=accent,
            )
        slot_label = " + ".join(sel_slots) if sel_slots else "ALL"

        filtered = [w for w in slot_weps if not sel_subs or w.get("sub") in sel_subs]
        if not filtered:
            st.warning("No weapons match.")
        else:
            w_name = image_picker(
                "Inspect Weapon",
                weapon_options(filtered),
                key="rev_wep_pick",
                tile=128,
                ratio="16 / 9",
                accent=accent,
            )
            w = next((x for x in filtered if x["name"] == w_name), filtered[0])
            w_img = weapon_image(w["name"])

            left, right = st.columns([1.0, 1.15], gap="large")
            with left:
                rpm = int(round(60 / w["cd"])) if w.get("cd") and w["cd"] > 0 else 0
                fire_lbl = f"{rpm} RPM" if w.get("kind") == "Firearm" and rpm > 0 else (f"{w['cd']}s Swing" if w.get("cd") else "Instant")
                ammo_lbl = f"{w['ammo']} Rounds" if w.get("kind") == "Firearm" else (f"{w['ammo']} Charges" if w.get("ammo") else "Melee / Unlimited")
                rng_val = min(int(w.get("rng", 0)), 150)
                _html(
                    f"""
                    <div class="k-gadget" style="border-top:4px solid {accent};">
                      <div style="display:flex;justify-content:space-between;align-items:center;">
                        <span style="font-size:11px;font-weight:900;letter-spacing:.14em;color:{accent};">{w['slot'].upper()} &bull; {w['sub']}</span>
                        <span class="k-chip">{w.get('kind','Weapon').upper()}</span>
                      </div>
                      <h2 style="margin:8px 0 10px;font-size:34px;font-weight:950;color:#F5F3EE;line-height:1;">{w['name']}</h2>
                      {f'<img src="{w_img}" alt="{w["name"]}" style="display:block;width:100%;max-height:150px;object-fit:contain;margin:0 0 14px;filter:drop-shadow(0 6px 10px rgba(0,0,0,.5));">' if w_img else ''}
                      {_bar_html("DAMAGE", f"{w['dmg']:,}", min(100, (w['dmg'] / 6000) * 100), accent)}
                      {_bar_html("CADENCE / COOLDOWN", fire_lbl, min(100, (rpm / 1200) * 100) if rpm else 45, "#FFB84D")}
                      {_bar_html("CAPACITY", ammo_lbl, min(100, (w['ammo'] / 100) * 100) if w['ammo'] else 70, "#38BDF8")}
                      {_bar_html("MOBILITY (WALK SPEED)", f"{w['spd']} STUDS/S", min(100, (w['spd'] / 28) * 100), "#34D399")}
                      {_bar_html("EFFECTIVE RANGE", f"{rng_val}m" if rng_val else "Close Quarters", min(100, (rng_val / 120) * 100) if rng_val else 25, "#A78BFA")}
                      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px;">
                        <span class="k-chip">RELOAD: {w['rld']}s</span>
                        <span class="k-chip">AIM CONE: {w['cone']}°</span>
                        <span class="k-chip">MELEE: {w['melee']:,}</span>
                      </div>
                    </div>
                    """
                )

            with right:
                # Visual Scatter / Bar comparison of all weapons in the filtered slot
                fig = go.Figure()
                fig.add_trace(
                    go.Bar(
                        x=[x["name"] for x in filtered],
                        y=[x["dmg"] for x in filtered],
                        marker=dict(
                            color=[accent if x["name"] == w["name"] else "rgba(56,189,248,0.38)" for x in filtered],
                            line=dict(color="rgba(255,255,255,0.16)", width=1),
                        ),
                        text=[f"{x['dmg']:,}" for x in filtered],
                        textposition="outside",
                        textfont=dict(color="#E6ECF3", size=10),
                    )
                )
                fig.update_layout(
                    title=dict(text=f"{slot_label.upper()} DAMAGE PROFILE", font=dict(size=12, color="#9AA4B2")),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(12,16,22,0.45)",
                    xaxis=dict(tickangle=-35, tickfont=dict(color="#F5F3EE", size=10)),
                    yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.06)", tickfont=dict(color="#9AA4B2")),
                    margin=dict(l=45, r=20, t=38, b=85),
                    height=390,
                )
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    with tab_loadouts:
        mains = [w for w in weapons if w.get("slot") == "Main"]
        secs = [w for w in weapons if w.get("slot") == "Secondary"]
        specs = [w for w in weapons if w.get("slot") == "Special"]

        presets = [
            ("LOADOUT 01", "Samurai", "M82", "Katana", "Molotov", "Smoke Grenade", "#F45338"),
            ("LOADOUT 02", "Commando", "M416", "Deagle .50", "Medkit", "Flash Grenade", "#38BDF8"),
            ("LOADOUT 03", "Marine", "AA-12", "Legion Shield", "Adrenaline", "Shield", "#FFB84D"),
        ]
        cols = st.columns(3, gap="medium")
        loadout_scores: list[tuple[str, str, int, int, int]] = []

        op_map = {o["name"]: o for o in ops}
        main_map = {w["name"]: w for w in mains}
        sec_map = {w["name"]: w for w in secs}
        spec_map = {w["name"]: w for w in specs}

        for i, (label, def_op, def_m, def_s, def_sp, def_sp2, col_hex) in enumerate(presets):
            with cols[i]:
                st.markdown(f"<div style='font-size:12px;font-weight:950;letter-spacing:.14em;color:{col_hex};margin-bottom:6px;'>{label}</div>", unsafe_allow_html=True)
                p_op = image_picker("Operator", operator_options(ops), default=def_op, key=f"ld_op_{i}", layout="strip", tile=78, ratio="3 / 4", accent=col_hex)
                p_m = image_picker("Main", weapon_options(mains), default=def_m, key=f"ld_m_{i}", layout="strip", tile=112, ratio="16 / 9", accent=col_hex)
                p_s = image_picker("Secondary", weapon_options(secs), default=def_s, key=f"ld_s_{i}", layout="strip", tile=112, ratio="16 / 9", accent=col_hex)
                p_sp = image_picker("Special 1", weapon_options(specs), default=def_sp, key=f"ld_sp_{i}", layout="strip", tile=96, ratio="4 / 3", accent=col_hex)
                # The two special slots must hold different items, so slot 2 never offers slot 1's pick.
                specs_2 = [w for w in specs if w["name"] != p_sp]
                p_sp2 = image_picker("Special 2", weapon_options(specs_2), default=def_sp2, key=f"ld_sp2_{i}", layout="strip", tile=96, ratio="4 / 3", accent=col_hex)

                hp_val = op_map[p_op]["hp"]
                spd_val = int((main_map[p_m]["spd"] + sec_map[p_s]["spd"]) / 2)
                dmg_val = main_map[p_m]["dmg"]
                loadout_scores.append((label, col_hex, hp_val, spd_val, dmg_val))

                st.markdown(
                    f"""
                    <div class="k-accent-card" style="--accent:{col_hex};margin-top:8px;">
                      <div style="display:flex;align-items:center;gap:6px;margin-bottom:6px;">
                        {"".join(f'<img src="{u}" alt="" style="height:44px;max-width:26%;object-fit:contain;">' for u in (operator_image(p_op), weapon_image(p_m), weapon_image(p_s)) if u)}
                        {_special_pair_html(weapon_image(p_sp), weapon_image(p_sp2))}
                      </div>
                      <div style="font-size:15px;font-weight:950;color:#F5F3EE;">{p_op} · {p_m}</div>
                      <div style="font-size:11px;color:#9AA4B2;margin:4px 0 10px;">{p_s} + {p_sp} + {p_sp2}</div>
                      <div style="display:flex;justify-content:space-between;font-size:12px;font-weight:850;color:#E6ECF3;">
                        <span>❤️ {hp_val:,} HP</span>
                        <span>🏃 {spd_val} SPD</span>
                        <span>💥 {dmg_val:,} DMG</span>
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        # Abilities strip
        if abilities:
            st.markdown("<div style='font-size:11px;font-weight:900;letter-spacing:.14em;color:#9AA4B2;margin:16px 0 8px;'>ACTIVE ABILITIES</div>", unsafe_allow_html=True)
            acols = st.columns(len(abilities), gap="small")
            for idx, ab in enumerate(abilities):
                with acols[idx]:
                    st.markdown(
                        f"""
                        <div class="k-op-card" style="--accent:{accent};padding:.85rem 1rem;">
                          <div style="font-size:10px;font-weight:900;color:{accent};letter-spacing:.12em;">{ab['slot'].upper()} &bull; {ab['cooldown']}s CD</div>
                          <div style="font-size:15px;font-weight:900;color:#F5F3EE;margin:3px 0;">{ab['name']}</div>
                          <div style="font-size:11px;color:#9AA4B2;">{ab['detail']}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )


def _special_pair_html(first: str | None, second: str | None) -> str:
    """Both special items overlapped on a diagonal, so two slots take the room of one."""
    imgs = [u for u in (first, second) if u]
    if not imgs:
        return ""
    style = "position:absolute;width:72%;height:72%;object-fit:contain;filter:drop-shadow(0 3px 5px rgba(0,0,0,.55));"
    spots = ["left:0;top:0;", "right:0;bottom:0;"]
    inner = "".join(f'<img src="{u}" alt="" style="{style}{spots[n]}">' for n, u in enumerate(imgs))
    return f'<div style="position:relative;flex:none;width:62px;height:50px;">{inner}</div>'


# ==================== REVENANTS: AIMING CONE & EVOLVING PHYSICS BATTLEFIELD ====================

def render_revenants_mechanics_visualizer(accent: str = "#F45338") -> None:
    left, right = st.columns(2, gap="large")

    with left:
        st.markdown(
            """
            <div style="font-size:11px;font-weight:900;letter-spacing:.14em;color:#F45338;margin-bottom:4px;">PRIMARY MECHANIC</div>
            <h3 style="margin:0 0 8px;font-size:22px;font-weight:950;color:#F5F3EE;">Directional Aiming Cone</h3>
            """,
            unsafe_allow_html=True,
        )
        c1, c2 = st.columns(2)
        with c1:
            aim_deg = st.slider("Aim Direction (°)", -90, 90, 0, key="rev_cone_aim")
        with c2:
            cone_width = st.select_slider("Weapon Cone (°)", options=[30, 45, 60], value=60, key="rev_cone_w")

        enemy_deg = 12
        in_cone = abs(aim_deg - enemy_deg) <= (cone_width / 2)
        state_color = "#F45338" if in_cone else "#34D399"
        state_txt = "AUTO-FIRE ENGAGED" if in_cone else "FIRE WITHHELD — REPOSITIONING"

        # Draw cone plot
        half = math.radians(cone_width / 2)
        center = math.radians(90 - aim_deg)
        angles = [center - half + (2 * half) * (i / 24) for i in range(25)]
        r = 10
        xs = [0.0] + [r * math.cos(a) for a in angles] + [0.0]
        ys = [0.0] + [r * math.sin(a) for a in angles] + [0.0]

        ex = 7.2 * math.cos(math.radians(90 - enemy_deg))
        ey = 7.2 * math.sin(math.radians(90 - enemy_deg))

        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=xs, y=ys, fill="toself",
                fillcolor="rgba(244, 83, 56, 0.22)" if in_cone else "rgba(56, 189, 248, 0.14)",
                line=dict(color=state_color, width=2),
                name="Aiming Cone",
                hoverinfo="skip",
            )
        )
        fig.add_trace(go.Scatter(x=[0], y=[0], mode="markers+text", text=["YOU"], textposition="bottom center",
                                 marker=dict(size=18, color="#F5F3EE", line=dict(color=accent, width=3)), textfont=dict(color="#F5F3EE")))
        fig.add_trace(go.Scatter(x=[ex], y=[ey], mode="markers+text", text=["TARGET"], textposition="top center",
                                 marker=dict(size=18, color=state_color, symbol="diamond"), textfont=dict(color=state_color)))
        fig.update_layout(
            title=dict(text=state_txt, font=dict(size=13, color=state_color)),
            showlegend=False,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(12,16,22,0.55)",
            xaxis=dict(range=[-11, 11], showgrid=True, gridcolor="rgba(255,255,255,0.05)", showticklabels=False, zeroline=False),
            yaxis=dict(range=[-2, 11.5], showgrid=True, gridcolor="rgba(255,255,255,0.05)", showticklabels=False, zeroline=False, scaleanchor="x"),
            margin=dict(l=12, r=12, t=38, b=12),
            height=300,
        )
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    with right:
        st.markdown(
            """
            <div style="font-size:11px;font-weight:900;letter-spacing:.14em;color:#FFB84D;margin-bottom:4px;">DYNAMIC ARENAS</div>
            <h3 style="margin:0 0 8px;font-size:22px;font-weight:950;color:#F5F3EE;">Physics-Driven Battlegrounds</h3>
            """,
            unsafe_allow_html=True,
        )
        phase = st.segmented_control(
            "Arena State",
            ["01 INITIAL CONFIGURATION", "02 EVOLVING CONFIGURATION"],
            default="01 INITIAL CONFIGURATION",
            key="rev_phys_phase",
        ) or "01 INITIAL CONFIGURATION"

        # Static walls + movable physics cover blocks (orange)
        fig2 = go.Figure()
        static_blocks = [
            (0.8, 1.0, 2.8, 2.2), (0.8, 4.0, 2.8, 5.4), (0.8, 6.8, 2.8, 8.2),
            (4.5, 7.6, 8.5, 8.5), (10.2, 1.0, 12.2, 2.2), (10.2, 6.8, 12.2, 8.2),
            (4.8, 1.4, 5.3, 6.2), (7.6, 1.8, 8.1, 7.0),
        ]
        for x0, y0, x1, y1 in static_blocks:
            fig2.add_shape(type="rect", x0=x0, y0=y0, x1=x1, y1=y1, fillcolor="rgba(130,145,140,0.45)", line=dict(width=0))

        if "01" in phase:
            movables = [(3.4, 2.2, 4.3, 2.8), (3.4, 5.0, 4.3, 5.8), (5.6, 5.6, 6.4, 6.5), (6.3, 3.8, 7.1, 4.6), (8.6, 5.4, 9.8, 6.4), (8.7, 2.0, 9.8, 2.7)]
            players = [(1.8, 6.0, "#38BDF8"), (1.8, 3.1, "#38BDF8"), (9.8, 4.4, "#F45338"), (9.1, 3.1, "#F45338")]
        else:
            movables = [(3.8, 4.9, 4.7, 5.7), (4.6, 3.2, 5.4, 3.9), (6.0, 5.5, 6.9, 6.4), (6.7, 1.5, 7.8, 2.3), (8.8, 1.1, 9.7, 2.7), (9.2, 7.4, 10.4, 8.6)]
            players = [(6.2, 7.1, "#38BDF8"), (4.1, 1.4, "#38BDF8"), (7.8, 7.1, "#F45338"), (8.4, 2.2, "#F45338")]

        for x0, y0, x1, y1 in movables:
            fig2.add_shape(type="rect", x0=x0, y0=y0, x1=x1, y1=y1, fillcolor="#F45338", line=dict(color="#FFB84D", width=1.5))

        fig2.add_trace(
            go.Scatter(
                x=[p[0] for p in players],
                y=[p[1] for p in players],
                mode="markers",
                marker=dict(size=14, color=[p[2] for p in players], line=dict(color="#F5F3EE", width=2)),
                hoverinfo="skip",
            )
        )
        fig2.update_layout(
            title=dict(text="Movable cover creates emergent sightlines mid-match", font=dict(size=12, color="#9AA4B2")),
            showlegend=False,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(16,28,26,0.75)",
            xaxis=dict(range=[0, 13], showgrid=True, gridcolor="rgba(255,255,255,0.06)", showticklabels=False, zeroline=False),
            yaxis=dict(range=[0, 9.4], showgrid=True, gridcolor="rgba(255,255,255,0.06)", showticklabels=False, zeroline=False),
            margin=dict(l=12, r=12, t=38, b=12),
            height=300,
        )
        st.plotly_chart(fig2, width="stretch", config={"displayModeBar": False})


# ==================== HEIST CITY: FACTIONS, MARTIAL ARTS & 24-SKILL TREE ====================

def render_heist_factions_and_playstyles(accent: str = "#FFB84D") -> None:
    hc = load_live_catalogs().get("heist_city", {})
    factions = hc.get("factions", [])
    martial = hc.get("martial_styles", [])
    skills = hc.get("skills", [])
    hc_weps = hc.get("weapons", [])

    # 1. Three Gang Factions
    if factions:
        fcols = st.columns(3, gap="medium")
        for idx, f in enumerate(factions):
            with fcols[idx]:
                st.markdown(
                    f"""
                    <div class="k-accent-card" style="--accent:{f['accent']};">
                      <div style="font-size:11px;font-weight:900;letter-spacing:.14em;color:{f['accent']};">GANG FACTION 0{idx+1}</div>
                      <h3 style="margin:6px 0 4px;font-size:26px;font-weight:950;color:#F5F3EE;">{f['name']}</h3>
                      <div style="font-size:12px;font-style:italic;color:{f['accent']};margin-bottom:8px;">“{f['motto']}”</div>
                      <p style="margin:0;font-size:13px;color:#C6CFD9;line-height:1.5;">{f['description']}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)

    # 2. Interactive Tabs: Martial Arts Dojo | 24-Skill Tree | City Arsenal
    t_martial, t_skills, t_arsenal = st.tabs(["🥋 6 MARTIAL ARTS PLAYSTYLES", "🧬 24-SKILL PROGRESSION TREE", "🔫 CITY ARSENAL (60)"])

    with t_martial:
        if martial:
            art_names = [m["name"] for m in martial]
            sel_art = st.segmented_control("Select Martial Art", art_names, default=art_names[0], key="hc_martial_sel") or art_names[0]
            art_obj = next((m for m in martial if m["name"] == sel_art), martial[0])

            st.markdown(
                f"""
                <div style="display:flex;align-items:center;justify-content:space-between;margin:8px 0 14px;">
                  <div>
                    <span style="font-size:11px;font-weight:900;letter-spacing:.14em;color:{accent};">COMBAT DISCIPLINE</span>
                    <h3 style="margin:2px 0 0;font-size:28px;font-weight:950;color:#F5F3EE;">{art_obj['name'].upper()}</h3>
                  </div>
                  <span class="k-chip" style="border-color:{accent};color:{accent};">Q / E / R SIGNATURE COMBO KIT</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            tcols = st.columns(3, gap="medium")
            slot_colors = {"Q": "#38BDF8", "E": "#FFB84D", "R": "#F45338"}
            for idx, tech in enumerate(art_obj["techniques"]):
                sc = slot_colors.get(tech["slot"], accent)
                with tcols[idx % 3]:
                    st.markdown(
                        f"""
                        <div class="k-gadget" style="border-top:4px solid {sc};min-height:155px;">
                          <div style="display:flex;justify-content:space-between;align-items:center;">
                            <span style="display:inline-grid;place-items:center;width:36px;height:36px;border-radius:10px;background:{sc};color:#0B0E12;font-weight:950;font-size:17px;">{tech['slot']}</span>
                            <span class="k-chip">TIER {tech['tier']} &bull; {tech['cost']} PT</span>
                          </div>
                          <h4 style="margin:12px 0 4px;font-size:20px;font-weight:950;color:#F5F3EE;">{tech['title']}</h4>
                          <p style="margin:0;font-size:12px;color:#9AA4B2;line-height:1.45;">{tech['desc']}</p>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

    with t_skills:
        if skills:
            cats = ["HACKING", "COMBAT", "DRIVING", "INTELLIGENCE"]
            cat_colors = {"HACKING": "#38BDF8", "COMBAT": "#F45338", "DRIVING": "#FFB84D", "INTELLIGENCE": "#34D399"}
            sel_cat = st.segmented_control("Skill Discipline", cats, default="HACKING", key="hc_skill_cat") or "HACKING"
            cat_skills = sorted([s for s in skills if s["cat"] == sel_cat], key=lambda x: (x["tier"], x["title"]))
            cc = cat_colors.get(sel_cat, accent)

            t1, t2, t3 = st.columns(3, gap="medium")
            tier_cols = {1: t1, 2: t2, 3: t3}
            for tier_num in (1, 2, 3):
                with tier_cols[tier_num]:
                    st.markdown(f"<div style='font-size:11px;font-weight:900;letter-spacing:.14em;color:{cc};margin-bottom:8px;'>TIER 0{tier_num}</div>", unsafe_allow_html=True)
                    for sk in [s for s in cat_skills if s["tier"] == tier_num]:
                        st.markdown(
                            f"""
                            <div class="k-op-card" style="--accent:{cc};">
                              <div style="display:flex;justify-content:space-between;font-size:10px;font-weight:850;color:{cc};letter-spacing:.08em;">
                                <span>{sk['branch']}</span>
                                <span>{sk['cost']} PT</span>
                              </div>
                              <div style="font-size:16px;font-weight:900;color:#F5F3EE;margin:4px 0;">{sk['title']}</div>
                              <div style="font-size:12px;color:#9AA4B2;line-height:1.45;">{sk['desc']}</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

    with t_arsenal:
        if hc_weps:
            subs = sorted({str(w.get("sub", "")) for w in hc_weps if w.get("sub")})
            # Icon = a captured city weapon from that category; categories with no capture
            # fall back to a matching Revenants model or a glyph.
            sub_img: dict[str, str | None] = {}
            for w in hc_weps:
                sb = str(w.get("sub", ""))
                if not sub_img.get(sb):
                    sub_img[sb] = weapon_image(w["id"])
            fallback_img = {"SHOTGUNS": "KSG-12"}
            glyph = {"BOWS": "🏹", "PROTOTYPES": "⚡"}
            options = []
            for sb in subs:
                img = sub_img.get(sb) or (weapon_image(fallback_img[sb]) if sb in fallback_img else None)
                opt = {"id": sb, "title": sb, "count": sum(1 for w in hc_weps if w.get("sub") == sb)}
                if img:
                    opt.update(image=img, photo=True)
                else:
                    opt.update(icon=glyph.get(sb, "🔫"), color="rgba(255,184,77,.22)")
                options.append(opt)
            sel_sub = icon_filter("Weapon Category", options, key="hc_wep_subs", accent=accent, all_label=f"All {len(hc_weps)}")
            filt = [w for w in hc_weps if not sel_sub or w.get("sub") in sel_sub]
            wcols = st.columns(4, gap="small")
            for idx, w in enumerate(filt[:24]):
                with wcols[idx % 4]:
                    st.markdown(
                        f"""
                        <div class="k-op-card" style="--accent:{accent};padding:.8rem .9rem;">
                          <div style="font-size:10px;font-weight:850;color:{accent};letter-spacing:.08em;">{w.get('sub','WEAPON')}</div>
                          <div style="font-size:15px;font-weight:900;color:#F5F3EE;margin:3px 0 6px;">{w['id']}</div>
                          <div style="font-size:11px;color:#C6CFD9;font-weight:700;">💥 {w.get('dmg',0):,} &bull; 📦 {w.get('mag',0)} &bull; 🎯 {w.get('rng',0)}m</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
