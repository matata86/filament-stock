# Uhr-App (Garmin)

Die PrintHub-App für Garmin-Uhren zeigt den Zustand des Druckers und steuert ihn über dein eigenes Home Assistant. Sie hat kein eigenes Cloud-Konto und keinen Server eines Dritten: Die App spricht nur mit der Home-Assistant-Adresse, die du eingibst.

- **Glance:** Fortschritt und Restzeit auf einen Blick, während des Drucks auch die Fertigstellungszeit.
- **Hauptseite:** Fortschrittsring, Restzeit, Prozent, Fertigstellungszeit, die vier Filamentfarben (die aktive hat einen Ring).
- **Details und Kamera:** Jobname, Schicht, Düsen- / Bett- / Kammertemperatur, AMS-Luftfeuchtigkeit und ein Kamerabild, das alle 30 s aktualisiert wird.
- **Steuerung:** Pause, Fortsetzen, Stopp (mit Bestätigung), Kammerlicht. Es werden nur Aktionen angeboten, die im aktuellen Zustand gültig sind.
- Sprachen: Englisch, Tschechisch, Deutsch. 49 runde Geräte (fr970, fr965, fr265, fenix 7 / 8 / 9, epix 2, venu 2 / 3 / 4, vivoactive 5 / 6 und weitere).

## Voraussetzungen

- Eine Garmin-Uhr mit Connect IQ, über Garmin Connect mit dem Handy verbunden.
- Home Assistant, vom Handy aus erreichbar (Home Assistant Cloud oder eine eigene HTTPS-Adresse), und ein langlebiges Zugriffstoken (Profil, Sicherheit).
- Die PrintHub-[Integration](installation.md): Sie legt für jeden Drucker `sensor.<printer>_watch` an.

## Einstellungen

In Garmin Connect: Geräte, Apps, PrintHub, Einstellungen.

| Feld | Was eintragen |
|---|---|
| Home-Assistant-Adresse | zum Beispiel `https://ha.example.com` (ein abschließender Schrägstrich und `/api` werden entfernt) |
| Langlebiges Zugriffstoken | aus deinem Home-Assistant-Profil, Sicherheit |
| Sensor-Entität | leer = automatisch den ersten `sensor.*_watch` finden; bei mehreren Druckern von Hand eintragen, z. B. `sensor.my_printer_watch` |

## Bedienung

- Nach oben wischen / DOWN: Details, dann die Kamera. Nach unten wischen / UP / BACK geht zurück.
- START oder Antippen: das Steuerungsmenü. Die Daten werden alle 30 s aktualisiert, solange die App geöffnet ist.
- Fehler werden als Text angezeigt: fehlende Einstellungen, falsches Token (401), Sensor nicht gefunden (404), kein Handy.

## Installation

Die App wird im Connect IQ Store veröffentlicht (der Link folgt nach der Veröffentlichung). Selbst bauen oder per USB sideloaden: siehe [garmin/watch/README.md](https://github.com/matata86/printhub/blob/master/garmin/watch/README.md) im Repository. Das Connect IQ SDK erfordert eine Garmin-Anmeldung, deshalb wird die App nicht in der CI gebaut.

## Der Uhr-Sensor

Die Integration legt pro Drucker `sensor.<printer>_watch` an. Sein Zustand ist der Druckzustand (`prepare`, `running`, `pause`, `finish`, `failed`, `idle`, `offline`), seine Attribute folgen dem Vertrag v1: `v`, `pct`, `rem_min`, `end`, `layer`, `layers`, `job`, `nozzle`, `bed`, `chamber`, `hum`, `slots`, `cam`, `cover`, `ents`, `light`, `ts`. Du kannst ihn auch in eigenen Dashboards und Automatisierungen verwenden.
