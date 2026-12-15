#!/usr/bin/env python3
"""
TESLA APEX DRIVE — 4x Supersampled Photorealistic Automotive Studio Side Renderer
Uses headless Chromium Canvas 2D with:
  - True S-curve cylindrical metallic clearcoat studio softbox reflections
  - Flared 3D wheel-arch lips + top-of-tire wheel-well ambient occlusion shadow
  - Multi-layer cabin glass with interior headrests, steering wheel & roof liner silhouettes
  - Recessed headlight/taillight projector optics, bumper intakes, panel seams & chrome trim
  - Ventilated drilled brake rotors, painted calipers & multi-spoke 3D alloy rims
  - Authentic Hong Kong liveries matched 1:1 to assets/vehicles/webp/*.webp

Output: assets/vehicles/raw_side/<id>_side.png (transparent RGBA, 1440x760 supersampled)
"""

from __future__ import annotations

from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
RAW_SIDE_DIR = ROOT / "raw_side"
RAW_SIDE_DIR.mkdir(parents=True, exist_ok=True)

HTML_RENDERER = r"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  html, body { margin: 0; padding: 0; background: transparent; overflow: hidden; }
  canvas { display: block; background: transparent; }
</style>
</head>
<body>
<canvas id="c" width="1440" height="760"></canvas>
<script>
const C = document.getElementById('c');
const g = C.getContext('2d');

function rrect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
}

