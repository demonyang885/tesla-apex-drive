#!/usr/bin/env node
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import readline from 'node:readline';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, '..');
const serverPath = path.join(rootDir, 'scripts', 'mcp-server.mjs');
const tmpDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'tesla-apex-mcp-'));

const child = spawn(process.execPath, [serverPath, '--data-dir', tmpDataDir], {
  env: { ...process.env, PLUGIN_ROOT: rootDir, PLUGIN_DATA: tmpDataDir },
  stdio: ['pipe', 'pipe', 'pipe']
});

let stderrBuf = '';
child.stderr.on('data', chunk => { stderrBuf += chunk.toString(); });

const rl = readline.createInterface({ input: child.stdout, crlfDelay: Infinity });
const pending = new Map();

rl.on('line', line => {
  const msg = JSON.parse(line);
  const waiter = pending.get(msg.id);
  if (waiter) {
    pending.delete(msg.id);
    waiter(msg);
  }
});

function rpc(id, method, params = {}) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error(`Timeout waiting for ${method}`)), 5000);
    pending.set(id, msg => {
      clearTimeout(timer);
      resolve(msg);
    });
    child.stdin.write(`${JSON.stringify({ jsonrpc: '2.0', id, method, params })}\n`);
  });
}

try {
  // 1. Initialize handshake
  const initRes = await rpc(1, 'initialize', {
    protocolVersion: '2025-06-18',
    capabilities: { extensions: { 'io.modelcontextprotocol/ui': {}, 'com.google.antigravity/ui': { entrypoints: ['aux_pane', 'global', 'file'] } } },
    clientInfo: { name: 'antigravity-test-harness', version: '2.41.0' }
  });
  assert.equal(initRes.result.protocolVersion, '2025-06-18');
  assert.equal(initRes.result.serverInfo.name, 'tesla-apex-drive');
  assert.ok(initRes.result.capabilities.tools && initRes.result.capabilities.resources);

  // Send initialized notification
  child.stdin.write(`${JSON.stringify({ jsonrpc: '2.0', method: 'notifications/initialized', params: {} })}\n`);

  // 2. tools/list — verify global (Apps sidebar) & aux_pane (side panel) entrypoints
  const toolsRes = await rpc(2, 'tools/list');
  const launchTool = toolsRes.result.tools.find(t => t.name === 'open_tesla_apex_drive');
  assert.ok(launchTool, 'open_tesla_apex_drive tool missing');
  assert.equal(launchTool._meta?.ui?.resourceUri, 'ui://tesla-apex-drive/game.html');
  const eps = launchTool._meta?.['com.google.antigravity/ui']?.entrypoints || [];
  assert.ok(eps.some(e => e.type === 'global'), 'Missing global (sidebar Apps) entrypoint');
  assert.ok(eps.some(e => e.type === 'aux_pane'), 'Missing aux_pane (side panel) entrypoint');

  // 3. resources/list & resources/read — verify text/html;profile=mcp-app and < 10 MiB
  const listRes = await rpc(3, 'resources/list');
  assert.equal(listRes.result.resources[0].uri, 'ui://tesla-apex-drive/game.html');
  assert.equal(listRes.result.resources[0].mimeType, 'text/html;profile=mcp-app');

  const readRes = await rpc(4, 'resources/read', { uri: 'ui://tesla-apex-drive/game.html' });
  const item = readRes.result.contents[0];
  assert.equal(item.mimeType, 'text/html;profile=mcp-app');
  assert.ok(item.text.startsWith('<!DOCTYPE html>'), 'Resource must be valid HTML5');
  assert.ok(item.text.includes('ui/initialize'), 'MCP App postMessage bridge missing');
  assert.ok(Buffer.byteLength(item.text, 'utf8') < 10 * 1024 * 1024, 'HTML exceeds 10 MiB Antigravity host limit');

  // 4. tools/call — launch + save/load state round-trip
  const callRes = await rpc(5, 'tools/call', { name: 'open_tesla_apex_drive', arguments: { car: 'model3', route: 1, autoStart: true } });
  assert.ok(callRes.result.content[0].text.includes('TESLA APEX DRIVE v2.7'));
  assert.equal(callRes.result.structuredContent.launchConfig.route, 1);

  const saveRes = await rpc(6, 'tools/call', { name: 'save_game_state', arguments: { state: { bestScore: 12345 } } });
  assert.equal(saveRes.result.structuredContent.ok, true);
  const loadRes = await rpc(7, 'tools/call', { name: 'load_game_state', arguments: {} });
  assert.equal(loadRes.result.structuredContent.state.bestScore, 12345);

  assert.equal(stderrBuf.trim(), '', `Unexpected stderr: ${stderrBuf}`);
  console.log(`✅ MCP App server verified (${(Buffer.byteLength(item.text, 'utf8') / 1024).toFixed(1)} KB ui:// HTML, global + aux_pane entrypoints, save/load OK)`);
} finally {
  child.kill();
  fs.rmSync(tmpDataDir, { recursive: true, force: true });
}
