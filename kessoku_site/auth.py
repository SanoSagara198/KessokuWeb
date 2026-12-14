from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

import streamlit as st

from kessoku_site.roblox_api import _get_secrets

VALID_RETURN_VIEWS = {"Home", "Revenants", "Heist City", "Aura TCG", "Myths & Legends", "Privacy", "Terms"}


def get_oauth_config() -> dict[str, str]:
    """Retrieve OAuth 2.0 client config."""
    sec = _get_secrets()
    return {
        "client_id": sec.get("roblox_client_id", "4804387660956036838"),
        "client_secret": sec.get("roblox_client_secret", ""),
        "redirect_uri": sec.get("roblox_redirect_uri", "https://k-games.streamlit.app/"),
    }


def get_roblox_auth_url(return_view: str | None = None, redirect_uri: str | None = None, companion: bool = False) -> str:
    """Generate the Roblox OAuth 2.0 authorization URL, preserving the visited page in state.

    ``companion`` marks a sign-in started from a Companion section, so the return scrolls back to it.
    """
    cfg = get_oauth_config()
    if not cfg["client_id"]:
        return ""
    target_redirect = redirect_uri or cfg["redirect_uri"]
    safe_view = return_view if return_view in VALID_RETURN_VIEWS else "Home"
    state_token = f"kessoku_auth|{safe_view}" + ("|companion" if companion else "")
    params = {
        "client_id": cfg["client_id"],
        "response_type": "code",
        "redirect_uri": target_redirect,
        "scope": "openid profile",
        "state": state_token,
    }
    return f"https://apis.roblox.com/oauth/v1/authorize?{urllib.parse.urlencode(params)}"


