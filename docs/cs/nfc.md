# NFC štítky

Nalep NFC štítek na kartičku filamentu (kartička, která se stěhuje mezi krabicí a AMS) a jednou ho přiřaď k filamentu. Když ho později přiložíš, Home Assistant ví, který filament držíš. Přiložení štítku nepřidá cívku; to dělají čárové kódy.

## Co štítek čte

Filament Stock poslouchá vlastní událost Home Assistantu `tag_scanned`, takže funguje cokoli, co hlásí štítky do Home Assistantu:

- **Aplikace Home Assistant** v telefonu. Štítek jednou zapiš v aplikaci (Nastavení → Companion app → NFC tagy → Zapsat); prázdný štítek se nehlásí.
- **Čtečka ESPHome** (například ESP32 + PN532) s `homeassistant.tag_scanned` v `on_tag`. Hlásí UID štítku:

```yaml
pn532_i2c:
  on_tag:
    then:
      - homeassistant.tag_scanned: !lambda 'return x;'
```

Filament může mít víc štítků (telefon hlásí ID zapsané aplikací, čtečka UID: přiřaď obě, jedno po druhém).

## Přiřazení štítku

V [dialogu filamentu](card.md#dialog-filamentu) tlačítko **Přiřadit NFC štítek**:

- Štítek přiložený v posledních dvou minutách, který ještě není přiřazený, se přiřadí hned. Můžeš tedy nejdřív přiložit kartičku a pak otevřít filament.
- Jinak dialog čeká až dvě minuty na další neznámý štítek: „Přiložte kartičku ke čtečce nebo telefonu…“.

Štítek patří jednomu filamentu: přiřazením tady se odebere ze všech ostatních. Křížek vedle štítku ho odebere.

## Známý štítek

Po přiložení přiřazeného štítku přijde událost `filament_stock_tag` s `tag_id`, `device_id` (telefon nebo čtečka), `entry_id`, `key` (položka), `label`, `profile`, `material` a `color`. Použij ji v automatizacích, například pro zobrazení filamentu nebo nastavení slotu AMS přes `bambu_lab.set_filament`:

```yaml
triggers:
  - trigger: event
    event_type: filament_stock_tag
actions:
  - action: notify.mobile_app_phone
    data:
      message: "{{ trigger.event.data.label }}"
```
