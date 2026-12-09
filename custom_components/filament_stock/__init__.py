"""Filament Stock: grams of filament left per slicer profile, fed by ha-bambulab."""

from __future__ import annotations

import logging
import re
import time
from dataclasses import asdict, is_dataclass
from datetime import timedelta

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.storage import Store

from .const import CONF_LOW, CONF_PRINTER, CONF_SPOOL, CONF_WASTE, DEFAULTS, DOMAIN, SLOT_TTL, SOURCE_PLATFORM
from .logic import (
    FACTS,
    JobTracker,
    filament_settings,
    is_custom,
    item_label,
    loaded_grams,
    merge_plan,
    pair_fresh,
    profile_facts,
    shortages,
    slots_to_recolor,
    slot_item,
    swatch,
)
from .panel import async_setup_panel
from .watch import ROLES

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.NUMBER, Platform.SENSOR]

SCHEMA = 2  # layout of the stored data: items keyed by profile
# How often the profile list is read from ha-bambulab; it fetches the list from Bambu Cloud when it connects.
SYNC_INTERVAL = timedelta(minutes=15)

LOW_MESSAGE = {
    "cs": ("Dochází filament", "{item}: zbývá {grams:.0f} g (práh {low:.0f} g)."),
    "de": ("Filament geht zur Neige", "{item}: noch {grams:.0f} g (Schwelle {low:.0f} g)."),
    "en": ("Filament running low", "{item}: {grams:.0f} g left (threshold {low:.0f} g)."),
}
SHORTAGE_MESSAGE = {
    "cs": ("Filament v AMS nemusí stačit", "{item}: tisk potřebuje {need:.0f} g, na cívce zbývá {loaded:.0f} g."),
    "de": ("Filament im AMS reicht eventuell nicht", "{item}: der Druck braucht {need:.0f} g, auf der Spule sind noch {loaded:.0f} g."),
    "en": ("Filament in the AMS may run out", "{item}: the print needs {need:.0f} g, the spool holds {loaded:.0f} g."),
}
SHORTAGE_EVENT = f"{DOMAIN}_shortage"
SLOT_EVENT = f"{DOMAIN}_slot_set"  # a slot was set from an NFC tag or the set_slot action


