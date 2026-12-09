# PrintHub for ha-bambulab

PrintHub führt deinen Filamentbestand in Gramm in Home Assistant und begleitet deinen Bambu-Lab-Drucker vom Sofa bis ans Handgelenk. Es baut auf der Community-Integration [ha-bambulab](https://github.com/greghesp/ha-bambulab) auf und ist für Drucker im Modus LAN Only + Developer Mode gedacht; früher hieß es **Filament Stock**.

Drei Teile, jeder auch allein nützlich:

- Die **Integration** (diese Seite, ab der [Installation](installation.md)): der Filamentbestand unten plus ein Uhr-Sensor pro Drucker.
- Das **[Add-on](addon.md)**: ein MakerWorld-Modell wählen, in Home Assistant slicen und vom Handy drucken.
- Die **[Garmin-Uhr-App](watch.md)**: Zustand und Steuerung des Druckers am Handgelenk.

## Filamentbestand

Dieser Teil führt deinen Filamentbestand in Gramm in Home Assistant, für Bambu Lab Drucker. Nach jedem Druck liest es aus der Community-Integration [ha-bambulab](https://github.com/greghesp/ha-bambulab), was jeder Slot verbraucht hat, und zieht es vom passenden Filament ab.

Die Bestandseinträge stammen aus deinen Bambu-Filamentprofilen, in Home Assistant musst du also nichts anlegen. In Home Assistant ergänzt du zu dem, was Bambu bereits kennt, nur einen Barcode und eine Menge in Gramm.

Es ist für dich gedacht, wenn du mit einem AMS druckst, mehrere Spulen verschiedener Marken besitzt und wissen willst, was übrig ist, ohne jede Spule zu wiegen.

Das bekommst du:

- Einen Bestandseintrag pro Bambu-Filamentprofil, mit den verbleibenden Gramm, einer Schaltfläche „Spule hinzufügen“ und einem Sensor „Bestand niedrig“.
- Automatischen Abzug nach jedem Druck, mit einem Aufschlag für Ausschuss.
- Eine [Dashboard-Karte](card.md) mit Suche, Filtern und einem Dialog pro Filament.
- [Barcode-Scan](barcodes.md) zum Hinzufügen einer Spule, optional mit einem Foto des Etiketts, das von einer AI-Task-Entität gelesen wird.
- [NFC-Tags](nfc.md) auf Filamentkarten: Scanne einen, und ein Ereignis teilt Automatisierungen mit, um welches Filament es sich handelt; wird er zusammen mit dem Einlegen einer Spule gescannt, setzt er den AMS-Slot.

Beginne mit der [Installation](installation.md) und lies dann, wie die Einträge aus den [Bambu-Profilen](profiles.md) entstehen.

!!! example "Gefällt dir PrintHub?"
    Unterstütze es auf [Ko-fi](https://ko-fi.com/matata86), mit [PayPal](https://paypal.me/matata86) oder mit [Bitcoin](support.md).
