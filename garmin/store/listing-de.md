# PrintHub – Connect-IQ-Store-Eintrag (Deutsch)

**Name:** PrintHub
**Kurzbeschreibung:** 3D-Drucker am Handgelenk überwachen und steuern, über Home Assistant.

## Beschreibung
PrintHub zeigt den Zustand deines 3D-Druckers auf deiner Garmin-Uhr und steuert ihn über dein eigenes Home Assistant. Kein Cloud-Konto, kein Server eines Dritten.

- Glance mit Fortschrittsbalken: Prozent und Restzeit auf einen Blick.
- Hauptseite: Fortschrittsring, Restzeit, Fertigstellungszeit, die vier Filamentfarben (aktiver Slot markiert).
- Details: Auftragsname, Schicht, Düsen-, Bett- und Kammertemperatur, AMS-Feuchte.
- Kamera: Schnappschuss vom Drucker, alle 30 s aktualisiert.
- Steuerung: Pausieren, Fortsetzen, Stoppen (mit Bestätigung), Kammerlicht.
- Sprachen: Englisch, Tschechisch, Deutsch.

## Voraussetzungen
- Home Assistant, vom Handy aus erreichbar (Home Assistant Cloud oder eigene HTTPS-Adresse).
- Die PrintHub-Integration für Home Assistant (Sensor mit dem Druckstatus), aufbauend auf ha-bambulab. Gedacht für Bambu-Lab-Drucker im LAN-Only-/Developer-Modus; andere Setups mit demselben Sensor funktionieren ebenfalls.
- Die Uhr muss über Garmin Connect (Bluetooth) mit dem Handy verbunden sein.

## Einrichtung
1. In Home Assistant ein langlebiges Zugriffstoken erstellen (Profil → Sicherheit).
2. In Garmin Connect die PrintHub-Einstellungen öffnen: Home-Assistant-Adresse und Token eintragen.
3. Optional: Entität setzen (z. B. `sensor.p2s_watch`). Leer lassen = automatische Erkennung.

## Datenschutz
Die App kommuniziert nur mit der von dir eingetragenen Home-Assistant-Adresse. Das Token bleibt in den App-Einstellungen auf Uhr und Handy. Keine Analyse, keine anderen Server.

*PrintHub ist ein unabhängiges Projekt und steht in keiner Verbindung zu Bambu Lab oder Garmin und wird von diesen nicht unterstützt. Druckernamen dienen nur der Kompatibilitätsangabe.*
