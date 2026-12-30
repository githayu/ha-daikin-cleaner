"""ダイキン空気清浄機 (MCK70Y) の統合

状態は LAN から読み、操作はダイキンのクラウドから送る。
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import DaikinCleanerApi
from .const import (
    CONF_API_HOST,
    CONF_CLIENT_ID,
    CONF_CLIENT_SECRET,
    CONF_PORT,
    CONF_REFRESH_TOKEN,
    CONF_TERMINAL_ID,
    CONF_TOKEN_URL,
    CONF_USERINFO_URL,
    DEFAULT_API_HOST,
    DEFAULT_TOKEN_URL,
    DEFAULT_USERINFO_URL,
)
from .coordinator import DaikinCleanerCoordinator

PLATFORMS = [Platform.FAN, Platform.SELECT, Platform.SENSOR]

type DaikinCleanerConfigEntry = ConfigEntry[DaikinCleanerCoordinator]


def build_api(hass: HomeAssistant, data: dict, on_refresh_token=None) -> DaikinCleanerApi:
    """設定の値から API を作る"""
    return DaikinCleanerApi(
        async_get_clientsession(hass),
        host=data[CONF_HOST],
        client_id=data[CONF_CLIENT_ID],
        client_secret=data[CONF_CLIENT_SECRET],
        refresh_token=data[CONF_REFRESH_TOKEN],
        terminal_id=data[CONF_TERMINAL_ID],
        port=data[CONF_PORT],
        api_host=data.get(CONF_API_HOST, DEFAULT_API_HOST),
        token_url=data.get(CONF_TOKEN_URL, DEFAULT_TOKEN_URL),
        userinfo_url=data.get(CONF_USERINFO_URL, DEFAULT_USERINFO_URL),
        on_refresh_token=on_refresh_token,
    )


async def async_setup_entry(hass: HomeAssistant, entry: DaikinCleanerConfigEntry) -> bool:
    """設定の項目から読み込む"""

    async def save_refresh_token(token: str) -> None:
        # refresh_token が新しくなったら設定の項目に残し、再起動のあとも使えるようにする
        hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_REFRESH_TOKEN: token})

    api = build_api(hass, dict(entry.data), save_refresh_token)
    coordinator = DaikinCleanerCoordinator(hass, entry, api)

    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: DaikinCleanerConfigEntry) -> bool:
    """設定の項目を外す"""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
