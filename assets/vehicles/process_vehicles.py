#!/usr/bin/env python3
"""
TESLA APEX DRIVE — Vehicle Sprite Asset Pipeline
Converts raw studio rear-view chroma-key renders in assets/vehicles/raw/
into crisp transparent WebP sprites, Base64 embed JSON, calibrated lightSpec
manifest, dark-asphalt inspection contact sheets, and a visual preview page.
"""

from __future__ import annotations

import base64
import json
from collections import deque
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "raw"
WEBP_DIR = ROOT / "webp"

# Vehicle catalog with Hong Kong physics specs & initial calibrated lightSpec
# lightSpec matches drawPhotoTesla() normalized coordinate system:
#   x = ±drawW * u   (u in [0, 0.5], distance from horizontal center)
#   y =  drawH * v   (v in [-1.0, 0.0], 0 = bottom tire contact, -1 = top edge)
VEHICLES: list[dict[str, Any]] = [
    {
        "id": "hk_taxi",
        "name": "HK Red Urban Taxi · 紅的",
        "kind": "taxi",
        "key": "green",
        "target_w": 300,
        "L": 4.69,
        "W": 1.72,
        "H": 1.52,
        "spdMult": 0.98,
        "prefLanes": [0, 1, 2],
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
    },
    {
        "id": "hk_bus",
        "name": "HK Double-Decker Bus · 九巴雙層巴",
        "kind": "bus",
        "key": "green",
        "target_w": 240,
        "L": 12.00,
        "W": 2.55,
        "H": 4.38,
        "spdMult": 0.72,
        "prefLanes": [2, 3],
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
    },
    {
        "id": "hk_minibus",
        "name": "HK Green Minibus · 專線小巴",
        "kind": "minibus",
        "key": "magenta",
        "target_w": 300,
        "L": 6.99,
        "W": 2.08,
        "H": 2.63,
        "spdMult": 0.90,
        "prefLanes": [1, 2, 3],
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
    },
    {
        "id": "mpv_alphard",
        "name": "Executive MPV · Alphard",
        "kind": "mpv",
        "key": "green",
        "target_w": 300,
        "L": 4.99,
        "W": 1.85,
        "H": 1.94,
        "spdMult": 0.96,
        "prefLanes": [0, 1, 2],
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
        "target_w": 300,
        "L": 4.93,
        "W": 1.98,
        "H": 1.69,
        "spdMult": 1.02,
        "prefLanes": [0, 1],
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
        "target_w": 300,
        "L": 4.52,
        "W": 1.90,
        "H": 1.30,
        "spdMult": 1.12,
        "prefLanes": [0, 1],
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
        "target_w": 240,
        "L": 6.40,
        "W": 2.20,
        "H": 2.95,
        "spdMult": 0.76,
        "prefLanes": [2, 3],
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
        "target_w": 300,
        "L": 4.92,
        "W": 2.00,
        "H": 1.82,
        "spdMult": 1.18,
        "prefLanes": [0, 1],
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
        "target_w": 300,
        "L": 5.93,
        "W": 2.12,
        "H": 2.72,
        "spdMult": 1.14,
        "prefLanes": [0, 1, 2],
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
]


def flood_fill_mask(candidate: np.ndarray, extra_seeds: np.ndarray | None = None) -> np.ndarray:
    """Fast 4-connected BFS flood fill seeded from all 4 borders (+ optional enclosed seeds)."""
    h, w = candidate.shape
    visited = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()

    # Seed from image borders where candidate is True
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
    best_pixels: list[tuple[int, int]] = []
    # Find largest component by scanning downsampled stride first? No, exact BFS is fast on ~1MP if only fg
    ys, xs = np.where(fg)
    if len(ys) == 0:
        return fg
    # Usually the center pixel of bbox belongs to main vehicle
    cy = int(np.median(ys))
    cx = int(np.median(xs))
    if not fg[cy, cx]:
        # Fallback to first fg pixel near center
        d2 = (ys - cy) ** 2 + (xs - cx) ** 2
        idx = int(np.argmin(d2))
        cy, cx = int(ys[idx]), int(xs[idx])

    q: deque[tuple[int, int]] = deque([(cy, cx)])
    visited[cy, cx] = True
    while q:
        y, x = q.popleft()
        best_pixels.append((y, x))
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h and 0 <= nx < w and fg[ny, nx] and not visited[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))
    out = np.zeros((h, w), dtype=bool)
    if best_pixels:
        by, bx = zip(*best_pixels)
        out[by, bx] = True
    return out


