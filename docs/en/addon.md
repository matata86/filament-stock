# Add-on: print from your phone

The PrintHub add-on prints MakerWorld models on a Bambu Lab printer from your phone. It downloads the model, slices it in Home Assistant, shows print time, filament and the mapping to the AMS slots, and starts the print through ha-bambulab only after you confirm. It runs through ingress only (a panel called "PrintHub" in the sidebar) and exposes no port. The panel follows the language of your Home Assistant user (English, Czech, German; other languages fall back to English).

It needs Home Assistant OS or Supervised. The add-on is optional: the [integration](installation.md) works without it.

## Install

1. **Settings, Add-ons, Add-on store, three-dot menu, Repositories**, add `https://github.com/matata86/printhub`.
2. Install **PrintHub**, start it and open the panel from the sidebar.
3. Install the slicer (see Requirements) and check `slicer_url`.

## How it works

1. Sign in to your Bambu / MakerWorld account with an e-mail code (the token is stored only in `/data/auth.json`, the password is never stored).
2. Pick a model (search, popular, likes, collections) or paste a link. You can also share a model from the MakerWorld app to Home Assistant, or upload your own 3MF or STL.
3. The add-on downloads the model, slices it, and shows print time, filament and the mapping to AMS slots.
4. The print starts only after you confirm it in the panel or with the button in the notification.

The Jobs tab also lists the print files already on the printer (section "On the printer"). Tap one to get it ready to print without slicing again.

While a print runs, the add-on sends a live notification (progress, time left, model cover) if `notify_service` is set, and redraws a status card at `/media/p2s/karta.png` (show it in Home Assistant with a `local_file` camera, for example in a Picture widget).

## Requirements

- The ha-bambulab integration (3.0.0-beta2 or newer) with the printer in LAN Only + Developer Mode.
- The Bambu Studio API add-on as the slicer, from the third-party repository [giorgioparri/homeassistant-addons](https://github.com/giorgioparri/homeassistant-addons), reachable at `slicer_url`. It is not part of PrintHub.
- Storage inserted in the printer (otherwise the upload fails with error 553).
- Optional: the PrintHub integration; its slot sensors add the remaining grams to the AMS slots.

## Options

| Option | Meaning |
|---|---|
| `printer_serial` | Serial number of the printer as known to ha-bambulab. Empty = the first ha-bambulab printer found. Printer entities are found through the entity registry, so their entity IDs and language do not matter. |
| `printer_host`, `printer_access_code` | IP address of the printer and its LAN access code (shown on the printer screen). With both set, the list "On the printer" shows the real content of the printer storage (root and `/cache`, read over FTPS on the local network) and a file already on the card is printed without uploading it. Empty = the list falls back to the ha-bambulab print history. |
| `notify_service` | Notify service of your phone (without `notify.`). Empty = no notifications. |
| `allowed_user_id` | ID of the Home Assistant user whose notification actions (Print, Cancel) and MakerWorld shares are accepted. Empty = the event must come from a Home Assistant administrator (any `mobile_app` device can fire an event, so the sender is checked). |
| `slicer_url` | Address of the slicer API. |
| `default_timelapse`, `default_bed_leveling` | Default print options. |

## MakerWorld

!!! warning "Unofficial client"
    MakerWorld has no official API. The add-on is an independent, unofficial client that uses **your own** account and can stop working at any time when MakerWorld changes its site. It respects the site's limits and does not work around them: on a captcha (HTTP 418) it stops talking to MakerWorld for 6 hours, and when the daily download limit is reached it shows a message. Check the license of every model before you print or share it. The project is not affiliated with MakerWorld or Bambu Lab.

## Notes

- Slicing uses the Bambu Lab P2S 0.4 nozzle profiles. Other printer models can be monitored, but slicing for them is not supported yet.
- Modified 3MF files stay on your server (`/data/jobs`, `/media/ha-bambulab`) and are not uploaded anywhere.
- The watch status sensor is provided by the integration, not by the add-on, see [Watch app](watch.md).
