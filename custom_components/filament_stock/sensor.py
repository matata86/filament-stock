"""Grams on the spool in each AMS slot and the external spool; the state for the watch app."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import UnitOfMass
from homeassistant.core import Event, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util, slugify

from .const import DOMAIN
from .watch import watch_payload


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    stock = entry.runtime_data
    entities: list[SensorEntity] = [SlotSensor(stock, slot) for slot in stock.slot_names]
    if stock.serial and stock.printer_device:
        entities.append(WatchSensor(stock))
    async_add_entities(entities)


class SlotSensor(SensorEntity):
    """Stock of the item in a slot, as the opened spool: the remainder after whole spools."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "slot"
    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_native_unit_of_measurement = UnitOfMass.GRAMS
    _attr_suggested_display_precision = 0
    _attr_icon = "mdi:printer-3d-nozzle"

    def __init__(self, stock, slot: str) -> None:
        self.stock = stock
        self.slot = slot
        entry_id = stock.entry.entry_id
        self._attr_unique_id = f"{entry_id}_slot_{slot.lower().replace(' ', '_')}"
        self._attr_translation_placeholders = {"slot": slot}
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name=stock.entry.title,
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self) -> float | None:
        return self.stock.loaded().get(self.slot)

    @property
    def extra_state_attributes(self) -> dict:
        key = self.stock.slot_items.get(self.slot)
        return {
            "item": key,
            "label": self.stock.label(key) if key else None,
            "stock": self.stock.items.get(key) if key else None,
        }

    async def async_added_to_hass(self) -> None:
        for signal in (self.stock.signal_update, self.stock.signal_slots):
            self.async_on_remove(async_dispatcher_connect(self.hass, signal, self.async_write_ha_state))


class WatchSensor(SensorEntity):
    """Printer state for the watch app: contract v1 of watch.py, on the ha-bambulab printer device."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "watch"
    _attr_icon = "mdi:watch"
    # cam/cover carry access tokens: keep them (and the bulky rest) out of the recorder database.
    _unrecorded_attributes = frozenset({"cam", "cover", "slots", "ents", "ts"})

    def __init__(self, stock) -> None:
        self.stock = stock
        self._attr_unique_id = f"{stock.serial}_watch"
        # On the ha-bambulab printer device; the entity_id does not follow the language: sensor.<printer>_watch.
        device = stock.printer_device
        self._attr_device_info = DeviceInfo(identifiers=device.identifiers)
        self.entity_id = f"sensor.{slugify(device.name_by_user or device.name or stock.serial)}_watch"
        self._attr_extra_state_attributes = {}

    def _build(self) -> tuple[str, dict]:
        states = self.hass.states

        def get(entity_id):
            return states.get(entity_id) if entity_id else None

        roles = {}
        for role, entity_id in self.stock.watch_entities.items():
            if (state := get(entity_id)) is not None:
                roles[role] = (entity_id, state.state, dict(state.attributes))
        trays = {n: dict(s.attributes) for n, e in self.stock.watch_trays.items() if (s := get(e)) is not None}
        hum = get(self.stock.watch_humidity)
        return watch_payload(roles, trays, hum.state if hum else None, int(dt_util.utcnow().timestamp()),
                             dt_util.get_default_time_zone())

    @callback
    def _changed(self, _event: Event | None = None) -> None:
        state, attrs = self._build()
        if state == self._attr_native_value and {k: v for k, v in attrs.items() if k != "ts"} == {
                k: v for k, v in self._attr_extra_state_attributes.items() if k != "ts"}:
            return
        self._attr_native_value, self._attr_extra_state_attributes = state, attrs
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        watched = [*self.stock.watch_entities.values(), *self.stock.watch_trays.values()]
        if self.stock.watch_humidity:
            watched.append(self.stock.watch_humidity)
        # Camera and image entities rewrite their state when the access token rotates (about every 5 min).
        self.async_on_remove(async_track_state_change_event(self.hass, watched, self._changed))
        self._changed()
