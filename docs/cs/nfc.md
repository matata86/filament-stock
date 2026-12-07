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

## Nastavení slotu AMS ze štítku

Zasuň cívku do slotu AMS a do 20 sekund přilož její kartičku, před tím nebo potom: Filament Stock nastaví slot na ten filament přes `bambu_lab.set_filament` (profil, barva, materiál a rozsah teplot trysky z profilu). Slot se počítá jako zavedený, když přejde z prázdného na plný. Víc cívek za sebou se páruje od nejstarší: zasunout, přiložit, zasunout, přiložit.

Potřebuje tiskárnu v **režimu LAN only se zapnutým developer mode**; jinak tiskárna příkaz odmítne a do logu se zapíše varování. Filament, jehož profil v ha-bambulab nemá rozsah teplot trysky, se nenastaví. Po nastavení slotu přijde událost `filament_stock_slot_set` s `entry_id`, `slot`, `entity_id`, `key` a `label`.

Štítek přiložený jen pro kontrolu kartičky platí taky 20 sekund: cívka zasunutá v té době dostane ten filament.

## Výběr slotu ručně

Akce `filament_stock.set_slot` (`entity_id` senzoru slotu, `key` položky) nastaví slot na položku; štítek té položky, který ještě čeká na cívku, se tím spotřebuje. Přiložená kartička se tak může zeptat, do kterého slotu patří, třeba v notifikaci s tlačítky. Událost `filament_stock_tag` má `paired: false`, když na štítek žádná cívka nečekala, a `slots` převádí senzory slotů na jejich názvy. Android ukáže v notifikaci nejvýš tři tlačítka, proto příklad nabízí první tři sloty:

```yaml
triggers:
  - trigger: event
    event_type: filament_stock_tag
    event_data:
      paired: false
    id: tag
  - trigger: event
    event_type: mobile_app_notification_action
    id: action
actions:
  - choose:
      - conditions:
          - condition: trigger
            id: tag
        sequence:
          - action: notify.mobile_app_phone
            data:
              message: "{{ trigger.event.data.label }}"
              data:
                actions: >-
                  {% set ns = namespace(a=[]) %}
                  {% for e, name in trigger.event.data.slots.items() %}
                    {% set ns.a = ns.a + [{'action': 'FSLOT|' ~ e ~ '|' ~ trigger.event.data.key, 'title': name}] %}
                  {% endfor %}
                  {{ ns.a[:3] }}
      - conditions:
          - condition: trigger
            id: action
          - "{{ trigger.event.data.action.startswith('FSLOT|') }}"
        sequence:
          - action: filament_stock.set_slot
            data:
              entity_id: "{{ trigger.event.data.action.split('|')[1] }}"
              key: "{{ trigger.event.data.action.split('|')[2] }}"
```

## Známý štítek

Po přiložení přiřazeného štítku přijde událost `filament_stock_tag` s `tag_id`, `device_id` (telefon nebo čtečka), `entry_id`, `key` (položka), `label`, `paired` (vzala si ho cívka zasunutá těsně předtím), `slots` (senzor slotu → název slotu), `profile`, `material` a `color`. Použij ji v automatizacích, například pro zobrazení filamentu nebo nastavení slotu AMS přes `bambu_lab.set_filament`:

```yaml
triggers:
  - trigger: event
    event_type: filament_stock_tag
actions:
  - action: notify.mobile_app_phone
    data:
      message: "{{ trigger.event.data.label }}"
```
