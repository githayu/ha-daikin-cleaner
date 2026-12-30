"""設定の流れ"""

from __future__ import annotations

from collections.abc import Mapping
import hashlib
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST

from .api import DaikinCleanerAuthError, DaikinCleanerError
from .const import (
    CONF_CLIENT_ID,
    CONF_CLIENT_SECRET,
    CONF_PORT,
    CONF_REFRESH_TOKEN,
    CONF_TERMINAL_ID,
    DEFAULT_PORT,
    DOMAIN,
)

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_CLIENT_ID): str,
        vol.Required(CONF_CLIENT_SECRET): str,
        vol.Required(CONF_REFRESH_TOKEN): str,
        vol.Required(CONF_TERMINAL_ID): str,
        vol.Required(CONF_PORT, default=DEFAULT_PORT): str,
    }
)

REAUTH_SCHEMA = vol.Schema({vol.Required(CONF_REFRESH_TOKEN): str})


class DaikinCleanerConfigFlow(ConfigFlow, domain=DOMAIN):
    """ダイキン空気清浄機の設定"""

    VERSION = 1

    async def _validate(self, data: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
        """トークンの更新が通るかを確かめる。更新された refresh_token を data に入れて返す"""
        from . import build_api

        latest: dict[str, str] = {}

        async def keep(token: str) -> None:
            latest[CONF_REFRESH_TOKEN] = token

        api = build_api(self.hass, data, keep)

        try:
            await api.validate()
        except DaikinCleanerAuthError:
            return data, "invalid_auth"
        except DaikinCleanerError:
            return data, "cannot_connect"

        return {**data, **latest}, None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """値を受け取って確かめる"""
        errors: dict[str, str] = {}

        if user_input is not None:
            unique = hashlib.sha256(user_input[CONF_TERMINAL_ID].encode()).hexdigest()[:16]

            await self.async_set_unique_id(unique)
            self._abort_if_unique_id_configured()

            data, error = await self._validate(user_input)

            if error is None:
                return self.async_create_entry(title="空気清浄機", data=data)

            errors["base"] = error

        return self.async_show_form(step_id="user", data_schema=USER_SCHEMA, errors=errors)

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """refresh_token が無効になったときに入れ直す"""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """新しい refresh_token を受け取る"""
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()

        if user_input is not None:
            data, error = await self._validate({**entry.data, **user_input})

            if error is None:
                return self.async_update_reload_and_abort(entry, data=data)

            errors["base"] = error

        return self.async_show_form(step_id="reauth_confirm", data_schema=REAUTH_SCHEMA, errors=errors)
