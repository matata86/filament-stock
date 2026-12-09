# Watch app (Garmin)

The PrintHub app for Garmin watches shows the state of the printer and controls it, through your own Home Assistant. No cloud account of its own and no third-party server: the app talks only to the Home Assistant address you enter.

- **Glance:** progress and time remaining at a glance, during a print also the finish time.
- **Main page:** progress ring, time remaining, percent, finish time, the four filament colours (the active one has a ring).
- **Details and camera:** job name, layer, nozzle / bed / chamber temperature, AMS humidity, and a camera snapshot refreshed every 30 s.
- **Control:** pause, resume, stop (with confirmation), chamber light. Only actions valid for the current state are offered.
- Languages: English, Czech, German. 49 round devices (fr970, fr965, fr265, fenix 7 / 8 / 9, epix 2, venu 2 / 3 / 4, vivoactive 5 / 6 and more).

## Requirements

- A Garmin watch with Connect IQ, connected to the phone with Garmin Connect.
- Home Assistant reachable from the phone (Home Assistant Cloud or your own HTTPS address) and a long-lived access token (profile, Security).
- The PrintHub [integration](installation.md): it creates `sensor.<printer>_watch` for every printer.

## Settings

In Garmin Connect: Devices, Apps, PrintHub, Settings.

| Field | What to enter |
|---|---|
| Home Assistant URL | for example `https://ha.example.com` (a trailing slash and `/api` are removed) |
| Long-lived access token | from your Home Assistant profile, Security |
| Sensor entity | empty = auto-detect the first `sensor.*_watch`; with several printers enter it by hand, e.g. `sensor.my_printer_watch` |

## Controls

- Swipe up / DOWN: details, then the camera. Swipe down / UP / BACK goes back.
- START or tap: the control menu. Data refresh every 30 s while the app is open.
- Errors are shown as text: missing settings, wrong token (401), sensor not found (404), no phone.

## Install

The app is published in the Connect IQ Store (link follows when published). To build it yourself or sideload it over USB, see [garmin/watch/README.md](https://github.com/matata86/printhub/blob/master/garmin/watch/README.md) in the repository. The Connect IQ SDK needs a Garmin sign-in, so the app is not built in CI.

## The watch sensor

Per printer the integration creates `sensor.<printer>_watch`. Its state is the print state (`prepare`, `running`, `pause`, `finish`, `failed`, `idle`, `offline`) and its attributes follow contract v1: `v`, `pct`, `rem_min`, `end`, `layer`, `layers`, `job`, `nozzle`, `bed`, `chamber`, `hum`, `slots`, `cam`, `cover`, `ents`, `light`, `ts`. You can use it in your own dashboards and automations too.