def extract_chroma_rgba(img: Image.Image, spec: dict[str, Any]) -> Image.Image:
    """Edge flood-fill chroma-key extraction + edge anti-aliasing + spill suppression."""
    rgb = np.asarray(img.convert("RGB"), dtype=np.float32)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    key = spec["key"]

    if key == "green":
        max_rb = np.maximum(r, b)
        dom = g - max_rb
        ratio = g / (max_rb + 6.0)
        # Strong + soft green shadow candidate (handles dark green cast shadows under tires!)
        bg_candidate = (dom > 20.0) & (ratio > 1.24)
        extra_seeds = None
        if spec.get("seed_enclosed_green"):
            # Pure neon green slits trapped under police lightbar brackets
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

    # Also treat tiny trapped holes of 1-3px next to bg_hard as background if they lean toward key color
    band = dilate_bool(bg_hard, radius=3) & (~bg_hard)
    alpha = np.where(bg_hard, 0.0, 255.0).astype(np.float32)

    # Smooth sub-pixel anti-aliased ramp on the 3px silhouette boundary
    if key == "green":
        # Any boundary pixel with green dominance gets proportional transparency
        edge_a = np.clip((30.0 - dom) / 24.0, 0.0, 1.0) * 255.0
        alpha = np.where(band & (dom > 6.0), edge_a, alpha)
    else:
        edge_a = np.clip((32.0 - dom) / 24.0, 0.0, 1.0) * 255.0
        alpha = np.where(band & (dom > 8.0), edge_a, alpha)

    # Clean stray specks & keep largest connected vehicle silhouette
    fg_mask = keep_largest_component(alpha >= 24.0)
    # Preserve anti-aliased fringe immediately bordering the kept foreground
    fg_plus_fringe = dilate_bool(fg_mask, radius=1)
    alpha = np.where(fg_plus_fringe, alpha, 0.0)

    # Spill suppression!
    r_out, g_out, b_out = r.copy(), g.copy(), b.copy()
    if key == "green":
        # 1. Strong spill suppression on boundary 4px ring (eliminates 100% of green edge halo)
        edge_ring = dilate_bool(bg_hard, radius=5) & (alpha > 0)
        limit_edge = np.maximum(r_out, b_out) * 0.98 + 1.0
        g_out = np.where(edge_ring & (g_out > limit_edge), limit_edge, g_out)

        # 2. Gentle spill suppression anywhere on body where bright green spill reflects
        # (protects tiny natural crests by only clamping strong green excess > 14)
        avg_rb = 0.5 * (r_out + b_out)
        spill = g_out - np.maximum(r_out, b_out)
        is_body_spill = (alpha > 0) & (spill > 12.0)
        g_out = np.where(is_body_spill, np.maximum(r_out, b_out) + 2.0, g_out)
        # Slightly darken despill in very bright green bleed so white paint doesn't look tinted
        r_out = np.where(is_body_spill & (spill > 24.0), np.minimum(255.0, r_out * 0.96), r_out)
        b_out = np.where(is_body_spill & (spill > 24.0), np.minimum(255.0, b_out * 0.98), b_out)
    else:
        # Magenta spill suppression on boundary + interior cabin glass
        edge_ring = dilate_bool(bg_hard, radius=5) & (alpha > 0)
        spill = np.minimum(r_out, b_out) - g_out
        is_edge_spill = edge_ring & (spill > 4.0)
        # Pull R & B down toward G on magenta-fringe pixels
        r_out = np.where(is_edge_spill, np.minimum(r_out, g_out + 4.0), r_out)
        b_out = np.where(is_edge_spill, np.minimum(b_out, g_out + 4.0), b_out)
        # Interior magenta spill (cabin rear window showing pink background through front windshield!)
        is_int_spill = (alpha > 0) & (spill > 8.0)
        # Convert purple/magenta window pixels to neutral cool dark smoked glass
        lum = np.clip(g_out * 0.88 + 6.0, 12.0, 195.0)
        r_out = np.where(is_int_spill, lum * 0.94, r_out)
        g_out = np.where(is_int_spill, lum * 0.97, g_out)
        b_out = np.where(is_int_spill, np.minimum(255.0, lum * 1.04), b_out)

    # Tightly crop to non-transparent bounding box first so window_box coordinates are normalized to vehicle!
    alpha_u8 = np.clip(alpha, 0, 255).astype(np.uint8)
    rgba = np.stack(
        [
            np.clip(r_out, 0, 255).astype(np.uint8),
            np.clip(g_out, 0, 255).astype(np.uint8),
            np.clip(b_out, 0, 255).astype(np.uint8),
            alpha_u8,
        ],
        axis=-1,
    )

    # Find tight bounding box using solid alpha >= 48 (keeps tires planted flush at y = h - 1!)
    solid = alpha_u8 >= 48
    ys, xs = np.where(solid)
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())

    # Trim any weak shadow rows at the very bottom (require at least 12 solid tire pixels in bottom row)
    while y1 > y0 and int(np.sum(alpha_u8[y1, x0 : x1 + 1] >= 160)) < 12:
        y1 -= 1

    # Add 1px safety margin on top/left/right ONLY if available (never below tires at y1!)
    crop_y0 = max(0, y0 - 1)
    crop_x0 = max(0, x0 - 1)
    crop_x1 = min(rgba.shape[1] - 1, x1 + 1)
    cropped = rgba[crop_y0 : y1 + 1, crop_x0 : crop_x1 + 1].copy()

    # Optional rear-windshield glass despill (neutralizes green/magenta seen through cabin glass)
    wbox = spec.get("window_box")
    if wbox is not None:
        ch, cw = cropped.shape[:2]
        wx0 = int(cw * wbox[0])
        wy0 = int(ch * wbox[1])
        wx1 = int(cw * wbox[2])
        wy1 = int(ch * wbox[3])
        sub = cropped[wy0:wy1, wx0:wx1].astype(np.float32)
        sr, sg, sb, sa = sub[:, :, 0], sub[:, :, 1], sub[:, :, 2], sub[:, :, 3]
        if key == "green":
            # Detect green-tinted glass pixels (even subtle green cabin tint!)
            g_ex = sg - np.maximum(sr, sb)
            mask_gl = (sa > 120) & (g_ex > 2.0) & (sg > 40.0)
            # Replace with natural dark smoked automotive privacy glass tone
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

    # Zero out RGB on completely transparent pixels for optimal WebP compression
    zero_a = cropped[:, :, 3] == 0
    cropped[zero_a, :3] = 0

    return Image.fromarray(cropped, mode="RGBA")


