"""センサーと本体の状態"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import DaikinCleanerConfigEntry
from .coordinator import DaikinCleanerCoordinator
from .entity import DaikinCleanerEntity


def level(raw: str) -> int:
    """0 始まりの段階を、アプリと同じ 1 始まりにする"""
    return int(raw) + 1


@dataclass(frozen=True, kw_only=True)
class DaikinCleanerSensorDescription(SensorEntityDescription):
    """センサーの定義"""

    object_id: str
    convert: Callable[[str], str | int | float] = str


SENSORS: tuple[DaikinCleanerSensorDescription, ...] = (
    DaikinCleanerSensorDescription(
        key="htemp",
        object_id="sensor.air_purifier_temperature",
        name="室温",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        convert=float,
    ),
    DaikinCleanerSensorDescription(
        key="hhum",
        object_id="sensor.air_purifier_humidity",
        name="湿度",
        device_class=SensorDeviceClass.HUMIDITY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        convert=int,
    ),
    DaikinCleanerSensorDescription(
        key="pm25",
        object_id="sensor.air_purifier_pm25_level",
        name="PM2.5 レベル",
        state_class=SensorStateClass.MEASUREMENT,
        convert=level,
    ),
    DaikinCleanerSensorDescription(
        key="dust",
        object_id="sensor.air_purifier_dust_level",
        name="ほこり レベル",
        state_class=SensorStateClass.MEASUREMENT,
        convert=level,
    ),
    DaikinCleanerSensorDescription(
        key="odor",
        object_id="sensor.air_purifier_odor_level",
        name="ニオイ レベル",
        state_class=SensorStateClass.MEASUREMENT,
        convert=level,
    ),
    DaikinCleanerSensorDescription(
        key="filter",
        object_id="sensor.air_purifier_filter",
        name="フィルター",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    DaikinCleanerSensorDescription(
        key="water_supply",
        object_id="sensor.air_purifier_water_supply",
        name="給水",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    DaikinCleanerSensorDescription(
        key="unit_err",
        object_id="sensor.air_purifier_error",
        name="エラーコード",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DaikinCleanerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """センサーを足す"""
    async_add_entities(DaikinCleanerSensor(entry.runtime_data, desc) for desc in SENSORS)


class DaikinCleanerSensor(DaikinCleanerEntity, SensorEntity):
    """読み取った値を 1 つ出す"""

    entity_description: DaikinCleanerSensorDescription

    def __init__(
        self, coordinator: DaikinCleanerCoordinator, description: DaikinCleanerSensorDescription
    ) -> None:
        super().__init__(coordinator, description.key, description.object_id)

        self.entity_description = description

    @property
    def native_value(self) -> str | int | float | None:
        raw = self.value(self.entity_description.key)

        if raw is None or raw in ("", "-"):
            return None

        try:
            return self.entity_description.convert(raw)
        except ValueError:
            return None
