"""Serve card art separately so browsers can load it near the viewport."""
import mimetypes
from pathlib import Path

from streamlit import runtime


def lazy_art_url(path: Path) -> str:
    if not path.is_file():
        return ""
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return runtime.get_instance().media_file_mgr.add(str(path), mime, f"card-art:{path}")
