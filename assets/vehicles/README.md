# TESLA APEX DRIVE — Hong Kong Vehicle Sprite Asset Library

Self-contained transparent-background studio **rear-view WebP** vehicle sprites and calibrated `lightSpec` metadata modeled directly after the `TESLA_PHOTO_B64` + `TESLA_LIGHT_SPEC` + `drawPhotoTesla()` pipeline in `index.html`.

## Directory Layout

| Path | Description |
| --- | --- |
| `raw/<id>.jpg` | Studio rear-view chroma-key source renders (`#00FF00` green key; `#FF00FF` magenta key for emerald-roofed `hk_minibus`) |
| `webp/<id>.webp` | Clean transparent-background WebP sprites (`quality=80`, `method=6`), wheels flush at `y = h - 1` |
| `ai-vehicles-b64.json` | Ready-to-embed JSON map (`id -> base64 webp string`) for zero-network inline runtime usage in `index.html` |
| `manifest.json` | Vehicle catalog with `w`, `h`, physical `L/W/H` (m), `spdMult`, `prefLanes`, `bytes`, and calibrated `lightSpec` |
| `contact_sheet.png` | 3×3 dark-asphalt (`#1c2432`) cutout QA inspection sheet |
| `contact_sheet_lights.png` | 3×3 dark-asphalt sheet overlaid with calibrated brake/signal/CHMSL/strobe reticles |
| `preview.html` | Standalone interactive visual manager (Dark Asphalt / Wet Night / Light Asphalt / Alpha Check + live LED & strobe preview) |
| `process_vehicles.py` | Reusable Python (Pillow + NumPy) chroma-key flood-fill, spill suppression, cabin glass neutralization, crop, WebP & manifest generator |
| `process_vehicles.mjs` | Node.js CLI wrapper to rebuild & verify WebP headers, Base64 parity, `lightSpec` schema, and byte budgets |

## Vehicle Fleet (9 Authentic Hong Kong Highway & Garage Vehicles)

| ID | Vehicle | Kind | Sprite | WebP Size | L × W × H (m) | Speed Mult | Preferred Lanes | Emergency |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `hk_taxi` | HK Red Urban Taxi · 紅的 | `taxi` | `300×267` | ~12.3 KB | `4.69 × 1.72 × 1.52` | `0.98` | `[0, 1, 2]` | No |
| `hk_bus` | HK Double-Decker Bus · 九巴雙層巴 | `bus` | `240×398` | ~14.3 KB | `12.00 × 2.55 × 4.38` | `0.72` | `[2, 3]` | No |
| `hk_minibus` | HK Green Minibus · 專線小巴 | `minibus` | `300×344` | ~13.5 KB | `6.99 × 2.08 × 2.63` | `0.90` | `[1, 2, 3]` | No |
| `mpv_alphard` | Executive MPV · Alphard | `mpv` | `300×306` | ~12.7 KB | `4.99 × 1.85 × 1.94` | `0.96` | `[0, 1, 2]` | No |
| `luxury_suv` | Performance SUV · Cayenne | `suv` | `300×245` | ~10.1 KB | `4.93 × 1.98 × 1.69` | `1.02` | `[0, 1]` | No |
| `supercar_gt` | Sports GT Supercar · 911 GT | `supercar` | `300×191` | ~10.0 KB | `4.52 × 1.90 × 1.30` | `1.12` | `[0, 1]` | No |
| `box_truck` | Commercial Box Truck · 貨車 | `truck` | `240×342` | ~9.1 KB | `6.40 × 2.20 × 2.95` | `0.76` | `[2, 3]` | No |
| `hk_police` | HK Traffic Police SUV · 交通警 | `police` | `300×272` | ~15.1 KB | `4.92 × 2.00 × 1.82` | `1.18` | `[0, 1]` | **Yes** |
| `hk_ambulance` | HK FSD Ambulance · 救護車 | `ambulance` | `300×333` | ~18.7 KB | `5.93 × 2.12 × 2.72` | `1.14` | `[0, 1, 2]` | **Yes** |

**Total Payload:** `~115.8 KB` binary WebP (`~154.4 KB` Base64).

## `lightSpec` Coordinate Convention (Matches `drawPhotoTesla`)

All sprites are drawn anchored at bottom-center `(cx, botY)` via `ctx.drawImage(sprite, -drawW * 0.5, -drawH, drawW, drawH)`:
- **Horizontal offset:** `x = ±drawW * u` (`u ∈ [0, 0.5]`, symmetrical around `0`)
- **Vertical offset:** `y = drawH * v` (`v ∈ [-1.0, 0.0]`, where `0` is tire ground contact and `-1.0` is top edge)
- Fields:
  - `uBrk`, `vBrk`: Left/right brake light center
  - `uSig`, `vSig`: Left/right amber turn signal center
  - `chV`: Optional center high-mounted stop lamp (`null` if absent)
  - `isEmergency`: `true` for HK Traffic Police & HK FSD Ambulance
  - `strobeY`, `strobeU`: Roof red/blue emergency lightbar vertical & horizontal pod offsets

## Rebuilding & Verifying Assets

```bash
# Full rebuild (Python Pillow + NumPy) + Node.js integrity & budget check
node assets/vehicles/process_vehicles.mjs

# Verify existing bundle without regenerating WebP files
node assets/vehicles/process_vehicles.mjs --verify

# Or run the Python pipeline directly
python3 assets/vehicles/process_vehicles.py
```

## Previewing Visually

Serve the repository with `npm run dev` (or any static server) and open `/assets/vehicles/preview.html`, or inspect `assets/vehicles/contact_sheet.png` and `assets/vehicles/contact_sheet_lights.png` directly.
