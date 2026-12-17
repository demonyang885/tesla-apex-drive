# TESLA APEX DRIVE — Dual-Plane Hong Kong Vehicle Sprite Library

Self-contained transparent-background studio **Rear View** + **Pure 90° Left-Side Profile** WebP vehicle sprites and calibrated 3D metadata modeled after the `TESLA_PHOTO_B64` + `TESLA_LIGHT_SPEC` + `drawPhotoTesla()` pipeline in `index.html`.

## Directory Layout

| Path | Description |
| --- | --- |
| `raw/<id>.jpg` | Studio rear-view chroma-key source renders (`#00FF00` green; `#FF00FF` magenta for `hk_minibus`, `hk_green_taxi`, `ev_hatch`) |
| `raw_side/<id>_side.(jpg\|png)` | Pure 90° LEFT-SIDE profile source renders facing LEFT (`.jpg` AI-photo takes precedence over `.png` 4× supersampled studio render) |
| `webp/<id>.webp` | Transparent Rear View WebP sprites (`quality=80`, `method=6`), tires flush at `y = h - 1` |
| `webp_side/<id>_side.webp` | Transparent Left-Side Profile WebP sprites (`quality=82`, `method=6`), front bumper flush left (`x = 0`), rear bumper flush right (`x = W`), tires flush bottom (`y = H`), zero baked shadow |
| `ai-vehicles-b64.json` | Inline Base64 map (`id -> rear webp b64`, 15 vehicles) |
| `ai-vehicles-side-b64.json` | Inline Base64 map (`id -> side webp b64`, same 15 keys) |
| `manifest.json` | Unified v3 vehicle catalog (15 HK models) with Rear & Side dimensions, byte sizes, physical `L/W/H`, `spdMult`, `prefLanes`, 3D roof/front geometry (`roofCol`, `frontCol`, `roofZ0`, `roofZ1`, `roofWFrac`, `roofHFrac`), side calibration (`sideTrim`, `sideHScale`, `sideYOff`), and calibrated `lightSpec` |
| `contact_sheet.png` | 5×3 dark-asphalt (`#1c2432`) Rear cutout QA sheet (15 vehicles) |
| `contact_sheet_lights.png` | 5×3 Rear cutout sheet overlaid with calibrated `lightSpec` reticles |
| `contact_sheet_side.png` | 3×5 dark-asphalt (`#1b2230`) Left-Side Profile cutout QA sheet (15 vehicles) |
| `preview.html` | Standalone interactive visual manager displaying all 15 Rear + Side views side-by-side with live LED/strobe overlays |
| `render_side_studio.py` | 4× supersampled Chromium Canvas 2D studio side-profile renderer for procedural `.png` sources |
| `process_vehicles.py` | Reusable Python (Pillow + NumPy) extraction, spill suppression, tight-crop, WebP encoding & manifest builder |
| `process_vehicles.mjs` | Node.js CLI wrapper to rebuild & verify WebP headers, Base64 parity, `lightSpec` + v3 roof/side schema, and byte budgets |

## Orientation & Coordinate Conventions

- **Rear View (`webp/<id>.webp`)**: Dead-on symmetrical rear elevation anchored at bottom-center `(cx, botY)`.
  - `x = ±drawW * u` (`u ∈ [0, 0.5]`), `y = drawH * v` (`v ∈ [-1.0, 0.0]`, `0` = tire contact, `-1.0` = top edge).
- **Left-Side Profile (`webp_side/<id>_side.webp`)**: Pure 90° orthographic left-side elevation **facing LEFT**:
  - Front bumper / headlights flush at `x = 0` (left edge).
  - Rear bumper / taillights flush at `x = W` (right edge).
  - Both front & rear tires resting flat on `y = H` (bottom edge), zero baked ground shadow.
- **3D Roof Geometry**: `roofZ0` (rear) to `roofZ1` (front) in normalized car length `[-0.5, +0.5]`, `roofWFrac ∈ (0, 1]`, `roofHFrac ∈ (0, 1]`, authentic `roofCol` hex matching both sprites.

## Rebuilding & Verifying Assets

```bash
# Re-render 4x supersampled side profiles (optional)
python3 assets/vehicles/render_side_studio.py

# Full rebuild (Rear + Side WebPs, Base64 JSONs, manifest.json, contact sheets) + Node verification
node assets/vehicles/process_vehicles.mjs

# Verify existing bundle without regenerating WebP files
node assets/vehicles/process_vehicles.mjs --verify
```

Drop any new AI-rendered `raw_side/<id>_side.jpg` into `assets/vehicles/raw_side/` and re-run `node assets/vehicles/process_vehicles.mjs` — the pipeline automatically prioritizes `.jpg` chroma-key photos over `.png` studio renders.
