---
name: tesla-apex-drive
description: >-
  Launch and configure TESLA APEX DRIVE v2.7 (3D Hong Kong Tesla driving game with 15 volumetric HK vehicles and B1/B2 underground garage) inside Google Antigravity Apps or the side panel. Use when the user asks to play, launch, or open Tesla Apex Drive.
---

## Instructions

1. Call the bundled MCP tool `open_tesla_apex_drive` to open the interactive 3D driving app in the Antigravity side panel (`aux_pane`).
2. Pass optional launch parameters when requested by the user:
   - `car`: `"model3"`, `"models"`, `"modely"`, `"modelx"`, or `"cybertruck"`
   - `route`: `0` (Central IFC), `1` (Eastern Corridor), `2` (Western Harbour Tunnel), `3` (Tolo Hwy), `4` (Stonecutters), `5` (Tsing Ma)
   - `weather`: `0` (Sunset), `1` (Coast Day), `2` (Night), `3` (Storm)
   - `mode`: `"time"`, `"kids"`, or `"cruise"`
   - `autoStart`: `true` to launch directly onto the highway
   - `garage`: `true` to start directly in the B1/B2 curved-ramp underground parking garage
3. Remind the user they can also open **Tesla Apex Drive** full-screen anytime from **Apps** in the Antigravity left sidebar.
