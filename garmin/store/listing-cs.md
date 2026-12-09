# PrintHub – text pro Connect IQ Store (česky)

**Název:** PrintHub
**Krátký popis:** Sleduj a ovládej 3D tiskárnu z hodinek přes Home Assistant.

## Popis
PrintHub ukazuje stav 3D tiskárny na hodinkách Garmin a umožňuje ji ovládat přes tvůj vlastní Home Assistant. Žádný cloudový účet, žádný cizí server.

- Glance s ukazatelem průběhu: procenta a zbývající čas na první pohled.
- Hlavní stránka: kruh průběhu, zbývající čas, čas dokončení, čtyři barvy filamentu (aktivní slot označen).
- Podrobnosti: název úlohy, vrstva, teplota trysky / podložky / komory, vlhkost AMS.
- Kamera: snímek z tiskárny, obnova každých 30 s.
- Ovládání: pozastavit, pokračovat, zastavit (s potvrzením), světlo komory.
- Jazyky: angličtina, čeština, němčina.

## Požadavky
- Home Assistant dosažitelný z telefonu (Home Assistant Cloud nebo vlastní HTTPS adresa).
- Integrace PrintHub pro Home Assistant (senzor se stavem tisku) postavená na ha-bambulab. Určeno pro tiskárny Bambu Lab v LAN Only / Developer Mode; funguje i jiné nastavení se stejným senzorem.
- Hodinky musí být přes Garmin Connect (Bluetooth) spojené s telefonem.

## Nastavení
1. V Home Assistantu vytvoř dlouhodobý přístupový token (profil → Zabezpečení).
2. V Garmin Connect otevři nastavení PrintHub: zadej adresu Home Assistantu a token.
3. Volitelně nastav Entitu (např. `sensor.p2s_watch`). Prázdné = automatická detekce.

## Soukromí
Aplikace komunikuje jen s adresou Home Assistantu, kterou zadáš. Token zůstává v nastavení aplikace v hodinkách a telefonu. Žádná analytika, žádné jiné servery.

*PrintHub je nezávislý projekt, nesouvisí s Bambu Lab ani Garmin a tyto firmy ho nepodporují. Názvy tiskáren slouží jen k informaci o kompatibilitě.*
