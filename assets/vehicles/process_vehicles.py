#!/usr/bin/env python3
"""
TESLA APEX DRIVE — Vehicle Sprite Asset Pipeline (Rear + Left-Side Profile)
Processes:
  - Rear studio renders:  assets/vehicles/raw/<id>.jpg -> webp/<id>.webp + ai-vehicles-b64.json
  - Side studio renders:  assets/vehicles/raw_side/<id>_side.(jpg|png) -> webp_side/<id>_side.webp + ai-vehicles-side-b64.json
  - Unified manifest:     assets/vehicles/manifest.json (dimensions, physics, lightSpec, roof geometry)
  - Visual QA sheets:     contact_sheet.png, contact_sheet_lights.png, contact_sheet_side.png
"""

from __future__ import annotations

import base64
import json
from collections import deque
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "raw"
RAW_SIDE_DIR = ROOT / "raw_side"
WEBP_DIR = ROOT / "webp"
WEBP_SIDE_DIR = ROOT / "webp_side"

# Vehicle catalog with Hong Kong physics specs, calibrated lightSpec, and 3D roof bounds
# lightSpec matches drawPhotoTesla() normalized coordinate system:
#   x = ±drawW * u   (u in [0, 0.5], distance from horizontal center)
#   y =  drawH * v   (v in [-1.0, 0.0], 0 = bottom tire contact, -1 = top edge)
# roofZ0 / roofZ1 are in normalized car-length coordinates [-0.5 (rear), +0.5 (front)].
VEHICLES: list[dict[str, Any]] = [
    {
        "id": "hk_taxi",
        "name": "HK Red Urban Taxi · 紅的",
        "kind": "taxi",
        "key": "green",
        "side_key": "green",
        "target_w": 300,
        "side_target_w": 360,
        "L": 4.69,
        "W": 1.72,
        "H": 1.52,
        "spdMult": 0.98,
        "prefLanes": [0, 1, 2],
        "roofCol": "#cfd8e3",
        "frontCol": "#b81828",
        "roofZ0": -0.24,
        "roofZ1": 0.16,
        "roofWFrac": 0.72,
        "roofHFrac": 0.90,
        "sideTrim": 0.95,
        "sideHScale": 1.00,
        "sideYOff": 0.00,
        "lightSpec": {
            "uBrk": 0.285,
            "vBrk": -0.460,
            "uSig": 0.420,
            "vSig": -0.460,
            "chV": -0.628,
            "isEmergency": False,
            "strobeY": None,
        },
        "window_box": (0.20, 0.14, 0.80, 0.37),
        "side_window_box": (0.26, 0.14, 0.76, 0.44),
    },
    {
        "id": "hk_bus",
        "name": "HK Double-Decker Bus · 九巴雙層巴",
        "kind": "bus",
        "key": "green",
        "side_key": "green",
        "target_w": 240,
        "side_target_w": 420,
        "L": 12.00,
        "W": 2.55,
        "H": 4.38,
        "spdMult": 0.72,
        "prefLanes": [2, 3],
        "roofCol": "#b91c1c",
        "frontCol": "#991b1b",
        "roofZ0": -0.48,
        "roofZ1": 0.48,
        "roofWFrac": 0.90,
        "roofHFrac": 0.98,
        "sideTrim": 0.95,
        "sideHScale": 1.00,
        "sideYOff": 0.00,
        "lightSpec": {
            "uBrk": 0.445,
            "vBrk": -0.245,
            "uSig": 0.445,
            "vSig": -0.285,
            "chV": -0.655,
            "isEmergency": False,
            "strobeY": None,
        },
        "window_box": (0.15, 0.10, 0.85, 0.32),
        "side_window_box": (0.04, 0.08, 0.95, 0.74),
    },
    {
        "id": "hk_minibus",
        "name": "HK Green Minibus · 專線小巴",
        "kind": "minibus",
        "key": "magenta",
        "side_key": "magenta",
        "target_w": 300,
        "side_target_w": 360,
        "L": 6.99,
        "W": 2.08,
        "H": 2.63,
        "spdMult": 0.90,
        "prefLanes": [1, 2, 3],
        "roofCol": "#15803d",
        "frontCol": "#e5e7eb",
        "roofZ0": -0.45,
        "roofZ1": 0.40,
        "roofWFrac": 0.84,
        "roofHFrac": 0.97,
        "sideTrim": 0.93,
        "sideHScale": 1.03,
        "sideYOff": 0.025,
        "lightSpec": {
            "uBrk": 0.405,
            "vBrk": -0.275,
            "uSig": 0.438,
            "vSig": -0.280,
            "chV": -0.925,
            "isEmergency": False,
            "strobeY": None,
        },
        "window_box": (0.10, 0.12, 0.90, 0.44),
        "side_window_box": (0.04, 0.16, 0.95, 0.52),
    },
    {
        "id": "mpv_alphard",
        "name": "Executive MPV · Alphard",
        "kind": "mpv",
        "key": "green",
        "side_key": "alpha",
        "target_w": 300,
        "side_target_w": 360,
        "L": 4.99,
        "W": 1.85,
        "H": 1.94,
        "spdMult": 0.96,
        "prefLanes": [0, 1, 2],
        "roofCol": "#1e2430",
        "frontCol": "#141923",
        "roofZ0": -0.42,
        "roofZ1": 0.28,
        "roofWFrac": 0.80,
        "roofHFrac": 0.96,
        "sideTrim": 0.94,
        "sideHScale": 1.00,
        "sideYOff": 0.00,
        "lightSpec": {
            "uBrk": 0.340,
            "vBrk": -0.585,
            "uSig": 0.430,
            "vSig": -0.595,
            "chV": -0.922,
            "isEmergency": False,
            "strobeY": None,
        },
        "window_box": (0.14, 0.12, 0.86, 0.36),
    },
    {
        "id": "luxury_suv",
        "name": "Performance SUV · Cayenne",
        "kind": "suv",
        "key": "green",
        "side_key": "alpha",
        "target_w": 300,
        "side_target_w": 360,
        "L": 4.93,
        "W": 1.98,
        "H": 1.69,
        "spdMult": 1.02,
        "prefLanes": [0, 1],
        "roofCol": "#243c60",
        "frontCol": "#1e3a5f",
        "roofZ0": -0.34,
        "roofZ1": 0.18,
        "roofWFrac": 0.72,
        "roofHFrac": 0.95,
        "sideTrim": 0.92,
        "sideHScale": 0.98,
        "sideYOff": 0.015,
        "lightSpec": {
            "uBrk": 0.355,
            "vBrk": -0.600,
            "uSig": 0.415,
            "vSig": -0.600,
            "chV": -0.900,
            "isEmergency": False,
            "strobeY": None,
        },
        "window_box": (0.18, 0.08, 0.82, 0.30),
    },
    {
        "id": "supercar_gt",
        "name": "Sports GT Supercar · 911 GT",
        "kind": "supercar",
        "key": "green",
        "side_key": "alpha",
        "target_w": 300,
        "side_target_w": 360,
        "L": 4.52,
        "W": 1.90,
        "H": 1.30,
        "spdMult": 1.12,
        "prefLanes": [0, 1],
        "roofCol": "#d9a416",
        "frontCol": "#ca9a12",
        "roofZ0": -0.22,
        "roofZ1": 0.14,
        "roofWFrac": 0.62,
        "roofHFrac": 0.95,
        "sideTrim": 0.93,
        "sideHScale": 0.99,
        "sideYOff": 0.00,
        "lightSpec": {
            "uBrk": 0.345,
            "vBrk": -0.585,
            "uSig": 0.395,
            "vSig": -0.578,
            "chV": -0.735,
            "isEmergency": False,
            "strobeY": None,
        },
        "window_box": None,
    },
    {
        "id": "box_truck",
        "name": "Commercial Box Truck · 貨車",
        "kind": "truck",
        "key": "green",
        "side_key": "alpha",
        "target_w": 240,
        "side_target_w": 360,
        "L": 6.40,
        "W": 2.20,
        "H": 2.95,
        "spdMult": 0.76,
        "prefLanes": [2, 3],
        "roofCol": "#e2e8f0",
        "frontCol": "#f1f5f9",
        "roofZ0": -0.48,
        "roofZ1": 0.24,
        "roofWFrac": 0.92,
        "roofHFrac": 0.98,
        "sideTrim": 0.94,
        "sideHScale": 0.96,
        "sideYOff": 0.045,
        "lightSpec": {
            "uBrk": 0.365,
            "vBrk": -0.195,
            "uSig": 0.425,
            "vSig": -0.195,
            "chV": None,
            "isEmergency": False,
            "strobeY": None,
        },
        "window_box": None,
    },
    {
        "id": "hk_police",
        "name": "HK Traffic Police SUV · 交通警",
        "kind": "police",
        "key": "green",
        "side_key": "alpha",
        "target_w": 300,
        "side_target_w": 360,
        "L": 4.92,
        "W": 2.00,
        "H": 1.82,
        "spdMult": 1.18,
        "prefLanes": [0, 1],
        "roofCol": "#e5ebf2",
        "frontCol": "#f1f5f9",
        "roofZ0": -0.34,
        "roofZ1": 0.18,
        "roofWFrac": 0.72,
        "roofHFrac": 0.89,
        "sideTrim": 0.93,
        "sideHScale": 1.00,
        "sideYOff": 0.00,
        "lightSpec": {
            "uBrk": 0.360,
            "vBrk": -0.555,
            "uSig": 0.420,
            "vSig": -0.555,
            "chV": -0.892,
            "isEmergency": True,
            "strobeY": -0.968,
            "strobeU": 0.165,
        },
        "window_box": None,
        "seed_enclosed_green": True,
    },
    {
        "id": "hk_ambulance",
        "name": "HK FSD Ambulance · 救護車",
        "kind": "ambulance",
        "key": "green",
        "side_key": "alpha",
        "target_w": 300,
        "side_target_w": 360,
        "L": 5.93,
        "W": 2.12,
        "H": 2.72,
        "spdMult": 1.14,
        "prefLanes": [0, 1, 2],
        "roofCol": "#f1f5f9",
        "frontCol": "#f8fafc",
        "roofZ0": -0.47,
        "roofZ1": 0.26,
        "roofWFrac": 0.88,
        "roofHFrac": 0.93,
        "sideTrim": 0.94,
        "sideHScale": 1.00,
        "sideYOff": 0.00,
        "lightSpec": {
            "uBrk": 0.448,
            "vBrk": -0.350,
            "uSig": 0.448,
            "vSig": -0.405,
            "chV": None,
            "isEmergency": True,
            "strobeY": -0.968,
            "strobeU": 0.145,
        },
        "window_box": (0.24, 0.14, 0.76, 0.42),
    },
    # --- v3 Expansion: +6 Iconic HK Vehicles (IDs 10-15) ---
    {
        "id": "hk_green_taxi",
        "name": "HK Green NT Taxi · 新界綠的",
        "kind": "taxi",
        "key": "magenta",
        "side_key": "magenta",
        "target_w": 300,
        "side_target_w": 360,
        "L": 4.69,
        "W": 1.78,
        "H": 1.52,
        "spdMult": 0.99,
        "prefLanes": [0, 1, 2],
        "roofCol": "#cfd8e3",
        "frontCol": "#167c42",
        "roofZ0": -0.24,
        "roofZ1": 0.16,
        "roofWFrac": 0.72,
        "roofHFrac": 0.90,
        "sideTrim": 0.95,
        "sideHScale": 1.00,
        "sideYOff": 0.00,
        "lightSpec": {
            "uBrk": 0.285,
            "vBrk": -0.460,
            "uSig": 0.420,
            "vSig": -0.460,
            "chV": -0.628,
            "isEmergency": False,
            "strobeY": None,
        },
        "window_box": (0.20, 0.14, 0.80, 0.37),
        "side_window_box": (0.26, 0.14, 0.76, 0.44),
    },
    {
        "id": "citybus_yellow",
        "name": "HK Citybus Double-Decker · 城巴 969",
        "kind": "bus",
        "key": "green",
        "side_key": "green",
        "target_w": 240,
        "side_target_w": 420,
        "L": 10.60,
        "W": 2.50,
        "H": 4.25,
        "spdMult": 0.74,
        "prefLanes": [2, 3],
        "roofCol": "#d99f0b",
        "frontCol": "#ca8a04",
        "roofZ0": -0.48,
        "roofZ1": 0.48,
        "roofWFrac": 0.90,
        "roofHFrac": 0.98,
        "sideTrim": 0.95,
        "sideHScale": 1.00,
        "sideYOff": 0.00,
        "lightSpec": {
            "uBrk": 0.445,
            "vBrk": -0.245,
            "uSig": 0.445,
            "vSig": -0.285,
            "chV": -0.655,
            "isEmergency": False,
            "strobeY": None,
        },
        "window_box": (0.15, 0.10, 0.85, 0.32),
        "side_window_box": (0.04, 0.08, 0.95, 0.74),
    },
    {
        "id": "hk_van",
        "name": "HK Commercial Cargo Van · 香港貨Van",
        "kind": "van",
        "key": "green",
        "side_key": "green",
        "target_w": 280,
        "side_target_w": 360,
        "L": 5.26,
        "W": 1.95,
        "H": 2.28,
        "spdMult": 0.92,
        "prefLanes": [1, 2, 3],
        "roofCol": "#cbd5e1",
        "frontCol": "#cbd5e1",
        "roofZ0": -0.44,
        "roofZ1": 0.34,
        "roofWFrac": 0.84,
        "roofHFrac": 0.96,
        "sideTrim": 0.94,
        "sideHScale": 1.00,
        "sideYOff": 0.00,
        "lightSpec": {
            "uBrk": 0.445,
            "vBrk": -0.440,
            "uSig": 0.445,
            "vSig": -0.365,
            "chV": -0.868,
            "isEmergency": False,
            "strobeY": None,
        },
        "window_box": (0.12, 0.17, 0.88, 0.48),
        "side_window_box": (0.08, 0.18, 0.64, 0.52),
        "seed_enclosed_green": True,
        "side_seed_enclosed_green": True,
    },
    {
        "id": "ev_hatch",
        "name": "Modern Urban EV Hatchback · 電動掀背車",
        "kind": "hatchback",
        "key": "magenta",
        "side_key": "magenta",
        "target_w": 300,
        "side_target_w": 360,
        "L": 4.35,
        "W": 1.84,
        "H": 1.54,
        "spdMult": 1.01,
        "prefLanes": [0, 1, 2],
        "roofCol": "#1e293b",
        "frontCol": "#38bdf8",
        "roofZ0": -0.32,
        "roofZ1": 0.20,
        "roofWFrac": 0.74,
        "roofHFrac": 0.94,
        "sideTrim": 0.94,
        "sideHScale": 1.00,
        "sideYOff": 0.00,
        "lightSpec": {
            "uBrk": 0.365,
            "vBrk": -0.635,
            "uSig": 0.420,
            "vSig": -0.635,
            "chV": -0.922,
            "isEmergency": False,
            "strobeY": None,
        },
        "window_box": (0.16, 0.10, 0.84, 0.34),
        "side_window_box": (0.26, 0.08, 0.86, 0.40),
    },
    {
        "id": "jdm_coupe",
        "name": "HK Midnight JDM Sports Coupe · JDM 跑車",
        "kind": "coupe",
        "key": "green",
        "side_key": "green",
        "target_w": 300,
        "side_target_w": 360,
        "L": 4.60,
        "W": 1.86,
        "H": 1.36,
        "spdMult": 1.15,
        "prefLanes": [0, 1],
        "roofCol": "#1e40af",
        "frontCol": "#1d4ed8",
        "roofZ0": -0.24,
        "roofZ1": 0.14,
        "roofWFrac": 0.66,
        "roofHFrac": 0.94,
        "sideTrim": 0.94,
        "sideHScale": 1.00,
        "sideYOff": 0.00,
        "lightSpec": {
            "uBrk": 0.395,
            "vBrk": -0.585,
            "uSig": 0.275,
            "vSig": -0.578,
            "chV": -0.690,
            "isEmergency": False,
            "strobeY": None,
        },
        "window_box": (0.22, 0.05, 0.78, 0.36),
        "side_window_box": (0.36, 0.08, 0.72, 0.42),
        "seed_enclosed_green": True,
        "side_seed_enclosed_green": True,
    },
    {
        "id": "hk_fire_truck",
        "name": "HK FSD Fire Engine · 香港消防車",
        "kind": "firetruck",
        "key": "green",
        "side_key": "green",
        "target_w": 240,
        "side_target_w": 360,
        "L": 7.80,
        "W": 2.40,
        "H": 3.35,
        "spdMult": 1.10,
        "prefLanes": [0, 1, 2],
        "roofCol": "#b91c1c",
        "frontCol": "#dc2626",
        "roofZ0": -0.47,
        "roofZ1": 0.42,
        "roofWFrac": 0.90,
        "roofHFrac": 0.94,
        "sideTrim": 0.94,
        "sideHScale": 1.00,
        "sideYOff": 0.00,
        "lightSpec": {
            "uBrk": 0.452,
            "vBrk": -0.315,
            "uSig": 0.452,
            "vSig": -0.382,
            "chV": None,
            "isEmergency": True,
            "strobeY": -0.905,
            "strobeU": 0.365,
        },
        "window_box": None,
        "side_window_box": (0.02, 0.22, 0.43, 0.56),
        "seed_enclosed_green": True,
        "side_seed_enclosed_green": True,
    },
]


