from __future__ import annotations


THEME_PALETTES = {
    "coral": {
        "accent": "#F45338",
        "name": "Kessoku Coral",
        "glow": "rgba(244, 83, 56, .26)",
        "bg_radial": "rgba(244, 83, 56, .13)",
        "secondary": "#FFB84D",
    },
    "amber": {
        "accent": "#FFB84D",
        "name": "Heist Amber",
        "glow": "rgba(255, 184, 77, .24)",
        "bg_radial": "rgba(255, 184, 77, .11)",
        "secondary": "#F45338",
    },
    "cobalt": {
        "accent": "#38BDF8",
        "name": "Tactical Cobalt",
        "glow": "rgba(56, 189, 248, .24)",
        "bg_radial": "rgba(56, 189, 248, .11)",
        "secondary": "#F45338",
    },
    "crimson": {
        "accent": "#F43F5E",
        "name": "Aura Crimson",
        "glow": "rgba(244, 63, 94, .25)",
        "bg_radial": "rgba(244, 63, 94, .12)",
        "secondary": "#FBBF24",
    },
}


def get_theme_css(theme_key: str = "coral", scanlines: bool = False) -> str:
    palette = THEME_PALETTES.get(theme_key, THEME_PALETTES["coral"])
    accent = palette["accent"]
    glow = palette["glow"]
    bg_radial = palette["bg_radial"]
    secondary = palette["secondary"]

    return f"""<style>
:root {{
  --bg:#0B0E12; --panel:#121820; --panel-2:#171F29; --panel-soft:rgba(255,255,255,.035);
  --text:#F5F3EE; --muted:#9AA4B2; --line:rgba(255,255,255,.10); --line-strong:rgba(255,255,255,.24);
  --coral:#F45338; --amber:#FFB84D; --cyan:#38BDF8; --crimson:#F43F5E;
  --radius:22px; --shadow:0 24px 64px rgba(0,0,0,.42);
  --theme-accent:{accent}; --theme-glow:{glow}; --theme-secondary:{secondary};
}}
html {{ scroll-behavior:smooth; }}
body,.stApp {{
  background:
    radial-gradient(circle at 8% -6%, {bg_radial}, transparent 36rem),
    radial-gradient(circle at 92% 10%, rgba(255,184,77,.07), transparent 34rem),
    linear-gradient(180deg, #0D1117 0%, #090C10 68%, #07090C 100%);
  color:var(--text);
}}
[data-testid="stHeader"]{{background:transparent;}}
[data-testid="stToolbar"],[data-testid="stDecoration"]{{display:none;}}
[data-testid="stSidebar"]{{background:#0C1016; border-right:1px solid var(--line);}}
.block-container{{max-width:100%;padding-top:.7rem;padding-bottom:4.5rem;padding-left:2rem;padding-right:2rem;}}
*{{box-sizing:border-box;}}
::selection{{background:var(--theme-glow);color:#fff;}}
h1,h2,h3,h4,p{{letter-spacing:-.02em;}}
a{{color:inherit;}}

/* Card browser actions */
[class*="st-key-card_inspect_"] button,
[class*="st-key-card_add_"] button {{
  min-height:2.7rem; border-radius:12px; font-weight:800; letter-spacing:.02em;
  transition:transform .18s ease, box-shadow .18s ease, border-color .18s ease;
}}
[class*="st-key-card_inspect_"] button {{
  background:linear-gradient(135deg,#242833,#11151c); color:#f6eee0;
  border:1px solid rgba(255,225,166,.4);
}}
[class*="st-key-card_add_"] button {{
  background:linear-gradient(135deg,#ffe39a,#e6a93e); color:#21180d;
  border:1px solid #ffeab5; box-shadow:0 4px 16px rgba(235,174,71,.22);
}}
[class*="st-key-card_inspect_"] button:hover,
[class*="st-key-card_add_"] button:hover {{
  transform:translateY(-2px); border-color:#fff0c5; box-shadow:0 7px 20px rgba(235,174,71,.35);
}}

/* Sticky Studio Topbar with Official KSSK Logo */
.k-topline{{
  position:sticky; top:.45rem; z-index:50;
  display:flex; justify-content:space-between; align-items:center; gap:1rem;
  padding:.62rem 1.1rem; border:1px solid var(--line); border-radius:20px;
  margin-bottom:1.1rem; background:rgba(11,14,18,.84);
  backdrop-filter:blur(22px); -webkit-backdrop-filter:blur(22px);
  box-shadow:0 14px 40px rgba(0,0,0,.30);
}}
.k-brand{{display:flex;align-items:center;gap:.85rem}}
.k-logo-img{{
  width:42px; height:42px; border-radius:11px; object-fit:cover;
  box-shadow:0 6px 20px rgba(244,83,56,.35), 0 0 0 1px rgba(255,255,255,.16);
}}
.k-word{{font-size:.86rem;letter-spacing:.2em;font-weight:900;color:#F5F3EE;}}
.k-sub{{color:var(--muted);font-size:.60rem;letter-spacing:.12em;margin-top:.12rem;text-transform:uppercase;}}
.k-live{{display:flex;align-items:center;gap:.55rem;color:var(--muted);font-size:.64rem;letter-spacing:.11em;font-weight:700;}}
.k-dot{{width:8px;height:8px;border-radius:99px;background:var(--theme-accent);box-shadow:0 0 16px var(--theme-accent);animation:kPulse 2s infinite}}

/* Bold Game-Studio Hero */
.k-hero{{
  min-height:510px; position:relative; overflow:hidden;
  display:grid; grid-template-columns:1.25fr .75fr; align-items:center; gap:2.5rem;
  border:1px solid rgba(255,255,255,.11); border-radius:28px;
  padding:clamp(2rem,4.2vw,3.8rem);
  background:
    radial-gradient(circle at 74% 48%, color-mix(in srgb, var(--hero-accent, var(--theme-accent)) 24%, transparent), transparent 36rem),
    linear-gradient(115deg, #0D1017 0%, #111520 52%, #19131F 100%);
  isolation:isolate; box-shadow:0 28px 72px rgba(0,0,0,.48); margin-bottom:1.25rem;
}}
.k-hero:before{{
  content:""; position:absolute; inset:0; z-index:-3;
  background-image:linear-gradient(rgba(255,255,255,.03) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.03) 1px,transparent 1px);
  background-size:44px 44px; mask-image:linear-gradient(to bottom,black,transparent 92%);
}}
.k-hero-glow{{
  position:absolute; inset:0; z-index:-2;
  background:radial-gradient(circle at 82% 20%, var(--hero-accent, var(--theme-accent)), transparent 30rem);
  opacity:.17;
}}
.k-hero-bar{{
  display:inline-flex; align-items:center; gap:.55rem;
  color:var(--hero-accent, var(--theme-accent)); font-size:.72rem; font-weight:900;
  letter-spacing:.16em; margin-bottom:1rem; text-transform:uppercase;
}}
.k-hero-bar:before{{
  content:""; width:4px; height:15px; border-radius:2px;
  background:var(--hero-accent, var(--theme-accent));
}}
.k-display{{
  font-size:clamp(3.1rem,6.5vw,6.2rem); line-height:.88; letter-spacing:-.055em;
  margin:0; font-weight:950; color:#F5F3EE;
}}
.k-lede{{
  color:#C8D0DC; font-size:clamp(.98rem,1.35vw,1.18rem); line-height:1.55;
  max-width:56ch; margin:1.15rem 0 0;
}}
.k-hero-badges{{display:flex;flex-wrap:wrap;gap:.6rem;margin-top:1.5rem;}}
.k-badge{{
  padding:.52rem .92rem; border-radius:12px; border:1px solid rgba(255,255,255,.12);
  background:rgba(15,20,27,.72); font-size:.72rem; font-weight:800; letter-spacing:.08em;
  color:#F5F3EE; display:inline-flex; align-items:center; gap:.45rem;
}}
.k-badge strong{{color:var(--hero-accent, var(--theme-accent));}}
.k-cta-row{{display:flex; flex-direction:column; align-items:flex-start; gap:.75rem; margin-top:1.45rem;}}
.k-cta-row > a{{margin-top:0 !important;}}
.k-learn-row{{display:flex; flex-wrap:wrap; gap:.6rem;}}
.k-home-play{{margin-top:1.3rem;}}
.k-community-cta{{
  display:inline-flex; align-items:center; gap:.45rem; padding:13px 22px; border-radius:14px;
  font-weight:950; font-size:13px; letter-spacing:.1em; text-decoration:none !important; color:#0B0E12 !important;
  background:linear-gradient(135deg, var(--hero-accent, #F45338), color-mix(in srgb, var(--hero-accent, #F45338) 70%, #000));
  box-shadow:0 12px 30px color-mix(in srgb, var(--hero-accent, #F45338) 35%, transparent); transition:transform .18s ease;
}}
.k-community-cta:hover, .k-community-cta:focus-visible{{transform:translateY(-2px);}}
.k-learn-link{{
  display:inline-flex; align-items:center; gap:.5rem; padding:12px 20px; border-radius:14px;
  border:1px solid color-mix(in srgb, var(--hero-accent, var(--theme-accent)) 65%, transparent);
  background:rgba(11,14,18,.55); color:#F5F3EE !important; font-weight:900; font-size:13px;
  letter-spacing:.1em; text-decoration:none !important; transition:background .18s ease, transform .18s ease;
}}
.k-learn-link:hover, .k-learn-link:focus-visible{{
  background:color-mix(in srgb, var(--hero-accent, var(--theme-accent)) 22%, rgba(11,14,18,.55));
  transform:translateY(-2px);
}}

/* Big Visual KPI Strip */
.k-kpi-grid{{
  display:grid; grid-template-columns:repeat(4,1fr); gap:.85rem; margin:1rem 0 1.8rem;
}}
.k-kpi{{
  background:linear-gradient(160deg, rgba(255,255,255,.045), rgba(255,255,255,.015));
  border:1px solid var(--line); border-top:3px solid var(--accent, var(--theme-accent));
  border-radius:18px; padding:1.35rem 1.4rem;
  transition:transform .2s ease, border-color .2s ease;
}}
.k-kpi:hover{{transform:translateY(-3px); border-color:var(--accent, var(--theme-accent));}}
.k-kpi-val{{
  font-size:clamp(2.1rem,3.4vw,3.3rem); font-weight:950; line-height:1;
  letter-spacing:-.05em; color:var(--accent, var(--theme-accent));
}}
.k-kpi-lbl{{
  margin-top:.55rem; font-size:.72rem; font-weight:850; letter-spacing:.12em;
  color:#F5F3EE; text-transform:uppercase;
}}
.k-kpi-sub{{margin-top:.28rem; font-size:.76rem; color:var(--muted); line-height:1.4;}}

/* Section Header — Compact & Visual */
.k-sec-head{{
  display:flex; justify-content:space-between; align-items:flex-end; flex-wrap:wrap;
  gap:1rem; margin:2.4rem 0 1.15rem; padding-bottom:.75rem;
  border-bottom:1px solid var(--line);
}}
.k-sec-kicker{{
  display:inline-flex; align-items:center; gap:.5rem;
  font-size:.68rem; font-weight:900; letter-spacing:.15em; color:var(--theme-accent);
  text-transform:uppercase; margin-bottom:.35rem;
}}
.k-sec-kicker:before{{content:""; width:3px; height:12px; background:var(--theme-accent); border-radius:2px;}}
.k-sec-title{{margin:0; font-size:clamp(1.7rem,2.9vw,2.6rem); font-weight:900; letter-spacing:-.04em; color:#F5F3EE;}}
.k-sec-sub{{margin:0; color:var(--muted); font-size:.9rem; max-width:52ch; line-height:1.5;}}

/* Big Interactive Game Portfolio Cards */
.k-game-card{{
  min-height:390px; position:relative; overflow:hidden;
  border:1px solid var(--line); border-radius:24px; padding:1.6rem;
  background:linear-gradient(155deg, var(--soft), rgba(14,19,26,.92) 62%);
  display:flex; flex-direction:column; justify-content:space-between;
  transition:transform .24s ease, border-color .24s ease, box-shadow .24s ease;
}}
.k-game-card:hover{{
  transform:translateY(-6px); border-color:var(--accent);
  box-shadow:0 24px 56px rgba(0,0,0,.45);
}}
.k-game-orb{{
  position:absolute; width:20rem; height:20rem; border-radius:50%;
  right:-6rem; top:-6rem; background:radial-gradient(circle, var(--accent), transparent 68%);
  opacity:.24; filter:blur(10px); pointer-events:none;
}}
.k-game-num{{
  position:absolute; right:1.1rem; bottom:-1.2rem; font-size:9.5rem; font-weight:950;
  line-height:1; color:rgba(255,255,255,.03); pointer-events:none; letter-spacing:-.08em;
}}
.k-game-top{{
  display:flex; justify-content:space-between; align-items:center;
  font-size:.66rem; font-weight:850; letter-spacing:.12em; color:var(--muted); z-index:2;
}}
.k-status-pill{{
  padding:.3rem .65rem; border-radius:99px; font-size:.62rem; font-weight:900;
  letter-spacing:.1em; color:#0B0E12; background:var(--accent);
}}
.k-game-title{{
  margin:.6rem 0 .45rem; font-size:clamp(2.2rem,3.4vw,3.1rem); font-weight:950;
  line-height:.92; letter-spacing:-.055em; color:#F5F3EE; z-index:2;
}}
.k-game-tag{{color:var(--accent); font-size:.82rem; font-weight:800; letter-spacing:.03em; margin-bottom:.65rem;}}
.k-game-copy{{color:#C6CFD9; font-size:.88rem; line-height:1.5; margin:0; max-width:44ch;}}
.k-game-metrics{{
  display:flex; flex-wrap:wrap; gap:.45rem; margin-top:1.1rem; z-index:2;
}}
.k-chip{{
  padding:.34rem .62rem; border-radius:10px; border:1px solid rgba(255,255,255,.12);
  background:rgba(255,255,255,.04); font-size:.66rem; font-weight:800; letter-spacing:.06em; color:#E8EDF3;
}}

/* Visual Gadget Panels & Stat Bars */
.k-gadget{{
  background:linear-gradient(180deg, rgba(255,255,255,.038), rgba(255,255,255,.014));
  border:1px solid var(--line); border-radius:20px; padding:1.35rem 1.45rem;
  box-shadow:0 12px 34px rgba(0,0,0,.22);
}}
.k-accent-card{{
  background:linear-gradient(160deg, rgba(255,255,255,.04), rgba(255,255,255,.012));
  border:1px solid var(--line); border-left:4px solid var(--accent, var(--theme-accent));
  border-radius:16px; padding:1.15rem 1.25rem; height:100%;
}}
.k-bar-track{{
  width:100%; height:9px; border-radius:99px; background:rgba(255,255,255,.08);
  overflow:hidden; margin-top:.35rem;
}}
.k-bar-fill{{
  height:100%; border-radius:99px;
  background:linear-gradient(90deg, var(--accent, var(--theme-accent)), #FFB84D);
}}

/* Operator & Car Showcase Cards */
.k-op-card{{
  background:linear-gradient(160deg, rgba(255,255,255,.045), rgba(14,19,26,.9));
  border:1px solid var(--line); border-top:4px solid var(--accent);
  border-radius:18px; padding:1.1rem 1.15rem; margin-bottom:.75rem;
  transition:transform .18s ease, border-color .18s ease;
}}
.k-op-card:hover{{transform:translateY(-3px); border-color:var(--accent);}}

/* Step Loop Strip */
.k-loop-grid{{display:grid; grid-template-columns:repeat(6,1fr); gap:.65rem; margin:.9rem 0;}}
.k-loop-step{{
  background:rgba(255,255,255,.03); border:1px solid var(--line);
  border-top:3px solid var(--accent, var(--theme-accent)); border-radius:15px;
  padding:.95rem; min-height:118px;
}}
.k-loop-num{{font-size:.66rem; font-weight:900; color:var(--accent, var(--theme-accent)); letter-spacing:.14em;}}
.k-loop-title{{font-size:1.05rem; font-weight:900; color:#F5F3EE; margin:.35rem 0 .25rem;}}
.k-loop-desc{{font-size:.74rem; color:var(--muted); line-height:1.4;}}

/* Breadcrumbs & Semantic Footer */
.k-breadcrumbs{{
  display:flex; align-items:center; flex-wrap:wrap; gap:.45rem;
  margin:0 0 .75rem .15rem; font-size:.72rem; font-weight:750;
  letter-spacing:.1em; text-transform:uppercase; color:var(--muted);
}}
.k-breadcrumbs a{{
  color:#C6CFD9; text-decoration:none; transition:color .15s ease;
}}
.k-breadcrumbs a:hover, .k-breadcrumbs a:focus-visible{{
  color:var(--theme-accent); text-decoration:underline;
}}
.k-breadcrumbs .k-crumb-sep{{ opacity:.45; }}
.k-breadcrumbs [aria-current="page"]{{ color:#F5F3EE; }}

.k-footer{{
  margin-top:3.5rem; padding:2rem 0 .9rem; border-top:1px solid var(--line);
  display:grid; grid-template-columns:minmax(220px,1.25fr) repeat(2,minmax(160px,1fr));
  gap:1.5rem 2rem; align-items:start; color:var(--muted); font-size:.76rem;
}}
.k-footer-brand{{ display:flex; align-items:stretch; gap:.85rem; }}
.k-footer-logo{{ width:84px; height:84px; flex:none; border-radius:18px; }}
.k-footer-brand-text{{ display:flex; flex-direction:column; justify-content:space-between; height:84px; padding:.5rem 0; box-sizing:border-box; }}
.k-footer-brand-row{{ display:flex; align-items:center; gap:.55rem; color:#F5F3EE; letter-spacing:.14em; font-weight:900; }}
.k-footer-desc{{ margin:0; font-size:.78rem; line-height:1.55; color:var(--muted); max-width:38ch; }}
.k-footer-col-title{{
  font-size:.66rem; font-weight:900; letter-spacing:.16em; text-transform:uppercase;
  color:#C6CFD9; margin:0 0 .6rem;
}}
.k-footer-links{{
  list-style:none; margin:0 !important; padding:0 !important; display:flex; flex-wrap:wrap; gap:.45rem 1rem;
}}
.k-footer-links li{{ margin:0 !important; padding:0 !important; }}
.k-footer-links a{{
  color:#9AA4B2; text-decoration:none; font-weight:650; letter-spacing:.04em;
  transition:color .15s ease;
}}
.k-footer-links a:hover, .k-footer-links a:focus-visible{{ color:#F5F3EE; text-decoration:underline; }}
.k-footer-links a[aria-current="page"]{{ color:var(--theme-accent); }}
@media(max-width:760px){{
  .k-footer{{ grid-template-columns:1fr; gap:1.25rem; }}
}}

/* Streamlit Native Overrides */
.stButton>button{{
  min-height:2.85rem; border-radius:14px !important;
  border:1px solid rgba(255,255,255,.16) !important;
  background:rgba(255,255,255,.045) !important; color:#F5F3EE !important;
  font-size:.76rem !important; font-weight:900 !important; letter-spacing:.1em !important;
  transition:all .18s ease !important;
}}
.stButton>button:hover{{
  background:var(--theme-accent) !important; color:#0B0E12 !important;
  border-color:var(--theme-accent) !important; transform:translateY(-2px);
}}
div[data-testid="stTabs"] button[data-baseweb="tab"]{{
  font-weight:850 !important; letter-spacing:.06em !important; font-size:.8rem !important;
}}
div[data-testid="stMetric"]{{
  background:rgba(255,255,255,.03); border:1px solid var(--line);
  border-radius:16px; padding:.9rem 1.05rem;
}}

@keyframes kPulse{{0%,100%{{opacity:.5;transform:scale(1)}}50%{{opacity:1;transform:scale(1.25)}}}}
@media(max-width:980px),(orientation:portrait){{
  .block-container{{padding-left:1rem;padding-right:1rem;}}
  .k-hero{{grid-template-columns:1fr;}}
  .k-kpi-grid{{grid-template-columns:repeat(2,1fr);}}
  .k-loop-grid{{grid-template-columns:repeat(2,1fr);}}
  /* Content columns wrap two-up instead of squeezing side by side */
  [data-testid="stHorizontalBlock"]{{flex-wrap:wrap;row-gap:1rem;}}
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]{{flex:1 1 calc(50% - 1rem) !important;min-width:calc(50% - 1rem) !important;}}
  /* Nav tabs stay in one row and scroll sideways */
  [class*="st-key-main-nav-"] [data-testid="stHorizontalBlock"]{{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;}}
  [class*="st-key-main-nav-"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]{{flex:1 0 auto !important;min-width:8.5rem !important;}}
  [data-testid="stPlotlyChart"],[data-testid="stDataFrame"]{{max-width:100%;overflow-x:auto;}}
}}
@media(max-width:640px){{
  .block-container{{padding-left:.6rem;padding-right:.6rem;}}
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]{{flex-basis:100% !important;min-width:100% !important;}}
  .k-kpi-grid,.k-loop-grid{{grid-template-columns:1fr 1fr;}}
  .k-display{{font-size:clamp(2.2rem,11vw,3.4rem) !important;}}
}}
</style>"""
