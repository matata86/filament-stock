# Websocket-API

Die Integration registriert diese Websocket-Befehle von Home Assistant. Sie werden von der Karte und vom Scanner verwendet, und du kannst sie aus Skripten oder aus den Entwicklerwerkzeugen deines Browsers nutzen. Keiner von ihnen ist auf Administratoren beschränkt: Jeder angemeldete Benutzer kann sie aufrufen.

Jeder Befehl folgt der üblichen Websocket-Konvention: Sende `{"id": <n>, "type": "...", ...}`, empfange `{"id": <n>, "type": "result", "success": true, "result": ...}` oder `"success": false` mit einem `error`-Objekt.

Ein Eintrag wird durch `entry_id` (den Config Entry des Druckers) und `key` (den Eintragsschlüssel, siehe [Speicherformat](storage.md#item-keys)) identifiziert. Beide stammen aus `filament_stock/items`.

## filament_stock/items

Jeder Bestandseintrag jedes geladenen Druckers. Wird von der Karte verwendet.

```json
{"id": 1, "type": "filament_stock/items"}
```

```json
{"id": 1, "type": "result", "success": true, "result": {"items": [
  {"entry_id": "01J...", "key": "GFG99_FFFFFF", "label": "Generic PETG white",
   "brand": "Generic", "material": "PETG", "color": "white", "hex": "FFFFFF",
   "grams": 1234.0, "low": false, "spool": 1000.0, "barcodes": ["8590000000000"], "tags": []}
]}}
```

`hex` ist die Farbe aus dem Slot (ohne `#`, oder `null`), `low` ist wahr unter dem Schwellenwert für niedrigen Bestand, `spool` ist die Option „Gewicht einer neuen Spule“.

## filament_stock/set

`{entry_id, key, grams}` setzt die Gramm eines Eintrags (nicht unter 0, auf 0,1 gerundet). Gibt `{"grams": <value>}` zurück. Fehler `not_found` bei einem unbekannten Eintrag.

## filament_stock/spool

`{entry_id, key}` fügt eine Spule hinzu (die Option „Gewicht einer neuen Spule“). Gibt `{"grams": <value>}` zurück. Fehler `not_found` bei einem unbekannten Eintrag.

## filament_stock/barcode

`{entry_id, key, code, remove?}` verknüpft einen Barcode mit einem Eintrag. Der Code wird zuerst von jedem Eintrag jedes Druckers weggenommen (ein Code gehört zu einem Eintrag). Mit `"remove": true` wird er nur entfernt. Es wird keine Spule hinzugefügt. Gibt `{"barcodes": [...]}` des Eintrags zurück. Fehler: `invalid_format` bei einem leeren Code, `not_found` bei einem unbekannten Eintrag.

## filament_stock/tag

`{entry_id, key, tag?, remove?}` verknüpft einen NFC-Tag mit einem Eintrag. Ein in den letzten zwei Minuten gescannter Tag, den noch kein Eintrag hat, wird sofort verknüpft, und `{"tag": <id>}` wird zurückgegeben. Andernfalls wartet der Eintrag auf den nächsten unbekannten Tag (bis zu zwei Minuten), und `{"armed": 120}` wird zurückgegeben; die Karte fragt `filament_stock/items` ab, bis der Tag erscheint. Mit `"remove": true` wird der Tag `tag` von jedem Eintrag weggenommen. Ein Tag gehört zu einem Eintrag. Fehler `not_found` bei einem unbekannten Eintrag.

Ein verknüpfter Tag, der später gescannt wird, löst das Ereignis `filament_stock_tag` aus (`tag_id`, `device_id`, `entry_id`, `key`, `label`, `paired`, `slots`, `profile`, `material`, `color`), siehe [NFC-Tags](../nfc.md).

## filament_stock/scan

`{code}` verarbeitet einen gescannten Code. Ein bekannter Code fügt eine Spule hinzu und gibt zurück

```json
{"known": true, "code": "8590000000000", "entry_id": "01J...", "key": "GFG99_FFFFFF",
 "label": "Generic PETG white", "grams": 2234.0, "added": 1000.0}
```

Ein unbekannter Code gibt die Einträge zurück, denen er zugeordnet werden kann, und ob eine AI-Task-Entität gesetzt ist:

```json
{"known": false, "code": "8590000000000", "ai": true,
 "items": [{"entry_id": "01J...", "key": "GFG99_FFFFFF", "label": "Generic PETG white",
            "brand": "Generic", "material": "PETG", "color": "white"}]}
```

## filament_stock/assign

`{entry_id, key, code}` verknüpft einen Barcode mit einem Eintrag und fügt eine Spule hinzu. Gibt dasselbe Objekt wie ein bekannter `scan` zurück. Fehler `not_found` bei einem unbekannten Eintrag oder einem leeren Code.

## filament_stock/undo

`{entry_id, key, code}` nimmt eine Spule wieder weg. Der Barcode bleibt verknüpft. Gibt `{}` zurück. Fehler `not_found` bei einem unbekannten Eintrag oder einem leeren Code.

## filament_stock/recognize

`{image, mime?}` liest ein Etikettenfoto über die AI-Task-Entität aus den Optionen. `image` ist base64 (bis 8 MB), `mime` ist standardmäßig `image/jpeg` und muss mit `image/` beginnen. Das Bild wird vorübergehend in `/media/filament_stock/` gespeichert, an `ai_task.generate_data` übergeben und danach gelöscht.

```json
{"brand": "Smart Print", "material": "PETG", "color": "grey", "key": "P1234567", "entry_id": "01J..."}
```

`key` und `entry_id` sind `null`, wenn die AI keinen passenden Eintrag gefunden hat (ein Schlüssel, der nicht in deinem Bestand ist, wird verworfen). Fehler: `not_supported`, wenn keine AI-Task-Entität gesetzt ist, `invalid_format` bei einem fehlerhaften oder zu großen Bild, `ai_failed`, wenn der AI-Task-Aufruf fehlschlägt.

## filament_stock/color

`{entry_id, key, color}` setzt die Farbe des Punktes des Eintrags, `color` als `#RRGGBB`; ein leerer String geht zurück zur Farbe vom Drucker. Gibt `{}` zurück. Fehler `not_found` bei einem unbekannten Eintrag.

## filament_stock/sync

Keine Parameter. Liest die Profilliste jetzt aus ha-bambulab, für jeden geladenen Drucker. Gibt die Summen zurück:

```json
{"profiles": 20, "new": 0, "changed": 0}
```

Fehler `sync_failed`, wenn ha-bambulab die Profilliste nicht liefert.

## filament_stock/merge

`{entry_id, key, into}` führt den Eintrag `key` in den Eintrag `into` desselben Druckers zusammen: Die Gramm und Barcodes werden addiert, das zusammengeführte Profil zählt von da an als das Ziel (ein Druck damit zieht vom Ziel ab), und der zusammengeführte Eintrag und seine Entitäten verschwinden. Gibt `{"key": <into>, "grams": <value>}` zurück. Fehler `not_found` bei einem unbekannten Eintrag oder Ziel (oder wenn beide gleich sind). Die Integration lädt neu. In der Karte gibt es dafür keine Ansicht; es wird über die API genutzt.

## filament_stock/brands

`{entry_id, brands}` setzt eine Zuordnung von Markennamen, die anstelle des vom Drucker gemeldeten Herstellers angezeigt werden, zum Beispiel `{"Smart Print": "PL/SM"}`. Gibt `{"brands": {...}}` zurück; die Integration lädt neu, um die neuen Namen zu übernehmen. Fehler `not_found` bei einem unbekannten Entry. In der Karte gibt es dafür keine Ansicht; es wird über die API genutzt.
