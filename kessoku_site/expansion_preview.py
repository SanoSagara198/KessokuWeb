"""Public, read-only previews for unreleased TCG expansions."""
from datetime import datetime, timezone
import calendar
import html

import streamlit as st

RELEASE_UTC = datetime(2027, 1, 1, tzinfo=timezone.utc)
GAMES = {
    "aura": ("Aura! TCG", "Chi", "#F43F5E"),
    "myths": ("Myths & Legends TCG", "Incas", "#F59E0B"),
}


def countdown_parts(now: datetime, target: datetime = RELEASE_UTC) -> tuple[int, int, int, int, int]:
    """Complete UTC calendar months followed by days, hours, minutes and seconds."""
    now = now.astimezone(timezone.utc)
    if now >= target:
        return (0, 0, 0, 0, 0)
    months = (target.year - now.year) * 12 + target.month - now.month

    def shifted(n: int) -> datetime:
        year, month = divmod(now.year * 12 + now.month - 1 + n, 12)
        month += 1
        return now.replace(year=year, month=month, day=min(now.day, calendar.monthrange(year, month)[1]))

    if shifted(months) > target:
        months -= 1
    seconds = max(0, int((target - shifted(months)).total_seconds()))
    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    return months, days, hours, minutes, seconds


def render_countdown(game: str, surface: str) -> None:
    _, name, accent = GAMES[game]
    node = f"expansion-clock-{game}-{surface}"
    target = RELEASE_UTC.isoformat()
    values = countdown_parts(datetime.now(timezone.utc))
    units = ("Months", "Days", "Hours", "Minutes", "Seconds")
    cells = "".join(
        f'<div><strong data-unit="{i}">{value:02d}</strong><span>{unit}</span></div>'
        for i, (value, unit) in enumerate(zip(values, units))
    )
    st.html(f"""
      <style>
      .expansion-clock {{padding:18px 20px;border:1px solid #ffffff26;border-radius:16px;
        background:linear-gradient(120deg,#161a22,#0b0e12);margin:8px 0 12px;color:#f5f3ee;}}
      .expansion-clock .expansion-clock-title {{font-weight:900;font-size:clamp(16px,2vw,25px);}}
      .expansion-clock .expansion-clock-units {{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px;margin:12px 0;}}
      .expansion-clock .expansion-clock-units div {{text-align:center;background:#ffffff08;border-radius:10px;padding:12px 3px;}}
      .expansion-clock strong {{display:block;font-size:clamp(20px,4vw,42px);font-variant-numeric:tabular-nums;line-height:1.1;}}
      .expansion-clock span {{display:block;font-size:clamp(10px,1.2vw,13px);color:#bdc5d0;}}
      </style>
      <div id="{node}" class="expansion-clock" style="border-top:3px solid {accent}">
        <div class="expansion-clock-title" style="color:{accent}">Next expansion · {name}</div>
        <span>January 1, 2027 · 00:00 UTC</span>
        <div class="expansion-clock-units" role="timer" aria-label="Time until scheduled expansion">{cells}</div>
        <span data-status>All times are UTC.</span>
      </div>
      <script>
      (() => {{
        const root = document.getElementById({node!r});
        if (!root) return;
        if (root._expansionTimer) clearInterval(root._expansionTimer);
        const target = new Date({target!r});
        const shift = (now, months) => {{
          const date = new Date(now);
          const day = date.getUTCDate();
          date.setUTCDate(1);
          date.setUTCMonth(date.getUTCMonth() + months);
          const last = new Date(Date.UTC(date.getUTCFullYear(),date.getUTCMonth()+1,0)).getUTCDate();
          date.setUTCDate(Math.min(day,last));
          return date;
        }};
        const tick = () => {{
          if (!root.isConnected) {{clearInterval(root._expansionTimer);return;}}
          const now = new Date();
          let months = 0, seconds = 0;
          if (now < target) {{
            months = (target.getUTCFullYear()-now.getUTCFullYear())*12+target.getUTCMonth()-now.getUTCMonth();
            if (shift(now,months)>target) months--;
            seconds = Math.max(0,Math.floor((target-shift(now,months))/1000));
          }}
          const values = [months, Math.floor(seconds/86400), Math.floor(seconds%86400/3600), Math.floor(seconds%3600/60), seconds%60];
          values.forEach((v,i)=>{{root.querySelector('[data-unit="'+i+'"]').textContent=String(v).padStart(2,'0');}});
          if (now >= target) {{
            root.querySelector('[data-status]').textContent = 'Scheduled release time reached. Check back for the official release.';
            clearInterval(root._expansionTimer);
          }}
        }};
        root._expansionTimer = setInterval(tick,1000);
        tick();
      }})();
      </script>
    """, unsafe_allow_javascript=True)


def placeholder_pack(name: str, accent: str, brand: str) -> str:
    """A deliberately non-final pack graphic when no official artwork exists."""
    return f"""
    <div role="img" aria-label="{html.escape(name)} preview booster"
      style="width:min(220px,65vw);aspect-ratio:2/3;border:2px solid {accent};
      border-radius:12px;padding:18px;display:flex;flex-direction:column;align-items:center;
      justify-content:space-between;text-align:center;background:linear-gradient(135deg,#0b0e12,{accent}66,#0b0e12);
      box-shadow:0 12px 30px #0009;color:white;">
      <b>{html.escape(brand)}</b><strong style="font-size:36px">{html.escape(name.upper())}</strong>
      <span>PREVIEW BOOSTER<br>Artwork pending</span>
    </div>"""


def render_preview_teaser(game: str) -> None:
    render_countdown(game, "landing")
    with st.expander("Preview the next expansion cards"):
        st.write("Explore upcoming cards and test-open expansion boosters before release. Card artwork and balance are not final.")
        if st.button("Open upcoming cards preview", key=f"open-preview-{game}", type="primary", width="stretch"):
            st.query_params["preview"] = game
            st.rerun()


def render_preview_page(game: str) -> None:
    title, _, _ = GAMES[game]
    if st.button(f"← Back to {title}", key=f"close-preview-{game}"):
        st.query_params.pop("preview", None)
        st.rerun()
    st.title(f"{title} — Upcoming Cards")
    render_countdown(game, "preview")
    st.caption("Preview only · No cards are added to your collection or decks. Artwork and balance may change.")
    if game == "aura":
        from kessoku_site.aura_tcg import render_aura_tcg
        render_aura_tcg(preview=True)
    else:
        from kessoku_site.myth_tcg import render_myth_tcg_viewer
        render_myth_tcg_viewer(preview=True)
