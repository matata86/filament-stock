# Speicherformat

Der Bestand jedes Druckers liegt in `/config/.storage/filament_stock.<entry_id>`, einer von Home Assistant geschriebenen JSON-Datei (einige Sekunden nach einer Änderung gespeichert). Bearbeite sie nicht, während Home Assistant läuft.

```json
{
  "schema": 2,
  "items": {"GFG99_FFFFFF": 1234.0, "P1234567": 0.0},
  "meta": {
    "GFG99_FFFFFF": {
      "profile": "Generic PETG",
      "brand": "Generic",
      "material": "PETG",
      "color": "FFFFFF",
      "name": "my own name",
      "barcodes": ["8590000000000"],
      "tags": ["04A1B2C3D4E580"]
    }
  },
  "brands": {"Smart Print": "PL/SM"},
  "aliases": {"P7654321": "P1234567"}
}
```

| Schlüssel | Inhalt |
|-----|---------|
| `schema` | Layout-Version, derzeit `2` |
| `items` | Eintragsschlüssel auf Gramm im Bestand |
| `meta` | Eintragsschlüssel auf die Fakten zum Eintrag |
| `brands` | Markenzuordnung: Hersteller vom Drucker auf die angezeigte Marke (gesetzt über `filament_stock/brands`) |
| `aliases` | Zusammengeführter Eintragsschlüssel auf den Eintrag, der seine Gramm hält (gesetzt über `filament_stock/merge`) |

## Eintragsschlüssel { #item-keys }

- Ein eingebautes Profil (ID beginnt mit `GF`): `filament_id` und die Hex-Farbe des Slots, zum Beispiel `GFG99_FFFFFF`.
- Dein eigenes Profil: nur die `filament_id`, zum Beispiel `P1234567`.

## meta

`profile`, `brand`, `material` und `color` werden aus dem geschrieben, was der Drucker meldet, und von ihm überschrieben. `name` (dein eigener Name), `barcodes` und `tags` (NFC-Tags) stammen aus Home Assistant. `color` ist eine Hex-Farbe ohne `#`.

## Ältere Daten

Daten ohne `"schema": 2` (Versionen bis 0.4.1, Einträge nach Material und Farbe) können nicht konvertiert werden. Sie werden beim Laden zusammen mit ihren Entitäten verworfen, und der Bestand beginnt neu aus den Profilen.