def flood_fill_mask(candidate: np.ndarray, extra_seeds: np.ndarray | None = None) -> np.ndarray:
    """Fast 4-connected BFS flood fill seeded from all 4 borders (+ optional enclosed seeds)."""
    h, w = candidate.shape
    visited = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()

    for x in range(w):
        if candidate[0, x] and not visited[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if candidate[h - 1, x] and not visited[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if candidate[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if candidate[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))

    if extra_seeds is not None:
        ys, xs = np.where(extra_seeds & candidate & (~visited))
        for y, x in zip(ys.tolist(), xs.tolist()):
            visited[y, x] = True
            q.append((y, x))

    while q:
        y, x = q.popleft()
        if y > 0 and candidate[y - 1, x] and not visited[y - 1, x]:
            visited[y - 1, x] = True
            q.append((y - 1, x))
        if y + 1 < h and candidate[y + 1, x] and not visited[y + 1, x]:
            visited[y + 1, x] = True
            q.append((y + 1, x))
        if x > 0 and candidate[y, x - 1] and not visited[y, x - 1]:
            visited[y, x - 1] = True
            q.append((y, x - 1))
        if x + 1 < w and candidate[y, x + 1] and not visited[y, x + 1]:
            visited[y, x + 1] = True
            q.append((y, x + 1))

    return visited


def dilate_bool(mask: np.ndarray, radius: int) -> np.ndarray:
    """Pure-numpy binary dilation (square structuring element)."""
    out = mask.copy()
    for _ in range(radius):
        p = np.pad(out, 1, mode="edge")
        out = (
            p[1:-1, 1:-1]
            | p[:-2, 1:-1]
            | p[2:, 1:-1]
            | p[1:-1, :-2]
            | p[1:-1, 2:]
            | p[:-2, :-2]
            | p[:-2, 2:]
            | p[2:, :-2]
            | p[2:, 2:]
        )
    return out


def keep_largest_component(fg: np.ndarray) -> np.ndarray:
    """Keep only the largest connected foreground component (eliminates stray specks)."""
    h, w = fg.shape
    visited = np.zeros((h, w), dtype=bool)
    ys, xs = np.where(fg)
    if len(ys) == 0:
        return fg
    cy = int(np.median(ys))
    cx = int(np.median(xs))
    if not fg[cy, cx]:
        d2 = (ys - cy) ** 2 + (xs - cx) ** 2
        idx = int(np.argmin(d2))
        cy, cx = int(ys[idx]), int(xs[idx])

    q: deque[tuple[int, int]] = deque([(cy, cx)])
    visited[cy, cx] = True
    kept: list[tuple[int, int]] = []
    while q:
        y, x = q.popleft()
        kept.append((y, x))
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h and 0 <= nx < w and fg[ny, nx] and not visited[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))
    out = np.zeros((h, w), dtype=bool)
    if kept:
        by, bx = zip(*kept)
        out[by, bx] = True
    return out


def tight_crop_rgba(rgba: np.ndarray, pad_lr_top: int = 0) -> np.ndarray:
    """Crop tightly to vehicle bounds with tires flush at bottom edge (y = h - 1)."""
    alpha_u8 = rgba[:, :, 3]
    solid = alpha_u8 >= 48
    ys, xs = np.where(solid)
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())

    # Trim any weak shadow rows at the very bottom (require >=12 solid tire pixels)
    while y1 > y0 and int(np.sum(alpha_u8[y1, x0 : x1 + 1] >= 160)) < 12:
        y1 -= 1

    crop_y0 = max(0, y0 - pad_lr_top)
    crop_x0 = max(0, x0 - pad_lr_top)
    crop_x1 = min(rgba.shape[1] - 1, x1 + pad_lr_top)
    cropped = rgba[crop_y0 : y1 + 1, crop_x0 : crop_x1 + 1].copy()
    cropped[cropped[:, :, 3] == 0, :3] = 0
    return cropped


