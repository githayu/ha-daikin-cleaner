"""電源と運転モード"""

from __future__ import annotations

from typing import Any

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import DaikinCleanerConfigEntry
from .const import MODES
from .entity import DaikinCleanerEntity

MODE_BY_NAME = {name: value for value, name in MODES.items()}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DaikinCleanerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """ファンを足す"""
    async_add_entities([DaikinCleanerFan(entry.runtime_data, "fan", "fan.air_purifier")])


class DaikinCleanerFan(DaikinCleanerEntity, FanEntity):
    """空気清浄機の電源と運転モード"""

    _attr_name = None
    _attr_preset_modes = list(MODES.values())
    _attr_supported_features = (
        FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF | FanEntityFeature.PRESET_MODE
    )

    @property
    def is_on(self) -> bool | None:
        pow_ = self.value("pow")

        return None if pow_ is None else pow_ == "1"

    @property
    def preset_mode(self) -> str | None:
        return MODES.get(self.value("mode") or "")

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        changes = {"pow": "1"}

        if preset_mode is not None:
            changes["mode"] = MODE_BY_NAME[preset_mode]

        await self.send(**changes)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.send(pow="0")

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        await self.send(pow="1", mode=MODE_BY_NAME[preset_mode])
