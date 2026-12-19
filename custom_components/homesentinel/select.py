"""Mode control for automations."""

from typing import ClassVar

from homeassistant.components.select import SelectEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .store import MODES


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Mode(entry.runtime_data)])


class Mode(CoordinatorEntity, SelectEntity):
    _attr_name = "HomeSentinel"
    _attr_unique_id = "homesentinel_mode"
    _attr_options: ClassVar[list[str]] = list(MODES)
    _attr_translation_key = "mode"
    _attr_icon = "homesentinel:beacon"

    @property
    def current_option(self):
        return self.coordinator.data["mode"]

    async def async_select_option(self, option):
        await self.coordinator.control("mode", option)
