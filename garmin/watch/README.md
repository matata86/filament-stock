# PrintHub for Garmin (Connect IQ)

A watch app with a glance that shows the state of a 3D printer in Home Assistant and controls it. It reads one sensor (the watch sensor of the PrintHub integration, attribute contract `v:1`: state, pct, rem_min, end, layer, layers, job, nozzle, bed, chamber, hum, slots, cam, cover, ents, light, ts) and otherwise only calls the services `button.press` and `light.toggle`.

The name and the icon do not contain "Bambu". Languages: English (default), Czech, German (`resources/`, `resources-ces/`, `resources-deu/`).

## Requirements

- A Garmin watch with Connect IQ, connected to your phone (Bluetooth) with Garmin Connect.
- Home Assistant reachable from your phone (Home Assistant Cloud or your own HTTPS address) and a long-lived access token.
- The PrintHub integration, which creates the sensor `sensor.<printer>_watch` for every printer.

## Supported devices

49 round devices from `manifest.xml` (fr970, fr965, fr955, fr265/265s, fr165/165m, fr170/170m, fr70, fr255 in four variants, fr570 42/47, fenix 7 in ten variants, fenix 8, fenix 9, epix 2 and 2 Pro, venu 2/2 Plus/2S/3/3S/4, vivoactive 5/6). The list lives in `gen-jungle.py` (`DEVICES`); the script regenerates `<iq:products>` and `monkey.jungle` (the launcher icon has a different size on every device, 38 to 70 px, generated into `resources-icon<N>/`). Rectangular devices (venu sq, edge) are not included, the layout is for a round display.

## Settings

Installed from the Connect IQ Store: Garmin Connect, Devices, Apps, PrintHub, Settings.

| Field | What to enter |
|---|---|
| Home Assistant URL (`url`) | for example `https://ha.example.com`. A trailing slash and `/api` are removed, a missing `http(s)://` becomes `https://`. |
| Long-lived access token (`token`) | Home Assistant, profile, Security, Long-lived access tokens. A `Bearer ` prefix is removed. |
| Sensor entity (`entity`) | Empty = **auto**: the app asks Home Assistant (`POST /api/template`) for the first `sensor.*_watch` and caches it on the watch. With several printers enter the entity by hand (`sensor.my_printer_watch`; without `sensor.` the prefix is added). Changing the settings clears the cache. |

Values set in Garmin Connect override those baked in at build time (a sideloaded app has no settings, the build values apply).

## Controls

- Main page: progress ring, remaining time, percent, finish time, four filament colour dots (the active one has a ring).
- Swipe up / DOWN: page 2 (details), page 3 (camera, refreshed every 30 s). Swipe down / UP / BACK goes back.
- START or tap: the "Control" menu (Pause, Resume, Stop, Chamber light, Refresh). Only actions valid for the current state are offered; Pause and Stop ask for confirmation.
- Data refresh every 30 s while the app is open.
- Errors: missing settings, wrong token (401), sensor not found (404), no phone, other codes.

## Glance

While printing (`running`): a vector hourglass with the remaining time and a clock icon with the finish time (`end`, converted to AM/PM on 12 h watches); when the end does not fit the width it is left out. The remaining time is recomputed from `rem_min` and the age of the cache. While the glance is visible a 30 s `Timer` downloads and redraws. Other states are shown plainly.

## Build

The Connect IQ SDK needs a Garmin sign-in, so **CI does not build this app**. Build it locally:

```bash
cd garmin/watch
./build-all.sh              # builds all devices and a Store export ~/.cache/printhub/PrintHub.iq
SDK=$(cat ~/.Garmin/ConnectIQ/current-sdk.cfg)
"$SDK/bin/monkeyc" -f monkey.jungle -d fr970 -y ~/.Garmin/developer_key.der -o /tmp/PrintHub.prg -w -l 2   # one device
```

Do not add `.` after `-w` (with `-f` the source path comes from the jungle). `-l 2` turns on type checking. The Store `.iq` (`monkeyc -e -r`) is built from the sources without any token (the property defaults are empty). Store texts, icon and screenshots are in `../store/`. Uploading to the Connect IQ developer portal is done by hand. **Never commit your developer key** (`*.der` is ignored), nor a `.prg` built by `build-sideload.sh`, which contains your token.

## Sideload over USB (your own watch)

An app copied over USB has **no settings in Garmin Connect** (only Store apps, including private betas, have them), so the URL and token are baked into the `.prg` at build time:

```bash
GARMIN_HA_URL=https://ha.example.com GARMIN_HA_TOKEN=<long-lived token> ./build-sideload.sh [device]
```

1. Create the long-lived token in Home Assistant and pass it through the environment as above (the script never reads files for it).
2. The output is `~/.cache/printhub/PrintHub.prg`, outside the repository because it contains the token.
3. Connect the watch with a USB cable and copy `PrintHub.prg` to `GARMIN/APPS/`.
4. Disconnect; the app shows up in the app list and as a glance. The entity stays in auto mode.

The sideload is signed with your developer key (`GARMIN_KEY`, default `~/.Garmin/developer_key.der`). Rebuild after changing the token. `APP_ID=<32 hex characters>` replaces the app id from `manifest.xml`, for example to overwrite an app sideloaded earlier.

## Sources

`source/`: `P2SData.mc` (settings, entity auto-detect, cache, download; shared with the glance), `P2SGlance.mc`, `P2SMainView.mc`, `P2SDetailView.mc`, `P2SCamView.mc`, `P2SDelegate.mc`, `P2SMenu.mc`, `P2SCtl.mc` (30 s refresh, control commands), `P2SUi.mc` (drawing). Class names keep the internal `P2S*` prefix. Texts: `resources*/strings`.

## Status

Verified in the simulator and on one watch (fr970). Not verified: behaviour on other real devices, the main page on small button-only displays (fr255s, 218 px; only the glance was checked), the details, camera and control pages in the simulator on devices other than fr970 and venu3s, the Store requirements for icon and screenshots (`../store/README.md`), and Garmin's review.
