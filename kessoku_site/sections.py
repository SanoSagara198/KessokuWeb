"""Collapsible page sections: the subtitle is the toggle, everything below it folds."""
import streamlit as st

SECTION_CSS = """
<style>
[class*="st-key-fold_"] [data-testid="stExpander"] details {border:0; background:transparent;}
[class*="st-key-fold_"] [data-testid="stExpander"] summary {
  padding:.8rem .2rem; border-bottom:1px solid rgba(255,255,255,.1); border-radius:0; background:transparent;
}
[class*="st-key-fold_"] [data-testid="stExpander"] summary p {
  font-size:clamp(1.7rem,2.9vw,2.6rem); font-weight:900; letter-spacing:-.04em; color:#F5F3EE; line-height:1.15;
}
[class*="st-key-fold_"] [data-testid="stExpander"] summary p > span {
  font-size:.7rem; letter-spacing:.16em; color:#9AA4B2;
}
[class*="st-key-fold_"] [data-testid="stExpanderDetails"] {padding:.9rem 0 0;}
[class*="st-key-fold_"] .k-sec-sub {margin:0 0 .4rem;}
</style>
"""


def section(key: str, kicker: str, title: str, subtitle: str = ""):
    """Open a section that starts expanded; use as ``with section(...):``."""
    st.html(SECTION_CSS)
    label = f":small[{kicker}]  \n{title}" if kicker else title
    with st.container(key=f"fold_{key}"):
        fold = st.expander(label, expanded=True, key=f"fold_exp_{key}")
    if subtitle:
        fold.html(f'<p class="k-sec-sub">{subtitle}</p>')
    return fold


def heading(kicker: str, title: str, subtitle: str = "") -> None:
    """A fixed section heading for pages that do not collapse."""
    sub_html = f'<p class="k-sec-sub">{subtitle}</p>' if subtitle else ""
    kick_html = f'<div class="k-sec-kicker">{kicker}</div>' if kicker else ""
    st.html(f'<div class="k-sec-head"><div>{kick_html}<h2 class="k-sec-title">{title}</h2></div>{sub_html}</div>')