def extract_rgba(
    img: Image.Image,
    key: str,
    window_box: tuple[float, float, float, float] | None = None,
    seed_enclosed_green: bool = False,
    pad_lr_top: int = 1,
) -> Image.Image:
    """Extract crisp transparent RGBA from either pre-keyed alpha PNG or chroma-key JPG."""
    if key == "alpha":
        rgba = np.asarray(img.convert("RGBA"), dtype=np.uint8).copy()
        cropped = tight_crop_rgba(rgba, pad_lr_top=0)
        return Image.fromarray(cropped, mode="RGBA")

    rgb = np.asarray(img.convert("RGB"), dtype=np.float32)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]

    if key == "green":
        max_rb = np.maximum(r, b)
        dom = g - max_rb
        ratio = g / (max_rb + 6.0)
        bg_candidate = (dom > 20.0) & (ratio > 1.24)
        extra_seeds = None
        if seed_enclosed_green:
            extra_seeds = (dom > 110.0) & (g > 160.0) & (max_rb < 85.0)
    elif key == "magenta":
        min_rb = np.minimum(r, b)
        dom = min_rb - g
        ratio = min_rb / (g + 6.0)
        bg_candidate = (dom > 22.0) & (ratio > 1.25)
        extra_seeds = None
    else:
        raise ValueError(f"Unsupported chroma key: {key}")

    bg_hard = flood_fill_mask(bg_candidate, extra_seeds=extra_seeds)
    band = dilate_bool(bg_hard, radius=3) & (~bg_hard)
    alpha = np.where(bg_hard, 0.0, 255.0).astype(np.float32)

    if key == "green":
        edge_a = np.clip((30.0 - dom) / 24.0, 0.0, 1.0) * 255.0
        alpha = np.where(band & (dom > 6.0), edge_a, alpha)
    else:
        edge_a = np.clip((32.0 - dom) / 24.0, 0.0, 1.0) * 255.0
        alpha = np.where(band & (dom > 8.0), edge_a, alpha)

    fg_mask = keep_largest_component(alpha >= 24.0)
    fg_plus_fringe = dilate_bool(fg_mask, radius=1)
    alpha = np.where(fg_plus_fringe, alpha, 0.0)

    r_out, g_out, b_out = r.copy(), g.copy(), b.copy()
    if key == "green":
        edge_ring = dilate_bool(bg_hard, radius=5) & (alpha > 0)
        limit_edge = np.maximum(r_out, b_out) * 0.98 + 1.0
        g_out = np.where(edge_ring & (g_out > limit_edge), limit_edge, g_out)

        spill = g_out - np.maximum(r_out, b_out)
        is_body_spill = (alpha > 0) & (spill > 12.0)
        g_out = np.where(is_body_spill, np.maximum(r_out, b_out) + 2.0, g_out)
        r_out = np.where(is_body_spill & (spill > 24.0), np.minimum(255.0, r_out * 0.96), r_out)
        b_out = np.where(is_body_spill & (spill > 24.0), np.minimum(255.0, b_out * 0.98), b_out)
    else:
        edge_ring = dilate_bool(bg_hard, radius=5) & (alpha > 0)
        spill = np.minimum(r_out, b_out) - g_out
        is_edge_spill = edge_ring & (spill > 4.0)
        r_out = np.where(is_edge_spill, np.minimum(r_out, g_out + 4.0), r_out)
        b_out = np.where(is_edge_spill, np.minimum(b_out, g_out + 4.0), b_out)

        is_int_spill = (alpha > 0) & (spill > 8.0)
        lum = np.clip(g_out * 0.88 + 6.0, 12.0, 195.0)
        r_out = np.where(is_int_spill, lum * 0.94, r_out)
        g_out = np.where(is_int_spill, lum * 0.97, g_out)
        b_out = np.where(is_int_spill, np.minimum(255.0, lum * 1.04), b_out)

    rgba = np.stack(
        [
            np.clip(r_out, 0, 255).astype(np.uint8),
            np.clip(g_out, 0, 255).astype(np.uint8),
            np.clip(b_out, 0, 255).astype(np.uint8),
            np.clip(alpha, 0, 255).astype(np.uint8),
        ],
        axis=-1,
    )
    cropped = tight_crop_rgba(rgba, pad_lr_top=pad_lr_top)

    if window_box is not None:
        ch, cw = cropped.shape[:2]
        wx0 = int(cw * window_box[0])
        wy0 = int(ch * window_box[1])
        wx1 = int(cw * window_box[2])
        wy1 = int(ch * window_box[3])
        sub = cropped[wy0:wy1, wx0:wx1].astype(np.float32)
        sr, sg, sb, sa = sub[:, :, 0], sub[:, :, 1], sub[:, :, 2], sub[:, :, 3]
        if key == "green":
            g_ex = sg - np.maximum(sr, sb)
            mask_gl = (sa > 120) & (g_ex > 2.0) & (sg > 40.0)
            base_l = np.clip((sr * 0.42 + sb * 0.42 + np.minimum(sg, np.maximum(sr, sb)) * 0.16) * 0.62, 16.0, 125.0)
            t = np.clip(g_ex / 18.0, 0.0, 1.0)
            sr = np.where(mask_gl, sr * (1 - t) + base_l * 0.92 * t, sr)
            sg = np.where(mask_gl, sg * (1 - t) + base_l * 0.97 * t, sg)
            sb = np.where(mask_gl, sb * (1 - t) + base_l * 1.06 * t, sb)
        else:
            m_ex = np.minimum(sr, sb) - sg
            mask_gl = (sa > 120) & (m_ex > 2.0)
            base_l = np.clip(sg * 0.78 + 8.0, 14.0, 110.0)
            t = np.clip(m_ex / 18.0, 0.0, 1.0)
            sr = np.where(mask_gl, sr * (1 - t) + base_l * 0.92 * t, sr)
            sg = np.where(mask_gl, sg * (1 - t) + base_l * 0.97 * t, sg)
            sb = np.where(mask_gl, sb * (1 - t) + base_l * 1.06 * t, sb)
        sub[:, :, 0] = np.clip(sr, 0, 255)
        sub[:, :, 1] = np.clip(sg, 0, 255)
        sub[:, :, 2] = np.clip(sb, 0, 255)
        cropped[wy0:wy1, wx0:wx1] = sub.astype(np.uint8)

    cropped[cropped[:, :, 3] == 0, :3] = 0
    return Image.fromarray(cropped, mode="RGBA")