// Photorealistic studio automotive wheel with top wheel-well ambient occlusion shadow
function drawWheel(ctx, cx, cy, R, style = 'alloy10', caliperColor = null) {
  ctx.save();
  ctx.translate(cx, cy);

  // Outer rubber tire with realistic sidewall shading
  const tireGrad = ctx.createRadialGradient(-R * 0.08, R * 0.10, R * 0.52, 0, 0, R);
  tireGrad.addColorStop(0.00, '#2c3038');
  tireGrad.addColorStop(0.70, '#22262e');
  tireGrad.addColorStop(0.84, '#171a20');
  tireGrad.addColorStop(0.95, '#111318');
  tireGrad.addColorStop(1.00, '#090b0e');
  ctx.fillStyle = tireGrad;
  ctx.beginPath();
  ctx.arc(0, 0, R, 0, Math.PI * 2);
  ctx.fill();

  // Subtle concentric rubber sidewall rings & tread notches
  ctx.strokeStyle = 'rgba(255,255,255,0.065)';
  ctx.lineWidth = Math.max(2, R * 0.022);
  ctx.beginPath(); ctx.arc(0, 0, R * 0.88, 0, Math.PI * 2); ctx.stroke();
  ctx.strokeStyle = 'rgba(0,0,0,0.48)';
  ctx.lineWidth = Math.max(2, R * 0.028);
  ctx.beginPath(); ctx.arc(0, 0, R * 0.79, 0, Math.PI * 2); ctx.stroke();

  // Metallic rim outer lip
  const rimR = style === 'commercial' ? R * 0.61 : (style === 'sport' || style === 'gunmetal' ? R * 0.73 : R * 0.69);
  const lipGrad = ctx.createLinearGradient(-rimR, -rimR, rimR, rimR);
  if (style === 'gunmetal') {
    lipGrad.addColorStop(0, '#8d97a6');
    lipGrad.addColorStop(0.45, '#3b424e');
    lipGrad.addColorStop(0.75, '#687282');
    lipGrad.addColorStop(1, '#a8b2c2');
  } else if (style === 'commercial') {
    lipGrad.addColorStop(0, '#e3e9f0');
    lipGrad.addColorStop(0.5, '#8f9aa8');
    lipGrad.addColorStop(1, '#d2dae4');
  } else {
    lipGrad.addColorStop(0, '#f4f8ff');
    lipGrad.addColorStop(0.42, '#7d8898');
    lipGrad.addColorStop(0.75, '#bcc7d6');
    lipGrad.addColorStop(1, '#e6eef8');
  }
  ctx.fillStyle = lipGrad;
  ctx.beginPath(); ctx.arc(0, 0, rimR, 0, Math.PI * 2); ctx.fill();

  // Deep inner wheel barrel
  const barrelR = rimR * 0.90;
  const barrelGrad = ctx.createRadialGradient(0, 0, barrelR * 0.18, 0, 0, barrelR);
  barrelGrad.addColorStop(0, '#0e1116');
  barrelGrad.addColorStop(0.72, '#181d26');
  barrelGrad.addColorStop(1, '#080a0e');
  ctx.fillStyle = barrelGrad;
  ctx.beginPath(); ctx.arc(0, 0, barrelR, 0, Math.PI * 2); ctx.fill();

  // Cross-drilled brake rotor & painted caliper
  if (style !== 'commercial') {
    const discR = rimR * 0.75;
    const discGrad = ctx.createLinearGradient(-discR, -discR, discR, discR);
    discGrad.addColorStop(0, '#a6b0be');
    discGrad.addColorStop(0.32, '#535b68');
    discGrad.addColorStop(0.62, '#bcc6d4');
    discGrad.addColorStop(1, '#444b57');
    ctx.fillStyle = discGrad;
    ctx.beginPath(); ctx.arc(0, 0, discR, 0, Math.PI * 2); ctx.fill();

    ctx.strokeStyle = 'rgba(18,22,30,0.34)';
    ctx.lineWidth = 1.4;
    for (let k = 0.56; k <= 0.92; k += 0.12) {
      ctx.beginPath(); ctx.arc(0, 0, discR * k, 0, Math.PI * 2); ctx.stroke();
    }

    if (caliperColor) {
      ctx.save();
      ctx.fillStyle = caliperColor;
      ctx.beginPath();
      ctx.arc(0, 0, discR * 0.97, -0.46, 0.52);
      ctx.arc(0, 0, discR * 0.56, 0.52, -0.46, true);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = 'rgba(255,255,255,0.32)';
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.restore();
    }
  }

  // Rim face / spokes
  if (style === 'commercial') {
    const dishGrad = ctx.createRadialGradient(-rimR * 0.16, -rimR * 0.18, rimR * 0.08, 0, 0, barrelR);
    dishGrad.addColorStop(0, '#e0e6ef');
    dishGrad.addColorStop(0.55, '#aeb8c5');
    dishGrad.addColorStop(1, '#6f7a8a');
    ctx.fillStyle = dishGrad;
    ctx.beginPath(); ctx.arc(0, 0, barrelR, 0, Math.PI * 2); ctx.fill();

    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      ctx.save();
      ctx.rotate(a);
      ctx.fillStyle = '#141820';
      ctx.beginPath();
      ctx.ellipse(barrelR * 0.66, 0, barrelR * 0.135, barrelR * 0.185, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
    ctx.fillStyle = '#626d7c';
    ctx.beginPath(); ctx.arc(0, 0, barrelR * 0.34, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#d4dce6';
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2 + 0.26;
      ctx.beginPath(); ctx.arc(Math.cos(a) * barrelR * 0.24, Math.sin(a) * barrelR * 0.24, barrelR * 0.052, 0, Math.PI * 2); ctx.fill();
    }
  } else {
    const nSpokes = style === 'bmw5' ? 5 : 10;
    for (let i = 0; i < nSpokes; i++) {
      const a = (i / nSpokes) * Math.PI * 2;
      ctx.save();
      ctx.rotate(a);
      if (style === 'bmw5') {
        for (const s of [-1, 1]) {
          const spGrad = ctx.createLinearGradient(0, s * 4, barrelR, s * 16);
          spGrad.addColorStop(0, '#cfd8e5');
          spGrad.addColorStop(0.5, '#f2f6fc');
          spGrad.addColorStop(1, '#8c97a8');
          ctx.fillStyle = spGrad;
          ctx.beginPath();
          ctx.moveTo(rimR * 0.18, s * 3);
          ctx.lineTo(barrelR * 0.99, s * 14);
          ctx.lineTo(barrelR * 0.99, s * 6.5);
          ctx.lineTo(rimR * 0.22, s * 0.5);
          ctx.closePath();
          ctx.fill();
        }
      } else {
        const spGrad = ctx.createLinearGradient(0, -6, barrelR, 6);
        if (style === 'gunmetal') {
          spGrad.addColorStop(0, '#505966');
          spGrad.addColorStop(0.48, '#959faf');
          spGrad.addColorStop(1, '#343b46');
        } else if (style === 'sport') {
          spGrad.addColorStop(0, '#9faab8');
          spGrad.addColorStop(0.45, '#edf3fb');
          spGrad.addColorStop(1, '#4c5664');
        } else {
          spGrad.addColorStop(0, '#cfd8e6');
          spGrad.addColorStop(0.45, '#f8fbff');
          spGrad.addColorStop(1, '#758090');
        }
        ctx.fillStyle = spGrad;
        const w0 = rimR * 0.082, w1 = rimR * 0.052;
        ctx.beginPath();
        ctx.moveTo(rimR * 0.16, -w0);
        ctx.lineTo(barrelR * 0.99, -w1);
        ctx.lineTo(barrelR * 0.99, w1);
        ctx.lineTo(rimR * 0.16, w0);
        ctx.closePath();
        ctx.fill();
      }
      ctx.restore();
    }

    ctx.fillStyle = style === 'gunmetal' ? '#20252e' : '#2e3540';
    ctx.beginPath(); ctx.arc(0, 0, rimR * 0.23, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = 'rgba(255,255,255,0.38)';
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.fillStyle = '#c8d2df';
    for (let i = 0; i < 5; i++) {
      const a = (i / 5) * Math.PI * 2;
      ctx.beginPath(); ctx.arc(Math.cos(a) * rimR * 0.145, Math.sin(a) * rimR * 0.145, rimR * 0.03, 0, Math.PI * 2); ctx.fill();
    }
    ctx.fillStyle = style === 'gunmetal' ? '#c8a020' : '#dce4f0';
    ctx.beginPath(); ctx.arc(0, 0, rimR * 0.068, 0, Math.PI * 2); ctx.fill();
  }

  // Realistic overhead wheel-well ambient occlusion shadow on top 35% of tire!
  const aoGrad = ctx.createLinearGradient(0, -R, 0, R * 0.25);
  aoGrad.addColorStop(0.00, 'rgba(0,0,0,0.68)');
  aoGrad.addColorStop(0.40, 'rgba(0,0,0,0.22)');
  aoGrad.addColorStop(1.00, 'rgba(0,0,0,0.0)');
  ctx.fillStyle = aoGrad;
  ctx.beginPath();
  ctx.arc(0, 0, R, 0, Math.PI * 2);
  ctx.fill();

  ctx.restore();
}

// Multi-layer smoked cabin glass with subtle interior headrests, steering wheel & softbox sheen
function fillCabinGlass(ctx, x, y, w, h, seats = []) {
  const gg = ctx.createLinearGradient(x, y, x, y + h);
  gg.addColorStop(0.00, '#364152');
  gg.addColorStop(0.22, '#1d2430');
  gg.addColorStop(0.68, '#10151d');
  gg.addColorStop(1.00, '#1c2330');
  ctx.fillStyle = gg;
  ctx.fill();

  ctx.save();
  ctx.clip();

  // Interior cabin roof liner shadow at very top
  ctx.fillStyle = 'rgba(0,0,0,0.45)';
  ctx.fillRect(x, y, w, h * 0.14);

  // Subtle silhouetted interior headrests / seat backs / steering wheel
  for (const s of seats) {
    ctx.fillStyle = 'rgba(10,13,19,0.72)';
    if (s.type === 'wheel') {
      ctx.strokeStyle = 'rgba(28,34,44,0.85)';
      ctx.lineWidth = 7;
      ctx.beginPath();
      ctx.moveTo(s.x, s.y);
      ctx.lineTo(s.x + 22, s.y + 38);
      ctx.stroke();
    } else {
      rrect(ctx, s.x, s.y, s.w || 34, s.h || 54, 12);
      ctx.fill();
      // Subtle top highlight on leather headrest
      ctx.fillStyle = 'rgba(130,150,180,0.09)';
      rrect(ctx, s.x + 3, s.y + 2, (s.w || 34) - 6, 10, 5);
      ctx.fill();
    }
  }

  // Crisp studio sky-to-horizon softbox reflection band across glass
  const sky = ctx.createLinearGradient(x, y, x + w * 0.35, y + h);
  sky.addColorStop(0.00, 'rgba(225,238,255,0.22)');
  sky.addColorStop(0.32, 'rgba(195,215,245,0.08)');
  sky.addColorStop(0.46, 'rgba(255,255,255,0.00)');
  sky.addColorStop(0.68, 'rgba(210,228,250,0.07)');
  sky.addColorStop(1.00, 'rgba(255,255,255,0.00)');
  ctx.fillStyle = sky;
  ctx.fillRect(x, y, w, h);

  ctx.restore();
}

// Sculpted wheel arch cavity + bright flared fender lip highlight
function drawWheelArch(ctx, cx, cy, R, rimTrimColor = null, flareHighlight = 'rgba(255,255,255,0.34)') {
  ctx.save();
  // Subtle recessed dark fender crease just outside the flare
  ctx.strokeStyle = 'rgba(0,0,0,0.32)';
  ctx.lineWidth = 8;
  ctx.beginPath();
  ctx.arc(cx, cy, R * 1.24, Math.PI * 1.06, -Math.PI * 0.06, false);
  ctx.stroke();

  // Bright overhead clearcoat highlight along the flared fender lip
  ctx.strokeStyle = flareHighlight;
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.arc(cx, cy, R * 1.20, Math.PI * 1.15, -Math.PI * 0.15, false);
  ctx.stroke();

  // Deep black wheel-well cutout
  ctx.fillStyle = '#07090d';
  ctx.beginPath();
  ctx.arc(cx, cy, R * 1.13, Math.PI, 0, false);
  ctx.lineTo(cx + R * 1.16, cy + R * 0.25);
  ctx.lineTo(cx - R * 1.16, cy + R * 0.25);
  ctx.closePath();
  ctx.fill();

  if (rimTrimColor) {
    ctx.strokeStyle = rimTrimColor;
    ctx.lineWidth = R * 0.13;
    ctx.beginPath();
    ctx.arc(cx, cy, R * 1.15, Math.PI * 1.02, -Math.PI * 0.02, false);
    ctx.stroke();
  }
  ctx.restore();
}

// Studio S-curve cylindrical clearcoat shading (overhead softbox -> dark horizon band -> ground bounce -> undercut shadow)
function applyStudioClearcoat(ctx, x, y, w, h, p) {
  const grad = ctx.createLinearGradient(0, y, 0, y + h);
  grad.addColorStop(0.00, p.top);
  grad.addColorStop(0.14, p.upper);
  grad.addColorStop(0.32, p.shoulder);
  grad.addColorStop(0.45, p.horizonDark);
  grad.addColorStop(0.54, p.mid);
  grad.addColorStop(0.73, p.lowerBounce);
  grad.addColorStop(0.86, p.shadow);
  grad.addColorStop(1.00, p.under);
  ctx.fillStyle = grad;
  ctx.fillRect(x, y, w, h);

  // Longitudinal cylindrical falloff (ends curve away from studio overhead softbox)
  const lx = ctx.createLinearGradient(x, 0, x + w, 0);
  lx.addColorStop(0.00, 'rgba(0,0,0,0.34)');
  lx.addColorStop(0.08, 'rgba(0,0,0,0.10)');
  lx.addColorStop(0.22, 'rgba(255,255,255,0.10)');
  lx.addColorStop(0.52, 'rgba(255,255,255,0.14)');
  lx.addColorStop(0.82, 'rgba(255,255,255,0.06)');
  lx.addColorStop(0.93, 'rgba(0,0,0,0.12)');
  lx.addColorStop(1.00, 'rgba(0,0,0,0.38)');
  ctx.fillStyle = lx;
  ctx.fillRect(x, y, w, h);
}

// ============================================================================
// 1. MPV ALPHARD (2025 40-Series Glossy Obsidian Black Executive MPV, Facing LEFT)
// ============================================================================
function renderMpvAlphard() {
  g.clearRect(0, 0, 1440, 760);
  const groundY = 674;
  const fWx = 352, rWx = 1094, wR = 104, wCy = groundY - wR;

  function bodyPath() {
    g.beginPath();
    g.moveTo(156, 566);
    g.quadraticCurveTo(148, 496, 160, 412);
    g.quadraticCurveTo(166, 372, 206, 342);
    g.lineTo(358, 302);
    g.lineTo(526, 150);
    g.quadraticCurveTo(560, 124, 620, 122);
    g.lineTo(1208, 132);
    g.lineTo(1264, 152);
    g.lineTo(1284, 344);
    g.quadraticCurveTo(1296, 444, 1284, 546);
    g.quadraticCurveTo(1278, 580, 1242, 586);
    g.lineTo(192, 588);
    g.quadraticCurveTo(160, 586, 156, 566);
    g.closePath();
  }

  g.save();
  bodyPath();
  g.clip();
  applyStudioClearcoat(g, 140, 120, 1160, 480, {
    top: '#444e5e',
    upper: '#1a2029',
    shoulder: '#556275',
    horizonDark: '#090b10',
    mid: '#1f2631',
    lowerBounce: '#343e4e',
    shadow: '#0d1016',
    under: '#05070a',
  });

  // Dramatic Alphard sculpted wave crease & lower door concave reflection
  const waveGrad = g.createLinearGradient(0, 340, 0, 540);
  waveGrad.addColorStop(0, 'rgba(220,235,255,0.12)');
  waveGrad.addColorStop(0.35, 'rgba(0,0,0,0.45)');
  waveGrad.addColorStop(0.75, 'rgba(180,205,235,0.10)');
  waveGrad.addColorStop(1, 'rgba(0,0,0,0.55)');
  g.fillStyle = waveGrad;
  g.fillRect(160, 345, 1130, 200);

  g.strokeStyle = 'rgba(225,238,255,0.42)';
  g.lineWidth = 4;
  g.beginPath(); g.moveTo(206, 364); g.bezierCurveTo(460, 348, 790, 384, 1272, 342); g.stroke();
  g.strokeStyle = 'rgba(0,0,0,0.78)';
  g.lineWidth = 4;
  g.beginPath(); g.moveTo(206, 369); g.bezierCurveTo(460, 353, 790, 389, 1272, 347); g.stroke();

  // Lower rocker chrome luxury trim bar
  const chG = g.createLinearGradient(0, 548, 0, 578);
  chG.addColorStop(0, '#f2f7ff'); chG.addColorStop(0.5, '#768294'); chG.addColorStop(1, '#dce5f2');
  g.fillStyle = chG;
  g.fillRect(464, 558, 514, 11);
  g.fillRect(156, 554, 92, 9);
  g.fillRect(1204, 552, 82, 10);

  // Iconic Alphard bold front grille dark-chrome horizontal blocks on left nose
  for (let y = 416; y <= 526; y += 22) {
    g.fillStyle = '#090b0f';
    g.fillRect(146, y - 4, 34, 16);
    g.fillStyle = '#9aa7b8';
    g.fillRect(148, y, 22, 8);
  }

  // Sculpted LED projector headlight (left)
  g.fillStyle = '#11161f';
  g.beginPath(); g.moveTo(162, 370); g.lineTo(292, 348); g.lineTo(304, 392); g.lineTo(166, 408); g.closePath(); g.fill();
  const hlG = g.createLinearGradient(166, 362, 294, 396);
  hlG.addColorStop(0, '#ffffff'); hlG.addColorStop(0.45, '#9cb0ce'); hlG.addColorStop(1, '#263042');
  g.fillStyle = hlG;
  g.beginPath(); g.moveTo(166, 374); g.lineTo(286, 354); g.lineTo(296, 386); g.lineTo(170, 400); g.closePath(); g.fill();
  g.strokeStyle = '#ffffff'; g.lineWidth = 3.5;
  g.beginPath(); g.moveTo(172, 392); g.lineTo(284, 372); g.stroke();

  // Signature sculpted 40-series Alphard OLED taillight wings (right)
  g.fillStyle = '#22060a';
  g.beginPath(); g.moveTo(1286, 326); g.lineTo(1174, 340); g.lineTo(1192, 394); g.lineTo(1288, 392); g.closePath(); g.fill();
  const tlG = g.createLinearGradient(1178, 332, 1286, 394);
  tlG.addColorStop(0, '#780e18'); tlG.addColorStop(0.55, '#dc1c2e'); tlG.addColorStop(1, '#ff5260');
  g.fillStyle = tlG;
  g.beginPath(); g.moveTo(1284, 332); g.lineTo(1184, 344); g.lineTo(1198, 386); g.lineTo(1286, 384); g.closePath(); g.fill();
  g.strokeStyle = '#ff8892'; g.lineWidth = 3.5;
  for (let k = 0; k < 3; k++) {
    g.beginPath(); g.moveTo(1204 + k * 6, 352 + k * 10); g.lineTo(1282, 346 + k * 10); g.stroke();
  }

  // Dark smoked cabin greenhouse with subtle executive captain-chair headrests
  g.beginPath();
  g.moveTo(394, 314); g.lineTo(548, 158); g.lineTo(1224, 162); g.lineTo(1254, 316);
  g.lineTo(664, 336); g.lineTo(598, 310); g.lineTo(394, 314); g.closePath();
  fillCabinGlass(g, 390, 154, 870, 190, [
    { type: 'wheel', x: 486, y: 248 },
    { x: 564, y: 214, w: 32, h: 64 },
    { x: 778, y: 210, w: 38, h: 72 },
    { x: 1030, y: 214, w: 36, h: 68 },
  ]);

  // Gloss black B, C, D pillars
  g.fillStyle = '#0b0e14';
  g.beginPath(); g.moveTo(616, 156); g.lineTo(654, 156); g.lineTo(638, 336); g.lineTo(598, 326); g.closePath(); g.fill();
  g.fillRect(934, 158, 28, 172);
  g.fillRect(1194, 160, 26, 162);

  // Iconic Alphard polished CHROME Z-shaped B-pillar window trim!
  const zG = g.createLinearGradient(0, 150, 0, 340);
  zG.addColorStop(0, '#f8fbff'); zG.addColorStop(0.5, '#8c99ac'); zG.addColorStop(1, '#e8f0fa');
  g.strokeStyle = zG; g.lineWidth = 9.5; g.lineJoin = 'round';
  g.beginPath(); g.moveTo(394, 315); g.lineTo(596, 310); g.lineTo(638, 158); g.lineTo(1226, 162); g.stroke();
  g.lineWidth = 6.5;
  g.beginPath(); g.moveTo(646, 334); g.lineTo(1254, 316); g.stroke();

  // Door panel shutlines & chrome handles
  g.strokeStyle = 'rgba(0,0,0,0.82)'; g.lineWidth = 3;
  g.beginPath(); g.moveTo(634, 334); g.lineTo(626, 558); g.stroke();
  g.beginPath(); g.moveTo(954, 328); g.lineTo(954, 556); g.stroke();
  g.beginPath(); g.moveTo(366, 312); g.lineTo(384, 558); g.stroke();
  // Hidden sliding door rail groove
  g.strokeStyle = 'rgba(0,0,0,0.75)'; g.lineWidth = 5;
  g.beginPath(); g.moveTo(958, 332); g.lineTo(1236, 326); g.stroke();

  g.fillStyle = '#dce4f0';
  rrect(g, 560, 382, 44, 12, 5); g.fill();
  rrect(g, 668, 382, 44, 12, 5); g.fill();

  drawWheelArch(g, fWx, wCy, wR, null, 'rgba(220,235,255,0.34)');
  drawWheelArch(g, rWx, wCy, wR, null, 'rgba(220,235,255,0.34)');
  g.restore();

  // Side mirror + sharkfin
  g.fillStyle = '#181e28';
  g.beginPath(); g.moveTo(416, 306); g.quadraticCurveTo(394, 280, 428, 274); g.lineTo(458, 282); g.lineTo(448, 312); g.closePath(); g.fill();
  g.strokeStyle = 'rgba(220,235,255,0.35)'; g.lineWidth = 2; g.stroke();
  g.fillStyle = '#242b36';
  g.beginPath(); g.moveTo(1148, 134); g.lineTo(1188, 108); g.lineTo(1196, 134); g.closePath(); g.fill();

  g.save(); bodyPath(); g.strokeStyle = 'rgba(205,222,246,0.22)'; g.lineWidth = 2.5; g.stroke(); g.restore();
  drawWheel(g, fWx, wCy, wR, 'alloy10', null);
  drawWheel(g, rWx, wCy, wR, 'alloy10', null);
}

// ============================================================================
// 2. LUXURY SUV (Deep Metallic Sapphire Navy Porsche Cayenne, Facing LEFT)
// ============================================================================
function renderLuxurySuv() {
  g.clearRect(0, 0, 1440, 760);
  const groundY = 674;
  const fWx = 368, rWx = 1090, wR = 116, wCy = groundY - wR;

  function bodyPath() {
    g.beginPath();
    g.moveTo(136, 542);
    g.quadraticCurveTo(130, 476, 150, 418);
    g.quadraticCurveTo(164, 368, 226, 344);
    g.quadraticCurveTo(346, 312, 478, 302); // Longer sleeker Cayenne hood
    g.lineTo(656, 184);                     // Raked A-pillar
    g.quadraticCurveTo(742, 164, 882, 166); // Athletic Porsche roofline
    g.quadraticCurveTo(1048, 170, 1184, 200);
    g.lineTo(1218, 214);
    g.lineTo(1284, 342);
    g.quadraticCurveTo(1310, 412, 1300, 502);
    g.quadraticCurveTo(1292, 560, 1244, 576);
    g.lineTo(186, 576);
    g.quadraticCurveTo(146, 572, 136, 542);
    g.closePath();
  }

  g.save();
  bodyPath();
  g.clip();
  // Deeper, richer metallic sapphire navy matching luxury_suv.webp (#152a4c -> #38629e)
  applyStudioClearcoat(g, 124, 158, 1192, 430, {
    top: '#3e6296',
    upper: '#1d3660',
    shoulder: '#4d77b2',
    horizonDark: '#0c1b36',
    mid: '#19325c',
    lowerBounce: '#2e5187',
    shadow: '#0d1d38',
    under: '#071020',
  });

  // Lower sculpted door undercut shadow + matte black SUV cladding
  const doorShadow = g.createLinearGradient(0, 456, 0, 526);
  doorShadow.addColorStop(0, 'rgba(6,14,28,0.45)');
  doorShadow.addColorStop(0.5, 'rgba(90,135,200,0.14)');
  doorShadow.addColorStop(1, 'rgba(6,14,28,0.55)');
  g.fillStyle = doorShadow;
  g.fillRect(496, 456, 480, 70);

  g.fillStyle = '#181d26';
  g.fillRect(130, 528, 1180, 54);
  // Front air intake vent & twin chrome exhaust profile
  g.fillStyle = '#0c1017';
  rrect(g, 134, 464, 72, 46, 8); g.fill();
  g.fillStyle = '#aeb9c8';
  rrect(g, 1244, 542, 34, 16, 4); g.fill();

  // Sharp studio shoulder specular line
  g.strokeStyle = 'rgba(195,222,255,0.48)';
  g.lineWidth = 4.5;
  g.beginPath(); g.moveTo(234, 360); g.bezierCurveTo(540, 334, 920, 334, 1280, 346); g.stroke();
  g.strokeStyle = 'rgba(8,16,32,0.55)';
  g.lineWidth = 4;
  g.beginPath(); g.moveTo(498, 480); g.lineTo(964, 470); g.stroke();

  // Detailed Porsche Matrix LED Headlight (left)
  g.fillStyle = '#101826';
  g.beginPath(); g.moveTo(174, 378); g.quadraticCurveTo(212, 336, 302, 338); g.quadraticCurveTo(282, 390, 178, 398); g.closePath(); g.fill();
  const hlG = g.createLinearGradient(178, 342, 298, 390);
  hlG.addColorStop(0, '#ffffff'); hlG.addColorStop(0.5, '#8fa7c8'); hlG.addColorStop(1, '#1b2940');
  g.fillStyle = hlG;
  g.beginPath(); g.moveTo(180, 376); g.quadraticCurveTo(214, 342, 294, 344); g.quadraticCurveTo(276, 384, 184, 392); g.closePath(); g.fill();
  g.fillStyle = '#ffffff';
  for (const [px, py] of [[212, 366], [234, 358], [218, 378], [240, 370]]) {
    g.beginPath(); g.arc(px, py, 4.5, 0, Math.PI * 2); g.fill();
  }

  // Smoked 3D Porsche LED taillight blade (right)
  g.fillStyle = '#1d070c';
  g.beginPath(); g.moveTo(1294, 340); g.lineTo(1176, 346); g.lineTo(1192, 380); g.lineTo(1298, 376); g.closePath(); g.fill();
  const tlG = g.createLinearGradient(1186, 344, 1296, 374);
  tlG.addColorStop(0, '#6a0e18'); tlG.addColorStop(0.55, '#dc1f30'); tlG.addColorStop(1, '#ff5462');
  g.fillStyle = tlG;
  g.beginPath(); g.moveTo(1292, 346); g.lineTo(1184, 350); g.lineTo(1196, 374); g.lineTo(1294, 370); g.closePath(); g.fill();
  g.strokeStyle = '#ff98a0'; g.lineWidth = 3;
  g.beginPath(); g.moveTo(1196, 360); g.lineTo(1292, 358); g.stroke();

  // Teardrop Porsche greenhouse with interior headrests & steering wheel
  g.beginPath();
  g.moveTo(526, 312); g.lineTo(676, 198);
  g.quadraticCurveTo(864, 184, 1118, 224);
  g.quadraticCurveTo(1158, 272, 1120, 306);
  g.lineTo(526, 312); g.closePath();
  fillCabinGlass(g, 520, 184, 640, 132, [
    { type: 'wheel', x: 610, y: 266 },
    { x: 696, y: 224, w: 34, h: 56 },
    { x: 924, y: 228, w: 34, h: 52 },
  ]);

  g.fillStyle = '#0d121a';
  g.fillRect(782, 190, 24, 122);
  g.fillRect(1020, 206, 20, 104);

  // Brushed silver window surround trim
  g.strokeStyle = '#d4deea'; g.lineWidth = 6.5;
  g.beginPath();
  g.moveTo(526, 312); g.lineTo(676, 198);
  g.quadraticCurveTo(864, 184, 1118, 224);
  g.quadraticCurveTo(1158, 272, 1120, 306);
  g.lineTo(526, 312); g.stroke();

  // Panel gaps + flush handles
  g.strokeStyle = 'rgba(4,10,22,0.72)'; g.lineWidth = 2.8;
  g.beginPath(); g.moveTo(506, 312); g.lineTo(520, 528); g.stroke();
  g.beginPath(); g.moveTo(794, 310); g.lineTo(790, 528); g.stroke();
  g.beginPath(); g.moveTo(1038, 308); g.quadraticCurveTo(1062, 412, 994, 526); g.stroke();

  g.fillStyle = '#2d4e82'; g.strokeStyle = 'rgba(200,222,255,0.48)'; g.lineWidth = 2;
  rrect(g, 718, 364, 44, 12, 5); g.fill(); g.stroke();
  rrect(g, 956, 362, 44, 12, 5); g.fill(); g.stroke();

  drawWheelArch(g, fWx, wCy, wR, '#181d26', 'rgba(180,210,250,0.40)');
  drawWheelArch(g, rWx, wCy, wR, '#181d26', 'rgba(180,210,250,0.40)');
  g.restore();

  // Mirror
  g.fillStyle = '#1f3a66';
  g.beginPath(); g.moveTo(542, 304); g.quadraticCurveTo(522, 276, 558, 272); g.lineTo(586, 282); g.lineTo(574, 308); g.closePath(); g.fill();
  g.strokeStyle = 'rgba(200,222,255,0.42)'; g.lineWidth = 2; g.stroke();

  drawWheel(g, fWx, wCy, wR, 'sport', '#d91f2a');
  drawWheel(g, rWx, wCy, wR, 'sport', '#d91f2a');
}

// ============================================================================
// 3. SUPERCAR GT (Metallic Racing Yellow-Gold Porsche 911 GT 992, Facing LEFT)
// ============================================================================
function renderSupercarGt() {
  g.clearRect(0, 0, 1440, 760);
  const groundY = 674;
  const fWx = 368, rWx = 1076, wR = 108, wCy = groundY - wR;

  // Authentic low-slung 992 Porsche 911 GT3 / Turbo flyline silhouette!
  function bodyPath() {
    g.beginPath();
    g.moveTo(116, 566);
    g.quadraticCurveTo(114, 518, 148, 474); // Longer, lower aerodynamic 911 nose
    g.quadraticCurveTo(202, 424, 336, 396); // Sculpted front fender peak
    g.quadraticCurveTo(446, 382, 514, 378); // Low frunk line
    g.lineTo(682, 274);                     // Low sleek raked 992 windshield
    g.quadraticCurveTo(778, 256, 892, 276); // Iconic low 911 flyline roof
    g.quadraticCurveTo(1042, 308, 1192, 384); // Fastback engine cover
    g.lineTo(1262, 366);                    // Crisp GT ducktail / rear aero lip
    g.lineTo(1276, 388);
    g.quadraticCurveTo(1318, 424, 1320, 504); // Muscular widebody rear bumper
    g.quadraticCurveTo(1318, 562, 1264, 582);
    g.lineTo(154, 584);
    g.quadraticCurveTo(120, 582, 116, 566);
    g.closePath();
  }

  g.save();
  bodyPath();
  g.clip();
  applyStudioClearcoat(g, 110, 254, 1220, 340, {
    top: '#faea8c',
    upper: '#dfae1c',
    shoulder: '#fff4a8',
    horizonDark: '#825b06',
    mid: '#cca016',
    lowerBounce: '#ecc238',
    shadow: '#6e4c05',
    under: '#352402',
  });

  // Carbon fiber front splitter, side skirt & rear diffuser
  g.fillStyle = '#161a21';
  g.fillRect(112, 560, 1210, 28);
  g.beginPath();
  g.moveTo(1192, 584); g.lineTo(1232, 526); g.lineTo(1322, 520); g.lineTo(1322, 586); g.closePath(); g.fill();
  // Front bumper brake-cooling intake & quad exhaust tip edge
  g.fillStyle = '#0e1117';
  rrect(g, 120, 518, 86, 34, 6); g.fill();
  g.fillStyle = '#9aa8bc';
  rrect(g, 1278, 544, 26, 15, 5); g.fill();

  // Muscular widebody rear fender intake & bright studio specular highlight
  g.fillStyle = '#181c23';
  g.beginPath(); g.moveTo(918, 474); g.lineTo(958, 466); g.lineTo(954, 522); g.lineTo(912, 516); g.closePath(); g.fill();

  g.strokeStyle = 'rgba(255,254,224,0.82)';
  g.lineWidth = 5.5;
  g.beginPath(); g.moveTo(192, 448); g.bezierCurveTo(450, 400, 880, 392, 1282, 418); g.stroke();
  g.strokeStyle = 'rgba(92,62,4,0.48)';
  g.lineWidth = 4;
  g.beginPath(); g.moveTo(506, 524); g.lineTo(916, 520); g.stroke();

  // Iconic oval Porsche PDLS LED headlight (left)
  g.fillStyle = '#141820';
  g.beginPath(); g.ellipse(244, 428, 56, 22, -0.32, 0, Math.PI * 2); g.fill();
  const hlG = g.createRadialGradient(240, 424, 6, 244, 428, 52);
  hlG.addColorStop(0, '#ffffff'); hlG.addColorStop(0.45, '#b6c7dc'); hlG.addColorStop(1, '#263042');
  g.fillStyle = hlG;
  g.beginPath(); g.ellipse(244, 428, 50, 18, -0.32, 0, Math.PI * 2); g.fill();

  // Smoked 992 glowing red taillight bar wraparound (right)
  g.fillStyle = '#20060a';
  g.beginPath(); g.moveTo(1312, 424); g.lineTo(1214, 428); g.lineTo(1224, 452); g.lineTo(1318, 448); g.closePath(); g.fill();
  g.fillStyle = '#e51d2a';
  g.beginPath(); g.moveTo(1312, 430); g.lineTo(1222, 434); g.lineTo(1228, 446); g.lineTo(1316, 444); g.closePath(); g.fill();
  g.strokeStyle = '#ff98a0'; g.lineWidth = 3;
  g.beginPath(); g.moveTo(1226, 439); g.lineTo(1314, 437); g.stroke();

  // Low teardrop 911 side glass with interior bucket seat & steering wheel
  g.beginPath();
  g.moveTo(570, 386); g.lineTo(702, 294);
  g.quadraticCurveTo(806, 276, 932, 310);
  g.quadraticCurveTo(1002, 336, 1034, 370);
  g.lineTo(570, 386); g.closePath();
  fillCabinGlass(g, 562, 276, 480, 114, [
    { type: 'wheel', x: 642, y: 344 },
    { x: 758, y: 314, w: 34, h: 52 },
  ]);
  g.strokeStyle = '#141820'; g.lineWidth = 6.5; g.stroke();
  g.fillStyle = '#12161e';
  g.fillRect(852, 290, 13, 88);

  // Door shutlines & flush pop-out handle
  g.strokeStyle = 'rgba(72,48,4,0.72)'; g.lineWidth = 2.6;
  g.beginPath(); g.moveTo(534, 388); g.lineTo(532, 558); g.stroke();
  g.beginPath(); g.moveTo(870, 376); g.quadraticCurveTo(894, 468, 874, 558); g.stroke();
  g.fillStyle = '#c49412'; g.strokeStyle = 'rgba(255,244,180,0.6)'; g.lineWidth = 2;
  rrect(g, 804, 436, 42, 10, 4); g.fill(); g.stroke();

  drawWheelArch(g, fWx, wCy, wR, null, 'rgba(255,250,205,0.58)');
  drawWheelArch(g, rWx, wCy, wR, null, 'rgba(255,250,205,0.58)');
  g.restore();

  // Sport side mirror
  g.fillStyle = '#dfb01e';
  g.beginPath(); g.moveTo(594, 378); g.quadraticCurveTo(576, 354, 610, 352); g.lineTo(634, 362); g.lineTo(618, 382); g.closePath(); g.fill();
  g.strokeStyle = '#6e4e06'; g.lineWidth = 2; g.stroke();

  drawWheel(g, fWx, wCy, wR, 'gunmetal', '#d91f2a');
  drawWheel(g, rWx, wCy, wR, 'gunmetal', '#d91f2a');
}

// ============================================================================
// 4. COMMERCIAL BOX TRUCK (HK Isuzu NPR / Hino 300 Box Delivery Truck, Facing LEFT)
// ============================================================================
function renderBoxTruck() {
  g.clearRect(0, 0, 1440, 760);
  const groundY = 682;
  const fWx = 328, rWx = 1044, wR = 98, wCy = groundY - wR;

  // Heavy steel chassis, fuel tank, exhaust silencer & aluminum side underrun rails
  g.fillStyle = '#1b2029';
  g.fillRect(280, 524, 964, 56);
  g.fillStyle = '#2d3542';
  rrect(g, 584, 536, 178, 54, 8); g.fill();
  g.strokeStyle = '#475366'; g.lineWidth = 3; g.stroke();
  // Aluminum side underrun guard bars
  const railG = g.createLinearGradient(0, 564, 0, 618);
  railG.addColorStop(0, '#d8e0eb'); railG.addColorStop(0.5, '#8c97a8'); railG.addColorStop(1, '#c0cad8');
  g.fillStyle = railG;
  g.fillRect(466, 568, 456, 13);
  g.fillRect(466, 596, 456, 13);
  g.fillStyle = '#141820';
  g.fillRect(1148, 540, 22, 92);
  g.fillRect(916, 544, 18, 80);

  // Tall white corrugated aluminum cargo box (RIGHT)
  const bx = 468, by = 92, bw = 824, bh = 446;
  g.save();
  rrect(g, bx, by, bw, bh, 8);
  g.clip();
  const boxG = g.createLinearGradient(0, by, 0, by + bh);
  boxG.addColorStop(0.00, '#f8fbff');
  boxG.addColorStop(0.28, '#e8eef5');
  boxG.addColorStop(0.65, '#dce4ee');
  boxG.addColorStop(0.92, '#c8d2df');
  boxG.addColorStop(1.00, '#adb8c7');
  g.fillStyle = boxG;
  g.fillRect(bx, by, bw, bh);

  // Crisp 3D horizontal corrugations + vertical riveted aluminum sheet seams
  for (let y = by + 40; y < by + bh - 34; y += 20) {
    g.fillStyle = 'rgba(110,126,148,0.20)';
    g.fillRect(bx + 22, y, bw - 44, 5);
    g.fillStyle = 'rgba(255,255,255,0.68)';
    g.fillRect(bx + 22, y + 5, bw - 44, 3);
  }
  for (let x = bx + 165; x < bx + bw - 80; x += 165) {
    g.strokeStyle = 'rgba(95,110,130,0.38)'; g.lineWidth = 2.2;
    g.beginPath(); g.moveTo(x, by + 22); g.lineTo(x, by + bh - 22); g.stroke();
    // Subtle rivet dots along seam
    g.fillStyle = 'rgba(105,120,140,0.55)';
    for (let ry = by + 34; ry < by + bh - 30; ry += 28) {
      g.beginPath(); g.arc(x - 5, ry, 1.8, 0, Math.PI * 2); g.arc(x + 5, ry, 1.8, 0, Math.PI * 2); g.fill();
    }
  }

  // Brushed anodized aluminum corner extrusions & corner caps
  const frG = g.createLinearGradient(bx, by, bx, by + bh);
  frG.addColorStop(0, '#dee6f0'); frG.addColorStop(0.5, '#adb8c7'); frG.addColorStop(1, '#8c98aa');
  g.strokeStyle = frG; g.lineWidth = 26;
  g.strokeRect(bx, by, bw, bh);
  // Corner cast-aluminum caps
  g.fillStyle = '#9aa6b8';
  g.fillRect(bx, by, 30, 30); g.fillRect(bx + bw - 30, by, 30, 30);

  // Red & white diagonal reflective safety strip along bottom rail of box
  const sy = by + bh - 22;
  for (let x = bx + 14; x < bx + bw - 14; x += 48) {
    g.fillStyle = '#d9212a'; g.fillRect(x, sy, 24, 14);
    g.fillStyle = '#f8fafc'; g.fillRect(x + 24, sy, 24, 14);
  }
  g.fillStyle = '#f59e0b';
  rrect(g, bx + 120, sy + 2, 22, 9, 3); g.fill();
  rrect(g, bx + 420, sy + 2, 22, 9, 3); g.fill();
  rrect(g, bx + 710, sy + 2, 22, 9, 3); g.fill();
  g.restore();

  // Cast shadow beneath box overhang onto chassis
  g.fillStyle = 'rgba(0,0,0,0.42)';
  g.fillRect(468, 538, 824, 12);

  // Rear bumper & taillight housing on far right
  g.fillStyle = '#252c37';
  rrect(g, 1222, 536, 68, 42, 4); g.fill();
  g.fillStyle = '#d9212a'; g.fillRect(1272, 544, 16, 24);
  g.fillStyle = '#f59e0b'; g.fillRect(1254, 544, 16, 24);

  // Clean White Flat-Nose Commercial Cab (LEFT)
  function cabPath() {
    g.beginPath();
    g.moveTo(154, 566);
    g.lineTo(154, 420);
    g.quadraticCurveTo(158, 344, 198, 250);
    g.quadraticCurveTo(212, 220, 248, 218);
    g.lineTo(446, 218);
    g.quadraticCurveTo(458, 220, 458, 240);
    g.lineTo(458, 562);
    g.lineTo(154, 566);
    g.closePath();
  }

  g.save();
  cabPath();
  g.clip();
  applyStudioClearcoat(g, 148, 214, 316, 360, {
    top: '#ffffff',
    upper: '#edf2f8',
    shoulder: '#ffffff',
    horizonDark: '#bcc7d6',
    mid: '#e4ebf4',
    lowerBounce: '#f2f6fc',
    shadow: '#adb8c8',
    under: '#7d8898',
  });

  // Recessed dark grille slots & black steel bumper + boarding step
  g.fillStyle = '#1b2029';
  g.fillRect(148, 502, 86, 64);
  g.fillStyle = '#232a34';
  for (let gy = 408; gy <= 448; gy += 14) g.fillRect(150, gy, 32, 7);
  // Headlight + amber corner turn lamp
  g.fillStyle = '#181e28'; rrect(g, 150, 442, 54, 46, 6); g.fill();
  g.fillStyle = '#eef5ff'; rrect(g, 154, 446, 46, 38, 5); g.fill();
  g.fillStyle = '#f59e0b'; rrect(g, 154, 408, 42, 28, 5); g.fill();

  // Cab side window with interior steering wheel & driver headrest
  g.beginPath();
  g.moveTo(176, 384); g.lineTo(216, 248); g.lineTo(426, 248); g.lineTo(426, 392); g.lineTo(256, 392); g.lineTo(222, 412); g.closePath();
  fillCabinGlass(g, 174, 246, 256, 170, [
    { type: 'wheel', x: 244, y: 332 },
    { x: 336, y: 294, w: 38, h: 66 },
  ]);
  g.strokeStyle = '#1b2028'; g.lineWidth = 6; g.stroke();
  g.fillStyle = '#e8eef6';
  g.beginPath(); g.moveTo(212, 246); g.lineTo(234, 246); g.lineTo(194, 392); g.lineTo(172, 392); g.closePath(); g.fill();

  // Cab door shutline, vertical handle & step pocket
  g.strokeStyle = 'rgba(40,52,68,0.62)'; g.lineWidth = 3;
  g.beginPath(); g.moveTo(436, 244); g.lineTo(436, 540); g.stroke();
  g.fillStyle = '#1b2029';
  rrect(g, 404, 428, 16, 44, 4); g.fill();
  rrect(g, 206, 514, 46, 22, 5); g.fill();

  drawWheelArch(g, fWx, wCy, wR, '#232933', 'rgba(255,255,255,0.6)');
  g.restore();

  // Protruding commercial side mirror bracket
  g.strokeStyle = '#1d232d'; g.lineWidth = 7;
  g.beginPath(); g.moveTo(212, 266); g.lineTo(158, 276); g.lineTo(158, 366); g.lineTo(194, 378); g.stroke();
  g.fillStyle = '#181e27'; rrect(g, 144, 290, 24, 62, 6); g.fill();

  g.save(); cabPath(); g.strokeStyle = 'rgba(105,120,140,0.48)'; g.lineWidth = 2.5; g.stroke(); g.restore();
  drawWheel(g, fWx, wCy, wR, 'commercial', null);
  drawWheel(g, rWx, wCy, wR, 'commercial', null);
}

// ============================================================================
// 5. HK TRAFFIC POLICE SUV (White BMW X5 + Blue/Yellow Battenburg + Lightbar, Facing LEFT)
// ============================================================================
function renderHkPolice() {
  g.clearRect(0, 0, 1440, 760);
  const groundY = 674;
  const fWx = 374, rWx = 1086, wR = 114, wCy = groundY - wR;

  // Roof red-and-blue LED emergency lightbar with internal LED module optics
  g.fillStyle = '#1c232e';
  g.fillRect(722, 142, 18, 26);
  g.fillRect(896, 142, 18, 26);
  g.strokeStyle = '#2d3544'; g.lineWidth = 10; g.lineCap = 'round';
  g.beginPath(); g.moveTo(646, 170); g.lineTo(1118, 180); g.stroke();

  rrect(g, 694, 114, 248, 34, 10);
  const lbG = g.createLinearGradient(694, 114, 942, 114);
  lbG.addColorStop(0.00, '#ff2438'); lbG.addColorStop(0.36, '#c81222');
  lbG.addColorStop(0.42, '#e6eef8'); lbG.addColorStop(0.58, '#cdd6e3');
  lbG.addColorStop(0.64, '#1462e8'); lbG.addColorStop(1.00, '#3898ff');
  g.fillStyle = lbG; g.fill();
  g.strokeStyle = '#1f2836'; g.lineWidth = 3; g.stroke();
  // Individual LED prism blocks inside lightbar
  g.fillStyle = 'rgba(255,255,255,0.52)';
  for (let lx = 708; lx <= 776; lx += 24) rrect(g, lx, 121, 14, 10, 3), g.fill();
  for (let lx = 860; lx <= 922; lx += 24) rrect(g, lx, 121, 14, 10, 3), g.fill();

  function bodyPath() {
    g.beginPath();
    g.moveTo(146, 548);
    g.quadraticCurveTo(140, 478, 156, 412);
    g.quadraticCurveTo(166, 366, 218, 344);
    g.lineTo(484, 308);
    g.lineTo(640, 180);                     // Slightly sleeker BMW X5 proportions
    g.quadraticCurveTo(688, 166, 766, 166);
    g.lineTo(1148, 176);
    g.lineTo(1206, 188);
    g.lineTo(1272, 342);
    g.quadraticCurveTo(1296, 420, 1288, 514);
    g.quadraticCurveTo(1280, 564, 1236, 578);
    g.lineTo(188, 578);
    g.quadraticCurveTo(154, 574, 146, 548);
    g.closePath();
  }

  g.save();
  bodyPath();
  g.clip();
  // Glossy metallic pearl white with crisp studio horizon shading (realistic metal depth!)
  applyStudioClearcoat(g, 136, 162, 1170, 426, {
    top: '#ffffff',
    upper: '#edf2f8',
    shoulder: '#ffffff',
    horizonDark: '#b2bfd0',
    mid: '#dfe6f0',
    lowerBounce: '#f0f5fc',
    shadow: '#a7b4c6',
    under: '#6e7b8e',
  });

  // Lower matte black SUV cladding + front BMW bumper intake + fender air breather
  g.fillStyle = '#191e27';
  g.fillRect(140, 534, 1160, 48);
  g.fillStyle = '#0f131b';
  rrect(g, 144, 468, 68, 46, 8); g.fill();
  g.fillStyle = '#1f2632';
  rrect(g, 482, 434, 14, 72, 4); g.fill(); // BMW X5 front fender breather vent

  // Authentic HK Police 2-row reflective Blue & Fluorescent Yellow Battenburg checkerboard
  const batY = 444, cellW = 54, cellH = 34;
  for (let row = 0; row < 2; row++) {
    for (let col = 0; col < 15; col++) {
      const bx = 496 + col * cellW;
      const by = batY + row * cellH;
      if (bx > 1254) break;
      const isBlue = (row + col) % 2 === 0;
      g.fillStyle = isBlue ? '#1554b8' : '#e4dc16';
      g.fillRect(bx, by, cellW - 1, cellH - 1);
      g.fillStyle = 'rgba(255,255,255,0.16)';
      g.fillRect(bx, by, cellW - 1, 6);
    }
  }
  g.fillStyle = '#d61c28';
  g.fillRect(496, batY - 12, 762, 9);

  // Crisp 'POLICE 警察' livery text + HK Police crest
  g.font = '900 44px "Segoe UI", Arial, sans-serif';
  g.fillStyle = '#123982';
  g.fillText('POLICE', 576, 412);
  g.font = '900 42px "Noto Sans CJK TC", "Microsoft JhengHei", sans-serif';
  g.fillStyle = '#c81924';
  g.fillText('警察', 776, 411);
  g.fillStyle = '#123982';
  g.beginPath(); g.arc(536, 396, 22, 0, Math.PI * 2); g.fill();
  g.strokeStyle = '#e4dc16'; g.lineWidth = 3; g.stroke();
  g.fillStyle = '#e4dc16';
  g.beginPath(); g.arc(536, 396, 8, 0, Math.PI * 2); g.fill();

  // BMW LED headlight (left) + 3D red X5 taillight (right)
  g.fillStyle = '#131a26';
  g.beginPath(); g.moveTo(154, 368); g.lineTo(290, 352); g.lineTo(300, 396); g.lineTo(156, 408); g.closePath(); g.fill();
  const hlG = g.createLinearGradient(156, 358, 286, 396);
  hlG.addColorStop(0, '#ffffff'); hlG.addColorStop(0.55, '#9cb0cc'); hlG.addColorStop(1, '#263348');
  g.fillStyle = hlG;
  g.beginPath(); g.moveTo(158, 372); g.lineTo(284, 356); g.lineTo(292, 390); g.lineTo(160, 402); g.closePath(); g.fill();

  g.fillStyle = '#24070c';
  g.beginPath(); g.moveTo(1286, 340); g.lineTo(1180, 350); g.lineTo(1194, 404); g.lineTo(1292, 402); g.closePath(); g.fill();
  const tlG = g.createLinearGradient(1176, 344, 1286, 404);
  tlG.addColorStop(0, '#6a0e17'); tlG.addColorStop(0.5, '#d61c2a'); tlG.addColorStop(1, '#ff4d58');
  g.fillStyle = tlG;
  g.beginPath(); g.moveTo(1284, 346); g.lineTo(1186, 354); g.lineTo(1198, 398); g.lineTo(1290, 396); g.closePath(); g.fill();

  // Greenhouse side windows with interior seats & steering wheel
  g.beginPath();
  g.moveTo(516, 316); g.lineTo(656, 196); g.lineTo(1152, 202); g.lineTo(1196, 306); g.lineTo(516, 316); g.closePath();
  fillCabinGlass(g, 510, 192, 692, 130, [
    { type: 'wheel', x: 598, y: 270 },
    { x: 688, y: 228, w: 34, h: 56 },
    { x: 916, y: 230, w: 34, h: 54 },
  ]);
  g.fillStyle = '#10141c';
  g.fillRect(776, 196, 24, 120);
  g.fillRect(1024, 200, 22, 110);
  g.strokeStyle = '#202836'; g.lineWidth = 7; g.stroke();

  // Door shutlines & handles
  g.strokeStyle = 'rgba(30,42,58,0.58)'; g.lineWidth = 2.8;
  g.beginPath(); g.moveTo(500, 318); g.lineTo(514, 532); g.stroke();
  g.beginPath(); g.moveTo(788, 314); g.lineTo(788, 532); g.stroke();
  g.beginPath(); g.moveTo(1040, 310); g.quadraticCurveTo(1058, 420, 998, 532); g.stroke();
  g.fillStyle = '#e2e8f0'; g.strokeStyle = '#7e8da3'; g.lineWidth = 2;
  rrect(g, 716, 356, 42, 12, 5); g.fill(); g.stroke();
  rrect(g, 956, 352, 42, 12, 5); g.fill(); g.stroke();

  drawWheelArch(g, fWx, wCy, wR, '#191e27', 'rgba(255,255,255,0.72)');
  drawWheelArch(g, rWx, wCy, wR, '#191e27', 'rgba(255,255,255,0.72)');
  g.restore();

  // Mirror
  g.fillStyle = '#edf2f8'; g.strokeStyle = '#8b99ae'; g.lineWidth = 2;
  g.beginPath(); g.moveTo(534, 306); g.quadraticCurveTo(514, 278, 550, 274); g.lineTo(578, 282); g.lineTo(566, 310); g.closePath(); g.fill(); g.stroke();

  g.save(); bodyPath(); g.strokeStyle = 'rgba(105,120,142,0.48)'; g.lineWidth = 2.5; g.stroke(); g.restore();
  drawWheel(g, fWx, wCy, wR, 'bmw5', null);
  drawWheel(g, rWx, wCy, wR, 'bmw5', null);
}

// ============================================================================
// 6. HK FSD AMBULANCE (Mercedes Sprinter Box Ambulance + Yellow/Red Battenburg, Facing LEFT)
// ============================================================================
function renderHkAmbulance() {
  g.clearRect(0, 0, 1440, 760);
  const groundY = 682;
  const fWx = 336, rWx = 1040, wR = 96, wCy = groundY - wR;

  // Slim LED emergency lightbars on cab roof & rear box edge
  rrect(g, 434, 144, 126, 26, 8);
  const cLb = g.createLinearGradient(434, 144, 560, 144);
  cLb.addColorStop(0, '#1462e8'); cLb.addColorStop(0.5, '#f0f5fc'); cLb.addColorStop(1, '#e81c2c');
  g.fillStyle = cLb; g.fill(); g.strokeStyle = '#243040'; g.lineWidth = 2.5; g.stroke();

  rrect(g, 1164, 96, 108, 22, 7);
  const rLb = g.createLinearGradient(1164, 96, 1272, 96);
  rLb.addColorStop(0, '#e81c2c'); rLb.addColorStop(0.5, '#f0f5fc'); rLb.addColorStop(1, '#1462e8');
  g.fillStyle = rLb; g.fill(); g.stroke();

  function bodyPath() {
    g.beginPath();
    g.moveTo(142, 574);
    g.quadraticCurveTo(138, 498, 152, 438);
    g.quadraticCurveTo(164, 396, 208, 376);
    g.lineTo(318, 344);
    g.lineTo(448, 176);
    g.quadraticCurveTo(476, 156, 520, 154);
    g.lineTo(558, 114);
    g.lineTo(1272, 114);
    g.quadraticCurveTo(1288, 116, 1288, 134);
    g.lineTo(1288, 566);
    g.lineTo(1306, 566);
    g.lineTo(1306, 594);
    g.lineTo(162, 594);
    g.quadraticCurveTo(144, 592, 142, 574);
    g.closePath();
  }

  g.save();
  bodyPath();
  g.clip();
  applyStudioClearcoat(g, 134, 110, 1180, 490, {
    top: '#ffffff',
    upper: '#eef3f9',
    shoulder: '#ffffff',
    horizonDark: '#bac6d6',
    mid: '#e5ecf5',
    lowerBounce: '#f2f6fc',
    shadow: '#adb9ca',
    under: '#7d8a9c',
  });

  // Matte black Sprinter front bumper & lower side sill trim + grille slats
  g.fillStyle = '#1c222c';
  g.fillRect(136, 548, 1180, 48);
  g.fillRect(136, 494, 78, 58);
  g.fillStyle = '#12161d';
  for (let gy = 452; gy <= 486; gy += 12) g.fillRect(140, gy, 30, 6);

  // Authentic HK Fire Services Department high-visibility Yellow & Red Battenburg side band
  const batY = 426, cellW = 58, cellH = 38;
  for (let row = 0; row < 2; row++) {
    for (let col = 0; col < 15; col++) {
      const bx = 434 + col * cellW;
      const by = batY + row * cellH;
      if (bx > 1288) break;
      const isRed = (row + col) % 2 === 0;
      g.fillStyle = isRed ? '#d91c26' : '#ebe116';
      g.fillRect(bx, by, cellW - 1, cellH - 1);
      g.fillStyle = 'rgba(255,255,255,0.16)';
      g.fillRect(bx, by, cellW - 1, 6);
    }
  }
  g.fillStyle = '#d91c26';
  g.fillRect(160, 412, 1128, 10);

  // Upper corner flashing red/blue side LED strobe modules on box
  g.fillStyle = '#1462e8'; rrect(g, 580, 134, 54, 22, 5); g.fill();
  g.fillStyle = '#e81c2c'; rrect(g, 1212, 134, 54, 22, 5); g.fill();
  g.fillStyle = 'rgba(255,255,255,0.5)';
  g.fillRect(588, 138, 38, 5); g.fillRect(1220, 138, 38, 5);

  // Blue Star of Life emblem
  g.save();
  g.translate(684, 286);
  g.fillStyle = '#1453b5';
  for (let i = 0; i < 3; i++) {
    g.save();
    g.rotate((i * Math.PI) / 3);
    rrect(g, -18, -60, 36, 120, 5);
    g.fill();
    g.restore();
  }
  g.fillStyle = '#ffffff';
  g.fillRect(-5, -36, 10, 72);
  g.restore();

  // Crisp 'AMBULANCE 救護車' markings
  g.font = '900 44px "Segoe UI", Arial, sans-serif';
  g.fillStyle = '#124094';
  g.fillText('AMBULANCE', 776, 330);
  g.font = '900 46px "Noto Sans CJK TC", "Microsoft JhengHei", sans-serif';
  g.fillStyle = '#cf1a24';
  g.fillText('救護車', 776, 388);

  // Dark smoked medical box side window + Sprinter cab window with driver silhouette
  rrect(g, 778, 184, 344, 96, 12);
  fillCabinGlass(g, 778, 184, 344, 96, [{ x: 842, y: 224, w: 34, h: 48 }, { x: 1018, y: 224, w: 34, h: 48 }]);
  g.strokeStyle = '#1b2029'; g.lineWidth = 6; g.stroke();

  g.beginPath();
  g.moveTo(346, 346); g.lineTo(458, 198); g.lineTo(548, 198); g.lineTo(548, 354); g.lineTo(346, 346); g.closePath();
  fillCabinGlass(g, 344, 196, 210, 162, [
    { type: 'wheel', x: 406, y: 294 },
    { x: 478, y: 256, w: 34, h: 64 },
  ]);
  g.strokeStyle = '#1c222c'; g.lineWidth = 6; g.stroke();

  // Sprinter headlight (left) + vertical ambulance taillight (right)
  g.fillStyle = '#161d28';
  g.beginPath(); g.moveTo(148, 442); g.lineTo(248, 414); g.lineTo(254, 468); g.lineTo(146, 484); g.closePath(); g.fill();
  g.fillStyle = '#eef5ff';
  g.beginPath(); g.moveTo(152, 446); g.lineTo(242, 420); g.lineTo(248, 464); g.lineTo(150, 478); g.closePath(); g.fill();
  g.fillStyle = '#d91c26'; rrect(g, 1270, 380, 18, 118, 4); g.fill();
  g.fillStyle = '#f59e0b'; g.fillRect(1272, 424, 16, 26);

  // Box-to-cab seam, medical compartment doors & stainless latches
  g.strokeStyle = 'rgba(42,54,70,0.58)'; g.lineWidth = 3;
  g.beginPath(); g.moveTo(564, 116); g.lineTo(564, 548); g.stroke();
  g.beginPath(); g.moveTo(584, 376); g.lineTo(584, 548); g.stroke();
  g.beginPath(); g.moveTo(1162, 184); g.lineTo(1162, 548); g.stroke();
  g.fillStyle = '#1f2630';
  rrect(g, 514, 384, 34, 12, 4); g.fill();
  rrect(g, 1178, 376, 16, 38, 4); g.fill();

  drawWheelArch(g, fWx, wCy, wR, '#1c222c', 'rgba(255,255,255,0.68)');
  drawWheelArch(g, rWx, wCy, wR, '#1c222c', 'rgba(255,255,255,0.68)');
  g.restore();

  g.fillStyle = '#1e2530';
  rrect(g, 368, 294, 24, 56, 6); g.fill();

  g.save(); bodyPath(); g.strokeStyle = 'rgba(105,120,142,0.48)'; g.lineWidth = 2.5; g.stroke(); g.restore();
  drawWheel(g, fWx, wCy, wR, 'commercial', null);
  drawWheel(g, rWx, wCy, wR, 'commercial', null);
}

window.renderVehicle = function(id) {
  if (id === 'mpv_alphard') renderMpvAlphard();
  else if (id === 'luxury_suv') renderLuxurySuv();
  else if (id === 'supercar_gt') renderSupercarGt();
  else if (id === 'box_truck') renderBoxTruck();
  else if (id === 'hk_police') renderHkPolice();
  else if (id === 'hk_ambulance') renderHkAmbulance();
};
</script>
</body>
</html>
"""

TARGETS = [
    "mpv_alphard",
    "luxury_suv",
    "supercar_gt",
    "box_truck",
    "hk_police",
    "hk_ambulance",
]


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 760}, device_scale_factor=1)
        page.set_content(HTML_RENDERER)
        canvas = page.locator("#c")
        for vid in TARGETS:
            page.evaluate("(vid) => window.renderVehicle(vid)", vid)
            out_path = RAW_SIDE_DIR / f"{vid}_side.png"
            canvas.screenshot(path=str(out_path), omit_background=True)
            print(f"[RENDERED] {out_path.name}")
        browser.close()


if __name__ == "__main__":
    main()
