#!/usr/bin/env node
/**
 * TESLA APEX DRIVE — Node.js Wrapper & Verifier for the Vehicle Asset Pipeline
 * Runs assets/vehicles/process_vehicles.py and validates output WebP files,
 * Base64 JSON integrity, calibrated lightSpec fields, and payload budgets.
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
const b64Path = path.join(__dirname, 'ai-vehicles-b64.json');
const verifyOnly = process.argv.includes('--verify');

if (!verifyOnly) {
  console.log('▶ Running Python vehicle sprite processor...');
  execFileSync('python3', [pyScript], { cwd: __dirname, stdio: 'inherit' });
}

console.log('\n▶ Verifying TESLA APEX DRIVE vehicle asset bundle...');
const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
const b64Map = JSON.parse(fs.readFileSync(b64Path, 'utf8'));

let ok = true;
function check(label, cond, detail = '') {
  console.log(`${cond ? '✅' : '❌'} ${label}${detail ? ` (${detail})` : ''}`);
  if (!cond) ok = false;
}

check('Manifest contains 9 vehicles', Array.isArray(manifest.vehicles) && manifest.vehicles.length === 9, `${manifest.vehicles?.length}`);
check('Base64 JSON has 9 entries', Object.keys(b64Map).length === 9, `${Object.keys(b64Map).length}`);

let sumWebp = 0;
let sumB64 = 0;
for (const v of manifest.vehicles) {
  const webpFile = path.join(__dirname, 'webp', `${v.id}.webp`);
  const exists = fs.existsSync(webpFile);
  const buf = exists ? fs.readFileSync(webpFile) : Buffer.alloc(0);
  const b64 = b64Map[v.id] || '';
  const decoded = Buffer.from(b64, 'base64');
  const isWebp = buf.slice(0, 4).toString('ascii') === 'RIFF' && buf.slice(8, 12).toString('ascii') === 'WEBP';
  const match = exists && buf.equals(decoded) && buf.length === v.bytes;
  const ls = v.lightSpec || {};
  const validLight =
    typeof ls.uBrk === 'number' &&
    typeof ls.vBrk === 'number' &&
    ls.vBrk < 0 &&
    ls.vBrk >= -1 &&
    typeof ls.uSig === 'number' &&
    typeof ls.vSig === 'number' &&
    typeof ls.isEmergency === 'boolean';

  sumWebp += buf.length;
  sumB64 += b64.length;
  check(
    `${v.id} (${v.w}x${v.h}px, ${(buf.length / 1024).toFixed(1)} KB)`,
    isWebp && match && validLight,
    `kind=${v.kind}, emergency=${ls.isEmergency}`
  );
}

check('Total WebP payload within compact budget (<= 160 KB)', sumWebp <= 160 * 1024, `${(sumWebp / 1024).toFixed(1)} KB`);
check('Total Base64 payload within lightweight budget (<= 200 KB)', sumB64 <= 200 * 1024, `${(sumB64 / 1024).toFixed(1)} KB`);
check('Contact sheet PNG exists', fs.existsSync(path.join(__dirname, 'contact_sheet.png')));
check('Visual preview.html exists', fs.existsSync(path.join(__dirname, 'preview.html')));

if (!ok) process.exit(1);
console.log(`\n🎉 Vehicle asset bundle verified! WebP: ${(sumWebp / 1024).toFixed(1)} KB | Base64: ${(sumB64 / 1024).toFixed(1)} KB`);