def resize_and_encode_webp(cutout: Image.Image, target_w: int, webp_path: Path, quality: int = 80) -> tuple[Image.Image, bytes]:
    th = max(1, int(round(cutout.height * (target_w / cutout.width))))
    sprite = cutout.resize((target_w, th), Image.Resampling.LANCZOS)
    arr = np.asarray(sprite, dtype=np.uint8).copy()
    arr[arr[:, :, 3] < 4, :] = 0
    sprite = Image.fromarray(arr, mode="RGBA")
    sprite.save(webp_path, format="WEBP", quality=quality, method=6)
    return sprite, webp_path.read_bytes()


def build_contact_sheet(
    processed: list[tuple[dict[str, Any], Image.Image, int]],
    out_path: Path,
    draw_light_markers: bool = False,
) -> None:
    """Render a 5x3 dark-asphalt (#1c2432) rear-view studio inspection sheet."""
    cols = 5
    rows = (len(processed) + cols - 1) // cols
    cell_w, cell_h = 380, 360
    pad = 20
    header_h = 54
    sheet_w = cols * cell_w + (cols + 1) * pad
    sheet_h = header_h + rows * cell_h + (rows + 1) * pad

    sheet = Image.new("RGB", (sheet_w, sheet_h), (18, 24, 34))
    draw = ImageDraw.Draw(sheet)

    title = f"TESLA APEX DRIVE - {len(processed)} HK Vehicle Sprites (Dark Asphalt Cutout QA)"
    if draw_light_markers:
        title += " + Calibrated lightSpec Overlay"
    draw.text((pad, 16), title, fill=(226, 238, 252))

    for idx, (spec, sprite, nbytes) in enumerate(processed):
        r_idx, c_idx = divmod(idx, cols)
        x0 = pad + c_idx * (cell_w + pad)
        y0 = header_h + pad + r_idx * (cell_h + pad)

        draw.rounded_rectangle(
            [x0, y0, x0 + cell_w, y0 + cell_h],
            radius=12,
            fill=(28, 36, 50),
            outline=(52, 66, 88),
            width=2,
        )
        ground_y = y0 + cell_h - 46
        draw.line([(x0 + 14, ground_y), (x0 + cell_w - 14, ground_y)], fill=(70, 88, 114), width=2)

        max_w = cell_w - 44
        max_h = cell_h - 94
        sw, sh = sprite.size
        scale = min(max_w / sw, max_h / sh)
        dw = max(1, int(round(sw * scale)))
        dh = max(1, int(round(sh * scale)))
        resized = sprite.resize((dw, dh), Image.Resampling.LANCZOS)

        px = x0 + (cell_w - dw) // 2
        py = ground_y - dh

        draw.ellipse(
            [px - int(dw * 0.08), ground_y - 6, px + dw + int(dw * 0.08), ground_y + 8],
            fill=(10, 14, 22),
        )
        sheet.paste(resized, (px, py), resized)

        if draw_light_markers:
            ls = spec["lightSpec"]
            cx = px + dw * 0.5
            by = ground_y + dh * ls["vBrk"]
            for side in (-1, 1):
                bx = cx + side * dw * ls["uBrk"]
                draw.ellipse([bx - 6, by - 6, bx + 6, by + 6], outline=(255, 50, 70), width=2)
            sy = ground_y + dh * ls["vSig"]
            for side in (-1, 1):
                sx = cx + side * dw * ls["uSig"]
                draw.rectangle([sx - 4, sy - 4, sx + 4, sy + 4], outline=(255, 196, 36), width=2)
            if ls.get("chV") is not None:
                chy = ground_y + dh * ls["chV"]
                draw.line([(cx - 12, chy), (cx + 12, chy)], fill=(255, 90, 160), width=2)
            if ls.get("isEmergency") and ls.get("strobeY") is not None:
                sty = ground_y + dh * ls["strobeY"]
                su = ls.get("strobeU", 0.16)
                draw.ellipse([cx - dw * su - 6, sty - 6, cx - dw * su + 6, sty + 6], outline=(255, 48, 64), width=2)
                draw.ellipse([cx + dw * su - 6, sty - 6, cx + dw * su + 6, sty + 6], outline=(48, 150, 255), width=2)

        label = f"{spec['id']}  ({sw}x{sh}px | {nbytes / 1024:.1f} KB)"
        draw.text((x0 + 14, y0 + 10), label, fill=(235, 243, 255))
        sub_label = f"{spec['kind']} | L={spec['L']}m W={spec['W']}m H={spec['H']}m | spd={spec['spdMult']}x"
        draw.text((x0 + 14, ground_y + 14), sub_label, fill=(148, 170, 202))

    sheet.save(out_path, format="PNG", optimize=True)


