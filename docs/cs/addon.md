# Doplněk: tisk z telefonu

Doplněk PrintHub tiskne modely z MakerWorldu na tiskárně Bambu Lab z telefonu. Stáhne model, naslicuje ho v Home Assistantu, ukáže čas tisku, spotřebu filamentu a přiřazení ke slotům AMS a tisk spustí přes ha-bambulab až po tvém potvrzení. Běží jen přes ingress (panel „PrintHub“ v postranní liště) a neotevírá žádný port. Panel používá jazyk tvého uživatele v Home Assistantu (angličtina, čeština, němčina; ostatní jazyky se vrátí k angličtině).

Vyžaduje Home Assistant OS nebo Supervised. Doplněk je volitelný: [integrace](installation.md) funguje i bez něj.

## Instalace

1. **Nastavení, Doplňky, Obchod s doplňky, nabídka se třemi tečkami, Repozitáře**, přidej `https://github.com/matata86/printhub`.
2. Nainstaluj **PrintHub**, spusť ho a otevři panel z postranní lišty.
3. Nainstaluj slicer (viz Požadavky) a zkontroluj `slicer_url`.

## Jak to funguje

1. Přihlas se ke svému účtu Bambu / MakerWorld e-mailovým kódem (token se ukládá jen do `/data/auth.json`, heslo se neukládá nikdy).
2. Vyber model (hledání, populární, srdíčka, kolekce) nebo vlož odkaz. Model můžeš také sdílet z aplikace MakerWorld do Home Assistantu nebo nahrát vlastní 3MF či STL.
3. Doplněk model stáhne, naslicuje a ukáže čas tisku, filament a přiřazení ke slotům AMS.
4. Tisk začne až po potvrzení v panelu nebo tlačítkem v oznámení.

Záložka Úlohy také ukazuje tiskové soubory, které už jsou v tiskárně (sekce „V tiskárně“). Klepnutím na soubor ho připravíš k tisku bez nového slicování.

Během tisku doplněk posílá živé oznámení (průběh, zbývající čas, obálka modelu), je-li nastaveno `notify_service`, a překresluje stavovou kartu v `/media/p2s/karta.png` (v Home Assistantu ji zobraz kamerou `local_file`, například ve widgetu Obrázek).

## Požadavky

- Integrace ha-bambulab (3.0.0-beta2 nebo novější) s tiskárnou v režimu LAN Only + Developer Mode.
- Doplněk Bambu Studio API jako slicer, z repozitáře třetí strany [giorgioparri/homeassistant-addons](https://github.com/giorgioparri/homeassistant-addons), dosažitelný na `slicer_url`. Není součástí PrintHubu.
- Úložiště vložené v tiskárně (jinak nahrání selže s chybou 553).
- Volitelně integrace PrintHub; její senzory slotů doplní do slotů AMS zbývající gramy.

## Volby

| Volba | Význam |
|---|---|
| `printer_serial` | Sériové číslo tiskárny, jak ho zná ha-bambulab. Prázdné = první nalezená tiskárna ha-bambulab. Entity tiskárny se hledají přes registr entit, takže na jejich ID ani jazyku nezáleží. |
| `printer_host`, `printer_access_code` | IP adresa tiskárny a její přístupový kód pro LAN (zobrazí se na displeji tiskárny). Jsou-li zadané oba, seznam „V tiskárně“ ukazuje skutečný obsah úložiště tiskárny (kořen a `/cache`, čtení přes FTPS v místní síti) a soubor, který už na kartě je, se tiskne bez nahrávání. Prázdné = seznam se vrátí k historii tisků z ha-bambulab. |
| `notify_service` | Služba notify tvého telefonu (bez `notify.`). Prázdné = žádná oznámení. |
| `allowed_user_id` | ID uživatele Home Assistantu, jehož akce z oznámení (Tisknout, Zrušit) a sdílení z MakerWorldu se přijmou. Prázdné = událost musí přijít od správce Home Assistantu (událost může vyvolat jakékoli zařízení `mobile_app`, proto se kontroluje odesílatel). |
| `slicer_url` | Adresa API slicera. |
| `default_timelapse`, `default_bed_leveling` | Výchozí volby tisku. |

## MakerWorld

!!! warning "Neoficiální klient"
    MakerWorld nemá oficiální API. Doplněk je nezávislý, neoficiální klient, který používá **tvůj vlastní** účet a může kdykoli přestat fungovat, když MakerWorld změní web. Respektuje limity webu a neobchází je: při captcha (HTTP 418) přestane na 6 hodin s MakerWorldem komunikovat a po dosažení denního limitu stahování zobrazí zprávu. Před tiskem nebo sdílením zkontroluj licenci každého modelu. Projekt nemá žádné spojení s MakerWorldem ani s Bambu Lab.

## Poznámky

- Slicování používá profily Bambu Lab P2S s tryskou 0,4. Jiné modely tiskáren lze sledovat, ale slicování pro ně zatím není podporováno.
- Upravené soubory 3MF zůstávají na tvém serveru (`/data/jobs`, `/media/ha-bambulab`) a nikam se nenahrávají.
- Senzor stavu pro hodinky poskytuje integrace, ne doplněk, viz [Aplikace pro hodinky](watch.md).
