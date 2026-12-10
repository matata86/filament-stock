# Changelog

## Unreleased
- Live print notification: progress-only updates are sent at most every 5 % and 3 minutes (the countdown keeps running on the phone). Short prints used to send an update every poll, and a day of printing ran into the Home Assistant cloud limit of 500 notifications a day.

## 0.6.3
- Jobs tab: new section "On the printer" lists the print files cached by ha-bambulab (thumbnail, name, size, date, newest first, 20 at a time). Tapping one creates a job that is already sliced, so it goes straight to "Ready" (time, filament, AMS mapping) without the slicer, and prints through the usual flow. A file without G-code is sliced as usual. Needs the ha-bambulab print history service (`bambu_lab/print_history`).
- New options `printer_host` (printer IP) and `printer_access_code` (LAN access code from the printer screen). With both set, the "On the printer" section lists the real content of the printer storage (the root and `/cache`, read over FTPS) instead of the ha-bambulab print history. Thumbnails come from the 3MF (downloaded once, small cache in `/data/sdcache`), and a file already on the card prints without any upload. Without the options the list falls back to the print history.

## 0.6.2
- Live print notification: "time left" is dropped from the text when the countdown is shown, and a space follows the separator before the countdown.

## 0.6.1
- Live print notification: a separator after the title, Android drew the countdown glued to it.
- Add-on icon.
- The "print finished" / "print failed" notification shows the last camera frame (the finished part) instead of the cover image; the cover is used only when the printer has no camera.

## 0.6.0
- Renamed to PrintHub and moved to the PrintHub repository. New slug `printhub`, prebuilt images on GHCR for amd64 and aarch64 (an add-on installed from the old private source has to be removed and installed again).
- Any ha-bambulab printer: `printer_serial` is optional (empty = the first printer found). Printer, AMS, camera and Filament Stock entities are found through the HA device and entity registries by translation key, so English or other-language entity IDs work.
- `notify_service` is optional and empty by default (no notifications).
- Panel in English, Czech and German, following the Home Assistant user's language; backend messages follow it as well, notifications and the status card use the Home Assistant system language. Option descriptions in English, Czech and German.
- Removed: the watch status sensor published by the add-on (the PrintHub integration provides it).
- Default options no longer contain a specific printer serial or phone.

## 0.5.1
- Discover: new tabs "For you" (personal MakerWorld recommendations, signed in only) and "Popular" (most liked of all time). The former "Popular" (`navKey=Trending`) is now called "Trending".

## 0.5.0
- Garmin watch state: every 30 s the add-on published a sensor with the printer state and attributes (progress, remaining time, end, layer, temperatures, AMS humidity, slots, camera and cover links, button entity IDs), sent only on change and at least every 5 min, `offline` when the printer drops. Moved to the integration in 0.6.0.

## 0.4.3
- Live notification: the progress bar takes the colour of the printed filament (white and black stay green), the nozzle is the slider, printer and target icons at the ends. Needs the HA app 2026.12+ on Android 16+, older versions ignore the key.

## 0.4.2
- Desktop card: the printer camera snapshot on the left (snapshot time, model cover as a badge), the cover when the light is off. The snapshot refreshes every 30 s while printing, otherwise every 5 min.

