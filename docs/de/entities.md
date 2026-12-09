# Entitäten und Optionen

## Entitäten

Pro Bestandseintrag, am Gerät `Filament <Druckername>`:

| Entität | Beschreibung |
|--------|-------------|
| `number.<device>_<filament>` | Gramm auf Lager, editierbar (0 bis 100000). Attribute: `profile`, `filament_id`, `material`, `brand`, `color`, `barcodes`, `tags`, `spools` (Gramm geteilt durch das Spulengewicht) |
| `button.<device>_<filament>_add_spool` | Addiert das Gewicht einer neuen Spule |
| `binary_sensor.<device>_<filament>_low` | An, wenn der Bestand unter dem Schwellenwert für niedrigen Bestand liegt (Geräteklasse problem) |

Eine pro Spulen-Slot (jeder AMS-Slot und die externe Spule):

| Entität | Beschreibung |
|--------|-------------|
| `sensor.<device>_<slot>` | Gramm auf der Spule im Slot, siehe [Spule in jedem Slot](deduction.md#spool-in-each-slot-and-the-check-at-print-start). Attribute: `item`, `label`, `stock` |

Eine pro Drucker, am Druckergerät von ha-bambulab (nicht am Gerät `Filament`):

| Entität | Beschreibung |
|--------|-------------|
| `sensor.<drucker>_watch` | Zustand für die Garmin-Uhren-App, Vertrag v1. Zustand: `prepare`, `running`, `pause`, `finish`, `failed`, `idle` oder `offline`. Attribute: `v` (1), `pct`, `rem_min`, `end` (HH:MM), `layer`, `layers`, `job`, `nozzle`, `bed`, `chamber`, `hum` (erstes AMS), `slots` (erstes AMS: `n`, `c` Farbe, `t` Name, `a` aktiv), `cam` und `cover` (relative Proxy-Pfade mit dem aktuellen Zugriffstoken), `ents` (Entitäts-IDs für `pause`, `resume`, `stop`, `light`), `light`, `ts`. Beim Aufheizen (`prepare`) und im Leerlauf sind die Werte des vorigen Drucks `null`. Die ID hängt nicht von der Sprache von Home Assistant ab. `cam`, `cover`, `slots`, `ents` und `ts` speichert der Recorder nicht |

Eine pro Integration:

| Entität | Beschreibung |
|--------|-------------|
| `button.<device>_reload_profiles` | Liest die Profilliste jetzt aus ha-bambulab (Entitätskategorie Konfiguration; `sync_with_bambu` bei Installation vor 0.7.2) |

Die genauen IDs hängen vom Namen des Geräts und des Filaments und von der Sprache von Home Assistant ab (die Beispiele oben sind englisch); sie werden beim Anlegen des Eintrags erzeugt und bleiben danach bestehen.

## Optionen

**Einstellungen, Geräte & Dienste, Filament Stock, Konfigurieren**, Eintrag **Einstellungen**:

| Option | Standard | Beschreibung |
|--------|---------|-------------|
| Zuschlag für Abfall (Spülen, Fehlstarts) | 5 % | Wird auf jeden Abzug aufgeschlagen |
| Schwelle für niedrigen Bestand | 300 g | Darunter gilt ein Filament als knapp |
| Gewicht einer neuen Spule | 1000 g | Wird von „Spule hinzufügen“ und von einem Scan addiert |
| KI zum Lesen des Etiketts (unbekannter Barcode) | keine | Eine `ai_task`-Entität, die Bilder akzeptiert; ohne sie wird die Foto-Schaltfläche nicht angezeigt |

Die beiden anderen Einträge des Menüs sind **Filament umbenennen** und **Filament entfernen**, siehe [Bambu-Profile](profiles.md#rename-and-remove).
