from __future__ import annotations

import ast
import base64
import binascii
import importlib.util
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MAX_MEDIA_BYTES = int(1.5 * 1024 * 1024)


def fail(message: str) -> None:
    raise RuntimeError(message)


def validate_python() -> int:
    checked = 0
    for path in sorted(ROOT.rglob("*.py")):
        if any(part in {".venv", "__pycache__"} for part in path.parts):
            continue
        try:
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as exc:
            fail(f"Python syntax error in {path.relative_to(ROOT)}: {exc}")
        checked += 1
    return checked


def validate_source_policy() -> None:
    python_files = [
        path
        for path in ROOT.rglob("*.py")
        if path.name != "validate_site.py"
        and not any(part in {".venv", "__pycache__"} for part in path.parts)
    ]
    for path in python_files:
        if "use_container_width" in path.read_text(encoding="utf-8"):
            fail(
                "Deprecated Streamlit width argument remains in "
                f"{path.relative_to(ROOT)}"
            )

    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    if "streamlit-option-menu" in requirements:
        fail("Removed navigation dependency remains in requirements.txt")


def validate_manifest() -> tuple[dict[str, object], ...]:
    path = ROOT / "assets" / "media" / "manifest.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    slots = tuple(payload.get("slots", ()))
    if not slots:
        fail("Media manifest has no slots")

    ids: set[str] = set()
    filenames: set[str] = set()
    for slot in slots:
        slot_id = str(slot.get("id", "")).strip()
        filename = str(slot.get("filename", "")).strip()
        if not slot_id or not filename:
            fail("Every media slot needs a non-empty id and filename")
        if slot_id in ids:
            fail(f"Duplicate media slot id: {slot_id}")
        if filename in filenames:
            fail(f"Duplicate media filename: {filename}")
        if not filename.endswith(".webp"):
            fail(f"Media slot is not WebP: {filename}")
        ids.add(slot_id)
        filenames.add(filename)
    return slots


def decode_media(filename: str) -> bytes | None:
    root = ROOT / "assets" / "media"
    binary = root / filename
    if binary.is_file():
        return binary.read_bytes()

    encoded = root / f"{filename}.b64"
    if encoded.is_file():
        try:
            return base64.b64decode(
                "".join(encoded.read_text(encoding="ascii").split()),
                validate=True,
            )
        except (ValueError, binascii.Error) as exc:
            fail(f"Invalid Base64 media payload {encoded.name}: {exc}")

    parts = sorted(root.glob(f"{filename}.b64.part[0-9][0-9]"))
    if parts:
        joined = "".join(part.read_text(encoding="ascii") for part in parts)
        try:
            return base64.b64decode("".join(joined.split()), validate=True)
        except (ValueError, binascii.Error) as exc:
            fail(f"Invalid Base64 media parts for {filename}: {exc}")
    return None


def validate_media(slots: tuple[dict[str, object], ...]) -> tuple[int, int]:
    present = 0
    missing = 0
    for slot in slots:
        filename = str(slot["filename"])
        payload = decode_media(filename)
        if payload is None:
            missing += 1
            continue
        if len(payload) > MAX_MEDIA_BYTES:
            fail(f"Media exceeds 1.5 MB budget: {filename} ({len(payload)} bytes)")
        if len(payload) < 16 or payload[:4] != b"RIFF" or payload[8:12] != b"WEBP":
            fail(f"Media is not a valid WebP container: {filename}")
        present += 1
    return present, missing


def validate_required_files() -> None:
    required = (
        "app.py",
        "requirements.txt",
        ".streamlit/config.toml",
        "kessoku_site/components.py",
        "kessoku_site/editorial.py",
        "kessoku_site/media.py",
        "kessoku_site/navigation.py",
        "kessoku_site/seo.py",
        "assets/media/manifest.json",
        "docs/KESSOKU_WEBSITE_V2_3_EDITORIAL.md",
        "static/sitemap.xml",
        "static/llms.txt",
        "static/seo/og-kessoku.png",
        "static/seo/kessoku-logo.png",
    )
    for relative in required:
        if not (ROOT / relative).is_file():
            fail(f"Missing required file: {relative}")


def validate_seo() -> int:
    sitemap_path = ROOT / "static" / "sitemap.xml"
    try:
        tree = ET.parse(sitemap_path)
    except ET.ParseError as exc:
        fail(f"Invalid XML in static/sitemap.xml: {exc}")
    root = tree.getroot()
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [el.text.strip() for el in root.findall("sm:url/sm:loc", ns) if el.text and el.text.strip()]
    if not locs:
        fail("static/sitemap.xml contains no <loc> URLs")
    if any("HeistCity_Operations" in loc for loc in locs):
        fail("Private HeistCity_Operations page must not appear in static/sitemap.xml")

    seo_path = ROOT / "kessoku_site" / "seo.py"
    spec = importlib.util.spec_from_file_location("kessoku_seo_standalone", seo_path)
    if spec is None or spec.loader is None:
        fail("Unable to load kessoku_site/seo.py")
    seo_mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = seo_mod
    spec.loader.exec_module(seo_mod)
    PUBLIC_ROUTES = seo_mod.PUBLIC_ROUTES
    canonical_url = seo_mod.canonical_url
    get_page_seo = seo_mod.get_page_seo

    expected_urls = {canonical_url(route) for route in PUBLIC_ROUTES}
    missing_urls = sorted(expected_urls - set(locs))
    if missing_urls:
        fail(f"static/sitemap.xml missing canonical URLs: {missing_urls}")

    for route in PUBLIC_ROUTES:
        seo = get_page_seo(route)
        if not seo.title or not seo.description:
            fail(f"Missing SEO title/description for route: {route}")
        if not seo.canonical_url.startswith("https://"):
            fail(f"Non-HTTPS canonical URL for route {route}: {seo.canonical_url}")
        if "@graph" not in seo.jsonld or not seo.jsonld["@graph"]:
            fail(f"Empty JSON-LD @graph for route: {route}")
        json.dumps(seo.jsonld)

    ops_source = (ROOT / "pages" / "HeistCity_Operations.py").read_text(encoding="utf-8")
    if "inject_noindex_head" not in ops_source:
        fail("pages/HeistCity_Operations.py must call inject_noindex_head")

    return len(locs)


def main() -> int:
    validate_required_files()
    python_files = validate_python()
    validate_source_policy()
    slots = validate_manifest()
    present, missing = validate_media(slots)
    sitemap_urls = validate_seo()
    print(
        "Kessoku validation passed: "
        f"{python_files} Python files, {len(slots)} media slots, "
        f"{present} media assets present, {missing} using fallback, "
        f"{sitemap_urls} sitemap URLs verified."
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as exc:
        print(f"Validation failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
