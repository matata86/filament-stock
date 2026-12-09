# Dashboard-Karte

## Karte hinzufügen

Die Integration registriert die Karte beim Start, es muss keine Ressource von Hand hinzugefügt werden. Wähle im Dashboard-Editor **Filament Stock** aus der Kartenliste, oder verwende YAML:

```yaml
type: custom:filament-stock-card
title: Filament
show_header: true
show_empty: false
```

| Option | Standard | Beschreibung |
|--------|---------|-------------|
| `title` | `Filament` | Überschrift der Karte |
| `show_header` | `true` | `false` blendet die Überschrift aus |
| `show_empty` | `false` | `true` zeigt Filamente mit 0 g von Anfang an |

## Die Liste

- **Filament suchen** sucht nach Name, Marke, Material und Farbe.
- Die Filter **Marke**, **Material** und **Farbe** bieten jeweils nur die Werte an, die nach den anderen Filtern und der Suche übrig bleiben.
- Jede Zeile zeigt den Farbpunkt, den Namen, Marke und Material sowie die Gramm. Ein Filament unter dem Schwellenwert für niedrigen Bestand ist orange.
- Filamente mit 0 g sind ausgeblendet. **Leere anzeigen (N)** zeigt sie an, **Leere ausblenden** blendet sie wieder aus.
- Über der Liste steht die Summe dessen, was Suche und Filter übrig lassen, zum Beispiel „11 of 21 · 20 kg“.

Die Karte zeigt Gramm, keine Spulenanzahl: Die Integration führt pro Filament nur Gramm, und Gramm geteilt durch eine Spulengröße würde in die Irre führen, wenn zwei Spulen angebrochen sind.

## Schaltflächen

- **Barcode scannen** öffnet den Scanner in einem Dialog, siehe [Barcodes und Etiketten](barcodes.md).
- Das Reload-Symbol (Tooltip „Profile aus ha-bambulab neu laden“) liest die Profilliste jetzt aus ha-bambulab; ein neues Profil in der Bambu Cloud erfordert zuerst ein Neuladen von ha-bambulab, siehe [Bambu-Profile](profiles.md#reloading-profiles). Das Symbol dreht sich, solange es läuft; das Ergebnis erscheint als Toast, zum Beispiel „Profiles loaded: 20 own, 0 new, 0 changed.“

## Filament-Dialog { #filament-dialog }

Klicke auf ein Filament, um seinen Dialog zu öffnen:

- Der Farbpunkt ist ein Farbwähler: Klicke darauf, um die Farbe einzustellen, die du auf der Spule siehst. Die Reihe aus 12 Grundfarben darunter setzt eine Farbe mit einem Klick. Das Feld dahinter nimmt deinen eigenen Code entgegen (`#RRGGBB`, das `#` ist optional), gespeichert mit Enter oder beim Verlassen des Feldes. Das Rückgängig-Symbol (Tooltip „Farbe vom Drucker“) geht zurück. Der Name und der Filter Colour ändern sich nicht. Bei einem eigenen Profil wird die neue Farbe auch in den AMS-Slots gesetzt, die das Filament enthalten (nur LAN only + Developer-Modus); der Slot, der gerade druckt, bleibt unverändert. „Farbe vom Drucker“ (das Rückgängig-Symbol) lässt die Slots unberührt.
- **Verbleibende Gramm** mit **Speichern** setzt den Bestand auf die eingegebene Zahl, zum Beispiel nach dem Wiegen der Spule.
- **Volle Spule hinzufügen (+1.000 g)** addiert das Gewicht einer neuen Spule (die Option „Gewicht einer neuen Spule“).
- **Barcodes** listet die mit diesem Filament verknüpften Codes. Der Stift bearbeitet einen Code (der neue wird verknüpft, der alte entfernt), das Kreuz entfernt ihn.
- **Barcode scannen** (Kamera oder App-Scanner) oder die Eingabe eines Codes in **Barcode** mit **Verknüpfen** verknüpft einen neuen Code. Ein Code gehört zu einem Filament: Wird er hier verknüpft, wird er jedem anderen weggenommen.
- **NFC-Tags** listet die mit diesem Filament verknüpften NFC-Tags, das Kreuz entfernt einen. **NFC-Tag verknüpfen** verknüpft den zuletzt gescannten Tag oder wartet auf den nächsten, siehe [NFC-Tags](nfc.md).
- Neben den Gramm erscheint die Markierung „Geht zur Neige“, wenn der Bestand unter dem Schwellenwert liegt.

Die Karte lädt ihre Daten neu, wenn sich eine Bestandsentität ändert, und nach jeder Aktion.
