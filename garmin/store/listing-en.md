# PrintHub – Connect IQ Store listing (English, default)

**Name:** PrintHub
**Short description (Store summary):** Watch and control your 3D printer from your wrist, via Home Assistant.

## Description
PrintHub shows the state of your 3D printer on your Garmin watch and lets you control it, using your own Home Assistant. No cloud account, no third-party server.

- Glance with progress bar: percent and time remaining at a glance.
- Main page: progress ring, time remaining, finish time, the four filament colours (active slot marked).
- Details: job name, layer, nozzle / bed / chamber temperature, AMS humidity.
- Camera: a snapshot from the printer, refreshed every 30 s.
- Control: pause, resume, stop (with confirmation), chamber light.
- Languages: English, Czech, German.

## Requirements
- Home Assistant reachable from your phone (Home Assistant Cloud or your own HTTPS address).
- The PrintHub integration for Home Assistant (a sensor with the print state), built on the ha-bambulab integration. Designed for Bambu Lab printers in LAN Only / Developer Mode; other setups that provide the sensor work too.
- The watch must be connected to the phone with Garmin Connect (Bluetooth).

## Setup
1. In Home Assistant create a long-lived access token (profile → Security).
2. In Garmin Connect open the PrintHub settings: enter the Home Assistant URL and the token.
3. Optional: set Entity (e.g. `sensor.p2s_watch`). Leave it empty for auto-detect.

## Privacy
The app talks only to the Home Assistant address you enter. The token stays in the app settings on your watch and phone. No analytics, no other servers.

*PrintHub is an independent project and is not affiliated with or endorsed by Bambu Lab or Garmin. Printer names are used for compatibility information only.*