def exchange_code_for_token(code: str, redirect_uri: str | None = None) -> dict[str, Any] | None:
    """Exchange authorization code for an OAuth 2.0 access token."""
    cfg = get_oauth_config()
    target_redirect = redirect_uri or cfg["redirect_uri"]
    token_url = "https://apis.roblox.com/oauth/v1/token"

    payload = {
        "client_id": cfg["client_id"],
        "client_secret": cfg["client_secret"],
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": target_redirect,
    }
    data = urllib.parse.urlencode(payload).encode("utf-8")
    req = urllib.request.Request(
        token_url,
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")[:240]
        st.session_state["auth_error"] = f"Roblox OAuth token exchange failed (HTTP {e.code}): {body}"
        return None
    except Exception as e:
        st.session_state["auth_error"] = f"Roblox OAuth connection failed: {e}"
        return None


def fetch_roblox_userinfo(access_token: str) -> dict[str, Any] | None:
    """Fetch authenticated Roblox user details from userinfo endpoint."""
    userinfo_url = "https://apis.roblox.com/oauth/v1/userinfo"
    req = urllib.request.Request(
        userinfo_url,
        headers={"Authorization": f"Bearer {access_token}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        st.session_state["auth_error"] = f"Could not fetch Roblox user profile: {e}"
        return None


@st.cache_data(ttl=600, show_spinner=False)
def fetch_avatar_headshot(user_id: str | int) -> str | None:
    """Fetch public avatar circular headshot URL from Roblox Thumbnails API."""
    url = (
        f"https://thumbnails.roblox.com/v1/users/avatar-headshot"
        f"?userIds={user_id}&size=150x150&format=Png&isCircular=true"
    )
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            items = data.get("data", [])
            if items and items[0].get("state") == "Completed":
                return items[0].get("imageUrl")
    except Exception:
        pass
    return None


def handle_oauth_flow() -> None:
    """Inspect query parameters and handle OAuth 2.0 callback, restoring the origin game page."""
    if "roblox_user" not in st.session_state:
        st.session_state["roblox_user"] = None

    err_param = st.query_params.get("error")
    if err_param:
        desc = st.query_params.get("error_description", err_param)
        st.session_state["auth_error"] = f"Roblox authorization declined or failed: {desc}"
        for k in ("error", "error_description", "state"):
            if k in st.query_params:
                del st.query_params[k]
        st.rerun()

    code = st.query_params.get("code")
    if code:
        raw_state = str(st.query_params.get("state", ""))
        return_view = None
        to_companion = False
        if raw_state.startswith("kessoku_auth|"):
            candidate, _, target = raw_state.split("|", 1)[1].partition("|")
            if candidate in VALID_RETURN_VIEWS:
                return_view = candidate
                to_companion = target == "companion"

        token_resp = exchange_code_for_token(code)
        if token_resp and "access_token" in token_resp:
            info = fetch_roblox_userinfo(token_resp["access_token"])
            if info:
                user_id = str(info.get("sub", "")).strip()
                avatar_url = fetch_avatar_headshot(user_id) or info.get("picture")
                st.session_state["roblox_user"] = {
                    "user_id": user_id,
                    "username": info.get("preferred_username", "Robloxian"),
                    "display_name": info.get("name", "Robloxian"),
                    "avatar_url": avatar_url,
                    "is_demo": False,
                }
                st.session_state.pop("auth_error", None)
                st.session_state.pop("kessoku_player_cache", None)

        if "code" in st.query_params:
            del st.query_params["code"]
        if "state" in st.query_params:
            del st.query_params["state"]
        if return_view:
            st.query_params["view"] = return_view
            st.session_state["_nav_sync_target"] = return_view
        if to_companion:
            st.session_state["_jump_companion"] = True
        st.rerun()


# --------------------------------------------------------------------------- persistent sign-in
# With an [auth] block in the secrets, Streamlit's st.login keeps the player signed in with a
# 30-day cookie, in the same tab. Without it, the query-parameter flow above stays in charge.

PROVIDER = "roblox"
RETURN_COOKIE = "kk_return"


def persistent_login_enabled() -> bool:
    try:
        # What st.login imports: Authlib and httpx. Without both it answers with a server error.
        from authlib.integrations import starlette_client  # noqa: F401

        auth = st.secrets["auth"]
        provider = auth[PROVIDER]
        redirect = str(auth["redirect_uri"])
        cookie_secret = str(auth["cookie_secret"])
        values = [str(provider[k]).strip() for k in ("client_id", "client_secret", "server_metadata_url")]
        # Unfilled "<...>" examples are public, so a placeholder cookie secret would let anyone
        # forge a signed-in cookie. Treat any placeholder as "not configured".
        return (
            redirect.endswith("/oauth2callback")
            and len(cookie_secret) >= 32
            and all(value and not value.startswith("<") for value in [cookie_secret, *values])
        )
    except Exception:
        return False


def login_button(label: str, key: str) -> None:
    """Start the persistent sign-in. ``key`` must begin with ``login_`` (see return_page_script)."""
    if st.button(label, key=key, width="stretch"):
        st.login(PROVIDER)


def sync_persistent_session() -> None:
    """Mirror the st.login cookie into the session state the pages read."""
    if not persistent_login_enabled():
        return
    user = st.session_state.get("roblox_user")
    signed_in = bool(st.user.get("is_logged_in")) and st.user.get("provider") == PROVIDER
    user_id = str(st.user.get("sub") or "").strip() if signed_in else ""
    if not user_id:
        if user and user.get("persistent"):
            st.session_state["roblox_user"] = None
            st.session_state.pop("kessoku_player_cache", None)
        return
    if user and user.get("user_id") == user_id:
        return
    st.session_state["roblox_user"] = {
        "user_id": user_id,
        "username": st.user.get("preferred_username") or "Robloxian",
        "display_name": st.user.get("name") or "Robloxian",
        "avatar_url": fetch_avatar_headshot(user_id) or st.user.get("picture"),
        "is_demo": False,
        "persistent": True,
    }
    st.session_state.pop("kessoku_player_cache", None)


def restore_return_page() -> None:
    """st.login and st.logout come back to "/": reopen the page the player left from."""
    if st.session_state.get("_return_checked"):
        return
    st.session_state["_return_checked"] = True
    if st.query_params.get("view") or st.query_params.get("code"):
        return
    raw = st.context.cookies.get(RETURN_COOKIE)
    if not raw:
        return
    view, _, mode = urllib.parse.unquote(raw).partition("|")
    if view in VALID_RETURN_VIEWS:
        st.query_params["view"] = view
        if mode == "companion":
            st.session_state["_jump_companion"] = True
    st.session_state["_clear_return"] = True


def return_page_script() -> None:
    """Note the current page in a short-lived cookie when a sign-in or sign-out button is clicked.

    Written in the browser on the click itself, so it cannot lose the race against the redirect.
    """
    if not persistent_login_enabled():
        return
    clear = f"document.cookie = '{RETURN_COOKIE}=; Max-Age=0; Path=/';" if st.session_state.pop("_clear_return", False) else ""
    st.html(
        "<script>(() => {" + clear + """
          if (window.__kkReturn) return;
          window.__kkReturn = true;
          document.addEventListener('click', event => {
            const hit = event.target.closest('[class*="st-key-login_"], .st-key-header_logout, .st-key-kc_hero_logout, [class*="st-key-logout_heist"]');
            if (!hit) return;
            const view = new URLSearchParams(location.search).get('view') || 'Home';
            const mode = hit.className.includes('st-key-login_companion') ? 'companion' : '';
            document.cookie = '""" + RETURN_COOKIE + """=' + encodeURIComponent(view + '|' + mode)
              + '; Max-Age=600; Path=/; SameSite=Lax' + (location.protocol === 'https:' ? '; Secure' : '');
          }, true);
        })();</script>""",
        unsafe_allow_javascript=True,
    )


def login_as_demo(rerun: bool = True) -> None:
    """Sign in as verified developer demo account (User 2725352577, read-only for DataStore writes)."""
    user_id = "2725352577"
    avatar = fetch_avatar_headshot(user_id)
    st.session_state["roblox_user"] = {
        "user_id": user_id,
        "username": "KessokuDev",
        "display_name": "Kessoku Lead",
        "avatar_url": avatar,
        "is_demo": True,
    }
    st.session_state.pop("auth_error", None)
    st.session_state.pop("kessoku_player_cache", None)
    if rerun:
        st.rerun()


def logout_user() -> None:
    """Clear user session and cached player profiles (and the sign-in cookie, if there is one)."""
    persistent = bool((st.session_state.get("roblox_user") or {}).get("persistent"))
    st.session_state["roblox_user"] = None
    st.session_state.pop("kessoku_player_cache", None)
    st.session_state.pop("auth_error", None)
    if persistent:
        st.logout()
        st.stop()
    st.rerun()
