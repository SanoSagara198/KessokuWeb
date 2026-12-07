from __future__ import annotations


THEME_PALETTES = {
    "cyan": {"accent": "#76f3ff", "name": "Tactical Cyan", "glow": "rgba(118,243,255,.22)", "bg_radial": "rgba(118,243,255,.10)"},
    "amber": {"accent": "#ffb84d", "name": "Cyber Amber", "glow": "rgba(255,184,77,.22)", "bg_radial": "rgba(255,184,77,.10)"},
    "titanium": {"accent": "#f4f2eb", "name": "Studio Titanium", "glow": "rgba(244,242,235,.18)", "bg_radial": "rgba(244,242,235,.08)"},
    "crimson": {"accent": "#ff5252", "name": "Crimson Protocol", "glow": "rgba(255,82,82,.25)", "bg_radial": "rgba(255,82,82,.12)"},
}


def get_theme_css(theme_key: str = "cyan", scanlines: bool = False) -> str:
    palette = THEME_PALETTES.get(theme_key, THEME_PALETTES["cyan"])
    accent = palette["accent"]
    glow = palette["glow"]
    bg_radial = palette["bg_radial"]

    scanlines_css = ""
    if scanlines:
        scanlines_css = r"""
        .stApp:after {
            content: "";
            position: fixed;
            inset: 0;
            z-index: 9998;
            pointer-events: none;
            background: linear-gradient(rgba(18, 16, 16, 0) 50%, rgba(0, 0, 0, 0.28) 50%), linear-gradient(90deg, rgba(255, 0, 0, 0.02), rgba(0, 255, 0, 0.01), rgba(0, 0, 255, 0.02));
            background-size: 100% 3px, 6px 100%;
            opacity: 0.85;
        }
        """

    return f"""<style>
:root {{
  --bg:#060709; --panel:#0d1014; --panel-2:#12171d; --text:#f4f2eb; --muted:#9ea4ad;
  --line:rgba(255,255,255,.11); --line-strong:rgba(255,255,255,.28); --cyan:#76f3ff;
  --amber:#ffb84d; --radius:20px; --shadow:0 30px 80px rgba(0,0,0,.36);
  --theme-accent:{accent}; --theme-glow:{glow};
}}
html {{ scroll-behavior:smooth; }}
body,.stApp {{
  background:radial-gradient(circle at 12% -8%,{bg_radial},transparent 32rem),radial-gradient(circle at 94% 16%,rgba(255,184,77,.09),transparent 38rem),linear-gradient(180deg,#07080a,#050608 72%);
  color:var(--text);
}}
.stApp:before {{
  content:""; position:fixed; inset:0; pointer-events:none; opacity:.23;
  background-image:radial-gradient(rgba(255,255,255,.07) .65px,transparent .65px);
  background-size:7px 7px; mask-image:linear-gradient(to bottom,black,transparent 82%);
}}
{scanlines_css}
[data-testid="stHeader"]{{background:transparent;}} [data-testid="stToolbar"],[data-testid="stDecoration"]{{display:none;}} [data-testid="stSidebar"]{{background:#090b0e;}}
.block-container{{max-width:1480px;padding-top:.65rem;padding-bottom:5rem;}} *{{box-sizing:border-box;}} ::selection{{background:var(--theme-glow);color:white;}} h1,h2,h3,h4,p{{letter-spacing:-.02em;}} a{{color:inherit;}}

.k-topline{{position:sticky;top:.45rem;z-index:50;display:flex;justify-content:space-between;align-items:center;gap:1rem;padding:.75rem 1rem;border:1px solid var(--line);border-radius:999px;margin-bottom:1rem;background:rgba(7,8,10,.72);backdrop-filter:blur(22px);box-shadow:0 12px 40px rgba(0,0,0,.22);}}
.k-brand{{display:flex;align-items:center;gap:.85rem}}
.k-logo{{height:42px;width:auto;display:block}}
.k-mark{{width:34px;height:34px;border:1px solid rgba(255,255,255,.72);transform:rotate(45deg);display:grid;place-items:center}}
.k-mark span{{transform:rotate(-45deg);font-weight:900;color:var(--theme-accent);}}
.k-word{{font-size:.78rem;letter-spacing:.22em;font-weight:900}}
.k-sub{{color:var(--muted);font-size:.58rem;letter-spacing:.11em;margin-top:.18rem}}
.k-live{{display:flex;align-items:center;gap:.55rem;color:var(--muted);font-size:.64rem;letter-spacing:.1em}}
.k-dot{{width:7px;height:7px;border-radius:99px;background:var(--theme-accent);box-shadow:0 0 18px var(--theme-accent);animation:kPulse 2s infinite}}

.k-hud-toolbar {{
  display: flex;
  align-items: center;
  gap: .5rem;
  padding: .35rem .75rem;
  border: 1px solid rgba(255,255,255,.09);
  border-radius: 999px;
  background: rgba(10,13,17,.65);
  font-size: .62rem;
  letter-spacing: .08em;
}}

.k-hero{{min-height:min(82vh,800px);position:relative;overflow:hidden;display:grid;grid-template-columns:1.16fr .84fr;align-items:end;gap:3rem;border:1px solid var(--line);border-radius:28px;padding:clamp(1.5rem,5vw,5.4rem);background:linear-gradient(140deg,rgba(255,255,255,.07),rgba(255,255,255,.012));isolation:isolate;box-shadow:var(--shadow)}}
.k-hero:before{{content:"";position:absolute;inset:0;z-index:-3;background-image:linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px);background-size:46px 46px;mask-image:linear-gradient(to bottom,black,transparent 90%)}}
.k-hero-noise{{position:absolute;inset:0;z-index:-2;background:radial-gradient(circle at 78% 22%,var(--hero-accent, var(--theme-accent)),transparent 28rem);opacity:.13}}
.k-orbit{{position:absolute;width:42rem;height:42rem;border:1px solid rgba(255,255,255,.12);border-radius:50%;right:-14rem;top:-14rem;animation:kRotate 30s linear infinite;z-index:-1}}
.k-orbit:after{{content:"";position:absolute;width:10px;height:10px;border-radius:50%;background:var(--hero-accent, var(--theme-accent));top:50%;left:-5px;box-shadow:0 0 25px var(--hero-accent, var(--theme-accent))}}
.k-crosshair{{position:absolute;right:15%;bottom:24%;width:160px;height:160px;border:1px solid rgba(255,255,255,.08);border-radius:50%;z-index:-1}}
.k-crosshair:before,.k-crosshair:after{{content:"";position:absolute;background:rgba(255,255,255,.08)}}
.k-crosshair:before{{width:1px;height:220px;left:50%;top:-30px}}
.k-crosshair:after{{height:1px;width:220px;top:50%;left:-30px}}

.k-eyebrow{{color:var(--hero-accent, var(--theme-accent));font-size:.72rem;font-weight:850;letter-spacing:.17em;margin-bottom:1.2rem}}
.k-display{{font-size:clamp(4rem,9vw,9.5rem);line-height:.77;letter-spacing:-.09em;margin:0;font-weight:950;max-width:9ch}}
.k-lede{{color:#ccd0d6;font-size:clamp(1rem,1.6vw,1.3rem);line-height:1.68;max-width:68ch;margin:1.7rem 0 0}}
.k-hero-side{{align-self:stretch;display:flex;flex-direction:column;justify-content:space-between}}
.k-hero-code{{color:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.69rem;letter-spacing:.07em;line-height:1.8;text-align:right}}
.k-signal{{border:1px solid var(--line);background:rgba(0,0,0,.24);backdrop-filter:blur(18px);padding:1rem;border-radius:16px}}
.k-signal-line{{height:1px;background:linear-gradient(90deg,transparent,var(--hero-accent, var(--theme-accent)),transparent);animation:kSweep 3.2s ease-in-out infinite}}
.k-signal-label{{display:flex;justify-content:space-between;gap:1rem;margin-top:.75rem;color:var(--muted);font-size:.62rem;letter-spacing:.1em}}

.k-section{{padding:clamp(4.5rem,9vw,9rem) 0 1.25rem}}
.k-section-head{{display:grid;grid-template-columns:1.08fr .92fr;gap:4rem;align-items:end;margin-bottom:2rem}}
.k-kicker{{color:var(--muted);font-size:.66rem;letter-spacing:.14em;margin-bottom:.7rem}}
.k-title{{margin:0;font-size:clamp(2.5rem,5vw,5.8rem);line-height:.9;letter-spacing:-.07em;max-width:13ch}}
.k-copy{{color:var(--muted);line-height:1.78;max-width:64ch;margin:0}}

.k-stat-strip{{display:grid;grid-template-columns:repeat(4,1fr);border:1px solid var(--line);border-radius:var(--radius);overflow:hidden;background:rgba(255,255,255,.018)}}
.k-stat{{padding:1.3rem;min-height:150px;border-right:1px solid var(--line)}}
.k-stat:last-child{{border-right:0}}
.k-stat-value{{color:var(--accent);font-size:clamp(2rem,4vw,4.4rem);line-height:.9;font-weight:900;letter-spacing:-.07em}}
.k-stat-label{{margin-top:1rem;font-size:.66rem;letter-spacing:.12em}}
.k-stat-copy{{color:var(--muted);font-size:.78rem;line-height:1.55;margin-top:.5rem}}

.k-game-card{{min-height:600px;position:relative;overflow:hidden;border:1px solid var(--line);border-radius:var(--radius);padding:1.5rem;background:linear-gradient(155deg,var(--soft),rgba(255,255,255,.015) 60%);transition:transform .25s ease,border-color .25s ease,box-shadow .25s ease}}
.k-game-card:hover{{transform:translateY(-7px);border-color:var(--accent);box-shadow:0 28px 70px rgba(0,0,0,.36)}}
.k-game-grid{{position:absolute;inset:0;opacity:.48;background-image:linear-gradient(rgba(255,255,255,.04) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.04) 1px,transparent 1px);background-size:31px 31px;transform:perspective(500px) rotateX(58deg) scale(1.6) translateY(18%);transform-origin:bottom}}
.k-game-art{{position:absolute;width:27rem;height:27rem;border-radius:50%;right:-8rem;top:-8rem;background:radial-gradient(circle,var(--accent),transparent 68%);filter:blur(12px);opacity:.3}}
.k-card-index{{position:absolute;right:1rem;bottom:-1.1rem;font-size:15rem;line-height:1;font-weight:950;color:rgba(255,255,255,.025);letter-spacing:-.1em}}
.k-card-top{{display:flex;justify-content:space-between;position:relative;z-index:2;color:var(--muted);font-size:.65rem;letter-spacing:.11em}}
.k-card-body{{position:absolute;left:1.5rem;right:1.5rem;bottom:1.5rem;z-index:2}}
.k-card-title{{margin:0;font-size:clamp(3.3rem,6vw,7rem);line-height:.77;letter-spacing:-.085em;max-width:7ch}}
.k-card-copy{{color:#c8ccd2;line-height:1.62;max-width:57ch}}
.k-tags{{display:flex;flex-wrap:wrap;gap:.45rem;margin-top:1rem}}
.k-tag{{padding:.38rem .56rem;border:1px solid var(--line);border-radius:99px;font-size:.58rem;letter-spacing:.09em}}

.k-feature-grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:1rem}}
.k-feature{{min-height:245px;border:1px solid var(--line);border-radius:17px;padding:1.3rem;background:linear-gradient(180deg,rgba(255,255,255,.038),rgba(255,255,255,.012));transition:transform .2s ease,border-color .2s ease}}
.k-feature:hover{{transform:translateY(-4px);border-color:var(--accent)}}
.k-feature-num{{color:var(--accent);font-family:ui-monospace,monospace;font-size:.64rem;letter-spacing:.1em}}
.k-feature h3{{margin:4.2rem 0 .75rem;font-size:1.38rem}}
.k-feature p{{color:var(--muted);line-height:1.68;margin:0}}

.k-editorial{{border:1px solid var(--line);border-radius:var(--radius);padding:clamp(1.4rem,3vw,2.5rem);background:linear-gradient(145deg,rgba(255,255,255,.045),rgba(255,255,255,.012));min-height:100%}}
.k-editorial-code{{color:var(--accent);font-size:.64rem;letter-spacing:.13em}}
.k-editorial h3{{font-size:clamp(2rem,4vw,4rem);line-height:.92;letter-spacing:-.06em;margin:1.1rem 0}}
.k-editorial p{{color:#c9cdd3;line-height:1.75}}
.k-editorial ul{{padding-left:1.1rem;color:var(--muted);line-height:1.8}}

.k-mode-panel{{border:1px solid var(--line);border-radius:var(--radius);padding:clamp(1.4rem,3vw,2.4rem);background:linear-gradient(145deg,rgba(255,255,255,.048),rgba(255,255,255,.012));box-shadow:0 24px 60px rgba(0,0,0,.2)}}
.k-mode-label{{color:var(--accent);font-size:.64rem;letter-spacing:.13em}}
.k-mode-title{{font-size:clamp(2.6rem,5vw,5.5rem);line-height:.84;letter-spacing:-.075em;margin:.9rem 0 1.1rem}}
.k-mode-fantasy{{font-size:1.12rem;line-height:1.65;color:#f0eee8;border-left:2px solid var(--accent);padding-left:1rem;margin:1.2rem 0}}
.k-mode-copy{{color:#c8ccd2;line-height:1.74;max-width:75ch}}
.k-objective{{margin:1.2rem 0;padding:1rem;border:1px solid var(--line);border-radius:14px;color:#d9dce1;line-height:1.65;background:rgba(0,0,0,.18)}}
.k-objective span{{display:block;color:var(--accent);font-size:.6rem;letter-spacing:.12em;margin-bottom:.45rem}}
.k-facts{{display:grid;grid-template-columns:repeat(4,1fr);gap:.65rem;margin-top:1.4rem}}
.k-fact{{border-top:1px solid var(--line-strong);padding-top:.65rem;color:var(--muted);font-size:.69rem;letter-spacing:.06em}}

.k-beat-grid{{display:grid;grid-template-columns:repeat(5,1fr);gap:.7rem}}
.k-beat{{position:relative;min-height:235px;padding:1.1rem;border:1px solid var(--line);border-radius:15px;background:rgba(255,255,255,.018)}}
.k-beat:before{{content:"";position:absolute;top:-1px;left:1.1rem;right:1.1rem;height:2px;background:linear-gradient(90deg,var(--accent),transparent)}}
.k-beat-code{{color:var(--accent);font-size:.61rem;letter-spacing:.1em}}
.k-beat h4{{font-size:1.15rem;margin:3rem 0 .7rem}}
.k-beat p{{color:var(--muted);line-height:1.62;font-size:.82rem}}
.k-expander-copy{{color:#c8ccd2;line-height:1.75;border-left:2px solid var(--accent);padding-left:1rem;margin-bottom:1rem}}
.k-mini-rule{{border:1px solid var(--line);border-radius:12px;padding:.9rem;margin-bottom:.65rem;color:#d9dce1;font-size:.82rem}}
.k-mini-rule span{{display:block;color:var(--muted);font-size:.56rem;letter-spacing:.1em;margin-bottom:.35rem}}

.k-manifesto{{border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:clamp(2rem,5vw,5rem) 0;font-size:clamp(2rem,5vw,6rem);line-height:.95;font-weight:850;letter-spacing:-.065em}}
.k-manifesto em{{color:var(--theme-accent);font-style:normal}}
.k-roadmap{{border-top:1px solid var(--line)}}
.k-road{{display:grid;grid-template-columns:90px 1fr 140px;gap:1rem;align-items:center;border-bottom:1px solid var(--line);padding:1.08rem 0}}
.k-road-num{{color:var(--accent);font-family:ui-monospace,monospace}}
.k-road-title{{font-weight:760}}
.k-road-state{{color:var(--muted);font-size:.62rem;letter-spacing:.1em;text-align:right}}

.k-update{{min-height:210px;padding:1.2rem;border:1px solid var(--line);border-radius:16px;background:linear-gradient(180deg,rgba(255,255,255,.032),rgba(255,255,255,.012))}}
.k-update-meta{{display:flex;justify-content:space-between;color:var(--muted);font-size:.59rem;letter-spacing:.1em}}
.k-update h4{{font-size:1.25rem;margin:3.1rem 0 .7rem}}
.k-update p{{color:var(--muted);line-height:1.62;margin:0;font-size:.84rem}}
.k-footer{{margin-top:8rem;border-top:1px solid var(--line);padding:1.4rem 0;display:flex;justify-content:space-between;color:var(--muted);font-size:.62rem;letter-spacing:.1em}}

.stButton>button,[data-testid="stBaseButton-secondary"]{{border-radius:999px!important;border:1px solid var(--line)!important;background:rgba(255,255,255,.035)!important;color:var(--text)!important;min-height:2.8rem;font-weight:800;letter-spacing:.07em;transition:.2s ease}}
.stButton>button:hover{{border-color:var(--line-strong)!important;transform:translateY(-1px);background:rgba(255,255,255,.08)!important}}
[data-testid="stSegmentedControl"]{{background:transparent}}
div[data-testid="stExpander"]{{border:1px solid var(--line);border-radius:14px;background:rgba(255,255,255,.015)}}
div[data-testid="stMetric"]{{background:linear-gradient(180deg,rgba(255,255,255,.035),rgba(255,255,255,.012));border-color:var(--line)!important;border-radius:16px;padding:1rem}}

@keyframes kPulse{{0%,100%{{opacity:.5;transform:scale(.9)}}50%{{opacity:1;transform:scale(1.2)}}}}
@keyframes kRotate{{to{{transform:rotate(360deg)}}}}
@keyframes kSweep{{0%,100%{{transform:translateX(-35%);opacity:.25}}50%{{transform:translateX(35%);opacity:1}}}}

@media(prefers-reduced-motion:reduce){{*,*:before,*:after{{animation-duration:.001ms!important;animation-iteration-count:1!important;scroll-behavior:auto!important;transition:none!important}}}}
@media(max-width:1050px){{.k-stat-strip{{grid-template-columns:1fr 1fr}}.k-stat:nth-child(2){{border-right:0}}.k-stat:nth-child(-n+2){{border-bottom:1px solid var(--line)}}.k-beat-grid{{grid-template-columns:1fr 1fr}}.k-feature-grid{{grid-template-columns:1fr 1fr}}}}
@media(max-width:900px){{.block-container{{padding-left:1rem;padding-right:1rem}}.k-hero{{grid-template-columns:1fr;min-height:700px}}.k-hero-side{{min-height:160px}}.k-hero-code{{text-align:left}}.k-section-head{{grid-template-columns:1fr;gap:1.5rem}}.k-facts{{grid-template-columns:1fr 1fr}}.k-game-card{{min-height:520px}}.k-card-index{{font-size:10rem}}.k-beat-grid{{grid-template-columns:1fr 1fr}}.k-feature-grid{{grid-template-columns:1fr}}}}
@media(max-width:560px){{.k-display{{font-size:3.8rem}}.k-live{{display:none}}.k-topline{{top:.25rem}}.k-stat-strip,.k-beat-grid{{grid-template-columns:1fr}}.k-stat{{border-right:0;border-bottom:1px solid var(--line)}}.k-stat:last-child{{border-bottom:0}}.k-facts{{grid-template-columns:1fr}}.k-road{{grid-template-columns:50px 1fr}}.k-road-state{{display:none}}.k-footer{{flex-direction:column;gap:.7rem}}.k-signal-label{{flex-direction:column}}.k-title{{font-size:2.8rem}}}}
</style>
"""


CSS = get_theme_css()

