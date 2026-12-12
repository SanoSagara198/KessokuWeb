"""Difference matting: recover a transparent cut-out from a white-backdrop and a
black-backdrop shot of the same Studio frame."""
from __future__ import annotations

import numpy as np
from PIL import Image

# Region of the Studio window that holds the 3D viewport subject area (window pixels).
# The stage frames each subject inside the central part of the viewport; this box (80% x 84%)
# leaves out the view-selector cube and plugin toasts docked in the corners.
VIEWPORT = (3, 97, 1549, 960)


def subject_box(win_size: tuple[int, int]) -> tuple[int, int, int, int]:
    x0, y0, x1, y1 = VIEWPORT
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hw, hh = (x1 - x0) * 0.40, (y1 - y0) * 0.42
    return int(cx - hw), int(cy - hh), int(cx + hw), int(cy + hh)


def matte(white: Image.Image, black: Image.Image, pad: int = 24) -> Image.Image:
    box = subject_box(white.size)
    return matte_crops(white.crop(box), black.crop(box), pad)


def matte_crops(white: Image.Image, black: Image.Image, pad: int = 24) -> Image.Image:
    w = np.asarray(white, dtype=np.float32)
    b = np.asarray(black, dtype=np.float32)
    # Backdrop levels as rendered (tone mapping keeps "white" below 255).
    edge = np.concatenate([w[:4].reshape(-1, 3), w[-4:].reshape(-1, 3), w[:, :4].reshape(-1, 3), w[:, -4:].reshape(-1, 3)])
    edge_b = np.concatenate([b[:4].reshape(-1, 3), b[-4:].reshape(-1, 3), b[:, :4].reshape(-1, 3), b[:, -4:].reshape(-1, 3)])
    bg_w = np.median(edge, axis=0)
    bg_b = np.median(edge_b, axis=0)
    span = np.maximum(bg_w - bg_b, 1.0)
    alpha = 1.0 - ((w - b) / span).mean(axis=2)
    alpha = np.clip(alpha, 0.0, 1.0)
    alpha[alpha < 0.02] = 0.0
    alpha[alpha > 0.98] = 1.0
    a3 = alpha[..., None]
    # Shot on black: b = a*C + (1-a)*bg_b  ->  C = (b - (1-a)*bg_b) / a
    color = np.where(a3 > 0, (b - (1.0 - a3) * bg_b) / np.maximum(a3, 1e-3), 0)
    rgba = np.dstack([np.clip(color, 0, 255), alpha * 255]).astype(np.uint8)
    img = Image.fromarray(rgba, "RGBA")
    bbox = img.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    if not bbox:
        return img
    x0, y0, x1, y1 = bbox
    return img.crop((max(0, x0 - pad), max(0, y0 - pad), min(img.width, x1 + pad), min(img.height, y1 + pad)))


def backdrop_phase(win: Image.Image) -> str:
    """Classify the frame by the backdrop colour at the subject box corner."""
    x0, y0, _, _ = subject_box(win.size)
    px = np.asarray(win.crop((x0, y0, x0 + 6, y0 + 6)), dtype=np.float32).reshape(-1, 3).mean(axis=0)
    r, g, bl = px
    if r > 150 and bl > 150 and g < 90:
        return "M"
    if min(px) > 150:
        return "W"
    if max(px) < 60:
        return "B"
    return "?"
