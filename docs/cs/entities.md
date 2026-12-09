# Entity a volby

## Entity

Na každou položku skladu, na zařízení `Filament <název tiskárny>`:

| Entita | Popis |
|--------|-------|
| `number.<zařízení>_<filament>` | Gramy na skladě, přepisovatelné (0 až 100000). Atributy: `profile`, `filament_id`, `material`, `brand`, `color`, `barcodes`, `tags`, `spools` (gramy dělené hmotností cívky) |
| `button.<zařízení>_<filament>_pridat_civku` | Přičte hmotnost nové cívky |
| `binary_sensor.<zařízení>_<filament>_dochazi` | Zapnuto, když je sklad pod prahem nízkého stavu (třída zařízení problém) |

Jedna na slot (každý slot AMS a externí cívka):

| Entita | Popis |
|--------|-------|
| `sensor.<zařízení>_<slot>` | Gramy na cívce ve slotu, viz [Cívka ve slotu](deduction.md#civka-ve-slotu-a-kontrola-pri-startu-tisku). Atributy: `item`, `label`, `stock` |

Jedna na tiskárnu, na zařízení tiskárny z ha-bambulab (ne na zařízení `Filament`):

| Entita | Popis |
|--------|-------|
| `sensor.<tiskárna>_watch` | Stav pro aplikaci do hodinek Garmin, kontrakt v1. Stav: `prepare`, `running`, `pause`, `finish`, `failed`, `idle` nebo `offline`. Atributy: `v` (1), `pct`, `rem_min`, `end` (HH:MM), `layer`, `layers`, `job`, `nozzle`, `bed`, `chamber`, `hum` (první AMS), `slots` (první AMS: `n`, `c` barva, `t` název, `a` aktivní), `cam` a `cover` (relativní cesty proxy s aktuálním přístupovým tokenem), `ents` (ID entit `pause`, `resume`, `stop`, `light`), `light`, `ts`. Při nahřívání (`prepare`) a v klidu jsou hodnoty minulého tisku `null`. ID nezávisí na jazyku Home Assistantu. `cam`, `cover`, `slots`, `ents` a `ts` recorder neukládá |

Jedna na integraci:

| Entita | Popis |
|--------|-------|
| `button.<zařízení>_znovu_nacist_profily` | Hned přečte seznam profilů z ha-bambulab (kategorie entity Konfigurace; při instalaci před 0.7.2 `synchronizovat_s_bambu`) |

Přesná ID závisejí na názvu zařízení a filamentu a na jazyku Home Assistantu (v angličtině končí `_add_spool`, `_low` a `reload_profiles`); vznikají při založení položky a pak se nemění.

## Volby

**Nastavení, Zařízení a služby, Filament Stock, Nastavit**, položka **Nastavení**:

| Volba | Výchozí | Popis |
|-------|---------|-------|
| Přirážka na odpad (purge, nepovedené starty) | 5 % | Přičte se ke každému odečtu |
| Práh nízkého stavu | 300 g | Pod ním filament dochází |
| Hmotnost nové cívky | 1000 g | Přičte ji „přidat cívku“ a sken |
| AI na čtení štítku (neznámý čárový kód) | žádná | Entita `ai_task`, která umí obrázky; bez ní se tlačítko fotky neukáže |

Další dvě položky menu jsou **Přejmenovat filament** a **Odebrat filament**, viz [Profily Bambu](profiles.md#prejmenovani-a-odebrani).
