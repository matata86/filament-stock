# Aplikace pro hodinky (Garmin)

Aplikace PrintHub pro hodinky Garmin zobrazuje stav tiskárny a ovládá ji přes tvůj vlastní Home Assistant. Nemá vlastní cloudový účet ani server třetí strany: komunikuje jen s adresou Home Assistantu, kterou zadáš.

- **Glance:** průběh a zbývající čas na první pohled, při tisku i čas dokončení.
- **Hlavní stránka:** kruh průběhu, zbývající čas, procenta, čas dokončení, čtyři barvy filamentu (aktivní má kroužek).
- **Podrobnosti a kamera:** název úlohy, vrstva, teplota trysky / podložky / komory, vlhkost AMS a snímek z kamery obnovovaný každých 30 s.
- **Ovládání:** pozastavit, pokračovat, zastavit (s potvrzením), světlo komory. Nabízí se jen akce platné pro aktuální stav.
- Jazyky: angličtina, čeština, němčina. 49 kulatých zařízení (fr970, fr965, fr265, fenix 7 / 8 / 9, epix 2, venu 2 / 3 / 4, vivoactive 5 / 6 a další).

## Požadavky

- Hodinky Garmin s Connect IQ, spojené s telefonem přes Garmin Connect.
- Home Assistant dosažitelný z telefonu (Home Assistant Cloud nebo vlastní HTTPS adresa) a dlouhodobý přístupový token (profil, Zabezpečení).
- [Integrace](installation.md) PrintHub: pro každou tiskárnu vytvoří `sensor.<printer>_watch`.

## Nastavení

V Garmin Connect: Zařízení, Aplikace, PrintHub, Nastavení.

| Pole | Co zadat |
|---|---|
| Adresa Home Assistant | například `https://ha.example.com` (lomítko na konci a `/api` se odstraní) |
| Dlouhodobý přístupový token | z profilu v Home Assistantu, Zabezpečení |
| Entita senzoru | prázdné = automaticky první `sensor.*_watch`; při více tiskárnách zadej ručně, např. `sensor.my_printer_watch` |

## Ovládání

- Přejetí nahoru / DOWN: podrobnosti, potom kamera. Přejetí dolů / UP / BACK vrací zpět.
- START nebo klepnutí: menu ovládání. Data se obnovují každých 30 s, dokud je aplikace otevřená.
- Chyby se zobrazí textem: chybějící nastavení, špatný token (401), senzor nenalezen (404), bez telefonu.

## Instalace

Aplikace se publikuje v Connect IQ Store (odkaz doplníme po zveřejnění). Vlastní build nebo sideload přes USB: [garmin/watch/README.md](https://github.com/matata86/printhub/blob/master/garmin/watch/README.md) v repozitáři. Connect IQ SDK vyžaduje přihlášení ke Garminu, proto se aplikace v CI nesestavuje.

## Senzor pro hodinky

Integrace vytvoří pro každou tiskárnu `sensor.<printer>_watch`. Jeho stav je stav tisku (`prepare`, `running`, `pause`, `finish`, `failed`, `idle`, `offline`) a atributy odpovídají kontraktu v1: `v`, `pct`, `rem_min`, `end`, `layer`, `layers`, `job`, `nozzle`, `bed`, `chamber`, `hum`, `slots`, `cam`, `cover`, `ents`, `light`, `ts`. Použít ho můžeš i ve vlastních dashboardech a automatizacích.
