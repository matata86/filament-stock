# NFC tags

Put an NFC tag on the label card of a filament (a card that moves between the box and the AMS) and link it to the filament once. Scanning it later tells Home Assistant which filament you hold. Scanning a tag adds no spool; barcodes do that.

## What reads the tag

Filament Stock listens to Home Assistant's own `tag_scanned` event, so anything that reports tags to Home Assistant works:

- **The Home Assistant app** on a phone. Write the tag once in the app (Settings → Companion app → NFC tags → Write); a blank tag is not reported.
- **An ESPHome reader** (for example ESP32 + PN532) with `homeassistant.tag_scanned` in `on_tag`. It reports the tag's UID:

```yaml
pn532_i2c:
  on_tag:
    then:
      - homeassistant.tag_scanned: !lambda 'return x;'
```

A filament can have several tags (the phone reports the ID written by the app, a reader the UID: link both, one after the other).

## Link a tag

In the [filament dialog](card.md#filament-dialog), **Link NFC tag**:

- A tag scanned in the last two minutes that is not linked yet is linked at once. So you can scan the card first and then open the filament.
- Otherwise the dialog waits up to two minutes for the next unknown tag: "Hold the card to the reader or phone…".

A tag belongs to one filament: linking it here takes it from any other. The cross next to a tag removes it.

## Set the AMS slot from a tag

Load a spool into an AMS slot and scan its card within two minutes, before or after: Filament Stock sets the slot to that filament with `bambu_lab.set_filament` (profile, colour, material and the nozzle range of the profile). The slot counts as loaded when it goes from empty to holding filament. Several spools in a row pair oldest first: load, scan, load, scan.

This needs the printer in **LAN only mode with developer mode** on; otherwise the printer refuses the command and a warning is logged. A filament whose profile has no nozzle range in ha-bambulab is not set. When the slot is set, the event `filament_stock_slot_set` is fired with `entry_id`, `slot`, `entity_id`, `key` and `label`.

A tag scanned just to check a card also counts for two minutes: a spool loaded in that time gets that filament.

## A known tag

When a linked tag is scanned, the event `filament_stock_tag` is fired with `tag_id`, `device_id` (the phone or reader), `entry_id`, `key` (the item), `label`, `profile`, `material` and `color`. Use it in automations, for example to show the filament or to set an AMS slot with `bambu_lab.set_filament`:

```yaml
triggers:
  - trigger: event
    event_type: filament_stock_tag
actions:
  - action: notify.mobile_app_phone
    data:
      message: "{{ trigger.event.data.label }}"
```
