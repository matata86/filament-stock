# NFC-Tags

Bringe einen NFC-Tag auf der Etikettenkarte eines Filaments an (eine Karte, die zwischen Karton und AMS wandert) und verknüpfe ihn einmal mit dem Filament. Wenn du ihn später scannst, weiß Home Assistant, welches Filament du in der Hand hältst. Das Scannen eines Tags fügt keine Spule hinzu; das erledigen Barcodes.

## Was den Tag liest

Filament Stock lauscht auf das eigene Ereignis `tag_scanned` von Home Assistant, daher funktioniert alles, was Tags an Home Assistant meldet:

- **Die Home-Assistant-App** auf einem Smartphone. Schreibe den Tag einmal in der App (Einstellungen → Companion-App → NFC-Tags → Schreiben); ein leerer Tag wird nicht gemeldet.
- **Ein ESPHome-Lesegerät** (zum Beispiel ESP32 + PN532) mit `homeassistant.tag_scanned` in `on_tag`. Es meldet die UID des Tags:

```yaml
pn532_i2c:
  on_tag:
    then:
      - homeassistant.tag_scanned: !lambda 'return x;'
```

Ein Filament kann mehrere Tags haben (das Smartphone meldet die von der App geschriebene ID, ein Lesegerät die UID: verknüpfe beide, nacheinander).

## Einen Tag verknüpfen

Im [Filament-Dialog](card.md#filament-dialog), **NFC-Tag verknüpfen**:

- Ein in den letzten zwei Minuten gescannter Tag, der noch nicht verknüpft ist, wird sofort verknüpft. Du kannst also zuerst die Karte scannen und dann das Filament öffnen.
- Andernfalls wartet der Dialog bis zu zwei Minuten auf den nächsten unbekannten Tag: „Halte die Karte an den Leser oder das Handy…“.

Ein Tag gehört zu einem Filament: Wird er hier verknüpft, wird er jedem anderen weggenommen. Das Kreuz neben einem Tag entfernt ihn.

## AMS-Slot über einen Tag setzen

Lege eine Spule in einen AMS-Slot und scanne ihre Karte innerhalb von 20 Sekunden, davor oder danach: Filament Stock setzt den Slot mit `bambu_lab.set_filament` auf dieses Filament (Profil, Farbe, Material und der Düsenbereich des Profils). Der Slot gilt als bestückt, wenn er von leer zu „enthält Filament“ wechselt. Mehrere Spulen hintereinander werden von der ältesten an gepaart: einlegen, scannen, einlegen, scannen.

Das erfordert, dass der Drucker im **LAN-only-Modus mit Developer-Modus** ist; andernfalls lehnt der Drucker den Befehl ab und es wird eine Warnung protokolliert. Ein Filament, dessen Profil in ha-bambulab keinen Düsenbereich hat, wird nicht gesetzt. Wenn der Slot gesetzt ist, wird das Ereignis `filament_stock_slot_set` mit `entry_id`, `slot`, `entity_id`, `key` und `label` ausgelöst.

Ein Tag, der nur gescannt wird, um eine Karte zu prüfen, zählt ebenfalls 20 Sekunden: Eine in dieser Zeit eingelegte Spule erhält dieses Filament.

## Den Slot selbst wählen

Die Aktion `filament_stock.set_slot` (`entity_id` des Slot-Sensors, `key` des Eintrags) setzt einen Slot auf einen Eintrag; ein Tag dieses Eintrags, der noch auf eine Spule wartet, wird dabei verbraucht. Damit kann eine gescannte Karte nachfragen, für welchen Slot sie gedacht ist, zum Beispiel in einer Benachrichtigung mit Aktionen. Das Ereignis `filament_stock_tag` meldet `paired: false`, wenn keine Spule auf den Tag gewartet hat, und `slots` ordnet die Slot-Sensoren den Slot-Namen zu. Android zeigt in einer Benachrichtigung höchstens drei Schaltflächen, daher bietet das Beispiel die ersten drei Slots an:

```yaml
triggers:
  - trigger: event
    event_type: filament_stock_tag
    event_data:
      paired: false
    id: tag
  - trigger: event
    event_type: mobile_app_notification_action
    id: action
actions:
  - choose:
      - conditions:
          - condition: trigger
            id: tag
        sequence:
          - action: notify.mobile_app_phone
            data:
              message: "{{ trigger.event.data.label }}"
              data:
                actions: >-
                  {% set ns = namespace(a=[]) %}
                  {% for e, name in trigger.event.data.slots.items() %}
                    {% set ns.a = ns.a + [{'action': 'FSLOT|' ~ e ~ '|' ~ trigger.event.data.key, 'title': name}] %}
                  {% endfor %}
                  {{ ns.a[:3] }}
      - conditions:
          - condition: trigger
            id: action
          - "{{ trigger.event.data.action.startswith('FSLOT|') }}"
        sequence:
          - action: filament_stock.set_slot
            data:
              entity_id: "{{ trigger.event.data.action.split('|')[1] }}"
              key: "{{ trigger.event.data.action.split('|')[2] }}"
```

## Ein bekannter Tag

Wenn ein verknüpfter Tag gescannt wird, wird das Ereignis `filament_stock_tag` mit `tag_id`, `device_id` (das Smartphone oder Lesegerät), `entry_id`, `key` (der Eintrag), `label`, `paired` (eine kurz zuvor eingelegte Spule hat ihn übernommen), `slots` (Slot-Sensor → Slot-Name), `profile`, `material` und `color` ausgelöst. Nutze es in Automatisierungen, zum Beispiel um das Filament anzuzeigen oder um einen AMS-Slot mit `bambu_lab.set_filament` zu setzen:

```yaml
triggers:
  - trigger: event
    event_type: filament_stock_tag
actions:
  - action: notify.mobile_app_phone
    data:
      message: "{{ trigger.event.data.label }}"
```
