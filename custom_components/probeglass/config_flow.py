"""Config flow: the address of ProbeGlass and a read-only key."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any

import voluptuous as vol
from yarl import URL

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_API_KEY, CONF_URL, CONF_VERIFY_SSL
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import ProbeGlassAuthError, ProbeGlassClient, ProbeGlassConnectionError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_URL): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
        vol.Required(CONF_API_KEY): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
        vol.Optional(CONF_VERIFY_SSL, default=True): bool,
    }
)
KEY_SCHEMA = vol.Schema(
    {vol.Required(CONF_API_KEY): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))}
)


def normalize_url(url: str) -> str:
    """Return the address without a trailing slash, with a scheme."""
    url = url.strip()
    if "://" not in url:
        url = f"http://{url}"
    parsed = URL(url)
    if not parsed.host:
        raise ValueError("no host")
    return str(parsed).rstrip("/")


class ProbeGlassConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for ProbeGlass."""

    VERSION = 1

    async def _validate(self, url: str, api_key: str, verify_ssl: bool) -> tuple[dict[str, str], str | None]:
        """Try the address and the key; return errors and the server version."""
        client = ProbeGlassClient(
            async_get_clientsession(self.hass, verify_ssl=verify_ssl), url, api_key, verify_ssl
        )
        try:
            info = await client.version()
            await client.summary()
        except ProbeGlassAuthError:
            return {"base": "invalid_auth"}, None
        except ProbeGlassConnectionError as err:
            _LOGGER.debug("ProbeGlass at %s is not reachable: %s", url, err)
            return {"base": "cannot_connect"}, None
        except Exception:
            _LOGGER.exception("Unexpected error while checking ProbeGlass")
            return {"base": "unknown"}, None
        return {}, info.get("version")

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The first and only step: address, key, certificate check."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                url = normalize_url(user_input[CONF_URL])
            except ValueError:
                errors[CONF_URL] = "invalid_url"
            else:
                await self.async_set_unique_id(url.lower())
                self._abort_if_unique_id_configured()
                api_key = user_input[CONF_API_KEY].strip()
                errors, _version = await self._validate(url, api_key, user_input[CONF_VERIFY_SSL])
                if not errors:
                    return self.async_create_entry(
                        title=URL(url).host or "ProbeGlass",
                        data={
                            CONF_URL: url,
                            CONF_API_KEY: api_key,
                            CONF_VERIFY_SSL: user_input[CONF_VERIFY_SSL],
                        },
                    )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """The key stopped working, most likely because it was revoked."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for a new key."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            api_key = user_input[CONF_API_KEY].strip()
            errors, _version = await self._validate(
                entry.data[CONF_URL], api_key, entry.data.get(CONF_VERIFY_SSL, True)
            )
            if not errors:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_API_KEY: api_key})
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=KEY_SCHEMA,
            errors=errors,
            description_placeholders={"url": entry.data[CONF_URL]},
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Change the address, the key or the certificate check."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                url = normalize_url(user_input[CONF_URL])
            except ValueError:
                errors[CONF_URL] = "invalid_url"
            else:
                # The address may change (a new IP, a proxy in front), but it
                # must not become the address of another entry.
                for other in self._async_current_entries(include_ignore=False):
                    if other.entry_id != entry.entry_id and other.unique_id == url.lower():
                        return self.async_abort(reason="already_configured")
                api_key = user_input[CONF_API_KEY].strip()
                errors, _version = await self._validate(url, api_key, user_input[CONF_VERIFY_SSL])
                if not errors:
                    return self.async_update_reload_and_abort(
                        entry,
                        unique_id=url.lower(),
                        data_updates={
                            CONF_URL: url,
                            CONF_API_KEY: api_key,
                            CONF_VERIFY_SSL: user_input[CONF_VERIFY_SSL],
                        },
                    )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, user_input or dict(entry.data)),
            errors=errors,
        )
