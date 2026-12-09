# So funktioniert der Abzug

## Einem Druck folgen

Ein Druck wird von den Druckerzuständen `prepare` / `running` / `pause` bis zu seinem Ende verfolgt. Die Integration beobachtet die Drucker-Sensoren von ha-bambulab: `print_status`, `print_progress` und `print_weight`.

## Gramm pro Slot

Die Hauptquelle ist der Sensor `print_weight` des Druckers. Seine Attribute enthalten die Gramm pro Slot, zum Beispiel `AMS 1 Tray 2: 12.5` oder `External Spool: 4.8`. Jeder Slot wird anhand dessen, was während des Drucks darin war, einem Bestandseintrag zugeordnet, sodass ein mehrfarbiger Druck von jeder verwendeten Spule abzieht.

Beim AMS-Auto-Refill (Filament-Backup) plant der Slicer die Gramm auf einen Slot, und der Drucker wechselt zu einem anderen Slot, wenn der erste leer läuft. Die Integration erkennt den Wechsel zu einem Slot, für den der Slicer nichts geplant hat. Dem leeren Slot wird abgezogen, was der Bestand noch dafür hatte (er endet also bei 0 g), und der Backup-Slot bekommt den Rest. Halte den Bestand einer fast leeren Spule direkt vor einem solchen Druck aktuell.

## Rückfall nach Fortschritt

Ein Druck ohne Cloud-Job (zum Beispiel am Druckerdisplay gestartet) hat keine Gewichte pro Slot. Dann wird das Gesamtgewicht danach aufgeteilt, wie viele Prozent des Fortschritts jeder Slot aktiv war.

## Wie ein Druck endete

- `finish`: 100 % des Gewichts werden abgezogen.
- Alles andere (`failed`, `idle`): der Anteil entsprechend dem erreichten Fortschritt.

## Aufschlag für Ausschuss

Die Option **Zuschlag für Abfall (Spülen, Fehlstarts)** (Standard 5 %) wird auf jeden Abzug aufgeschlagen: Ein Druck mit 100 g zieht 105 g ab. Ob das Gewicht aus der Cloud Purge und den Prime Tower bereits enthält, ist nicht verifiziert, daher der Aufschlag. Stelle ihn ein, indem du eine Spule vor und nach einigen Drucken wiegst.

## Niedriger Bestand

Fällt ein Filament unter **Schwelle für niedrigen Bestand** (Standard 300 g), erscheint die dauerhafte Benachrichtigung „Filament running low“, und sein `binary_sensor` `…_low` schaltet sich ein. Die Benachrichtigung wird einmal erzeugt, wenn der Bestand den Schwellenwert unterschreitet.

## Spule in jedem Slot und die Prüfung beim Druckstart { #spool-in-each-slot-and-the-check-at-print-start }

Der Bestand weiß nicht, welche Spule im AMS steckt. Er nimmt an, der Bestand bestehe aus ganzen Spulen plus einer angebrochenen Spule, und dass die angebrochene Spule die eingelegte ist: Bei 3092 g Bestand und **Gewicht einer neuen Spule** 1000 g enthält der Slot 92 g. Besteht der Bestand genau aus ganzen Spulen, enthält der Slot eine volle. Befindet sich ein Filament in zwei Slots, enthält der erste Slot (nach Namen) die angebrochene Spule und der nächste eine volle, solange der Bestand reicht. Der Sensor `sensor.<device>_<slot>` zeigt diese Gramm für jeden AMS-Slot und die externe Spule.

Wenn ein Druck startet und die Gewichte pro Slot eintreffen, wird der Job einmal mit diesen Spulen verglichen, Ausschuss eingerechnet, für jedes Filament eines mehrfarbigen Drucks. Ein Slot, der dasselbe Filament enthält, aber vom Job nicht verwendet wird, zählt ebenfalls, da das AMS-Auto-Refill von dort weitermacht. Reicht ein Filament nicht aus, erscheint die dauerhafte Benachrichtigung „Filament im AMS reicht eventuell nicht“, und das Ereignis `filament_stock_shortage` wird mit `title`, `message` und `items` (`item`, `label`, `needed`, `loaded`, `slots`) ausgelöst. Ein Druck ohne Gewichte pro Slot (am Druckerdisplay gestartet) wird nicht geprüft.

Um die Warnung auf dem Smartphone zu erhalten, füge eine Automatisierung hinzu:

```yaml
triggers:
  - trigger: event
    event_type: filament_stock_shortage
actions:
  - action: notify.mobile_app_<your_phone>
    data:
      title: "{{ trigger.event.data.title }}"
      message: "{{ trigger.event.data.message }}"
```

## Korrekturen

Der Bestand ist eine Zahl, die du jederzeit überschreiben kannst: im Filament-Dialog, mit der `number`-Entität oder mit der Schaltfläche **Spule hinzufügen**.

## Grenzen

Ein unfertiger Druck wird nicht gespeichert: Ein Neustart von Home Assistant während eines Drucks verliert den Rückfall nach Fortschritt (die Gewichte pro Slot aus ha-bambulab funktionieren weiterhin).