def build_side_contact_sheet(
    processed_side: list[tuple[dict[str, Any], Image.Image, int, str]],
    out_path: Path,
) -> None:
    """Render a 3x5 dark-asphalt (#1b2230) side-profile inspection sheet (all facing LEFT)."""
    cols = 3
    rows = (len(processed_side) + cols - 1) // cols
    cell_w, cell_h = 460, 265
    pad = 18
    header_h = 54
    sheet_w = cols * cell_w + (cols + 1) * pad
    sheet_h = header_h + rows * cell_h + (rows + 1) * pad

    sheet = Image.new("RGB", (sheet_w, sheet_h), (16, 21, 31))
    draw = ImageDraw.Draw(sheet)
    draw.text(
        (pad, 16),
        f"TESLA APEX DRIVE - {len(processed_side)} HK Vehicle LEFT-SIDE Profiles (Facing LEFT, Dark Asphalt #1b2230 QA)",
        fill=(226, 238, 252),
    )

    for idx, (spec, sprite, nbytes, src_tag) in enumerate(processed_side):
        r_idx, c_idx = divmod(idx, cols)
        x0 = pad + c_idx * (cell_w + pad)
        y0 = header_h + pad + r_idx * (cell_h + pad)

        draw.rounded_rectangle(
            [x0, y0, x0 + cell_w, y0 + cell_h],
            radius=12,
            fill=(27, 34, 48),  # #1b2230
            outline=(50, 64, 86),
            width=2,
        )
        ground_y = y0 + cell_h - 42
        draw.line([(x0 + 14, ground_y), (x0 + cell_w - 14, ground_y)], fill=(72, 90, 118), width=2)

        max_w = cell_w - 36
        max_h = cell_h - 86
        sw, sh = sprite.size
        scale = min(max_w / sw, max_h / sh)
        dw = max(1, int(round(sw * scale)))
        dh = max(1, int(round(sh * scale)))
        resized = sprite.resize((dw, dh), Image.Resampling.LANCZOS)

        px = x0 + (cell_w - dw) // 2
        py = ground_y - dh

        # Subtle synthetic ground shadow on QA sheet (verifies sprites themselves have zero baked shadow)
        draw.ellipse(
            [px + int(dw * 0.03), ground_y - 4, px + dw - int(dw * 0.03), ground_y + 7],
            fill=(10, 14, 21),
        )
        sheet.paste(resized, (px, py), resized)

        # Facing LEFT arrow & metadata
        label = f"<- {spec['id']}_side  ({sw}x{sh}px | {nbytes / 1024:.1f} KB) [{src_tag}]"
        draw.text((x0 + 14, y0 + 10), label, fill=(235, 243, 255))
        sub = f"roofCol={spec['roofCol']} | frontCol={spec['frontCol']} | roofZ=[{spec['roofZ0']}, {spec['roofZ1']}]"
        draw.text((x0 + 14, ground_y + 13), sub, fill=(148, 170, 202))

    sheet.save(out_path, format="PNG", optimize=True)


