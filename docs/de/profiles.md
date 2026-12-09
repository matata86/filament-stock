# Bambu-Profile

## Ein Eintrag pro Profil

Ein Bestandseintrag ist ein Filamentprofil von Bambu, identifiziert durch seine `filament_id`:

- **Dein eigenes Profil** ist ein Eintrag (zum Beispiel „Professional Lab PETG Red Matte“). Ein Profil ist eine Marke, ein Material und eine Farbe.
- **Ein eingebautes Profil** (die Bambu- und Generic-Profile, die ID beginnt mit `GF`) wird nach Farbe aufgeteilt: Ein Generic PETG mit einer weißen Spule und eines mit einer schwarzen Spule sind zwei Einträge.

Du fügst keine Filamente in Home Assistant hinzu. Einträge erscheinen von selbst:

- Sobald ein Slot ein Profil meldet, das der Bestand noch nicht kennt, wird ein Eintrag mit 0 g angelegt. Ein leerer oder unbekannter Slot wird übersprungen.
- Deine eigenen Profile werden aus der Bambu Cloud gelesen (über ha-bambulab), und jedes wird zu einem Eintrag, auch wenn es nicht im AMS ist.

## Create Filament, nicht Save as { #create-filament-not-save-as }

Ein benutzerdefiniertes Profil braucht eine eigene `filament_id`. Lege es in Bambu Studio mit **Create Filament** an; es erhält eine ID, die mit `P` beginnt.

Ein Profil, das mit **Save as** aus einem Generic-Profil gespeichert wird, erbt die ID seiner Basis (zum Beispiel `GFG99` oder `GFU99`). ha-bambulab listet es nicht auf, und ein Slot kann es nicht von Generic unterscheiden, daher wird es nie zu einem eigenen Eintrag.

## Profile neu laden { #reloading-profiles }

Filament Stock liest die Profilliste über den öffentlichen Dienst `bambu_lab.get_filament_data` von ha-bambulab:

- wenn Home Assistant startet,
- alle 15 Minuten,
- wenn du die Schaltfläche **Profile neu laden** drückst (die Integration hat eine) oder das Reload-Symbol neben **Barcode scannen** in der [Karte](card.md).

ha-bambulab holt deine Profile nur beim Verbinden aus der Bambu Cloud. Um ein neues Profil sofort zu sehen, lade die Bambu-Lab-Integration neu (**Einstellungen → Geräte & Dienste → Bambu Lab → ⋮ → Neu laden**) und drücke dann **Profile neu laden**.

Neue Profile werden zu Einträgen, geänderte Namen werden aktualisiert. Ein Name von Bambu hat immer Vorrang vor einem Namen, den du eingegeben hast.

## Namen und Farben

Der Name eines benutzerdefinierten Profils kommt von Bambu. Bei anderen Einträgen ist der Name das Profil (oder Material) plus die nächstliegende von 12 Grundfarben, zum Beispiel „Generic PETG white“. Der Farbpunkt stammt von der zuletzt in einem Slot gesehenen Farbe; bis dahin wird er aus dem Profilnamen geschätzt.

Entitäts-IDs werden beim Anlegen des Eintrags aus dem Namen erzeugt und ändern sich danach nicht. Ändert sich ein Name oder eine Farbe von Bambu, lädt sich die Integration selbst neu, um sie zu übernehmen.

## Umbenennen und entfernen { #rename-and-remove }

**Einstellungen, Geräte & Dienste, Filament Stock, Konfigurieren:**

- **Filament umbenennen** ändert nur den in Home Assistant angezeigten Namen, als Rückfall, wenn Bambu keinen sendet. Lass das Feld leer, um zum Bambu-Namen zurückzukehren.
- **Filament entfernen** löscht den Eintrag und seine Entitäten. Befindet sich das Filament noch in einem Slot, wird er mit 0 g neu angelegt.

Das Löschen eines Profils in Bambu löscht den Bestandseintrag nicht (er enthält deinen Bestand), entferne ihn von Hand.
