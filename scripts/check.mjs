import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const indexPath = path.resolve(__dirname, '..', 'index.html');
const html = fs.readFileSync(indexPath, 'utf8');

let failed = false;
function check(label, ok, detail = '') {
  console.log(`${ok ? '✅' : '❌'} ${label}${detail ? ` (${detail})` : ''}`);
  if (!ok) failed = true;
}

const bfCount = (html.match(/backdrop-filter/g) || []).length;
const sbCount = (html.match(/\.shadowBlur/g) || []).length;
check('Zero CSS backdrop-filter', bfCount === 0, `found ${bfCount}`);
check('Zero Canvas 2D .shadowBlur', sbCount === 0, `found ${sbCount}`);
check('VVA green EV plate present', html.includes('VVA'));
check('P·R·N·D gear shifter present', html.includes('gearShifter') && html.includes('setGearPRND'));
check('Traffic lights & VVA parking plaza present', html.includes('getTrafficLightAt') && html.includes('VVA_BAY_LAT'));
check('Tesla Vision 360° Park Assist present', html.includes('drawParkAssistHUD'));
check('Dynamic driving missions system present', html.includes('progressMission') && html.includes('missionChip'));
check('Showroom light testing & prefs persistence present', html.includes('showroomLights') && html.includes('tesla8_prefs_v1'));
check('VVA Supercharger bay service & green launch boost present', html.includes('vvaServiceBar') && html.includes('launchReadyT'));
check('Hong Kong trunk routes & landmarks present', html.includes('中环湾仔绕道') && html.includes('青马大桥') && html.includes('西区海底隧道'));
check('Interactive HK route map & selector present', html.includes('hkRouteSvg') && html.includes('selectHKRoute') && html.includes('selRoute'));
check('3D Tunnels, work zones & emergency vehicles present', html.includes('isInTunnel') && html.includes('workZoneAt') && html.includes('isEmergency'));
check('Cybertruck 3D, Light Show & Voice narrator present', html.includes('drawCybertruck3D') && html.includes('toggleLightShow') && html.includes('Voice8'));
check('Achievement badge wall & career stats present', html.includes('badgeDrawer') && html.includes('tesla8_career_v1'));
check('HK speed camera flash & Traffic Police pursuit present', html.includes('speedCamAt') && html.includes('ticketCard') && html.includes('policeActive'));
check('Per-lane HK speed limits & gantry signs present', html.includes('getLaneSpeedLimit') && html.includes('slLane'));
check('v1.9 responsive HUD stack, sticky launch & idle paint baking present', html.includes('leftHudStack') && html.includes('arcade-foot') && html.includes('ensureTeslaPaint') && html.includes('scheduleIdleBake'));
check('B2 Underground Parking Garage 3D renderer & multi-bay free-roam present', html.includes('initUndergroundGarage') && html.includes('enterUndergroundGarage') && html.includes('updateUndergroundPhysics') && html.includes('renderUnderground3D'));
check('v2.1 ALPR boom gate, speed bumps, roving AI cars, B1/B2 switch & S-grade parking present', html.includes('drawUgBoomGate3D') && html.includes('switchUndergroundFloor') && html.includes('speedBumps') && html.includes('roamers') && html.includes('parkS'));
check('v2.2 physical multi-level ramps (Highway<->B1 normal bays<->B2 exclusive VVA superchargers) present', html.includes('northRampMaxZ') && html.includes('transitionGarageFloor') && html.includes('ugSlopePitch') && html.includes('下坡进 B1 车库'));
check('v2.3 curved zero-stutter ramps, pre-allocated floor pools & smooth optical veil present', html.includes('ugRampCenterX') && html.includes('UG_FLOORS') && html.includes('ugTransAlpha') && html.includes('_hwAiOpts'));
check('v2.4 9 studio-photo HK AI traffic vehicles embedded & wired (matching Tesla sprite architecture)', html.includes('drawPhotoAIVehicle') && html.includes('AI_PHOTO_B64') && ['hk_taxi', 'hk_bus', 'hk_minibus', 'mpv_alphard', 'luxury_suv', 'supercar_gt', 'box_truck', 'hk_police', 'hk_ambulance'].every(id => html.includes(`"${id}": "`)));
check('v2.5 3D volumetric dual-plane side-profile sprites & perspective strip mapper present', html.includes('drawPhotoStripWall') && html.includes('AI_SIDE_PHOTO_B64') && html.includes('AI_SIDE_PHOTO_SPRITES') && html.indexOf('AI_SIDE_PHOTO_B64 = {') !== -1 && (html.match(/"hk_bus": "/g) || []).length >= 2);
check('v2.6 sharper ~42° curved ramp & anti-3D-dizziness damped look-at camera present', html.includes('ugCamYaw') && html.includes('ugCamPitch') && html.includes('curveAmp: 12.8'));
check('v2.7 15 HK vehicles (rear + side) & simplified Tesla minimalist UI accordions present',
  ['hk_green_taxi', 'citybus_yellow', 'hk_van', 'ev_hatch', 'jdm_coupe', 'hk_fire_truck'].every(id => (html.match(new RegExp(`"${id}": "`, 'g')) || []).length >= 2) &&
  html.includes('btnToggleRouteMap') && html.includes('btnToggleMoreCfg') && html.includes('collapseStartDrawers') && html.includes('routeSummaryLbl')
);

const scripts = [...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)];
check('Inline script block found', scripts.length > 0, `${scripts.length} block(s)`);

scripts.forEach((m, i) => {
  const tmp = path.join(os.tmpdir(), `tesla-apex-check-${process.pid}-${i}.js`);
  fs.writeFileSync(tmp, m[1], 'utf8');
  try {
    execFileSync(process.execPath, ['--check', tmp], { stdio: 'pipe' });
    check(`Script[${i}] JS syntax valid`, true);
  } catch (err) {
    check(`Script[${i}] JS syntax valid`, false, err.stderr?.toString().trim() || err.message);
  } finally {
    fs.rmSync(tmp, { force: true });
  }
});

const rootDir = path.resolve(__dirname, '..');
const pluginJsonPath = path.join(rootDir, 'plugin.json');
const mcpConfigPath = path.join(rootDir, 'mcp_config.json');
const skillPath = path.join(rootDir, 'skills', 'tesla-apex-drive', 'SKILL.md');
let pluginOk = false;
try {
  const pj = JSON.parse(fs.readFileSync(pluginJsonPath, 'utf8'));
  const mc = JSON.parse(fs.readFileSync(mcpConfigPath, 'utf8'));
  const sk = fs.readFileSync(skillPath, 'utf8');
  const logoExists = typeof pj.logo === 'string' && fs.existsSync(path.join(rootDir, pj.logo));
  const allowedKeys = new Set(['$schema', 'name', 'displayName', 'version', 'description', 'disabled', 'logo', 'suggestedPrompts', 'skills', 'author', 'homepage', 'repository', 'license', 'keywords', 'extensions']);
  const keysValid = Object.keys(pj).every(k => allowedKeys.has(k));
  pluginOk =
    /^[a-z0-9]+(-[a-z0-9]+)*$/.test(pj.name) &&
    keysValid &&
    logoExists &&
    Array.isArray(pj.suggestedPrompts) && pj.suggestedPrompts.length <= 3 &&
    mc.mcpServers?.app?.command === 'node' &&
    sk.includes('name: tesla-apex-drive');
} catch (_) {
  pluginOk = false;
}
check('Google Antigravity Plugin manifest, mcp_config.json, logo & skill valid', pluginOk);

try {
  execFileSync(process.execPath, [path.join(__dirname, 'test-mcp-server.mjs')], { stdio: 'pipe' });
  check('Google Antigravity MCP App server (global + aux_pane + ui://) verified', true);
} catch (err) {
  check('Google Antigravity MCP App server (global + aux_pane + ui://) verified', false, err.stderr?.toString().trim() || err.message);
}

if (failed) process.exit(1);
console.log('\n🎉 All TESLA APEX DRIVE checks passed!');
