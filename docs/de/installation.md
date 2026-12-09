# Installation

## Voraussetzungen

- Home Assistant 2025.1.0 oder neuer.
- Die Integration [ha-bambulab](https://github.com/greghesp/ha-bambulab), eingerichtet für deinen Drucker, entweder mit deinem Bambu-Konto (Cloud) oder im Modus LAN Only + Developer Mode. PrintHub hat keine eigenen Zugangsdaten: Nur ha-bambulab spricht mit der Bambu Cloud.
- Ein Bambu Lab Drucker. Getestet mit einem P2S und einem AMS 2 Pro; andere Modelle sind nicht verifiziert.

## Installation mit HACS

PrintHub ist im Standardkatalog von HACS.

1. Suche in HACS nach **PrintHub**.
2. Öffne den Eintrag und klicke auf **Download**.
3. Starte Home Assistant neu.

### Als benutzerdefiniertes Repository

Wenn es in der Suche nicht auftaucht (zum Beispiel bei einem älteren HACS):

1. Öffne in HACS das Drei-Punkte-Menü und **Benutzerdefinierte Repositories** (Custom repositories).
2. Füge `https://github.com/matata86/printhub` mit der Kategorie **Integration** hinzu.
3. Suche **PrintHub** und klicke auf **Download**.
4. Starte Home Assistant neu.

## Manuelle Installation

Kopiere den Ordner `custom_components/filament_stock` aus dem Repository nach `/config/custom_components/` und starte Home Assistant neu.

## Integration hinzufügen

1. **Einstellungen, Geräte & Dienste, Integration hinzufügen, PrintHub.**
2. Wähle den Drucker (den Drucker selbst, nicht das AMS). Ein Gerät ohne Sensor für das Druckgewicht wird mit „Dieses Gerät ist kein Drucker“ abgelehnt.
3. Fertig. Die Bestandseinträge entstehen aus den Filamentprofilen in deinen Slots und aus deinen eigenen Bambu-Profilen, siehe [Bambu-Profile](profiles.md).

Jeder Drucker wird nur einmal hinzugefügt; ein zweiter Versuch zeigt „This printer is already set up“.

Die Karte wird beim Start automatisch registriert. Zur Verwendung siehe [Dashboard-Karte](card.md).

## Aktualisieren

Aktualisiere über HACS und starte dann Home Assistant neu. Die Karte ist eine Datei, die der Browser zwischenspeichert: Wenn die Karte nach einem Update noch wie die alte Version aussieht, leere den Browser-Cache (in der Home-Assistant-App: App-Cache leeren oder die App neu laden).
