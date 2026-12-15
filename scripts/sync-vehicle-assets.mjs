import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, '..');
const rearJsonPath = path.join(rootDir, 'assets', 'vehicles', 'ai-vehicles-b64.json');
const sideJsonPath = path.join(rootDir, 'assets', 'vehicles', 'ai-vehicles-side-b64.json');
const indexPath = path.join(rootDir, 'index.html');

function injectMap(html, startMarker, endMarker, constName, b64Map) {
  const startIdx = html.indexOf(startMarker);
  const endIdx = html.indexOf(endMarker);
  if (startIdx === -1 || endIdx === -1 || endIdx <= startIdx) {
    console.error(`❌ Could not locate markers ${startMarker} .. ${endMarker} in index.html`);
    process.exit(1);
  }
  const ids = Object.keys(b64Map);
  const lines = ids.map((id) => `    ${JSON.stringify(id)}: ${JSON.stringify(b64Map[id])}`);
  const block = `${startMarker}\n  const ${constName} = {\n${lines.join(',\n')}\n  };\n  ${endMarker}`;
  return {
    html: html.slice(0, startIdx) + block + html.slice(endIdx + endMarker.length),
    ids,
    totalChars: ids.reduce((acc, k) => acc + b64Map[k].length, 0),
  };
}

let html = fs.readFileSync(indexPath, 'utf8');

const rearMap = JSON.parse(fs.readFileSync(rearJsonPath, 'utf8'));
const rearRes = injectMap(html, '// >>> AI_PHOTO_B64_START', '// <<< AI_PHOTO_B64_END', 'AI_PHOTO_B64', rearMap);
html = rearRes.html;
console.log(`✅ Embedded ${rearRes.ids.length} REAR studio HK vehicles (${(rearRes.totalChars / 1024).toFixed(1)} KB base64)`);

if (fs.existsSync(sideJsonPath)) {
  const sideMap = JSON.parse(fs.readFileSync(sideJsonPath, 'utf8'));
  const sideRes = injectMap(html, '// >>> AI_SIDE_PHOTO_B64_START', '// <<< AI_SIDE_PHOTO_B64_END', 'AI_SIDE_PHOTO_B64', sideMap);
  html = sideRes.html;
  console.log(`✅ Embedded ${sideRes.ids.length} SIDE studio HK vehicles (${(sideRes.totalChars / 1024).toFixed(1)} KB base64)`);
} else {
  console.log('ℹ️  Side-profile JSON not found yet (skipping AI_SIDE_PHOTO_B64):', sideJsonPath);
}

fs.writeFileSync(indexPath, html, 'utf8');
