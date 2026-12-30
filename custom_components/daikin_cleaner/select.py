"""風量と加湿"""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import DaikinCleanerConfigEntry
from .const import FAN_SPEEDS, HUMIDITY_LEVELS
from .coordinator import DaikinCleanerCoordinator
from .entity import DaikinCleanerEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DaikinCleanerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """選択肢を足す"""
    coordinator = entry.runtime_data

    async_add_entities(
        [
            DaikinCleanerSelect(
                coordinator, "airvol", "select.air_purifier_fan_speed", "風量", FAN_SPEEDS
            ),
            DaikinCleanerSelect(
                coordinator, "humd", "select.air_purifier_humidification", "加湿", HUMIDITY_LEVELS
            ),
        ]
    )


class DaikinCleanerSelect(DaikinCleanerEntity, SelectEntity):
    """運転の値を 1 つ選ぶ"""

    def __init__(
        self,
        coordinator: DaikinCleanerCoordinator,
        key: str,
        object_id: str,
        name: str,
        choices: dict[str, str],
    ) -> None:
        super().__init__(coordinator, key, object_id)

        self._key = key
        self._choices = choices
        self._by_name = {label: value for value, label in choices.items()}
        self._attr_name = name
        self._attr_options = list(choices.values())

    @property
    def current_option(self) -> str | None:
        return self._choices.get(self.value(self._key) or "")

    async def async_select_option(self, option: str) -> None:
        await self.send(**{self._key: self._by_name[option]})
