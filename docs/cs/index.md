# PrintHub for ha-bambulab

PrintHub drží v Home Assistantu sklad filamentu v gramech a provází tvou tiskárnu Bambu Lab od gauče až na zápěstí. Staví na komunitní integraci [ha-bambulab](https://github.com/greghesp/ha-bambulab) a je určen pro tiskárny v režimu LAN Only + Developer Mode; dříve se jmenoval **Filament Stock**.

Tři části, každá užitečná i samostatně:

- **Integrace** (tento web, od [instalace](installation.md)): sklad filamentu níže a senzor pro hodinky u každé tiskárny.
- **[Doplněk](addon.md)**: vyber model z MakerWorldu, naslicuj ho v Home Assistantu a tiskni z telefonu.
- **[Aplikace pro hodinky Garmin](watch.md)**: stav a ovládání tiskárny na zápěstí.

## Sklad filamentu

Sklad filamentu v gramech pro tiskárny Bambu Lab. Po každém tisku si z komunitní integrace [ha-bambulab](https://github.com/greghesp/ha-bambulab) přečte, kolik které cívky spotřebovaly, a odečte to z správného filamentu.

Položky skladu se berou z tvých filamentových profilů v Bambu, takže v Home Assistantu nemusíš nic zakládat. V Home Assistantu k tomu, co Bambu už zná, jen přidáš čárový kód a stav v gramech.

Hodí se, pokud tiskneš s AMS, máš víc cívek různých značek a chceš vědět, co zbývá, aniž bys každou cívku vážil.

Co dostaneš:

- Položku skladu na každý filamentový profil Bambu, se zbývajícími gramy, tlačítkem „přidat cívku“ a senzorem „dochází“.
- Automatický odečet po každém tisku s přirážkou na odpad.
- [Kartu na dashboard](card.md) s hledáním, filtry a dialogem u každého filamentu.
- [Skenování čárových kódů](barcodes.md) pro naskladnění cívky, volitelně s fotkou štítku, kterou přečte entita AI Task.
- [NFC štítky](nfc.md) na kartičkách filamentu: po přiložení událost řekne automatizacím, o který filament jde; se zasunutím cívky nastaví slot AMS.

Začni [instalací](installation.md), potom si přečti, jak položky vznikají z [profilů Bambu](profiles.md).

!!! example "Líbí se ti PrintHub?"
    Podpoř ho na [Ko-fi](https://ko-fi.com/matata86), přes [PayPal](https://paypal.me/matata86) nebo [Bitcoinem](support.md).
