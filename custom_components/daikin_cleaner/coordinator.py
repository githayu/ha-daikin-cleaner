"""状態の定期的な読み取り"""

from __future__ import annotations

import asyncio
import logging

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import DaikinCleanerApi, DaikinCleanerAuthError, DaikinCleanerError
from .const import DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

# 操作が状態に出るまで読み直す回数と間隔 (秒)
REFLECT_ATTEMPTS = 5
REFLECT_INTERVAL = 1


class DaikinCleanerCoordinator(DataUpdateCoordinator[dict[str, str]]):
    """LAN から読み、LAN で読めないときはクラウドから読む"""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: DaikinCleanerApi) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.api = api
        self._control_lock = asyncio.Lock()

    async def _read(self) -> dict[str, str]:
        """LAN から読み、読めないときはクラウドから読む"""
        try:
            return await self.api.lan_unit_info()
        except (aiohttp.ClientError, TimeoutError, DaikinCleanerError) as err:
            _LOGGER.debug("LAN の読み取りに失敗したのでクラウドから読む: %s", err)

        return await self.api.cloud_unit_info()

    async def _async_update_data(self) -> dict[str, str]:
        try:
            return await self._read()
        except DaikinCleanerAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except DaikinCleanerError as err:
            raise UpdateFailed(str(err)) from err

    async def async_set_control(self, **changes: str) -> None:
        """読み直した運転の値に changes を重ねて送り、状態に出るまで待つ"""
        async with self._control_lock:
            try:
                await self._send(changes)
            except DaikinCleanerAuthError:
                # LAN で読めている間は定期の読み取りが認証の失敗に気付かないので、ここから入れ直しを始める
                self.config_entry.async_start_reauth(self.hass)

                raise

    async def _send(self, changes: dict[str, str]) -> None:
        current = await self._read()
        missing = [key for key in ("pow", "mode", "airvol", "humd") if key not in current]

        if missing:
            raise DaikinCleanerError(f"運転の値を読めません: {', '.join(missing)}")

        values = {key: current[key] for key in ("pow", "mode", "airvol", "humd")} | changes

        await self.api.set_control(values)

        for _ in range(REFLECT_ATTEMPTS):
            await asyncio.sleep(REFLECT_INTERVAL)

            latest = await self._read()

            self.async_set_updated_data(latest)

            if all(latest.get(key) == value for key, value in changes.items()):
                return
