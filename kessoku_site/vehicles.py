from __future__ import annotations

from typing import Any

import plotly.graph_objects as go
import streamlit as st
from pydantic import BaseModel, ConfigDict

from kessoku_site.roblox_api import load_live_catalogs


class VehicleSpec(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    category: str
    rarity: str
    seats: int
    max_speed: int
    acceleration: int
    braking: int
    grip: int
    emergency: bool = False
    visual_pass: bool = False


RARITY_COLORS = {
    "COMMON": "#9AA4B2",
    "UNCOMMON": "#34D399",
    "RARE": "#38BDF8",
    "EPIC": "#C084FC",
    "LEGENDARY": "#FFB84D",
}


def _load_authored_vehicles() -> tuple[VehicleSpec, ...]:
    catalogs = load_live_catalogs()
    raw = catalogs.get("heist_city", {}).get("vehicles", [])
    specs: list[VehicleSpec] = []
    for item in raw:
        specs.append(
            VehicleSpec(
                id=str(item.get("id", "")),
                name=str(item.get("name", "")),
                category=str(item.get("class", "Vehicle")),
                rarity=str(item.get("rarity", "COMMON")).upper(),
                seats=int(item.get("seats", 1) or 1),
                max_speed=int(item.get("maxSpeed", 100) or 100),
                acceleration=int(item.get("acceleration", 15) or 15),
                braking=int(item.get("braking", 25) or 25),
                grip=int(item.get("grip", 40) or 40),
                emergency=bool(item.get("emergency", False)),
                visual_pass=bool(item.get("visualPass", False)),
            )
        )
    return tuple(specs)


HEIST_VEHICLES: tuple[VehicleSpec, ...] = _load_authored_vehicles()


def _vehicle_radar(v1: VehicleSpec, v2: VehicleSpec | None, accent: str) -> go.Figure:
    cats = ["TOP SPEED", "ACCELERATION", "BRAKING", "GRIP", "CAPACITY"]

    def norm(v: VehicleSpec) -> list[float]:
        return [
            min(100.0, v.max_speed / 3.1),
            min(100.0, v.acceleration / 0.50),
            min(100.0, v.braking / 0.55),
            min(100.0, v.grip / 0.92),
            min(100.0, (v.seats / 12.0) * 100.0),
        ]

    fig = go.Figure()
    vals1 = norm(v1)
    fig.add_trace(
        go.Scatterpolar(
            r=vals1 + [vals1[0]],
            theta=cats + [cats[0]],
            fill="toself",
            name=v1.name,
            line=dict(color=accent, width=3),
            fillcolor="rgba(255, 184, 77, 0.24)",
        )
    )
    if v2 and v2.id != v1.id:
        vals2 = norm(v2)
        fig.add_trace(
            go.Scatterpolar(
                r=vals2 + [vals2[0]],
                theta=cats + [cats[0]],
                fill="toself",
                name=v2.name,
                line=dict(color="#38BDF8", width=3),
                fillcolor="rgba(56, 189, 248, 0.18)",
            )
        )
    fig.update_layout(
        polar=dict(
            bgcolor="rgba(12,16,22,0.7)",
            radialaxis=dict(visible=True, range=[0, 100], showticklabels=False, gridcolor="rgba(255,255,255,0.09)"),
            angularaxis=dict(color="#D8DFE8", tickfont=dict(size=11, color="#F5F3EE")),
        ),
        showlegend=True,
        legend=dict(orientation="h", y=-0.12, x=0.5, xanchor="center", font=dict(color="#F5F3EE", size=12)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=36, r=36, t=24, b=40),
        height=390,
    )
    return fig


def _html(markup: str) -> None:
    st.markdown("".join(line.strip() for line in markup.splitlines()), unsafe_allow_html=True)


def _stat_bar(label: str, val: int, max_val: int, unit: str, color: str) -> str:
    pct = min(100, int((val / max_val) * 100))
    return (
        f'<div style="margin-bottom:10px;">'
        f'<div style="display:flex;justify-content:space-between;font-size:11px;font-weight:800;letter-spacing:.08em;color:#D4DCE6;">'
        f'<span>{label}</span><span style="color:{color};">{val} {unit}</span></div>'
        f'<div class="k-bar-track"><div class="k-bar-fill" style="width:{pct}%;background:{color};"></div></div>'
        f'</div>'
    )


def render_heist_vehicle_showroom(accent: str = "#FFB84D") -> None:
    """Visual showroom & telemetry comparator for Heist City's authored HC_* fleet."""
    fleet = HEIST_VEHICLES
    if not fleet:
        st.info("No authored vehicles loaded.")
        return

    all_classes = sorted({v.category for v in fleet})
    c1, c2, c3 = st.columns([1.4, 1.2, 0.9], gap="medium")
    with c1:
        sel_classes = st.multiselect(
            "Vehicle Class",
            all_classes,
            default=[],
            placeholder=f"All {len(all_classes)} classes ({len(fleet)} authored cars)",
            key="hc_car_classes",
        )
    with c2:
        query = st.text_input("Search Fleet", placeholder="Mustang, Gallardo, Falcon, Bus, Ambulance...", key="hc_car_search")
    with c3:
        st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
        only_vp = st.toggle("Visual Pass Verified Only", value=False, key="hc_car_vp_only")

    filtered = list(fleet)
    if sel_classes:
        filtered = [v for v in filtered if v.category in sel_classes]
    if only_vp:
        filtered = [v for v in filtered if v.visual_pass]
    if query.strip():
        q = query.strip().lower()
        filtered = [v for v in filtered if q in v.name.lower() or q in v.category.lower() or q in v.id.lower()]

    if not filtered:
        st.warning("No vehicles match those filters.")
        return

    # Big Interactive 2-Car Visual Comparator
    names = [f"{v.name} ({v.category})" for v in filtered]
    sel_a, sel_b = st.columns(2, gap="medium")
    with sel_a:
        idx_a = st.selectbox("Primary Vehicle", range(len(filtered)), format_func=lambda i: names[i], key="hc_cmp_a")
    with sel_b:
        default_b = min(1, len(filtered) - 1)
        idx_b = st.selectbox(
            "Compare Against (Optional)",
            [-1] + list(range(len(filtered))),
            index=default_b + 1 if len(filtered) > 1 else 0,
            format_func=lambda i: "— None —" if i == -1 else names[i],
            key="hc_cmp_b",
        )

    v1 = filtered[idx_a]
    v2 = filtered[idx_b] if idx_b >= 0 else None

    left, right = st.columns([1.05, 0.95], gap="large")
    with left:
        rar_col = RARITY_COLORS.get(v1.rarity, accent)
        vp_badge = '<span class="k-chip" style="border-color:#34D399;color:#34D399;">VISUAL PASS</span>' if v1.visual_pass else ""
        emg_badge = '<span class="k-chip" style="border-color:#F45338;color:#F45338;">EMERGENCY SIRENS</span>' if v1.emergency else ""
        _html(
            f"""
            <div class="k-gadget" style="border-top:4px solid {rar_col};">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
                <span style="font-size:11px;font-weight:900;letter-spacing:.14em;color:{rar_col};">{v1.id} &bull; {v1.category.upper()}</span>
                <span class="k-chip" style="color:{rar_col};border-color:{rar_col};">{v1.rarity}</span>
              </div>
              <h3 style="margin:10px 0 8px;font-size:28px;font-weight:950;color:#F5F3EE;line-height:1.1;">{v1.name}</h3>
              <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:18px;">
                <span class="k-chip">{v1.seats} SEATS</span>
                {vp_badge}
                {emg_badge}
              </div>
              {_stat_bar("TOP SPEED", v1.max_speed, 310, "STUDS/S", accent)}
              {_stat_bar("ACCELERATION", v1.acceleration, 50, "ACCEL", "#F45338")}
              {_stat_bar("BRAKING FORCE", v1.braking, 55, "BRK", "#38BDF8")}
              {_stat_bar("TRACTION / GRIP", v1.grip, 92, "GRIP", "#34D399")}
            </div>
            """
        )
    with right:
        st.plotly_chart(_vehicle_radar(v1, v2, accent), width="stretch", config={"displayModeBar": False})

    # Compact Visual Fleet Grid (top 18 matching cards)
    st.markdown(
        f"<div style='font-size:11px;font-weight:850;letter-spacing:.12em;color:#9AA4B2;margin:14px 0 10px;'>SHOWING {min(len(filtered), 18)} OF {len(filtered)} AUTHORED VEHICLES</div>",
        unsafe_allow_html=True,
    )
    cols = st.columns(3, gap="small")
    for idx, v in enumerate(filtered[:18]):
        rc = RARITY_COLORS.get(v.rarity, accent)
        with cols[idx % 3]:
            st.markdown(
                f"""
                <div class="k-op-card" style="--accent:{rc};">
                  <div style="display:flex;justify-content:space-between;align-items:center;font-size:10px;font-weight:850;letter-spacing:.1em;color:{rc};">
                    <span>{v.category.upper()}</span>
                    <span>{v.rarity}</span>
                  </div>
                  <div style="font-size:16px;font-weight:900;color:#F5F3EE;margin:4px 0 8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{v.name}</div>
                  <div style="display:flex;gap:12px;font-size:11px;color:#C6CFD9;font-weight:700;">
                    <span>⚡ {v.max_speed} SPD</span>
                    <span>🛞 {v.grip} GRIP</span>
                    <span>💺 {v.seats}</span>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
