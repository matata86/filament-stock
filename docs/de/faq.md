# FAQ

## Ein Filament taucht nicht auf

- Es wurde in Bambu Studio mit **Save as** gespeichert. Ein solches Profil hat die ID seiner Generic-Basis und kann nicht erkannt werden. Lege es mit **Create Filament** neu an, siehe [Bambu-Profile](profiles.md#create-filament-not-save-as).
- Es steckt nur in einem leeren oder unbekannten Slot: Ein Slot ohne Profil wird übersprungen.
- Es ist ein neues Profil: ha-bambulab hat es noch nicht geladen. Um ein neues Profil sofort zu sehen, lade die Bambu-Lab-Integration neu (**Einstellungen → Geräte & Dienste → Bambu Lab → ⋮ → Neu laden**) und drücke dann **Profile neu laden**.
- Es hat 0 g: Die Karte blendet leere Filamente aus, nutze **Leere anzeigen**.

## Die Karte ist nach einem Update noch die alte Version

Der Browser (oder die Home-Assistant-App) speichert die Kartendatei zwischen. Lade die Seite mit geleertem Cache neu, in der App leere den App-Cache. Die Adresse der Datei ändert sich nach einem Neustart von Home Assistant mit der Version.

## Die Kamera funktioniert nicht

Die Browser-Kamera braucht eine über **HTTPS** geöffnete Seite. Nutze die Home-Assistant-App (mit eigenem Scanner), öffne Home Assistant über HTTPS oder tippe den Code in das Feld **Barcode** (ein USB-Leser funktioniert ebenfalls). Siehe [Barcodes und Etiketten](barcodes.md).

## Warum gingen beim Neustart von Home Assistant während eines Drucks Gramm verloren?

Ein unfertiger Druck wird nicht gespeichert. Die Gewichte pro Slot aus ha-bambulab funktionieren weiterhin, aber der Rückfall nach Fortschritt geht für diesen Druck verloren. Vermeide einen Neustart während eines Drucks.

## Ein anderer Farbton derselben Farbe wurde zu einem neuen Eintrag

Ein eingebautes Profil wird nach seiner exakten Farbe aufgeteilt: Ein anderer Farbton im Slot ist ein anderer Eintrag. Entferne den, den du nicht brauchst, oder nutze dein eigenes Profil (ein Eintrag, egal welche Farbe im Slot steckt).

## Zwei Filamente haben denselben Namen

Zwei Farbtöne mit derselben nächstliegenden Grundfarbe erhalten denselben Namen und unterscheiden sich nur durch den Farbpunkt. Benenne eines mit **Filament umbenennen** um.

## Ist Purge im abgezogenen Gewicht enthalten?

Es ist nicht verifiziert, ob das Gewicht aus der Cloud Purge und den Prime Tower enthält. Die Option **Zuschlag für Abfall** deckt das ab; wiege eine Spule vor und nach einigen Drucken, um deinen Wert zu finden.

## Funktioniert es mit AMS HT?

Der Name seines Slots (`AMS HT n`) stammt aus dem Quellcode von ha-bambulab und ist an einem Gerät nicht verifiziert.

## Funktioniert der App-Scanner nach einem Home-Assistant-Update weiter?

Der App-Scanner wird über eine interne API des Home-Assistant-Frontends aufgerufen, keine öffentliche. Ein Update kann ihn kaputt machen. Die Browser-Kamera und die Eingabe des Codes funktionieren weiterhin.

## Welche Drucker funktionieren?

Getestet mit einem Bambu Lab P2S und einem AMS 2 Pro im Cloud-Modus. Andere Modelle, die ha-bambulab unterstützt, sind nicht verifiziert.

Nicht gelöst? Eröffne ein [Issue auf GitHub](https://github.com/matata86/filament-stock/issues).
