import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, '..');
const b64JsonPath = path.join(rootDir, 'assets', 'vehicles', 'ai-vehicles-b64.json');
const indexPath = path.join(rootDir, 'index.html');

const START_MARKER = '// >>> AI_PHOTO_B64_START';
const END_MARKER = '// <<< AI_PHOTO_B64_END';

const b64Map = JSON.parse(fs.readFileSync(b64JsonPath, 'utf8'));
const ids = Object.keys(b64Map);
if (ids.length === 0) {
  console.error('❌ No vehicle entries found in', b64JsonPath);
  process.exit(1);
}

const html = fs.readFileSync(indexPath, 'utf8');
const startIdx = html.indexOf(START_MARKER);
const endIdx = html.indexOf(END_MARKER);
if (startIdx === -1 || endIdx === -1 || endIdx <= startIdx) {
  console.error('❌ Could not locate AI_PHOTO_B64 markers in index.html');
  process.exit(1);
}

const lines = ids.map((id) => `    ${JSON.stringify(id)}: ${JSON.stringify(b64Map[id])}`);
const block = `${START_MARKER}\n  const AI_PHOTO_B64 = {\n${lines.join(',\n')}\n  };\n  ${END_MARKER}`;
const updated = html.slice(0, startIdx) + block + html.slice(endIdx + END_MARKER.length);

fs.writeFileSync(indexPath, updated, 'utf8');
const totalChars = ids.reduce((acc, k) => acc + b64Map[k].length, 0);
console.log(`✅ Embedded ${ids.length} studio-photo HK vehicles into index.html (${(totalChars / 1024).toFixed(1)} KB base64):`);
console.log(`   ${ids.join(', ')}`);