def _number(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


class Stock:
    """Stock of one printer: storage, source entities and the job tracker."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.items: dict[str, float] = {}  # item key -> grams
        # item key -> {'profile', 'brand', 'material', 'color': from the printer; 'name': typed by the user; 'barcodes', 'tags'}
        self.meta: dict[str, dict] = {}
        self.brands: dict[str, str] = {}  # vendor from the printer -> brand shown ('Smart Print' -> 'PL/SM')
        self.aliases: dict[str, str] = {}  # merged item key -> the item that holds its grams and barcodes
        self.profiles: dict[str, dict] = {}  # profile id -> ha-bambulab filament data
        self.tracker = JobTracker()
        self.signal_new = f"{DOMAIN}_new_{entry.entry_id}"
        self.signal_update = f"{DOMAIN}_update_{entry.entry_id}"
        self._store: Store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self._printer: dict[str, str] = {}  # translation_key -> entity_id
        self._slots: dict[str, str] = {}  # entity_id -> slot name
        self.printer_device: dr.DeviceEntry | None = None
        self.serial: str | None = None  # printer serial number, from ha-bambulab's unique_id
        self.watch_entities: dict[str, str] = {}  # watch payload role -> entity_id
        self.watch_trays: dict[int, str] = {}  # slot 1..4 of the first AMS -> tray entity_id
        self.watch_humidity: str | None = None  # humidity sensor of the first AMS
        self.slot_items: dict[str, str | None] = {}  # slot name -> item key loaded in it
        self.signal_slots = f"{DOMAIN}_slots_{entry.entry_id}"
        self._checked = False  # the running job was compared with the loaded spools
        self._stale = None  # when the per-slot grams seen at job start were written (the previous job's)
        # A spool loaded into a slot and an NFC tag scanned within SLOT_TTL set that slot: (value, time).
        self._loaded_slots: list[tuple[str, float]] = []
        self._scanned_tags: list[tuple[str, float]] = []

    def option(self, key: str) -> float:
        return self.entry.options.get(key, DEFAULTS[key])

    @property
    def slot_entities(self) -> dict[str, str]:
        """Slot sensor entity_id -> slot name."""
        return dict(self._slots)

    @property
    def slot_names(self) -> list[str]:
        return sorted(set(self._slots.values()))

    def loaded(self) -> dict[str, float]:
        """Grams on the spool in each slot."""
        return loaded_grams(self.slot_items, self.items, self.option(CONF_SPOOL))

    async def async_load(self) -> None:
        data = (await self._store.async_load()) or {}
        if data.get("schema") != SCHEMA:
            # Items used to be material + colour; they cannot be mapped to profiles, start empty.
            ent_reg = er.async_get(self.hass)
            for entity in er.async_entries_for_config_entry(ent_reg, self.entry.entry_id):
                ent_reg.async_remove(entity.entity_id)
            data = {}
        self.items = data.get("items", {})
        self.meta = data.get("meta", {})
        self.brands = data.get("brands", {})
        self.aliases = data.get("aliases", {})

    async def async_sync_profiles(self, _now=None) -> dict | None:
        """Read the profile list from ha-bambulab again and apply new names and items."""
        result = await self.async_load_profiles()
        self.refresh()
        return result

    async def async_load_profiles(self) -> dict | None:
        """Ask ha-bambulab for the profile list; the user's own profiles become items.

        Returns how many own profiles there are, how many are new and how many changed; None on error.
        """
        try:
            response = await self.hass.services.async_call(
                SOURCE_PLATFORM,
                "get_filament_data",
                {"device_id": self.entry.data[CONF_PRINTER]},
                blocking=True,
                return_response=True,
            )
        except Exception as err:  # noqa: BLE001 - optional data, the slots still work without it
            _LOGGER.warning("Profile list from ha-bambulab not available: %s", err)
            return None
        # Built-in profiles are dicts, the user's own ones come as a FilamentInfo dataclass.
        profiles = {k: asdict(v) if is_dataclass(v) else v for k, v in (response or {}).items()}
        self.profiles = {k: v for k, v in profiles.items() if isinstance(v, dict) and "name" in v}
        new, renamed = [], 0
        for key, profile in self.profiles.items():
            if is_custom(key) and key not in self.aliases:
                old = self.meta.get(key, {})
                facts = profile_facts(profile)
                if old.get("color"):
                    # A colour seen in a slot beats the guess from the profile name.
                    facts["color"] = old["color"]
                changed = self._learn(key, {**old, **facts})
                if key not in self.items:
                    self.items[key] = 0.0
                    new.append(key)
                else:
                    renamed += bool(changed)
        self._save()
        # During setup the entities do not exist yet, they are created from the items.
        loaded = self.entry.state is ConfigEntryState.LOADED
        if loaded and new:
            async_dispatcher_send(self.hass, self.signal_new, new)
        if loaded and renamed:
            # The name is part of the entities, reload to apply it.
            self.hass.config_entries.async_schedule_reload(self.entry.entry_id)
        own = sum(1 for key in self.profiles if is_custom(key) and key not in self.aliases)
        return {"profiles": own, "new": len(new), "changed": renamed}

    def _learn(self, key: str, facts: dict) -> bool:
        """Store what the printer says about an item; True when it changed."""
        old = self.meta.get(key, {})
        new = {**{k: v for k, v in old.items() if k not in FACTS}, **facts}
        self.meta[key] = new
        return new != old

    def discover(self) -> None:
        """Find the ha-bambulab entities of the printer, its AMS units and the external spool."""
        ent_reg, dev_reg = er.async_get(self.hass), dr.async_get(self.hass)
        printer_id = self.entry.data[CONF_PRINTER]
        self.printer_device = dev_reg.async_get(printer_id)
        for entity in er.async_entries_for_device(ent_reg, printer_id):
            if entity.platform == SOURCE_PLATFORM and entity.translation_key:
                if (role := ROLES.get((entity.domain, entity.translation_key))):
                    self.watch_entities[role] = entity.entity_id
                if entity.domain != "sensor":
                    continue  # 'camera' is also a switch, sensors keep their own keys
                self._printer[entity.translation_key] = entity.entity_id
                if entity.translation_key == "print_status":
                    self.serial = entity.unique_id.removesuffix("_print_status")
        for entity in ent_reg.entities.values():
            if entity.platform != SOURCE_PLATFORM or entity.translation_key not in ("tray", "external_spool", "humidity"):
                continue
            device = dev_reg.async_get(entity.device_id) if entity.device_id else None
            if device is None or device.via_device_id != printer_id:
                continue
            if entity.translation_key == "external_spool":
                self._slots[entity.entity_id] = "External Spool"
                continue
            # ha-bambulab names child devices '<printer>_AMS_1', '<printer>_AMS_HT_1'.
            ams = re.search(r"AMS_(HT_)?(\d+)$", device.name or "")
            first_ams = ams is None or (not ams.group(1) and ams.group(2) == "1")
            if entity.translation_key == "humidity":
                if first_ams:
                    self.watch_humidity = entity.entity_id
                continue
            tray = re.search(r"_tray_(\d+)$", entity.unique_id)
            if tray and first_ams:
                self.watch_trays[int(tray.group(1))] = entity.entity_id
            if ams and ams.group(1):
                self._slots[entity.entity_id] = f"AMS HT {ams.group(2)}"
            elif tray:
                unit = ams.group(2) if ams else "1"
                self._slots[entity.entity_id] = f"AMS {unit} Tray {tray.group(1)}"
        missing = {"print_status", "print_weight", "print_progress"} - set(self._printer)
        if missing or not self._slots:
            raise ConfigEntryNotReady(f"ha-bambulab entities not found: {sorted(missing) or 'spool slots'}")

    def start(self) -> None:
        watched = [*self._printer.values(), *self._slots]
        self.entry.async_on_unload(async_track_state_change_event(self.hass, watched, self._changed))
        self.entry.async_on_unload(async_track_time_interval(self.hass, self.async_sync_profiles, SYNC_INTERVAL))
        self.refresh()

    @callback
    def _changed(self, event: Event) -> None:
        old, new = event.data.get("old_state"), event.data.get("new_state")
        if event.data["entity_id"] in self._slots and old and new and old.attributes.get("empty") and new.attributes.get("empty") is False:
            # A spool was just loaded: an NFC tag scanned around now says what it is.
            self._loaded_slots.append((event.data["entity_id"], time.monotonic()))
            self._fill_slots()
        self.refresh()

    @callback
    def tag_scanned(self, key: str) -> bool:
        """A tag of this item was scanned: set the slot a spool was just loaded into (or will be).

        True when a slot was waiting for it, False when the tag now waits for a spool.
        """
        scan = (key, time.monotonic())
        self._scanned_tags.append(scan)
        self._fill_slots()
        return scan not in self._scanned_tags

    @callback
    def _fill_slots(self) -> None:
        pairs, self._loaded_slots, self._scanned_tags = pair_fresh(self._loaded_slots, self._scanned_tags, time.monotonic(), SLOT_TTL)
        for entity_id, key in pairs:
            self.hass.async_create_task(self._async_fill_slot(entity_id, key))

    async def _async_fill_slot(self, entity_id: str, key: str) -> None:
        try:
            await self.async_set_slot(entity_id, key)
        except HomeAssistantError as err:
            _LOGGER.warning("%s", err)

    async def async_recolor(self, key: str) -> dict:
        """Give the slots holding an item the colour picked for it in Home Assistant."""
        states = {e: s.attributes for e in self._slots if (s := self.hass.states.get(e)) is not None}
        todo, skipped = slots_to_recolor(states, key, self.aliases, self.tracker.active)
        color = swatch(self.meta.get(key, {}))
        done, errors = [], []
        for entity_id, slot_key in todo:
            try:
                await self.async_set_slot(entity_id, slot_key, color)
                done.append(self._slots[entity_id])
            except HomeAssistantError as err:
                errors.append(str(err))
        return {"slots": done, "skipped": [self._slots[e] for e in skipped], "errors": errors}

    async def async_set_slot(self, entity_id: str, key: str, color: str | None = None) -> None:
        """Set an AMS slot to an item, in color ('RRGGBB') if given; a tag of it still waiting for a spool is used up."""
        self._scanned_tags = [scan for scan in self._scanned_tags if scan[0] != key]
        fid = key.partition("_")[0]
        if fid not in self.profiles:
            # Right after a restart ha-bambulab may not have had the cloud profiles yet.
            await self.async_load_profiles()
        data = filament_settings(key, self.meta.get(key, {}), self.profiles.get(fid, {}))
        if data is None:
            raise HomeAssistantError(f"No profile with a nozzle range for {key}, slot {self._slots[entity_id]} not set")
        if color:
            data["tray_color"] = f"{color}FF"
        try:
            await self.hass.services.async_call(SOURCE_PLATFORM, "set_filament", {"entity_id": entity_id, **data}, blocking=True)
        except Exception as err:  # noqa: BLE001 - e.g. the printer is not in LAN only + developer mode
            raise HomeAssistantError(f"Setting {self._slots[entity_id]} to {key} failed: {err}") from err
        _LOGGER.info("%s set to %s", self._slots[entity_id], key)
        self.hass.bus.async_fire(
            SLOT_EVENT,
            {"entry_id": self.entry.entry_id, "slot": self._slots[entity_id], "entity_id": entity_id, "key": key, "label": self.label(key)},
        )

    @callback
    def refresh(self) -> None:
        """Read the printer state, register new items and deduct a finished job."""
        states = self.hass.states
        slots: dict[str, tuple[str | None, bool]] = {}
        seen: dict[str, dict] = {}
        for entity_id, slot in self._slots.items():
            if (state := states.get(entity_id)) is None:
                continue
            key, facts = slot_item(state.attributes, self.profiles) or (None, {})
            if key in self.aliases:
                # A merged profile: its grams are kept on the item it was merged into.
                slots[slot] = (self.aliases[key], bool(state.attributes.get("active")))
                continue
            if key:
                # Keep a profile name learnt earlier when the slot has none right now.
                seen[key] = {**{k: v for k, v in self.meta.get(key, {}).items() if k in ("profile", "brand")}, **facts}
            slots[slot] = (key, bool(state.attributes.get("active")))
        new = [key for key in seen if key not in self.items]
        renamed = False
        for key, facts in seen.items():
            changed = self._learn(key, facts)
            renamed |= changed and key in self.items
            self.items.setdefault(key, 0.0)
        if new:
            async_dispatcher_send(self.hass, self.signal_new, new)
        if new or renamed:
            self._save()
        if renamed:
            # Name and colour are part of the entities, reload to apply them.
            self.hass.config_entries.async_schedule_reload(self.entry.entry_id)
        slot_items = {slot: key for slot, (key, _) in slots.items()}
        if slot_items != self.slot_items:
            self.slot_items = slot_items
            async_dispatcher_send(self.hass, self.signal_slots)

        status = states.get(self._printer["print_status"])
        progress = states.get(self._printer["print_progress"])
        weight = states.get(self._printer["print_weight"])
        weights = {}
        if weight is not None:
            weights = {
                k: float(v)
                for k, v in weight.attributes.items()
                if k.startswith(("AMS", "External")) and isinstance(v, (int, float))
            }
        factor = 1 + self.option(CONF_WASTE) / 100
        usage = self.tracker.update(
            status.state if status else None,
            _number(progress.state) if progress else None,
            _number(weight.state) if weight else None,
            weights,
            slots,
            # Grams a spool that runs out can still give to the model; the waste comes from it too.
            {key: grams / factor for key, grams in self.items.items()},
        )
        if not self.tracker.active:
            self._checked = False
            self._stale = None
        elif not self._checked:
            # The new job's per-slot grams arrive a few seconds after it starts; until then the
            # sensor still holds the previous job's. Compare once, with grams written after the start.
            updated = weight.last_updated if weight is not None else None
            if self._stale is None:
                self._stale = updated
            elif weights and updated != self._stale:
                self._checked = True
                self.check_job(weights, factor)
        if usage:
            _LOGGER.info("Print ended, deducting %s (x%.2f waste)", usage, factor)
            for key, grams in usage.items():
                self.set(key, self.items.get(key, 0.0) - grams * factor)

    @callback
    def check_job(self, weights: dict[str, float], factor: float) -> None:
        """Warn when the job needs more of an item than its spools in the AMS hold."""
        short = shortages(weights, self.slot_items, self.loaded(), factor)
        notification_id = f"{DOMAIN}_shortage_{self.entry.entry_id}"
        if not short:
            persistent_notification.async_dismiss(self.hass, notification_id)
            return
        title, text = SHORTAGE_MESSAGE.get(self.hass.config.language, SHORTAGE_MESSAGE["en"])
        lines = [text.format(item=self.label(key), need=need, loaded=have) for key, (need, have) in short.items()]
        _LOGGER.warning("Not enough filament loaded: %s", short)
        persistent_notification.async_create(self.hass, "\n".join(lines), title, notification_id)
        self.hass.bus.async_fire(
            SHORTAGE_EVENT,
            {
                "entry_id": self.entry.entry_id,
                "title": title,
                "message": "\n".join(lines),
                "items": [
                    {
                        "item": key,
                        "label": self.label(key),
                        "needed": need,
                        "loaded": have,
                        "slots": [slot for slot, item in self.slot_items.items() if item == key],
                    }
                    for key, (need, have) in short.items()
                ],
            },
        )

    @callback
    def set(self, key: str, grams: float) -> None:
        old = self.items.get(key, 0.0)
        new = self.items[key] = round(max(0.0, grams), 1)
        self._save()
        async_dispatcher_send(self.hass, self.signal_update)
        low = self.option(CONF_LOW)
        if old >= low > new:
            title, text = LOW_MESSAGE.get(self.hass.config.language, LOW_MESSAGE["en"])
            persistent_notification.async_create(
                self.hass,
                text.format(item=self.label(key), grams=new, low=low),
                title,
                f"{DOMAIN}_{key}",
            )

    def label(self, key: str) -> str:
        return item_label(key, self.meta.get(key, {}), self.hass.config.language, self.brands)

    async def async_set_brands(self, brands: dict[str, str]) -> None:
        """Brand map (vendor -> shown brand); names are part of the entities, so the entry reloads."""
        self.brands = {k: v for k, v in brands.items() if k and v}
        await self._store.async_save(self._data())
        self.hass.config_entries.async_schedule_reload(self.entry.entry_id)

    async def async_merge(self, source: str, target: str) -> None:
        """Merge item source into target: grams and barcodes move, the source profile now counts as the target."""
        grams, codes = merge_plan(self.items, self.meta, source, target)
        self.items[target] = grams
        self.meta.setdefault(target, {}).update(codes)
        # Everything that pointed at the source follows it to the target.
        self.aliases = {k: (target if v == source else v) for k, v in self.aliases.items()}
        self.aliases[source] = target
        self.remove_item(source)
        await self._store.async_save(self._data())
        self.hass.config_entries.async_schedule_reload(self.entry.entry_id)

    async def async_rename_item(self, key: str, name: str) -> None:
        """Name typed by the user; empty goes back to the name from the printer."""
        meta = self.meta.setdefault(key, {})
        meta.pop("name", None)
        if name:
            meta["name"] = name
        # Saved right away: the caller reloads the entry, which reads the store again.
        await self._store.async_save(self._data())

    @callback
    def set_swatch(self, key: str, color: str) -> None:
        """Colour of the dot picked by the user ('RRGGBB'); empty goes back to the printer's."""
        meta = self.meta.setdefault(key, {})
        meta.pop("swatch", None)
        if color:
            meta["swatch"] = color
        self._save()
        async_dispatcher_send(self.hass, self.signal_update)

    @callback
    def remove_item(self, key: str) -> None:
        self.items.pop(key, None)
        self.meta.pop(key, None)
        # Profiles merged into this item become items of their own again.
        self.aliases = {k: v for k, v in self.aliases.items() if v != key}
        self._save()
        ent_reg = er.async_get(self.hass)
        prefix = f"{self.entry.entry_id}_{key}_"
        for entity in er.async_entries_for_config_entry(ent_reg, self.entry.entry_id):
            if entity.unique_id.startswith(prefix):
                ent_reg.async_remove(entity.entity_id)

    @callback
    def add_spool(self, key: str) -> None:
        self.set(key, self.items.get(key, 0.0) + self.option(CONF_SPOOL))

    @callback
    def assign_barcode(self, key: str, code: str, field: str = "barcodes") -> None:
        """Remember that the barcode (field='tags': NFC tag) means this item (a code belongs to one item only)."""
        self.forget_barcode(code, field)
        self.meta.setdefault(key, {}).setdefault(field, []).append(code)
        self._save()

    @callback
    def forget_barcode(self, code: str, field: str = "barcodes") -> None:
        for meta in self.meta.values():
            if code in meta.get(field, ()):
                meta[field].remove(code)
        self._save()

    def _save(self) -> None:
        self._store.async_delay_save(self._data, 5)

    def _data(self) -> dict:
        return {"schema": SCHEMA, "items": self.items, "meta": self.meta, "brands": self.brands, "aliases": self.aliases}


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    stock = Stock(hass, entry)
    stock.discover()
    await stock.async_load()
    await stock.async_load_profiles()
    entry.runtime_data = stock
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    stock.start()
    await async_setup_panel(hass)
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
