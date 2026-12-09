# Changelog

Jede Version ist mit Hinweisen in den [GitHub Releases](https://github.com/matata86/filament-stock/releases) aufgeführt. Diese Seite listet, was sich für Nutzer geändert hat, eine Zeile pro Version.

## 0.13.0

- **0.13.0:** die Integration heißt jetzt **PrintHub for ha-bambulab** (die Domain bleibt `filament_stock`, keine Neuinstallation nötig). Deutsche Übersetzung von Integration, Panel, Karte und Dokumentation. Neuer `sensor.<drucker>_watch` pro Drucker für die Garmin-Uhren-App (Druckstatus, Fortschritt, Temperaturen, AMS-Slots, Links zu Kamera und Titelbild).

## 0.9.0 – 0.12.0

- **0.12.0:** Ändert man die Farbe eines Filaments in Home Assistant, wird sie auch in den AMS-Slots gesetzt, die es enthalten (eigene Profile, erfordert LAN only + Developer-Modus). Der Slot, der gerade druckt, bleibt unberührt. Ein über einen NFC-Tag gesetzter Slot erhält die in Home Assistant gewählte Farbe. Außerdem: Die Farbreihe hat ein Feld für deinen eigenen Farbcode (`#RRGGBB`); ein falscher Code zeigt einen Fehler und speichert nichts. Der Filter Colour heißt wieder „Farbe“, nicht „Farbe ändern“.
- **0.11.1:** Der Filament-Dialog hat unter dem Farbpunkt eine Reihe mit 12 Grundfarben: ein Klick setzt die Farbe.
- **0.11.0:** Die Aktion `filament_stock.set_slot` setzt einen AMS-Slot auf einen Eintrag, z. B. aus einer Benachrichtigung, die fragt, für welchen Slot eine gescannte Karte gedacht ist. `filament_stock_tag` erhält `paired` und `slots`. Eine Karte und eine eingelegte Spule werden nun innerhalb von 20 Sekunden statt zwei Minuten gepaart.
- **0.10.0:** Lege eine Spule in einen AMS-Slot und scanne ihre NFC-Karte innerhalb von zwei Minuten: Der Slot wird auf dieses Filament gesetzt (erfordert LAN only + Developer-Modus). Ereignis `filament_stock_slot_set`.
- **0.9.0:** NFC-Tags: Verknüpfe einen Tag im Dialog eines Filaments mit diesem (**NFC-Tag verknüpfen**); ein verknüpfter Tag, der von der Home-Assistant-App oder einem ESPHome-Lesegerät gescannt wird, löst das Ereignis `filament_stock_tag` aus. Das Scannen eines Tags fügt keine Spule hinzu.

## 0.8.0 – 0.8.1

- **0.8.1:** Fix: Der Farbwähler im Filament-Dialog ist wieder rund, wie die anderen Punkte.
- **0.8.0:** Der Farbpunkt im Filament-Dialog ist ein Farbwähler, mit einem Weg zurück zur Farbe vom Drucker.

## 0.1.0 – 0.7.4

- **0.7.4:** Fix: Die Prüfung beim Druckstart verglich die Gramm des vorherigen Jobs, die nach dem Start eines neuen Jobs noch einige Sekunden am Sensor bleiben.
- **0.7.3:** Ein Sensor pro AMS-Slot zeigt die Gramm auf der eingelegten Spule (der Bestand, der nach ganzen Spulen übrig bleibt). Beim Druckstart wird der Job gegen die Spulen im AMS geprüft, auch bei mehrfarbigen Drucken; ein Filament, das nicht reicht, löst eine Benachrichtigung und das Ereignis `filament_stock_shortage` aus. AMS-Auto-Refill: Dem leeren Slot wird abgezogen, was er noch hatte, dem Backup-Slot der Rest.
- **0.7.2:** Filament Stock aktualisiert die Cloud-Sitzung von ha-bambulab nicht mehr selbst; es liest Profile nur über den öffentlichen Dienst `bambu_lab.get_filament_data`. Die Schaltfläche **Sync with Bambu** heißt jetzt **Profile neu laden**. Ein in der Bambu Cloud neues Profil erscheint, nachdem ha-bambulab neu geladen wurde.
- **0.7.1:** Ein Sync-Symbol neben **Barcode scannen** in der Karte liest deine Profile sofort aus der Bambu Cloud und zeigt das Ergebnis als Toast. Marken-Aliase (mehrere Hersteller als eine Marke anzeigen) und das Zusammenführen eines Eintrags in einen anderen sind über die Websocket-API verfügbar (`filament_stock/brands`, `filament_stock/merge`).
- **0.7.0:** Die Dashboard-Karte `custom:filament-stock-card` mit Suche, Filtern nach Brand / Material / Colour, einer Summe, ausgeblendeten leeren Filamenten und einem Dialog pro Filament. Das Scannen wanderte in die Karte, das Seitenleisten-Panel entfällt. **Rückgängig** nach einem Scan hebt die Verknüpfung des Codes nicht mehr auf; Codes werden im Filament-Dialog bearbeitet und entfernt. Die Integration registriert die Karte selbst.
- **0.6.2:** EAN-/GTIN-Barcodes werden anhand ihrer Prüfziffer geprüft, eine Fehllesung wird abgelehnt statt hinzugefügt.
- **0.6.1:** Das Zuordnen eines unbekannten Codes erfolgt Schritt für Schritt, beginnend mit einem leeren Brand; das Etikettenfoto nutzt eine Live-Kameraansicht.
- **0.6.0:** Die Option **KI zum Lesen des Etiketts (unbekannter Barcode)**: Fotografiere ein Etikett, und eine AI-Task-Entität schlägt das Filament vor.
- **0.5.6:** Neue Profile erhalten einen Farbpunkt, der aus dem Profilnamen geschätzt wird.
- **0.5.5:** Ein unbekannter Code wird mit Brand, Material und Colour statt einer langen Liste zugeordnet.
- **0.5.4:** Deine Profile werden auch beim Start von Home Assistant aus der Bambu Cloud gelesen.
- **0.5.3:** Fix: Deine eigenen Profile aus ha-bambulab wurden stillschweigend verworfen.
- **0.5.2:** Die Schaltfläche **Sync with Bambu**.
- **0.5.1:** Deine eigenen Profile werden alle 15 Minuten aus der Bambu Cloud synchronisiert; der Name von Bambu hat Vorrang vor einem eingetippten.
- **0.5.0:** Bestandseinträge folgen den Bambu-Filamentprofilen statt Material und Farbe und werden automatisch angelegt. Das Formular „Filament hinzufügen“ entfällt. Einträge und Entitäten früherer Versionen werden beim Upgrade entfernt.
- **0.4.1:** Der Scanner nutzt die eigenen Bedienelemente von Home Assistant und funktioniert, wenn er direkt geöffnet wird.
- **0.4.0:** Barcode-Scanner in einem Seitenleisten-Panel: Ein bekannter Code fügt eine Spule hinzu, ein unbekannter wird einmal zugeordnet, **Rückgängig**.
- **0.3.0:** Marke und ein eigener Farbname beim Hinzufügen oder Bearbeiten eines Filaments (in 0.5.0 ersetzt).
- **0.2.0:** Ein Filament von Hand hinzufügen und entfernen, Farbnamen und ein Farbpunkt (in 0.5.0 ersetzt).
- **0.1.0:** Erste Version: Bestand in Gramm pro Material und Farbe, Abzug nach einem Druck pro Slot, Schaltfläche „Spule hinzufügen“, Benachrichtigung bei niedrigem Bestand.
