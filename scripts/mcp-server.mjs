#!/usr/bin/env node
/**
 * TESLA APEX DRIVE — Zero-dependency Google Antigravity MCP App Server (stdio JSON-RPC 2.0)
 *
 * Implements:
 * - Model Context Protocol (tools/list, tools/call, resources/list, resources/read, ping)
 * - Open MCP Apps UI extension (`io.modelcontextprotocol/ui`, `text/html;profile=mcp-app`)
 * - Google Antigravity UI entrypoints (`com.google.antigravity/ui`):
 *     * `global`   -> Full-page App accessible directly from the left sidebar (`Apps` / `Plugins`)
 *     * `aux_pane` -> Interactive side-panel view beside any active conversation
 * - Optional persistent save/load to `${PLUGIN_DATA}/save.json` for sandboxed iframes
 */
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PLUGIN_ROOT = process.env.PLUGIN_ROOT || path.resolve(__dirname, '..');

function resolveDataDir() {
  const idx = process.argv.indexOf('--data-dir');
  if (idx !== -1 && process.argv[idx + 1] && !process.argv[idx + 1].includes('${PLUGIN_DATA}')) {
    return process.argv[idx + 1];
  }
  if (process.env.PLUGIN_DATA) return process.env.PLUGIN_DATA;
  return path.join(PLUGIN_ROOT, '.plugin-data');
}

const DATA_DIR = resolveDataDir();
const SAVE_PATH = path.join(DATA_DIR, 'save.json');
const INDEX_PATH = path.join(PLUGIN_ROOT, 'index.html');
const UI_URI = 'ui://tesla-apex-drive/game.html';
const UI_MIME = 'text/html;profile=mcp-app';
const SERVER_INFO = { name: 'tesla-apex-drive', version: '2.7.0' };

const CAR_MAP = { model3: 0, models: 1, modely: 2, modelx: 3, cybertruck: 4 };
const ROUTE_NAMES = [
  '4号干线 · 中环湾仔绕道 (IFC)',
  '4号干线 · 东区走廊海滨',
  '3号干线 · 西区海底隧道',
  '9号干线 · 吐露港大埔山弯',
  '8号干线 · 昂船洲高架双弯',
  '8号干线 · 青马大桥跨海段'
];

