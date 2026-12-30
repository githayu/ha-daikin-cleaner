"""共通のエンティティ"""

from __future__ import annotations

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import DaikinCleanerError
from .const import DOMAIN
from .coordinator import DaikinCleanerCoordinator


class DaikinCleanerEntity(CoordinatorEntity[DaikinCleanerCoordinator]):
    """空気清浄機のエンティティの土台"""

    _attr_has_entity_name = True

    def __init__(self, coordinator: DaikinCleanerCoordinator, key: str, object_id: str) -> None:
        super().__init__(coordinator)

        entry = coordinator.config_entry

        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self.entity_id = object_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id or entry.entry_id)},
            name="空気清浄機",
            manufacturer="ダイキン",
            model="MCK70Y-W",
        )

    def value(self, key: str) -> str | None:
        """読み取った値を返す"""
        return (self.coordinator.data or {}).get(key)

    async def send(self, **changes: str) -> None:
        """運転を変える。失敗は Home Assistant の画面に出す"""
        try:
            await self.coordinator.async_set_control(**changes)
        except DaikinCleanerError as err:
            raise HomeAssistantError(f"空気清浄機の操作に失敗しました: {err}") from err
