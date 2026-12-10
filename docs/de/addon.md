# Add-on: Drucken vom Handy

Das PrintHub-Add-on druckt MakerWorld-Modelle vom Handy auf einem Bambu-Lab-Drucker. Es lädt das Modell herunter, slict es in Home Assistant, zeigt Druckzeit, Filamentverbrauch und die Zuordnung zu den AMS-Slots und startet den Druck über ha-bambulab erst, nachdem du bestätigt hast. Es läuft nur über Ingress (ein Panel „PrintHub“ in der Seitenleiste) und öffnet keinen Port. Das Panel folgt der Sprache deines Home-Assistant-Benutzers (Englisch, Tschechisch, Deutsch; andere Sprachen fallen auf Englisch zurück).

Es benötigt Home Assistant OS oder Supervised. Das Add-on ist optional: Die [Integration](installation.md) funktioniert auch ohne.

## Installation

1. **Einstellungen, Add-ons, Add-on-Store, Menü mit den drei Punkten, Repositories**, füge `https://github.com/matata86/printhub` hinzu.
2. Installiere **PrintHub**, starte es und öffne das Panel in der Seitenleiste.
3. Installiere den Slicer (siehe Voraussetzungen) und prüfe `slicer_url`.

## So funktioniert es

1. Melde dich mit einem E-Mail-Code bei deinem Bambu- / MakerWorld-Konto an (das Token wird nur in `/data/auth.json` gespeichert, das Passwort wird nie gespeichert).
2. Wähle ein Modell (Suche, Beliebt, Likes, Sammlungen) oder füge einen Link ein. Du kannst ein Modell auch aus der MakerWorld-App an Home Assistant teilen oder eine eigene 3MF- oder STL-Datei hochladen.
3. Das Add-on lädt das Modell herunter, slict es und zeigt Druckzeit, Filament und die Zuordnung zu den AMS-Slots.
4. Der Druck startet erst, nachdem du im Panel oder mit der Schaltfläche in der Benachrichtigung bestätigt hast.

Der Reiter Aufträge zeigt auch die Druckdateien, die schon im Drucker liegen (Abschnitt „Im Drucker“). Tippe auf eine Datei, um sie ohne erneutes Slicen druckbereit zu machen.

Während eines Drucks sendet das Add-on eine Live-Benachrichtigung (Fortschritt, Restzeit, Modellcover), wenn `notify_service` gesetzt ist, und zeichnet eine Statuskarte unter `/media/p2s/karta.png` neu (in Home Assistant mit einer `local_file`-Kamera anzeigen, zum Beispiel in einem Bild-Widget).

## Voraussetzungen

- Die Integration ha-bambulab (3.0.0-beta2 oder neuer) mit dem Drucker im Modus LAN Only + Developer Mode.
- Das Add-on Bambu Studio API als Slicer, aus dem Drittanbieter-Repository [giorgioparri/homeassistant-addons](https://github.com/giorgioparri/homeassistant-addons), erreichbar unter `slicer_url`. Es gehört nicht zu PrintHub.
- Ein im Drucker eingelegter Speicher (sonst schlägt der Upload mit Fehler 553 fehl).
- Optional: die PrintHub-Integration; ihre Slot-Sensoren ergänzen die AMS-Slots um die verbleibenden Gramm.

## Optionen

| Option | Bedeutung |
|---|---|
| `printer_serial` | Seriennummer des Druckers, wie ha-bambulab sie kennt. Leer = der erste gefundene ha-bambulab-Drucker. Die Entitäten des Druckers werden über die Entitätsregistrierung gefunden, ihre Entity-IDs und Sprache spielen also keine Rolle. |
| `printer_host`, `printer_access_code` | IP-Adresse des Druckers und sein LAN-Zugangscode (am Drucker-Display zu sehen). Sind beide gesetzt, zeigt die Liste „Im Drucker“ den tatsächlichen Inhalt des Druckerspeichers (Stammverzeichnis und `/cache`, per FTPS im lokalen Netz gelesen), und eine Datei, die schon auf der Karte liegt, wird ohne Hochladen gedruckt. Leer = die Liste fällt auf den Druckverlauf von ha-bambulab zurück. |
| `notify_service` | Notify-Dienst deines Handys (ohne `notify.`). Leer = keine Benachrichtigungen. |
| `allowed_user_id` | ID des Home-Assistant-Benutzers, dessen Aktionen aus Benachrichtigungen (Drucken, Abbrechen) und MakerWorld-Freigaben akzeptiert werden. Leer = das Ereignis muss von einem Home-Assistant-Administrator kommen (jedes `mobile_app`-Gerät kann ein Ereignis auslösen, deshalb wird der Absender geprüft). |
| `slicer_url` | Adresse der Slicer-API. |
| `default_timelapse`, `default_bed_leveling` | Standardoptionen für den Druck. |

## MakerWorld

!!! warning "Inoffizieller Client"
    MakerWorld hat keine offizielle API. Das Add-on ist ein unabhängiger, inoffizieller Client, der **dein eigenes** Konto verwendet und jederzeit aufhören kann zu funktionieren, wenn MakerWorld seine Website ändert. Es respektiert die Limits der Website und umgeht sie nicht: Bei einem Captcha (HTTP 418) kommuniziert es 6 Stunden lang nicht mehr mit MakerWorld, und beim Erreichen des täglichen Download-Limits zeigt es eine Meldung. Prüfe vor dem Drucken oder Teilen die Lizenz jedes Modells. Das Projekt steht in keiner Verbindung zu MakerWorld oder Bambu Lab.

## Hinweise

- Das Slicing verwendet die Profile für Bambu Lab P2S mit 0,4-mm-Düse. Andere Druckermodelle lassen sich überwachen, das Slicing dafür wird aber noch nicht unterstützt.
- Geänderte 3MF-Dateien bleiben auf deinem Server (`/data/jobs`, `/media/ha-bambulab`) und werden nirgendwohin hochgeladen.
- Den Statussensor für die Uhr liefert die Integration, nicht das Add-on, siehe [Uhr-App](watch.md).