## 0.4.1
- Tags (#tag) on the model page are clickable and start a MakerWorld search.

## 0.4.0
- Live print notification on the phone (Android Live Update): progress bar, countdown to the end, model cover, layer. Works for every print, also one started from Bambu Studio. At the end it is replaced by a "Print finished" / "Print failed" notification with a picture.
- Card for the Picture widget on the home screen: `/media/p2s/karta.png` (progress, cover, AMS slots, humidity; temperatures when idle), shown in HA as a `local_file` camera.
- The job notification "Printing" is replaced by the live notification.

## 0.3.1
- Model gallery: arrows left and right on desktop, clickable dots and keyboard arrows.
- Print thumbnails from the cloud (S3 `binary/octet-stream`) load, object names on the plate have no extension and wrap.

## 0.3.0
- Discover: new tabs Collections (your MakerWorld collections including the Default Collection, collection page), Viewed (browsing history) and Printed (prints from the MakerWorld cloud).
- Model page: Like and Save buttons (add and remove from a collection; directly with one collection, otherwise a picker). Tiles show your own like and save.
- Job: plate preview from the 3MF and the list of objects on it when picking a plate.
- After scrolling past the search, the search field appears in the top bar.

## 0.2.2
- Gallery: empty margins around images of another aspect ratio are filled with a blurred copy of the photo.
- Black AMS spools and colour swatches have a thin outline, so they stay visible in the dark theme.

## 0.2.1
- Print speed shown as a label, the model gallery spans the full width on desktop.
- Contrast: solid buttons, labels and errors in a darker accent shade (white text at least 4.5:1), muted text on coloured surfaces easier to read.
- AMS: problems fixable by choosing a slot no longer block printing permanently (`slice_blocking` is separate); an empty slot and a material type mismatch block it.
- The Print button locks while confirming and sending, so there is no double submit.
- Retry for a failed or cancelled job.
- The status bar shows a lost connection together with the last known state.
- Accessibility: the stepper is a list with the current step, filters have `aria-pressed`, the gallery works with the keyboard.

## 0.2.0
- New look in Material 3 on top of the HA theme: navigation with an indicator, glass top bar with a progress ring, labels with icons, loading skeletons, animations.
- New Printer tab: camera snapshot (every 5 s), progress, end of print, layers, nozzle, bed and chamber temperatures, AMS with slots, humidity and temperature.
- Discover: search, pasting a link from the clipboard, filters, tiles with likes and downloads, author, infinite loading.
- Model: scrolling gallery, author, statistics, license, tags, collapsible description, profiles with a compatibility label.
- Jobs: plate previews, groups In progress / Ready / Earlier; detail with a stepper, AMS slot picking with tiles and toggles.
- API: `/api/printer/camera.jpg`, `/api/printer/cover`, extended printer state, author, statistics and model tags.

## 0.1.4
- Look follows the active Home Assistant theme (colours, light/dark mode, font, card radius); without HA the default HA colours.

## 0.1.3
- Thumbnails: the CDN shrinks photos to webp (400 / 1200 px), the image type is also recognised from the content (some photos arrive as application/octet-stream and did not load before).
- Model page: gallery of all photos (tap the large preview) and the description as plain text; a Chinese/Japanese/Korean description is shown in MakerWorld's machine translation.
- Larger gap between the slot circle and the material.

## 0.1.2
- Gap between the Print button and the notice below it.

## 0.1.1
- A 3MF made for another printer (by `printer_model` / `printer_settings_id` in the project) is re-sliced for the P2S with stub profiles: process preset by `layer_height` (nearest of 0.08 to 0.28), walls, infill, supports, brim and other keys carried over from the project (no speeds or accelerations), as many filaments as the project (Generic <type> @BBL P2S with the project colour). The result carries a warning.
- MakerWorld: the primary P2S profile is preferred, then a P2S in the extended compatibility, then the first profile (always re-sliced). Profile labels "P2S", "P2S (will be re-sliced)", "Other printer (will be re-sliced)".
- Fix in `api/status`: the slot `name` is the filament name from the slot sensor (it was a number from the remaining-grams sensor); new field `remaining_g`, shown in the slot circle title.

## 0.1.0
- First version: backend (ingress server, MakerWorld client, job queue, slicer client, output checks, AMS mapping, printing through ha-bambulab, notifications, receiving shares from the app).

### Fixes after review (0.1.0)
- Stopping the add-on no longer turns unfinished jobs into "Cancelled", they are restored at start.
- Thumbnails: whole body read, only PNG/JPEG/WebP/GIF, CSP header, S3 only `s3*.amazonaws.com` hosts.
- Actions from notifications and shares are accepted only from an HA administrator (or `allowed_user_id`); the Print button is bound to the result version.
- The printer state is checked again before a print starts; checks of the plate G-code and 3MF item sizes; log redaction including tracebacks.
