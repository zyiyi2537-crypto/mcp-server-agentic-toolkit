"""WeChat Official Account template message notifier."""

import json
import logging
import time
from typing import Any

import httpx

logger = logging.getLogger(__name__)

_TOKEN_URL = "https://api.weixin.qq.com/cgi-bin/token"
_TEMPLATE_URL = "https://api.weixin.qq.com/cgi-bin/message/template/send"


class WeChatNotifier:
    """Sends template messages via WeChat Official Account API."""

    def __init__(self, app_id: str, app_secret: str, template_id: str, user_openid: str):
        self._app_id = app_id
        self._app_secret = app_secret
        self._template_id = template_id
        self._user_openid = user_openid

        self._access_token: str = ""
        self._token_expires_at: float = 0

    @property
    def configured(self) -> bool:
        """Check if all required credentials are set."""
        return all([
            self._app_id,
            self._app_secret,
            self._template_id,
            self._user_openid,
        ])

    async def _refresh_token(self) -> str:
        """Fetch a new access_token from WeChat API."""
        async with httpx.AsyncClient() as client:
            resp = await client.get(_TOKEN_URL, params={
                "grant_type": "client_credential",
                "appid": self._app_id,
                "secret": self._app_secret,
            })
            data = resp.json()

        if "access_token" not in data:
            raise RuntimeError(f"WeChat token error: {data}")

        self._access_token = data["access_token"]
        self._token_expires_at = time.time() + data.get("expires_in", 7200) - 300
        logger.info("WeChat access_token refreshed")
        return self._access_token

    async def _get_token(self) -> str:
        """Return a valid access_token, refreshing if expired."""
        if not self._access_token or time.time() >= self._token_expires_at:
            await self._refresh_token()
        return self._access_token

    async def send(self, title: str, content: str, **extra_fields: Any) -> dict:
        """Send a template message.

        The template should have at least {{first.DATA}} and {{remark.DATA}}.
        extra_fields are mapped to {{key.DATA}} pairs.

        Returns the WeChat API response dict.
        """
        if not self.configured:
            raise RuntimeError("WeChat notifier not configured. Set wechat.* in config.yaml")

        token = await self._get_token()

        data = {
            "first": {"value": title, "color": "#173177"},
        }
        for key, value in extra_fields.items():
            data[key] = {"value": str(value), "color": "#173177"}
        data["remark"] = {"value": content, "color": "#173177"}

        payload = {
            "touser": self._user_openid,
            "template_id": self._template_id,
            "data": data,
        }

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{_TEMPLATE_URL}?access_token={token}",
                json=payload,
            )
            result = resp.json()

        if result.get("errcode", 0) != 0:
            logger.error("WeChat send failed: %s", result)
            raise RuntimeError(f"WeChat send failed: {result}")

        logger.info("WeChat message sent: %s", result)
        return result

    async def notify(self, title: str, content: str, **extra_fields: Any) -> str:
        """High-level notify method for scheduler callbacks."""
        try:
            result = await self.send(title, content, **extra_fields)
            return f"WeChat notification sent. MsgID: {result.get('msgid', 'N/A')}"
        except Exception as e:
            return f"WeChat notification failed: {e}"