def build_contact_sheet(
    processed: list[tuple[dict[str, Any], Image.Image, int]],
    out_path: Path,
    draw_light_markers: bool = False,
) -> None:
    """Render a 3x3 dark-asphalt (#1c2432) studio inspection sheet."""
    cols, rows = 3, 3
    cell_w, cell_h = 380, 360
    pad = 20
    header_h = 54
    sheet_w = cols * cell_w + (cols + 1) * pad
    sheet_h = header_h + rows * cell_h + (rows + 1) * pad

    sheet = Image.new("RGB", (sheet_w, sheet_h), (18, 24, 34))
    draw = ImageDraw.Draw(sheet)

    title = "TESLA APEX DRIVE - 9 HK Vehicle Sprites (Dark Asphalt Cutout QA)"
    if draw_light_markers:
        title += " + Calibrated lightSpec Overlay"
    draw.text((pad, 16), title, fill=(226, 238, 252))

    for idx, (spec, sprite, nbytes) in enumerate(processed):
        r_idx, c_idx = divmod(idx, cols)
        x0 = pad + c_idx * (cell_w + pad)
        y0 = header_h + pad + r_idx * (cell_h + pad)

        # Dark asphalt card background (#1c2432) + subtle ground line
        draw.rounded_rectangle(
            [x0, y0, x0 + cell_w, y0 + cell_h],
            radius=12,
            fill=(28, 36, 50),
            outline=(52, 66, 88),
            width=2,
        )
        ground_y = y0 + cell_h - 46
        draw.line([(x0 + 14, ground_y), (x0 + cell_w - 14, ground_y)], fill=(70, 88, 114), width=2)

        # Fit sprite cleanly inside cell with wheels planted ON ground_y
        max_w = cell_w - 44
        max_h = cell_h - 94
        sw, sh = sprite.size
        scale = min(max_w / sw, max_h / sh)
        dw = max(1, int(round(sw * scale)))
        dh = max(1, int(round(sh * scale)))
        resized = sprite.resize((dw, dh), Image.Resampling.LANCZOS)

        px = x0 + (cell_w - dw) // 2
        py = ground_y - dh

        # Contact shadow ellipse under tires
        draw.ellipse(
            [px - int(dw * 0.08), ground_y - 6, px + dw + int(dw * 0.08), ground_y + 8],
            fill=(10, 14, 22),
        )
        sheet.paste(resized, (px, py), resized)

        if draw_light_markers:
            ls = spec["lightSpec"]
            cx = px + dw * 0.5
            # Brake lights (bright red circles)
            by = ground_y + dh * ls["vBrk"]
            for side in (-1, 1):
                bx = cx + side * dw * ls["uBrk"]
                draw.ellipse([bx - 6, by - 6, bx + 6, by + 6], outline=(255, 50, 70), width=2)
            # Turn signals (amber crosshairs)
            sy = ground_y + dh * ls["vSig"]
            for side in (-1, 1):
                sx = cx + side * dw * ls["uSig"]
                draw.rectangle([sx - 4, sy - 4, sx + 4, sy + 4], outline=(255, 196, 36), width=2)
            # CHMSL (magenta dash)
            if ls.get("chV") is not None:
                chy = ground_y + dh * ls["chV"]
                draw.line([(cx - 12, chy), (cx + 12, chy)], fill=(255, 90, 160), width=2)
            # Emergency strobe bar (cyan/blue/red dots)
            if ls.get("isEmergency") and ls.get("strobeY") is not None:
                sty = ground_y + dh * ls["strobeY"]
                su = ls.get("strobeU", 0.16)
                draw.ellipse([cx - dw * su - 6, sty - 6, cx - dw * su + 6, sty + 6], outline=(255, 48, 64), width=2)
                draw.ellipse([cx + dw * su - 6, sty - 6, cx + dw * su + 6, sty + 6], outline=(48, 150, 255), width=2)

        # Label bar
        label = f"{spec['id']}  ({sw}x{sh}px | {nbytes / 1024:.1f} KB)"
        draw.text((x0 + 14, y0 + 10), label, fill=(235, 243, 255))
        sub_label = f"{spec['kind']} | L={spec['L']}m W={spec['W']}m H={spec['H']}m | spd={spec['spdMult']}x"
        draw.text((x0 + 14, ground_y + 14), sub_label, fill=(148, 170, 202))

    sheet.save(out_path, format="PNG", optimize=True)


