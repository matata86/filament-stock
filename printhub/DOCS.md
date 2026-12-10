# PrintHub

Print MakerWorld models on a Bambu Lab printer from your phone. The add-on runs through ingress only (panel "PrintHub") and exposes no port. The panel follows the language of your Home Assistant user (English, Czech, German; other languages fall back to English).

## How it works
1. Sign in to your Bambu / MakerWorld account with an e-mail code (the token is stored only in `/data/auth.json`, the password is never stored).
2. Pick a model (search, popular, likes, collections) or paste a link. You can also share a model from the MakerWorld app to Home Assistant.
3. The add-on downloads the model, slices it, and shows print time, filament and the mapping to AMS slots.
4. The print starts only after you confirm it in the panel or with the button in the notification.

While a print runs, the add-on sends a live notification (progress, time left, model cover) if `notify_service` is set, and redraws a status card at `/media/p2s/karta.png` (show it in HA with a `local_file` camera).

## Requirements
- The ha-bambulab integration (3.0.0-beta2 or newer) with the printer in LAN Only + Developer Mode.
- The Bambu Studio API add-on (slicer), reachable at `slicer_url`.
- Storage inserted in the printer (otherwise the upload fails with error 553).
- Optional: the Filament Stock integration; its slot sensors add the remaining grams to the AMS slots.

## Options
- `printer_serial`: serial number of the printer as known to ha-bambulab. Empty = the first ha-bambulab printer found in Home Assistant. Printer entities are found through the entity registry, so their entity IDs and language do not matter.
- `printer_host`, `printer_access_code`: IP address of the printer and its LAN access code (from the printer screen). With both set, the Jobs tab lists the real content of the printer storage (read over FTPS, local network only) and prints files already on the card without uploading. Empty = the list falls back to the ha-bambulab print history.
- `notify_service`: notify service of your phone (without `notify.`). Empty = no notifications.
- `allowed_user_id`: ID of the HA user whose notification actions (Print, Cancel) and MakerWorld shares are accepted. Empty = the event must come from a Home Assistant administrator (any `mobile_app` device can fire an event, so the sender is checked).
- `slicer_url`: address of the slicer API.
- `default_timelapse`, `default_bed_leveling`: default print options.

## Notes
- Slicing uses the Bambu Lab P2S 0.4 nozzle profiles. Other printer models can be monitored, but slicing for them is not supported yet.
- MakerWorld has no official API. On a captcha (HTTP 418) the add-on stops talking to MakerWorld for 6 hours; when the daily download limit is reached it shows a message.
- Modified 3MF files stay on your server (`/data/jobs`, `/media/ha-bambulab`) and are not uploaded anywhere. The model license is shown on the model page.
- The watch status sensor is no longer published by the add-on; the PrintHub integration provides it.
