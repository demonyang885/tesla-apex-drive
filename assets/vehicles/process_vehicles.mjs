#!/usr/bin/env node
/**
 * TESLA APEX DRIVE — Node.js Wrapper & Verifier for the Dual-Plane Vehicle Asset Pipeline
 * Runs assets/vehicles/process_vehicles.py and validates BOTH Rear & Left-Side WebP files,
 * Base64 JSON integrity, calibrated lightSpec + roof geometry fields, and payload budgets.
 *
 * Usage:
 *   node assets/vehicles/process_vehicles.mjs            # Rebuild & verify
 *   node assets/vehicles/process_vehicles.mjs --verify   # Verify only (no rebuild)
 */

import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const pyScript = path.join(__dirname, 'process_vehicles.py');
const manifestPath = path.join(__dirname, 'manifest.json');
const rearB64Path = path.join(__dirname, 'ai-vehicles-b64.json');
const sideB64Path = path.join(__dirname, 'ai-vehicles-side-b64.json');
const verifyOnly = process.argv.includes('--verify');

if (!verifyOnly) {
  console.log('▶ Running Python dual-plane vehicle sprite processor...');
  execFileSync('python3', [pyScript], { cwd: __dirname, stdio: 'inherit' });
}

console.log('\n▶ Verifying TESLA APEX DRIVE dual-plane vehicle asset bundle...');
const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
const rearB64Map = JSON.parse(fs.readFileSync(rearB64Path, 'utf8'));
const sideB64Map = JSON.parse(fs.readFileSync(sideB64Path, 'utf8'));

let ok = true;
function check(label, cond, detail = '') {
  console.log(`${cond ? '✅' : '❌'} ${label}${detail ? ` (${detail})` : ''}`);
  if (!cond) ok = false;
}

check('Manifest version is 3', manifest.version === 3, `v${manifest.version}`);
check('Manifest contains 15 vehicles', Array.isArray(manifest.vehicles) && manifest.vehicles.length === 15, `${manifest.vehicles?.length}`);
check('Rear Base64 JSON has 15 entries', Object.keys(rearB64Map).length === 15, `${Object.keys(rearB64Map).length}`);
check('Side Base64 JSON has 15 entries', Object.keys(sideB64Map).length === 15, `${Object.keys(sideB64Map).length}`);

let sumRearWebp = 0, sumRearB64 = 0;
let sumSideWebp = 0, sumSideB64 = 0;

for (const v of manifest.vehicles) {
  // Rear check
  const rearFile = path.join(__dirname, 'webp', `${v.id}.webp`);
  const rearBuf = fs.existsSync(rearFile) ? fs.readFileSync(rearFile) : Buffer.alloc(0);
  const rearB64 = rearB64Map[v.id] || '';
  const rearValid =
    rearBuf.slice(0, 4).toString('ascii') === 'RIFF' &&
    rearBuf.slice(8, 12).toString('ascii') === 'WEBP' &&
    rearBuf.equals(Buffer.from(rearB64, 'base64')) &&
    rearBuf.length === v.bytes;

  // Side check
  const sideFile = path.join(__dirname, 'webp_side', `${v.id}_side.webp`);
  const sideBuf = fs.existsSync(sideFile) ? fs.readFileSync(sideFile) : Buffer.alloc(0);
  const sideB64 = sideB64Map[v.id] || '';
  const sideValid =
    sideBuf.slice(0, 4).toString('ascii') === 'RIFF' &&
    sideBuf.slice(8, 12).toString('ascii') === 'WEBP' &&
    sideBuf.equals(Buffer.from(sideB64, 'base64')) &&
    sideBuf.length === v.sideBytes;

  // Roof, frontCol, side calibration & lightSpec metadata check
  const ls = v.lightSpec || {};
  const metaValid =
    typeof ls.uBrk === 'number' && typeof ls.vBrk === 'number' && ls.vBrk < 0 && ls.vBrk >= -1 &&
    typeof ls.uSig === 'number' && typeof ls.vSig === 'number' && typeof ls.isEmergency === 'boolean' &&
    typeof v.roofCol === 'string' && v.roofCol.startsWith('#') &&
    typeof v.frontCol === 'string' && v.frontCol.startsWith('#') &&
    typeof v.roofZ0 === 'number' && typeof v.roofZ1 === 'number' && v.roofZ0 < v.roofZ1 &&
    typeof v.roofWFrac === 'number' && v.roofWFrac > 0 && v.roofWFrac <= 1 &&
    typeof v.sideTrim === 'number' && typeof v.sideHScale === 'number' && typeof v.sideYOff === 'number';

  sumRearWebp += rearBuf.length; sumRearB64 += rearB64.length;
  sumSideWebp += sideBuf.length; sumSideB64 += sideB64.length;

  check(
    `${v.id} | REAR ${v.w}x${v.h} (${(rearBuf.length / 1024).toFixed(1)} KB) | SIDE ${v.sideW}x${v.sideH} (${(sideBuf.length / 1024).toFixed(1)} KB)`,
    rearValid && sideValid && metaValid,
    `roof=${v.roofCol}, front=${v.frontCol}, src=${v.sideSource}`
  );
}

check('Rear WebP payload within budget (<= 260 KB)', sumRearWebp <= 260 * 1024, `${(sumRearWebp / 1024).toFixed(1)} KB`);
check('Side WebP payload within budget (<= 220 KB)', sumSideWebp <= 220 * 1024, `${(sumSideWebp / 1024).toFixed(1)} KB`);
check('Rear contact_sheet.png exists', fs.existsSync(path.join(__dirname, 'contact_sheet.png')));
check('Side contact_sheet_side.png exists', fs.existsSync(path.join(__dirname, 'contact_sheet_side.png')));
check('Visual preview.html exists', fs.existsSync(path.join(__dirname, 'preview.html')));

if (!ok) process.exit(1);
console.log(
  `\n🎉 Dual-plane vehicle bundle verified! ` +
  `REAR: ${(sumRearWebp / 1024).toFixed(1)} KB WebP (${(sumRearB64 / 1024).toFixed(1)} KB B64) | ` +
  `SIDE: ${(sumSideWebp / 1024).toFixed(1)} KB WebP (${(sumSideB64 / 1024).toFixed(1)} KB B64)`
);
