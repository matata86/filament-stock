<p align="center"><img src="https://raw.githubusercontent.com/matata86/printhub/master/custom_components/filament_stock/brand/icon.png" alt="PrintHub logo" width="96"></p>

# PrintHub for ha-bambulab

Filament stock, print from your phone and a watch app for Bambu Lab printers, built on the community integration [ha-bambulab](https://github.com/greghesp/ha-bambulab) in Home Assistant. The integration used to be called **Filament Stock**; it keeps its domain `filament_stock`, so existing installs update in place.

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz)
[![GitHub release](https://img.shields.io/github/v/release/matata86/printhub)](https://github.com/matata86/printhub/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/matata86/printhub/blob/master/LICENSE)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2025.1%2B-blue.svg)](https://www.home-assistant.io)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-support-ff5e5b?logo=ko-fi&logoColor=white)](https://ko-fi.com/matata86)
[![PayPal](https://img.shields.io/badge/PayPal-donate-00457C?logo=paypal&logoColor=white)](https://paypal.me/matata86)
[![Bitcoin](https://img.shields.io/badge/Bitcoin-donate-F7931A?logo=bitcoin&logoColor=white)](#support)

[![Open your Home Assistant instance and open the repository inside HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=matata86&repository=printhub&category=integration)
[![Open your Home Assistant instance and start setting up PrintHub](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=filament_stock)
[![Open your Home Assistant instance and show the add add-on repository dialog](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fmatata86%2Fprinthub)

**Documentation:** [English](https://matata86.github.io/printhub/) | [Česky](https://matata86.github.io/printhub/cs/) | [Deutsch](https://matata86.github.io/printhub/de/)

## What is PrintHub

PrintHub has three parts that work together, and each one is useful on its own:

| Part | Where | What it does |
|---|---|---|
| **Integration** (`custom_components/filament_stock`, HACS) | Home Assistant core | The filament stock in grams (deduction after every print, low stock, barcodes, NFC, dashboard card), the entities around it, and a **watch sensor** `sensor.<printer>_watch` per printer with the whole print state in one entity. |
| **Add-on** (`printhub/`, Home Assistant add-on repository) | Home Assistant OS / Supervised | Pick a model on **MakerWorld** (or upload a 3MF/STL), slice it in Home Assistant, check time, filament and the AMS slot mapping, and start the print after you confirm, from your phone. Also a live notification with progress and a status card while a print runs. |
| **Garmin app** (`garmin/`, Connect IQ) | Garmin watch | Glance, progress ring, details, camera snapshot and pause / resume / stop / light, read from the watch sensor through your own Home Assistant. |

### The main scenario: LAN Only + Developer Mode

PrintHub is designed for a printer in **LAN Only mode with Developer Mode**, controlled only through Home Assistant and ha-bambulab: no cloud, no Bambu Handy. The add-on starts prints through ha-bambulab, the watch app and the NFC slot setting need the local connection. The filament stock also works with a printer connected to the Bambu cloud; that is how the deduction was tested. All printers supported by ha-bambulab should work, but it was tested only on a **P2S with an AMS 2 Pro**. The add-on slices with P2S profiles only for now.

## Installation

### 1. Integration (HACS)

1. In HACS search for **PrintHub for ha-bambulab** and **Download** it, or add `https://github.com/matata86/printhub` as a custom repository (category **Integration**).
2. Restart Home Assistant.
3. **Settings, Devices & services, Add integration, PrintHub** and pick the printer.

Manually: copy `custom_components/filament_stock` into `/config/custom_components/` and restart Home Assistant. Details: [Installation](https://matata86.github.io/printhub/installation/).

### 2. Add-on (optional, needs Home Assistant OS or Supervised)

1. **Settings, Add-ons, Add-on store, three-dot menu, Repositories**, add `https://github.com/matata86/printhub` (or use the badge above).
2. Install **PrintHub** and open it from the sidebar.
3. Install a slicer: the add-on slices through the API of the Bambu Studio add-on from [giorgioparri/homeassistant-addons](https://github.com/giorgioparri/homeassistant-addons), a separate third-party project that is not bundled here. The default `slicer_url` points to it.

Requirements, options and notes: [Add-on documentation](https://matata86.github.io/printhub/addon/).

### 3. Garmin app (optional)

Install **PrintHub** from the Connect IQ Store (link follows when published), then enter your Home Assistant URL and a long-lived access token in Garmin Connect. Building it yourself or sideloading it over USB: [garmin/watch/README.md](garmin/watch/README.md) and [Watch app](https://matata86.github.io/printhub/watch/).

## MakerWorld

The add-on uses the **unofficial** MakerWorld web API; there is no official one. It is an independent client that signs in with **your own** MakerWorld / Bambu account (an e-mail code, the password is never stored), can stop working whenever MakerWorld changes its site, and respects the site's limits: it does not work around the captcha (after an HTTP 418 it stops talking to MakerWorld for 6 hours) or the daily download limit. Use it for your own printing, check the license shown for every model, and do not use it to bulk download. The project is not affiliated with MakerWorld or Bambu Lab.

## Integration: filament stock and watch sensor

- One stock item per Bambu filament profile: your own profile is one item, a built-in profile is split by colour. Nothing to set up by hand.
- Deduction per slot after every print, with a fallback by print progress when the per-slot weights are missing (for example a print started from the printer display).
- Extra for waste, added to every deduction (default 5 %).
- Grams on the spool in each AMS slot, and a check when a print starts: a notification and an event when the filament in the AMS will not last, also for multicolour prints.
- Low stock: a notification and a `binary_sensor` per filament when it drops below a threshold.
- Dashboard card with search, Brand / Material / Colour filters, a total, and a dialog per filament (set the grams, add a full spool, manage barcodes, pick the colour of the dot).
- Barcode scanning to add a spool: the Home Assistant app scanner, the browser camera, or typing the code (works with a USB reader too). Numeric EAN / GTIN codes are checked, so a misread is rejected.
- NFC tags on filament cards: link a tag in the filament dialog; scanning it (Home Assistant app or an ESPHome reader) fires `filament_stock_tag` with the filament for your automations, and a spool loaded into an AMS slot within 20 seconds gets that filament set, or `filament_stock.set_slot` sets a slot you choose (LAN only + developer mode).
- An unknown code is assigned once with three picks (Brand, Material, Colour); next time it is recognised. Optionally photograph the label and let an AI Task entity suggest the filament.
- Your profiles come from the public `bambu_lab.get_filament_data` service of ha-bambulab: read at start, every 15 minutes and with a button.
- A watch sensor per printer (`sensor.<printer>_watch`) with the print state, progress, temperatures, AMS slots and camera links in one entity, for the Garmin watch app.
- English, Czech and German.

## Requirements

- Home Assistant 2025.1.0 or newer (the add-on also needs Home Assistant OS or Supervised).
- [ha-bambulab](https://github.com/greghesp/ha-bambulab) set up for your printer: with your Bambu account (cloud), or in LAN Only + Developer Mode. The add-on needs ha-bambulab 3.0.0-beta2 or newer.
- A Bambu Lab printer. Tested with a P2S and an AMS 2 Pro; other models are not verified.
- Own filament profiles must be created in Bambu Studio with **Create Filament**, not **Save as**: a profile saved with Save as keeps the id of its Generic base profile and cannot be told apart from Generic in a slot.

## Dashboard card

The integration registers the card by itself. Add it to a dashboard:

```yaml
type: custom:filament-stock-card
title: Filament
show_header: true
show_empty: false
```

| Option | Default | Description |
|--------|---------|-------------|
| `title` | `Filament` | Heading of the card |
| `show_header` | `true` | `false` hides the heading |
| `show_empty` | `false` | `true` shows filaments with 0 g from the start (the card also has a toggle) |

More: [Dashboard card](https://matata86.github.io/printhub/card/).

## Entities

Per stock item, on the device `Filament <printer name>`:

| Entity | Description |
|--------|-------------|
| `number.<device>_<filament>` | Grams in stock, editable. Attributes: `profile`, `filament_id`, `material`, `brand`, `color`, `barcodes`, `tags`, `spools` |
| `button.<device>_<filament>_add_spool` | Adds the weight of a new spool |
| `binary_sensor.<device>_<filament>_low` | On when the stock is below the low stock threshold |

One per spool slot (each AMS slot and the external spool):

| Entity | Description |
|--------|-------------|
| `sensor.<device>_<slot>` | Grams on the spool in the slot: the stock left after whole spools. Attributes: `item`, `label`, `stock` |

One per printer, on the ha-bambulab printer device:

| Entity | Description |
|--------|-------------|
| `sensor.<printer>_watch` | State for the watch app: the print state (`prepare`, `running`, `pause`, `finish`, `failed`, `idle`, `offline`). Attributes (contract v1): `v`, `pct`, `rem_min`, `end`, `layer`, `layers`, `job`, `nozzle`, `bed`, `chamber`, `hum`, `slots`, `cam`, `cover`, `ents`, `light`, `ts` |

One per integration:

| Entity | Description |
|--------|-------------|
| `button.<device>_reload_profiles` | Reads the profile list from ha-bambulab now |

## Options

**Settings, Devices & services, PrintHub, Configure.**

| Option | Default | Description |
|--------|---------|-------------|
| Extra for waste (purge, failed starts) | 5 % | Added on top of every deduction |
| Low stock threshold | 300 g | Below this a filament counts as running low |
| Weight of a new spool | 1000 g | Added by "add spool" and by a scan |
| AI to read the label (unknown barcode) | none | An `ai_task` entity that accepts images; without it the photo button is not shown |

The menu also has **Rename filament** (only the name shown in Home Assistant, empty goes back to the Bambu name) and **Remove filament** (deletes the item and its entities).

## How deduction works

- A print is followed from `prepare` / `running` / `pause` until it ends.
- Main path: the grams per slot from the attributes of the printer's `print_weight` sensor, assigned to the filament that was in each slot during the print.
- AMS auto refill: when the job switches to a slot the slicer planned nothing for, the slot that ran out is deducted what the stock had left for it, the backup slot the rest.
- Fallback (a print without a cloud job, for example from the display): the total weight is split by how much of the progress each slot was active.
- `finish` deducts 100 %; any other end (`failed`, `idle`) deducts the share reached by the progress.
- The extra for waste is added to the deduction.
- At print start the job is compared with the spools in the AMS (the opened spool is assumed to be the loaded one); when a filament falls short, a notification and the event `filament_stock_shortage` (for a phone push via an automation).

Details: [How deduction works](https://matata86.github.io/printhub/deduction/).

## Known limitations

- The grams in a slot are a guess: the stock does not know which spool is loaded. It assumes the opened spool (stock modulo the spool weight) is in the AMS.
- An unfinished print is not stored: restarting Home Assistant during a print loses the progress fallback (the per-slot weights still work).
- A built-in profile is split by the exact hex colour: a different shade in a slot is a new item.
- Own profiles saved with **Save as** share the id of the built-in profile, are not listed by ha-bambulab and are not recognised in a slot.
- Two shades with the same nearest basic colour get the same name and differ only by the colour dot.
- Whether the weight from the cloud includes purge and the prime tower is not verified, hence the extra for waste.
- The AMS HT slot name (`AMS HT n`) comes from the ha-bambulab source and is not verified on a device.
- ha-bambulab fetches your profiles from Bambu Cloud only when it connects. A profile created later shows up after ha-bambulab reconnects or is reloaded.
- The app scanner uses an internal API of the Home Assistant frontend; a Home Assistant update may break it (the browser camera and typing the code keep working).

## Support

Questions, bugs and feature requests: [GitHub issues](https://github.com/matata86/printhub/issues). The [FAQ](https://matata86.github.io/printhub/faq/) covers the common problems.

If PrintHub saves you time, you can support its development:

- **Ko-fi:** https://ko-fi.com/matata86
- **PayPal:** https://paypal.me/matata86
- **Bitcoin:** `bc1qhjwt8xxmuym0xsd50yfpvjph00386uz73gqwlc` ([QR code](https://matata86.github.io/printhub/support/))

## Trademarks

PrintHub is an independent open-source project. It is not affiliated with, authorized, or endorsed by Bambu Lab, MakerWorld, Garmin or the Home Assistant project. "Bambu Lab", "Bambu Studio", "MakerWorld", "AMS", "Garmin" and "Connect IQ" are trademarks of their respective owners and are used here only to describe compatibility.

## License

[MIT](https://github.com/matata86/printhub/blob/master/LICENSE)
