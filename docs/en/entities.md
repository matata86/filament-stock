# Entities and options

## Entities

Per stock item, on the device `Filament <printer name>`:

| Entity | Description |
|--------|-------------|
| `number.<device>_<filament>` | Grams in stock, editable (0 to 100000). Attributes: `profile`, `filament_id`, `material`, `brand`, `color`, `barcodes`, `tags`, `spools` (grams divided by the spool weight) |
| `button.<device>_<filament>_add_spool` | Adds the weight of a new spool |
| `binary_sensor.<device>_<filament>_low` | On when the stock is below the low stock threshold (device class problem) |

One per spool slot (each AMS slot and the external spool):

| Entity | Description |
|--------|-------------|
| `sensor.<device>_<slot>` | Grams on the spool in the slot, see [Spool in each slot](deduction.md#spool-in-each-slot-and-the-check-at-print-start). Attributes: `item`, `label`, `stock` |

One per printer, on the ha-bambulab printer device (not on the `Filament` device):

| Entity | Description |
|--------|-------------|
| `sensor.<printer>_watch` | State for the Garmin watch app, contract v1. State: `prepare`, `running`, `pause`, `finish`, `failed`, `idle` or `offline`. Attributes: `v` (1), `pct`, `rem_min`, `end` (HH:MM), `layer`, `layers`, `job`, `nozzle`, `bed`, `chamber`, `hum` (first AMS), `slots` (first AMS: `n`, `c` colour, `t` name, `a` active), `cam` and `cover` (relative proxy paths with the current access token), `ents` (`pause`, `resume`, `stop`, `light` entity ids), `light`, `ts`. While heating (`prepare`) and when idle the values of the previous print are `null`. Its id does not follow the language of Home Assistant. `cam`, `cover`, `slots`, `ents` and `ts` are not stored by the recorder |

One per integration:

| Entity | Description |
|--------|-------------|
| `button.<device>_reload_profiles` | Reads the profile list from ha-bambulab now (entity category Configuration; `sync_with_bambu` when installed before 0.7.2) |

The exact ids depend on the name of the device and of the filament; they are made when the item is created and then stay.

## Options

**Settings, Devices & services, Filament Stock, Configure**, entry **Settings**:

| Option | Default | Description |
|--------|---------|-------------|
| Extra for waste (purge, failed starts) | 5 % | Added on top of every deduction |
| Low stock threshold | 300 g | Below this a filament counts as running low |
| Weight of a new spool | 1000 g | Added by "add spool" and by a scan |
| AI to read the label (unknown barcode) | none | An `ai_task` entity that accepts images; without it the photo button is not shown |

The other two entries of the menu are **Rename filament** and **Remove filament**, see [Bambu profiles](profiles.md#rename-and-remove).
