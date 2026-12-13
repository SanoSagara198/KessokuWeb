from __future__ import annotations

from typing import Any

import streamlit as st

from kessoku_site.asset_picker import heist_weapon_image, image_picker, operator_image, operator_options, weapon_image, weapon_options
from kessoku_site.icon_filter import icon_filter
from kessoku_site.roblox_api import authored_weapons, load_live_catalogs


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

    st.html(_ARMORY_CSS)
    with st.container(key="rev-roster"):
        pick_col, inspect_col = st.columns([1.45, 1.0], gap="large")
        with pick_col:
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

        op = next((o for o in ops if o["name"] == sel_name), ops[0])
        op_img = operator_image(op["name"])
        op_accent = op.get("accent") or accent
        with inspect_col:
            max_hp = int(op["hp"]) + int(op["hpPerLevel"]) * 9
            _html(
                f"""
                <div class="k-gadget" style="border-top:4px solid {op_accent};">
                  <div style="display:flex;justify-content:space-between;align-items:center;">
                    <span style="font-size:11px;font-weight:900;letter-spacing:.14em;color:{op_accent};">OPERATOR #{op['number']:02d}</span>
                    <span class="k-chip" style="border-color:{op_accent};color:{op_accent};">RANKS 1&ndash;10</span>
                  </div>
                  <div style="display:flex;gap:16px;align-items:center;margin:8px 0 18px;">
                    {f'<img src="{op_img}" alt="{op["name"]}" style="width:112px;aspect-ratio:3/4;object-fit:contain;filter:drop-shadow(0 6px 10px rgba(0,0,0,.5));">' if op_img else ''}
                    <div>
                      <h2 style="margin:0 0 2px;font-size:36px;font-weight:950;color:#F5F3EE;line-height:1;">{op['name'].upper()}</h2>
                      <div style="font-size:13px;font-weight:850;letter-spacing:.12em;color:#9AA4B2;">{op['classification']}</div>
                    </div>
                  </div>
                  {_bar_html("BASE HEALTH (RANK 1)", f"{op['hp']:,} HP", (op['hp'] / 7500) * 100, "#38BDF8")}
                  {_bar_html("MAX HEALTH (RANK 10)", f"{max_hp:,} HP", (max_hp / 16500) * 100, op_accent)}
                  {_bar_html("PASSIVE RECOVERY", f"{op['hpRecoveryPerSecond']} HP/s", (op['hpRecoveryPerSecond'] / 188) * 100, "#34D399")}
                  {_bar_html("SCALING PER RANK", f"+{op['hpPerLevel']:,} HP / LVL", 100, "#FFB84D")}
                  <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:14px;">
                    <span class="k-chip">EVASION: {op.get('dodgeAbility', 'dodge').upper()}</span>
                    <span class="k-chip">NO RARITY TIERS</span>
                  </div>
                </div>
                """
            )


# ==================== REVENANTS: AUTHORED WEAPONS & 3-LOADOUT BUILDER ====================

