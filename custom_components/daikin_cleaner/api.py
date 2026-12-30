"""ダイキン空気清浄機の LAN とクラウドの呼び出し

LAN (http://<host>/) は読み取りだけ。操作はダイキンのクラウド (非公開 API) で送る。
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
import logging
import time
from typing import Any
from urllib.parse import unquote

import aiohttp

_LOGGER = logging.getLogger(__name__)

TIMEOUT = aiohttp.ClientTimeout(total=15)
LAN_TIMEOUT = aiohttp.ClientTimeout(total=5)
# 期限のこの秒数前にアクセストークンを更新する
TOKEN_MARGIN = 300


class DaikinCleanerError(Exception):
    """呼び出しの失敗"""


class DaikinCleanerAuthError(DaikinCleanerError):
    """トークンの更新の失敗 (refresh_token が無効など)"""


def parse_kv(text: str) -> dict[str, str]:
    """key=value をコンマでつないだ応答を辞書にする。入れ子の値は URL デコードして展開する"""
    result: dict[str, str] = {}

    for part in text.strip().split(","):
        if "=" not in part:
            continue

        key, value = part.split("=", 1)

        if "%3d" in value.lower():
            for inner in unquote(value).split(","):
                if "=" in inner:
                    inner_key, inner_value = inner.split("=", 1)
                    result[inner_key] = inner_value
        else:
            result[key] = value

    return result


class DaikinCleanerApi:
    """LAN の読み取りとクラウドの読み書き"""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        *,
        host: str,
        client_id: str,
        client_secret: str,
        refresh_token: str,
        terminal_id: str,
        port: str,
        api_host: str,
        token_url: str,
        userinfo_url: str,
        on_refresh_token: Callable[[str], Awaitable[None]] | None = None,
    ) -> None:
        self._session = session
        self.host = host
        self._client_id = client_id
        self._client_secret = client_secret
        self._refresh_token = refresh_token
        self._terminal_id = terminal_id
        self._port = port
        self._api_host = api_host.rstrip("/")
        self._token_url = token_url
        self._userinfo_url = userinfo_url
        self._on_refresh_token = on_refresh_token

        self._access_token: str | None = None
        self._expires_at = 0.0
        self._device_id: str | None = None
        self._device_password: str | None = None
        self._lock = asyncio.Lock()

    async def lan_unit_info(self) -> dict[str, str]:
        """LAN から運転・センサー・本体の状態・設定を読む"""
        url = f"http://{self.host}/cleaner/get_unit_info"

        async with self._session.get(url, timeout=LAN_TIMEOUT) as resp:
            text = await resp.text()

        return self._check(text, "LAN get_unit_info")

    async def cloud_unit_info(self) -> dict[str, str]:
        """クラウドから運転・センサー・本体の状態・設定を読む"""
        text = await self._cloud_get("/cleaner/get_unit_info", {})

        return self._check(text, "cloud get_unit_info")

    async def set_control(self, values: dict[str, str]) -> None:
        """クラウドから運転を変える。values は pow・mode・airvol・humd の 4 つ"""
        params = {"terminalid": self._terminal_id, **values}
        text = await self._cloud_get("/cleaner/set_control_info", params)

        if text.strip() != "ret=OK":
            raise DaikinCleanerError(f"set_control_info: {text.strip()[:80]}")

    async def validate(self) -> None:
        """トークンの更新と機器の資格の取得が通るかを確かめる"""
        await self._ensure_credentials()

    def _check(self, text: str, label: str) -> dict[str, str]:
        data = parse_kv(text)

        if data.get("ret") != "OK":
            raise DaikinCleanerError(f"{label}: {text.strip()[:80]}")

        return data

    async def _cloud_get(self, path: str, params: dict[str, str], retried: bool = False) -> str:
        await self._ensure_credentials()

        query = {"id": self._device_id, "spw": self._device_password, "port": self._port, **params}
        headers = {"authorization": self._access_token or ""}

        try:
            async with self._session.get(
                f"{self._api_host}{path}", params=query, headers=headers, timeout=TIMEOUT
            ) as resp:
                text = await resp.text()
                status = resp.status
        except (aiohttp.ClientError, TimeoutError) as err:
            # 例外の文には id・spw・terminalid の入った URL が含まれることがあるので、種類だけを出す
            raise DaikinCleanerError(f"{path}: {type(err).__name__}") from None

        if status in (401, 403) and not retried:
            # トークンか機器の資格が切れたので、取り直して 1 回だけやり直す
            self._access_token = None
            self._device_id = None

            return await self._cloud_get(path, params, retried=True)

        if status != 200:
            raise DaikinCleanerError(f"{path}: HTTP {status}")

        return text

    async def _ensure_credentials(self) -> None:
        async with self._lock:
            if self._access_token is None or time.time() > self._expires_at - TOKEN_MARGIN:
                await self._refresh()

            if self._device_id is None:
                await self._userinfo()

    async def _refresh(self) -> None:
        data = {
            "grant_type": "refresh_token",
            "client_id": self._client_id,
            "client_secret": self._client_secret,
            "refresh_token": self._refresh_token,
        }

        try:
            async with self._session.post(self._token_url, data=data, timeout=TIMEOUT) as resp:
                status = resp.status
                body: dict[str, Any] = await resp.json(content_type=None) if status == 200 else {}
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise DaikinCleanerError(f"token: {type(err).__name__}") from None

        if status in (400, 401):
            raise DaikinCleanerAuthError(f"token: HTTP {status}")

        if status != 200 or "access_token" not in body:
            raise DaikinCleanerError(f"token: HTTP {status}")

        self._access_token = body["access_token"]
        self._expires_at = time.time() + int(body.get("expires_in", 3600))

        new_refresh = body.get("refresh_token")

        if new_refresh and new_refresh != self._refresh_token:
            self._refresh_token = new_refresh

            if self._on_refresh_token:
                await self._on_refresh_token(new_refresh)

    async def _userinfo(self) -> None:
        try:
            async with self._session.get(
                self._userinfo_url, params={"access_token": self._access_token}, timeout=TIMEOUT
            ) as resp:
                status = resp.status
                body: dict[str, Any] = await resp.json(content_type=None) if status == 200 else {}
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            # 例外の文には access_token の入った URL が含まれることがあるので、種類だけを出す
            raise DaikinCleanerError(f"userinfo: {type(err).__name__}") from None

        if not body.get("l_user_id") or not body.get("l_password"):
            raise DaikinCleanerError(f"userinfo: HTTP {status}")

        self._device_id = body["l_user_id"]
        self._device_password = body["l_password"]