def find_raw_side(vid: str) -> tuple[Path, str]:
    """Prefer raw_side/<id>_side.jpg (AI render) if present, else raw_side/<id>_side.png (studio render)."""
    jpg = RAW_SIDE_DIR / f"{vid}_side.jpg"
    if jpg.exists():
        return jpg, "AI-photo"
    png = RAW_SIDE_DIR / f"{vid}_side.png"
    if png.exists():
        return png, "studio-4x"
    raise FileNotFoundError(f"Missing raw side image for {vid} in {RAW_SIDE_DIR}")


def main() -> None:
    WEBP_DIR.mkdir(parents=True, exist_ok=True)
    WEBP_SIDE_DIR.mkdir(parents=True, exist_ok=True)

    rear_b64_map: dict[str, str] = {}
    side_b64_map: dict[str, str] = {}
    manifest_vehicles: list[dict[str, Any]] = []
    processed_rear: list[tuple[dict[str, Any], Image.Image, int]] = []
    processed_side: list[tuple[dict[str, Any], Image.Image, int, str]] = []
    total_rear_bytes = 0
    total_side_bytes = 0

    for spec in VEHICLES:
        vid = spec["id"]

        # 1. Rear sprite
        raw_rear_path = RAW_DIR / f"{vid}.jpg"
        if not raw_rear_path.exists():
            raise FileNotFoundError(f"Missing raw rear image: {raw_rear_path}")
        rear_cutout = extract_rgba(
            Image.open(raw_rear_path),
            key=spec["key"],
            window_box=spec.get("window_box"),
            seed_enclosed_green=bool(spec.get("seed_enclosed_green", False)),
            pad_lr_top=1,
        )
        rear_sprite, rear_bytes = resize_and_encode_webp(
            rear_cutout, int(spec["target_w"]), WEBP_DIR / f"{vid}.webp", quality=80
        )
        total_rear_bytes += len(rear_bytes)
        rear_b64_map[vid] = base64.b64encode(rear_bytes).decode("ascii")
        processed_rear.append((spec, rear_sprite, len(rear_bytes)))

        # 2. Left-side profile sprite (facing LEFT)
        raw_side_path, src_tag = find_raw_side(vid)
        side_key = spec["side_key"] if raw_side_path.suffix.lower() != ".jpg" else spec["key"]
        side_cutout = extract_rgba(
            Image.open(raw_side_path),
            key=side_key,
            window_box=spec.get("side_window_box") if side_key != "alpha" else None,
            seed_enclosed_green=bool(spec.get("side_seed_enclosed_green", False)),
            pad_lr_top=0,
        )
        side_sprite, side_bytes = resize_and_encode_webp(
            side_cutout, int(spec["side_target_w"]), WEBP_SIDE_DIR / f"{vid}_side.webp", quality=82
        )
        total_side_bytes += len(side_bytes)
        side_b64_map[vid] = base64.b64encode(side_bytes).decode("ascii")
        processed_side.append((spec, side_sprite, len(side_bytes), src_tag))

        manifest_vehicles.append(
            {
                "id": vid,
                "name": spec["name"],
                "kind": spec["kind"],
                "w": rear_sprite.width,
                "h": rear_sprite.height,
                "L": spec["L"],
                "W": spec["W"],
                "H": spec["H"],
                "spdMult": spec["spdMult"],
                "prefLanes": spec["prefLanes"],
                "bytes": len(rear_bytes),
                "webpPath": f"assets/vehicles/webp/{vid}.webp",
                "sideW": side_sprite.width,
                "sideH": side_sprite.height,
                "sideBytes": len(side_bytes),
                "sideWebpPath": f"assets/vehicles/webp_side/{vid}_side.webp",
                "sideSource": src_tag,
                "roofCol": spec["roofCol"],
                "frontCol": spec["frontCol"],
                "roofZ0": spec["roofZ0"],
                "roofZ1": spec["roofZ1"],
                "roofWFrac": spec["roofWFrac"],
                "roofHFrac": spec["roofHFrac"],
                "sideTrim": spec["sideTrim"],
                "sideHScale": spec["sideHScale"],
                "sideYOff": spec["sideYOff"],
                "lightSpec": spec["lightSpec"],
            }
        )
        print(
            f"[OK] {vid:15s} | REAR {rear_sprite.width:3d}x{rear_sprite.height:3d} ({len(rear_bytes)/1024:4.1f} KB) "
            f"| SIDE {side_sprite.width:3d}x{side_sprite.height:3d} ({len(side_bytes)/1024:4.1f} KB) [{src_tag}]"
        )

    # Write Rear & Side Base64 embed JSONs
    rear_b64_out = ROOT / "ai-vehicles-b64.json"
    rear_b64_out.write_text(json.dumps(rear_b64_map, indent=2) + "\n", encoding="utf-8")

    side_b64_out = ROOT / "ai-vehicles-side-b64.json"
    side_b64_out.write_text(json.dumps(side_b64_map, indent=2) + "\n", encoding="utf-8")

    # Write unified Manifest JSON (v3: 15 HK vehicles)
    manifest_out = ROOT / "manifest.json"
    manifest_payload = {
        "version": 3,
        "coordinateSystem": {
            "origin": "bottom-center (cx, botY) matching drawPhotoTesla in index.html",
            "x": "±drawW * u (u in [0, 0.5])",
            "y": "drawH * v (v in [-1.0, 0.0], 0 = tire contact, -1 = top edge)",
            "sideOrientation": "pure 90-deg LEFT-SIDE profile facing LEFT (front bumper at x=0, rear bumper at x=W, tires flush at y=H)",
        },
        "totalCount": len(manifest_vehicles),
        "totalWebpBytes": total_rear_bytes,
        "totalBase64Bytes": sum(len(v) for v in rear_b64_map.values()),
        "totalSideWebpBytes": total_side_bytes,
        "totalSideBase64Bytes": sum(len(v) for v in side_b64_map.values()),
        "vehicles": manifest_vehicles,
    }
    manifest_out.write_text(json.dumps(manifest_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Build QA contact sheets
    build_contact_sheet(processed_rear, ROOT / "contact_sheet.png", draw_light_markers=False)
    build_contact_sheet(processed_rear, ROOT / "contact_sheet_lights.png", draw_light_markers=True)
    build_side_contact_sheet(processed_side, ROOT / "contact_sheet_side.png")

    print("-" * 80)
    print(f"REAR Total WebP: {total_rear_bytes:,} B ({total_rear_bytes / 1024:.1f} KB) | Base64: {manifest_payload['totalBase64Bytes'] / 1024:.1f} KB")
    print(f"SIDE Total WebP: {total_side_bytes:,} B ({total_side_bytes / 1024:.1f} KB) | Base64: {manifest_payload['totalSideBase64Bytes'] / 1024:.1f} KB")


if __name__ == "__main__":
    main()