function readSavedState() {
  try {
    if (!fs.existsSync(SAVE_PATH)) return null;
    const raw = fs.readFileSync(SAVE_PATH, 'utf8');
    if (raw.length > 65536) return null;
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

function writeSavedState(payload) {
  const serialized = JSON.stringify(payload);
  if (serialized.length > 65536) throw new Error('Save payload exceeds 64 KB limit');
  fs.mkdirSync(DATA_DIR, { recursive: true });
  const tmpPath = `${SAVE_PATH}.tmp.${process.pid}`;
  fs.writeFileSync(tmpPath, serialized, 'utf8');
  fs.renameSync(tmpPath, SAVE_PATH);
}

const MCP_APP_BRIDGE_SCRIPT = `
<script>
(() => {
  'use strict';
  if (window.parent === window) return;
  let rpcSeq = 1;
  const pending = new Map();
  let initialized = false;
  let appliedLaunch = false;

  function postRpc(msg) {
    try { window.parent.postMessage(msg, '*'); } catch (_) {}
  }
  function sendRequest(method, params) {
    return new Promise((resolve, reject) => {
      const id = rpcSeq++;
      pending.set(id, { resolve, reject });
      postRpc({ jsonrpc: '2.0', id, method, params });
      setTimeout(() => {
        if (pending.has(id)) {
          pending.delete(id);
          reject(new Error('MCP App bridge timeout'));
        }
      }, 6000);
    });
  }

  function clickSelector(sel) {
    const el = document.querySelector(sel);
    if (el) el.click();
  }

  function applyLaunchConfig(cfg) {
    if (!cfg || typeof cfg !== 'object' || appliedLaunch) return;
    const carMap = { model3: 0, models: 1, modely: 2, modelx: 3, cybertruck: 4 };
    if (typeof cfg.car === 'string' && cfg.car in carMap) {
      clickSelector('#selCar button[data-v="' + carMap[cfg.car] + '"]');
    }
    if (Number.isInteger(cfg.route) && cfg.route >= 0 && cfg.route <= 5) {
      clickSelector('#selRoute button[data-v="' + cfg.route + '"]');
    }
    if (Number.isInteger(cfg.weather) && cfg.weather >= 0 && cfg.weather <= 3) {
      clickSelector('#selWeather button[data-v="' + cfg.weather + '"]');
    }
    if (cfg.mode === 'time' || cfg.mode === 'kids' || cfg.mode === 'cruise') {
      clickSelector('#selMode button[data-v="' + cfg.mode + '"]');
    }
    if (cfg.autoStart || cfg.garage) {
      appliedLaunch = true;
      setTimeout(() => {
        clickSelector('#btnLaunch');
        if (cfg.garage) {
          setTimeout(() => clickSelector('#btnParkLot'), 320);
        }
      }, 120);
    }
  }

  window.addEventListener('message', ev => {
    const msg = ev.data;
    if (!msg || msg.jsonrpc !== '2.0') return;
    if (msg.id != null && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.error) reject(msg.error);
      else resolve(msg.result);
      return;
    }
    if (msg.method === 'ui/notifications/tool-input' && msg.params) {
      applyLaunchConfig(msg.params.arguments || msg.params);
    } else if (msg.method === 'ui/notifications/tool-result' && msg.params) {
      const sc = msg.params.structuredContent;
      if (sc && sc.launchConfig) applyLaunchConfig(sc.launchConfig);
    }
  });

  sendRequest('ui/initialize', {
    appInfo: { name: 'tesla-apex-drive', version: '2.7.0' },
    appCapabilities: {},
    protocolVersion: '2026-01-26'
  }).then(() => {
    initialized = true;
    postRpc({ jsonrpc: '2.0', method: 'ui/notifications/initialized', params: {} });
  }).catch(() => {});
})();
</script>
`;

function buildAppHtml() {
  const html = fs.readFileSync(INDEX_PATH, 'utf8');
  const idx = html.lastIndexOf('</body>');
  if (idx === -1) return html + MCP_APP_BRIDGE_SCRIPT;
  return html.slice(0, idx) + MCP_APP_BRIDGE_SCRIPT + html.slice(idx);
}

const TOOLS = [
  {
    name: 'open_tesla_apex_drive',
    title: 'Tesla Apex Drive',
    description:
      'Launch TESLA APEX DRIVE v2.7 — a 3D Hong Kong Tesla driving simulator with 15 volumetric HK road vehicles, minimalist HUD, and B1/B2 curved-ramp underground parking garage. Opens full-page from Antigravity Apps or in the side panel.',
    inputSchema: {
      type: 'object',
      properties: {
        car: {
          type: 'string',
          enum: ['model3', 'models', 'modely', 'modelx', 'cybertruck'],
          description: 'Optional starting Tesla vehicle (default: model3)'
        },
        route: {
          type: 'integer',
          minimum: 0,
          maximum: 5,
          description: 'Optional HK route (0=Central IFC, 1=Eastern Corridor, 2=Western Harbour Tunnel, 3=Tolo Hwy, 4=Stonecutters, 5=Tsing Ma)'
        },
        weather: {
          type: 'integer',
          minimum: 0,
          maximum: 3,
          description: 'Optional weather preset (0=Sunset, 1=Coast Day, 2=Night, 3=Storm)'
        },
        mode: {
          type: 'string',
          enum: ['time', 'kids', 'cruise'],
          description: 'Optional driving mode (time, kids, or cruise)'
        },
        autoStart: {
          type: 'boolean',
          description: 'If true, start driving immediately instead of waiting on the showroom screen'
        },
        garage: {
          type: 'boolean',
          description: 'If true, launch straight into the B1/B2 curved-ramp underground parking garage'
        }
      },
      additionalProperties: false
    },
    _meta: {
      ui: {
        resourceUri: UI_URI
      },
      'com.google.antigravity/ui': {
        entrypoints: [
          { type: 'global', title: 'Tesla Apex Drive' },
          { type: 'aux_pane', title: 'Tesla Apex Drive' }
        ]
      }
    }
  },
  {
    name: 'load_game_state',
    title: 'Load Tesla Apex Drive Save State',
    description: 'Load persisted player preferences and career achievements from plugin storage.',
    inputSchema: { type: 'object', properties: {}, additionalProperties: false },
    _meta: {
      ui: {
        visibility: ['app']
      }
    }
  },
  {
    name: 'save_game_state',
    title: 'Save Tesla Apex Drive State',
    description: 'Persist player preferences, best score, and career achievements to plugin storage.',
    inputSchema: {
      type: 'object',
      properties: {
        state: { type: 'object', description: 'JSON state payload (max 64 KB)' }
      },
      required: ['state'],
      additionalProperties: false
    },
    _meta: {
      ui: {
        visibility: ['app']
      }
    }
  }
];

const RESOURCES = [
  {
    uri: UI_URI,
    name: 'Tesla Apex Drive v2.7',
    description: 'Self-contained 3D Hong Kong Tesla driving game with 15 volumetric HK vehicles and B1/B2 underground garage.',
    mimeType: UI_MIME,
    _meta: {
      ui: {
        prefersBorder: false,
        csp: {
          connectDomains: [],
          resourceDomains: []
        }
      }
    }
  }
];

function send(obj) {
  process.stdout.write(`${JSON.stringify(obj)}\n`);
}

function sendResult(id, result) {
  send({ jsonrpc: '2.0', id, result });
}

function sendError(id, code, message) {
  send({ jsonrpc: '2.0', id, error: { code, message } });
}

function handleMessage(msg) {
  const { id, method, params } = msg;
  // Notifications (no id) require no response
  if (id === undefined || id === null) return;

  try {
    if (method === 'initialize') {
      const clientVer = params?.protocolVersion || '2025-06-18';
      sendResult(id, {
        protocolVersion: clientVer,
        capabilities: {
          tools: {},
          resources: {}
        },
        serverInfo: SERVER_INFO
      });
      return;
    }

    if (method === 'ping') {
      sendResult(id, {});
      return;
    }

    if (method === 'tools/list') {
      sendResult(id, { tools: TOOLS });
      return;
    }

    if (method === 'resources/list') {
      sendResult(id, { resources: RESOURCES });
      return;
    }

    if (method === 'resources/read') {
      const uri = params?.uri;
      if (uri !== UI_URI) {
        sendError(id, -32602, `Unknown resource URI: ${uri}`);
        return;
      }
      sendResult(id, {
        contents: [
          {
            uri: UI_URI,
            mimeType: UI_MIME,
            text: buildAppHtml(),
            _meta: RESOURCES[0]._meta
          }
        ]
      });
      return;
    }

    if (method === 'tools/call') {
      const name = params?.name;
      const args = params?.arguments || {};

      if (name === 'open_tesla_apex_drive') {
        const car = typeof args.car === 'string' && args.car in CAR_MAP ? args.car : 'model3';
        const routeIdx = Number.isInteger(args.route) && args.route >= 0 && args.route <= 5 ? args.route : 0;
        const routeName = ROUTE_NAMES[routeIdx];
        const savedState = readSavedState();
        const summary = [
          `TESLA APEX DRIVE v2.7 launched (${car}, ${routeName}).`,
          'Features: 15 volumetric 3D Hong Kong vehicles, Tesla Highland minimalist HUD, and B1/B2 curved-ramp underground garage.',
          'Web fallback: https://demonyang885.github.io/tesla-apex-drive/?v=2.7'
        ].join('\n');
        sendResult(id, {
          content: [{ type: 'text', text: summary }],
          structuredContent: {
            version: '2.7.0',
            launchConfig: args,
            routeName,
            savedState,
            webUrl: 'https://demonyang885.github.io/tesla-apex-drive/?v=2.7'
          }
        });
        return;
      }

      if (name === 'load_game_state') {
        const savedState = readSavedState();
        sendResult(id, {
          content: [{ type: 'text', text: savedState ? 'Loaded saved state.' : 'No saved state found.' }],
          structuredContent: { state: savedState }
        });
        return;
      }

      if (name === 'save_game_state') {
        if (!args.state || typeof args.state !== 'object') {
          sendError(id, -32602, 'Missing state object');
          return;
        }
        writeSavedState(args.state);
        sendResult(id, {
          content: [{ type: 'text', text: 'Saved game state.' }],
          structuredContent: { ok: true }
        });
        return;
      }

      sendError(id, -32601, `Unknown tool: ${name}`);
      return;
    }

    sendError(id, -32601, `Method not found: ${method}`);
  } catch (err) {
    sendError(id, -32603, err?.message || String(err));
  }
}

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
rl.on('line', line => {
  const trimmed = line.trim();
  if (!trimmed) return;
  try {
    handleMessage(JSON.parse(trimmed));
  } catch (err) {
    sendError(null, -32700, `Parse error: ${err?.message || err}`);
  }
});