def render_revenants_armory_and_loadouts(accent: str = "#F45338") -> None:
    rev = load_live_catalogs().get("revenants", {})
    weapons = authored_weapons(rev)
    ops = rev.get("operators", [])
    if not weapons:
        st.info("Weapon catalog unavailable.")
        return

    with st.container(key="rev-armory"):
        st.html(_ARMORY_CSS)
        for slot in ("Main", "Secondary", "Special"):
            _render_armory_compartment(slot, [w for w in weapons if w.get("slot") == slot])

    _html(
        f"""
        <div style="margin:.6rem 0 .9rem;">
          <div style="font-size:11px;font-weight:900;letter-spacing:.14em;color:{accent};">LOADOUT BUILDER</div>
          <h3 style="margin:4px 0 0;font-size:26px;font-weight:950;color:#F5F3EE;">3 Adaptive Loadouts</h3>
        </div>
        """
    )
    with st.container(key="rev-loadout-builder"):
        mains = [w for w in weapons if w.get("slot") == "Main"]
        secs = [w for w in weapons if w.get("slot") == "Secondary"]
        specs = [w for w in weapons if w.get("slot") == "Special"]

        presets = [
            ("LOADOUT 01", "Samurai", "M82", "Katana", "Molotov", "Smoke Grenade", "#F45338"),
            ("LOADOUT 02", "Commando", "M416", "Deagle .50", "Medkit", "Flash Grenade", "#38BDF8"),
            ("LOADOUT 03", "Marine", "AA-12", "Legion Shield", "Adrenaline", "Frag Grenade", "#FFB84D"),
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


_ARMORY_SLOTS = {
    "Main": ("#F45338", "MAIN WEAPONS"),
    "Secondary": ("#38BDF8", "SECONDARY WEAPONS"),
    "Special": ("#FFB84D", "SPECIALS"),
}

_ARMORY_CSS = """
<style>
[class*="st-key-rev-armory-"], .st-key-rev-roster {
  border:1px solid var(--line, rgba(255,255,255,.1)); border-top:4px solid var(--slot-accent);
  border-radius:20px; padding:1.1rem 1.25rem 1.25rem; margin:0 0 1.1rem;
  background:linear-gradient(180deg, rgba(255,255,255,.035), rgba(255,255,255,.01));
}
.st-key-rev-armory-main, .st-key-rev-roster { --slot-accent:#F45338; }
.st-key-rev-armory-secondary { --slot-accent:#38BDF8; }
.st-key-rev-armory-special { --slot-accent:#FFB84D; }
/* Each weapon panel's header is a full-width toggle: closed it is a single line. */
[class*="st-key-rev_toggle_"] button {
  display:grid; grid-template-columns:1fr auto; align-items:center; column-gap:12px; width:100%;
  min-height:0; padding:0 !important; border:0 !important; background:transparent !important;
  box-shadow:none !important; color:#F5F3EE !important; text-align:left; cursor:pointer;
}
[class*="st-key-rev_toggle_"] button::before {
  grid-column:1 / -1; margin-bottom:4px;
  font-size:11px; font-weight:900; letter-spacing:.14em; color:var(--slot-accent);
}
.st-key-rev_toggle_main button::before { content:"MAIN SLOT"; }
.st-key-rev_toggle_secondary button::before { content:"SECONDARY SLOT"; }
.st-key-rev_toggle_special button::before { content:"SPECIAL SLOT"; }
[class*="st-key-rev_toggle_"] button > div { justify-self:stretch; justify-content:flex-start; width:100%; }
[class*="st-key-rev_toggle_"] button > div * { text-align:left !important; justify-content:flex-start !important; }
[class*="st-key-rev_toggle_"] button p {
  margin:0; font-size:26px !important; font-weight:950 !important; line-height:1.1; letter-spacing:-.01em;
}
[class*="st-key-rev_toggle_"] button::after {
  content:"\\25BE"; display:grid; place-items:center; width:34px; height:34px; border-radius:50%;
  border:1px solid color-mix(in srgb, var(--slot-accent) 55%, transparent);
  color:var(--slot-accent); font-size:18px; line-height:1;
  transition:transform .2s ease, background-color .2s ease;
}
[class*="st-key-rev_toggle_"] button:hover::after { background-color:color-mix(in srgb, var(--slot-accent) 18%, transparent); }
[class*="st-key-rev_toggle_"] button:focus-visible { outline:2px solid var(--slot-accent) !important; outline-offset:4px; border-radius:8px; }
</style>
"""


def _render_armory_compartment(slot: str, slot_weps: list[dict[str, Any]]) -> None:
    """One self-contained display per weapon slot: its own filter, picker, inspector and chart."""
    if not slot_weps:
        return
    color, title = _ARMORY_SLOTS[slot]
    key = slot.lower()
    open_key = f"rev_armory_open_{key}"
    is_open = bool(st.session_state.get(open_key, False))
    # Streamlit drops widget state while a panel is closed (its widgets aren't drawn), so keep
    # the panel's choices in plain session keys and hand them back as defaults on reopen.
    saved_subs_key, saved_pick_key = f"rev_armory_saved_subs_{key}", f"rev_armory_saved_pick_{key}"

    def _toggle() -> None:
        st.session_state[open_key] = not st.session_state.get(open_key, False)

    def _header() -> None:
        st.button(
            f"{title} · {len(slot_weps)}",
            key=f"rev_toggle_{key}",
            on_click=_toggle,
            help=f"{'Hide' if is_open else 'Show'} {title.lower()}",
            width="stretch",
        )

    with st.container(key=f"rev-armory-{key}"):
        if not is_open:
            _header()
            return
        # Open: the chevron points up, and the header leads the left column so the
        # inspector card on the right starts level with it.
        st.html(f"<style>.st-key-rev_toggle_{key} button::after{{transform:rotate(180deg);}}</style>")
        pick_col, inspect_col = st.columns([1.45, 1.0], gap="large")
        with pick_col:
            _header()
            subs = sorted({str(w.get("sub", "")) for w in slot_weps if w.get("sub")})
            sub_first: dict[str, str] = {}
            for w in slot_weps:
                sub_first.setdefault(str(w.get("sub", "")), w["name"])
            sel_subs = icon_filter(
                "Category",
                [
                    {"id": sb, "title": sb, "image": weapon_image(sub_first[sb]), "photo": True,
                     "count": sum(1 for w in slot_weps if w.get("sub") == sb)}
                    for sb in subs
                ],
                key=f"rev_wep_subs_{key}",
                default=st.session_state.get(saved_subs_key, []),
                accent=color,
            )
            st.session_state[saved_subs_key] = list(sel_subs)
            filtered = [w for w in slot_weps if not sel_subs or w.get("sub") in sel_subs] or slot_weps
            w_name = image_picker(
                f"Inspect {slot} Weapon",
                weapon_options(filtered),
                key=f"rev_wep_pick_{key}",
                default=st.session_state.get(saved_pick_key),
                tile=120,
                ratio="16 / 9",
                accent=color,
            )
            st.session_state[saved_pick_key] = w_name
            w = next((x for x in filtered if x["name"] == w_name), filtered[0])

        with inspect_col:
            w_img = weapon_image(w["name"])
            kind = w.get("kind", "Weapon")
            rpm = int(round(60 / w["cd"])) if w.get("cd") and w["cd"] > 0 else 0
            if kind == "Firearm" and rpm > 0:
                fire_lbl = f"{rpm} RPM"
            elif w.get("cd"):
                fire_lbl = f"{w['cd']}s {'Swing' if kind == 'Melee' else 'Cooldown'}"
            else:
                fire_lbl = "Instant"
            if kind == "Firearm":
                ammo_lbl = f"{w['ammo']} Rounds"
            else:
                ammo_lbl = f"{w['ammo']} Charges" if w.get("ammo") else "Unlimited"
            rng_val = min(int(w.get("rng", 0)), 150)
            _html(
                f"""
                <div class="k-gadget" style="border-top:4px solid {color};">
                  <div style="display:flex;justify-content:space-between;align-items:center;">
                    <span style="font-size:11px;font-weight:900;letter-spacing:.14em;color:{color};">{w['slot'].upper()} &bull; {w['sub']}</span>
                    <span class="k-chip">{kind.upper()}</span>
                  </div>
                  <h2 style="margin:8px 0 10px;font-size:34px;font-weight:950;color:#F5F3EE;line-height:1;">{w['name']}</h2>
                  {f'<img src="{w_img}" alt="{w["name"]}" style="display:block;width:100%;max-height:150px;object-fit:contain;margin:0 0 14px;filter:drop-shadow(0 6px 10px rgba(0,0,0,.5));">' if w_img else ''}
                  {_bar_html("DAMAGE", f"{w['dmg']:,}", min(100, (w['dmg'] / 6000) * 100), color)}
                  {_bar_html("CADENCE / COOLDOWN", fire_lbl, min(100, (rpm / 1200) * 100) if rpm and kind == "Firearm" else 45, "#FFB84D")}
                  {_bar_html("CAPACITY", ammo_lbl, min(100, (w['ammo'] / 100) * 100) if w['ammo'] else 70, "#38BDF8")}
                  {_bar_html("MOBILITY (WALK SPEED)", f"{w['spd']} STUDS/S", min(100, (w['spd'] / 28) * 100), "#34D399")}
                  {_bar_html("EFFECTIVE RANGE", f"{rng_val}m" if rng_val else "Close Quarters", min(100, (rng_val / 120) * 100) if rng_val else 25, "#A78BFA")}
                  <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px;">
                    <span class="k-chip">RELOAD: {w['rld']}s</span>
                    <span class="k-chip">AIM CONE: {w['cone']}&deg;</span>
                    <span class="k-chip">MELEE: {w['melee']:,}</span>
                  </div>
                </div>
                """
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
    from kessoku_site.revenants_demos import render_aim_cone_demo, render_arena_demo

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown(
            """
            <div style="font-size:11px;font-weight:900;letter-spacing:.14em;color:#F45338;margin-bottom:4px;">PRIMARY MECHANIC</div>
            <h3 style="margin:0 0 4px;font-size:22px;font-weight:950;color:#F5F3EE;">Directional Aiming Cone</h3>
            <p style="margin:0 0 10px;font-size:13px;color:#9AA4B2;">Move and aim independently: line the cone up with a target and auto-fire takes over.</p>
            """,
            unsafe_allow_html=True,
        )
        render_aim_cone_demo()

    with right:
        st.markdown(
            """
            <div style="font-size:11px;font-weight:900;letter-spacing:.14em;color:#FFB84D;margin-bottom:4px;">DYNAMIC ARENAS</div>
            <h3 style="margin:0 0 4px;font-size:22px;font-weight:950;color:#F5F3EE;">Physics-Driven Battlegrounds</h3>
            <p style="margin:0 0 10px;font-size:13px;color:#9AA4B2;">Every weapon style has its own aim cone: operators fire only when an enemy is inside it, and cover only moves when shoved.</p>
            """,
            unsafe_allow_html=True,
        )
        render_arena_demo()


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
            # Icon = the Studio capture of the category's first city weapon.
            sub_img: dict[str, str | None] = {}
            for w in hc_weps:
                sb = str(w.get("sub", ""))
                if not sub_img.get(sb):
                    sub_img[sb] = heist_weapon_image(w["id"])
            options = []
            for sb in subs:
                opt = {"id": sb, "title": sb, "count": sum(1 for w in hc_weps if w.get("sub") == sb)}
                if sub_img.get(sb):
                    opt.update(image=sub_img[sb], photo=True)
                else:
                    opt.update(icon="🔫", color="rgba(255,184,77,.22)")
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
                          {f'<img src="{heist_weapon_image(w["id"])}" alt="" loading="lazy" style="display:block;width:100%;height:70px;object-fit:contain;margin:6px 0 2px;filter:drop-shadow(0 4px 6px rgba(0,0,0,.5));">' if heist_weapon_image(w["id"]) else ''}<div style="font-size:15px;font-weight:900;color:#F5F3EE;margin:3px 0 6px;">{w['id']}</div>
                          <div style="font-size:11px;color:#C6CFD9;font-weight:700;">💥 {w.get('dmg',0):,} &bull; 📦 {w.get('mag',0)} &bull; 🎯 {w.get('rng',0)}m</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
