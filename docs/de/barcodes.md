# Barcodes und Etiketten

Scanne den Barcode auf einem Karton oder einer Spule, und dem passenden Filament wird eine volle Spule hinzugefügt.

## Wie der Code gelesen wird

Der Scanner versucht der Reihe nach:

1. Den **Scanner der Home-Assistant-App** (wenn die App einen hat).
2. **Die Kamera im Browser** (der `BarcodeDetector` des Browsers), nur auf einer Seite, die über **HTTPS** geöffnet wurde.
3. **Eingabe des Codes** in das Feld **Barcode** und **Hinzufügen**. Das funktioniert auch mit einem USB-Barcodeleser, der wie eine Tastatur tippt.

Öffne den Scanner mit **Barcode scannen** in der [Karte](card.md) oder im Dialog eines Filaments, um einen Code mit diesem Filament zu verknüpfen.

### Prüfung auf Fehllesung

Ein numerischer Code der Länge 8, 12, 13 oder 14 muss eine gültige EAN-/GTIN-Prüfziffer haben, sonst gilt er als Fehllesung. Der App-Scanner bleibt offen und zeigt „Falsch gelesen, halte die Kamera ruhig und versuche es erneut.“; die Browser-Kamera liest weiter und akzeptiert einen Code, wenn zwei aufeinanderfolgende Bilder übereinstimmen. Codes ohne Prüfziffer (QR, Code 128 mit Buchstaben) werden durchgelassen.

## Ein bekannter Code

Das Spulengewicht (Option „Gewicht einer neuen Spule“) wird zum Filament addiert, und die Karte meldet zum Beispiel „Generic PETG white: +1000 g, now 1500 g“. **Rückgängig** nimmt die Spule wieder weg. Der Code bleibt verknüpft; entferne ihn im Dialog des Filaments, falls er falsch war.

## Ein unbekannter Code

Du ordnest ihn einmal zu, beim nächsten Mal wird er erkannt:

1. Wähle **Marke**. Die nächste Liste erscheint erst, wenn die vorherige gewählt ist, und eine Liste mit nur einer Option wählt sich selbst.
2. Wähle **Material**.
3. Wähle **Farbe**.
4. **Assign and add a spool.**

## Etikett fotografieren

Wenn du in den Optionen eine AI-Task-Entität festlegst (**KI zum Lesen des Etiketts (unbekannter Barcode)**), bietet ein unbekannter Code zusätzlich **Etikett fotografieren** an. Es öffnet eine Live-Kameraansicht (**Foto aufnehmen**); wo die Seite die Kamera nicht verwenden darf (einfaches `http://`), wählst du stattdessen eine Datei. Das Foto wird verkleinert (längste Seite 1600 px) und an Home Assistant gesendet, das es kurz in `/media/filament_stock/` speichert, an die AI-Task-Entität übergibt und danach löscht.

Die AI liefert Marke, Material und Farbe und wählt einen passenden Eintrag aus deinem Bestand. Die drei Auswahlen werden ausgefüllt, und du bestätigst mit **Zuordnen und Spule hinzufügen**. Wenn nichts passt, siehst du „Kein passendes Filament im Lager, wähle es von Hand.“

Welche AI das Foto liest, hängt von der gewählten Entität ab; das Bild geht an diesen Dienst.

## Einen Code später ändern

Im [Filament-Dialog](card.md#filament-dialog): Der Stift bearbeitet einen Code, das Kreuz entfernt ihn.