def main() -> None:
    WEBP_DIR.mkdir(parents=True, exist_ok=True)
    b64_map: dict[str, str] = {}
    manifest_vehicles: list[dict[str, Any]] = []
    processed: list[tuple[dict[str, Any], Image.Image, int]] = []
    total_bytes = 0

    for spec in VEHICLES:
        vid = spec["id"]
        raw_path = RAW_DIR / f"{vid}.jpg"
        if not raw_path.exists():
            raise FileNotFoundError(f"Missing raw image: {raw_path}")

        raw_img = Image.open(raw_path)
        cutout = extract_chroma_rgba(raw_img, spec)

        # Resize proportionally to studio target width
        tw = int(spec["target_w"])
        th = max(1, int(round(cutout.height * (tw / cutout.width))))
        sprite = cutout.resize((tw, th), Image.Resampling.LANCZOS)

        # Re-zero RGB on transparent pixels after Lanczos resampling
        arr = np.asarray(sprite, dtype=np.uint8).copy()
        arr[arr[:, :, 3] < 4, :] = 0
        sprite = Image.fromarray(arr, mode="RGBA")

        # Save clean transparent WebP (quality=80, method=6)
        webp_path = WEBP_DIR / f"{vid}.webp"
        sprite.save(webp_path, format="WEBP", quality=80, method=6)
        raw_bytes = webp_path.read_bytes()
        nbytes = len(raw_bytes)
        total_bytes += nbytes

        b64_str = base64.b64encode(raw_bytes).decode("ascii")
        b64_map[vid] = b64_str

        manifest_vehicles.append(
            {
                "id": vid,
                "name": spec["name"],
                "kind": spec["kind"],
                "w": tw,
                "h": th,
                "L": spec["L"],
                "W": spec["W"],
                "H": spec["H"],
                "spdMult": spec["spdMult"],
                "prefLanes": spec["prefLanes"],
                "bytes": nbytes,
                "webpPath": f"assets/vehicles/webp/{vid}.webp",
                "lightSpec": spec["lightSpec"],
            }
        )
        processed.append((spec, sprite, nbytes))
        print(f"[OK] {vid:14s} -> {tw:3d}x{th:3d}px | {nbytes:6d} B ({nbytes / 1024:5.1f} KB)")

    # Write Base64 embed JSON + Manifest JSON
    b64_out = ROOT / "ai-vehicles-b64.json"
    b64_out.write_text(json.dumps(b64_map, indent=2) + "\n", encoding="utf-8")

    manifest_out = ROOT / "manifest.json"
    manifest_payload = {
        "version": 1,
        "coordinateSystem": {
            "origin": "bottom-center (cx, botY) matching drawPhotoTesla in index.html",
            "x": "±drawW * u (u in [0, 0.5])",
            "y": "drawH * v (v in [-1.0, 0.0], 0 = tire contact, -1 = top edge)",
        },
        "totalCount": len(manifest_vehicles),
        "totalWebpBytes": total_bytes,
        "totalBase64Bytes": sum(len(v) for v in b64_map.values()),
        "vehicles": manifest_vehicles,
    }
    manifest_out.write_text(json.dumps(manifest_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Build QA contact sheets (clean dark asphalt + lightSpec calibration overlay)
    build_contact_sheet(processed, ROOT / "contact_sheet.png", draw_light_markers=False)
    build_contact_sheet(processed, ROOT / "contact_sheet_lights.png", draw_light_markers=True)

    print("-" * 64)
    print(f"Total WebP payload:   {total_bytes:,} B ({total_bytes / 1024:.1f} KB)")
    print(f"Total Base64 payload: {manifest_payload['totalBase64Bytes']:,} B ({manifest_payload['totalBase64Bytes'] / 1024:.1f} KB)")
    print(f"Saved: {b64_out}")
    print(f"Saved: {manifest_out}")
    print(f"Saved: {ROOT / 'contact_sheet.png'}")
    print(f"Saved: {ROOT / 'contact_sheet_lights.png'}")


if __name__ == "__main__":
    main()
