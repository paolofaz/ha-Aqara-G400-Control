"""Account configuration and astronomical offsets."""
import uuid
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType
from homeassistant.helpers import entity_registry as er
from homeassistant.components.button import ButtonDeviceClass
from .api import AqaraClient, AqaraError, AqaraAPIError
from .const import DOMAIN, LOGIN_AUTH_CODES


class G400ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self.account = {}
        self.devices = {}
        self.reauth_entry = None

    @staticmethod
    def async_get_options_flow(config_entry):
        return G400OptionsFlow()

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            phone = (self.reauth_entry.data["phone_id"] if self.reauth_entry
                     else str(uuid.uuid4()).upper())
            api = AqaraClient(async_get_clientsession(self.hass), phone)
            email = user_input["email"].strip()
            password = user_input["password"]
            try:
                await api.login(email, password)
                devices = await api.devices()
            except AqaraAPIError as err:
                errors["base"] = ("invalid_auth" if err.code in LOGIN_AUTH_CODES
                                  else "cannot_connect")
            except AqaraError:
                errors["base"] = "cannot_connect"
            else:
                self.account = {"email": email, "password": password, "phone_id": phone}
                self.devices = {d["did"]: d for d in devices}
                if self.reauth_entry:
                    if self.reauth_entry.data["did"] not in self.devices:
                        errors["base"] = "device_missing"
                    else:
                        return self.async_update_reload_and_abort(
                            self.reauth_entry, data_updates={**self.account,
                                "firmware": self.devices[self.reauth_entry.data["did"]].get("firmwareVersion")
                                or self.reauth_entry.data.get("firmware")})
                elif not devices:
                    errors["base"] = "no_devices"
                elif len(devices) == 1:
                    return await self._finish(devices[0]["did"])
                else:
                    return await self.async_step_device()
        return self.async_show_form(step_id="user", data_schema=vol.Schema({
            vol.Required("email", default=self.reauth_entry.data["email"]
                         if self.reauth_entry else ""): str,
            vol.Required("password"): TextSelector(
                TextSelectorConfig(type=TextSelectorType.PASSWORD)),
        }), errors=errors)

    async def async_step_device(self, user_input=None):
        if user_input is not None:
            return await self._finish(user_input["did"])
        return self.async_show_form(step_id="device", data_schema=vol.Schema({
            vol.Required("did"): vol.In({
                did: f"{d.get('deviceName') or 'G400'} ({did[-6:]})"
                for did, d in self.devices.items()
            })
        }))

    async def _finish(self, did):
        device = self.devices[did]
        await self.async_set_unique_id(did)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=device.get("deviceName") or "Aqara G400",
            data={**self.account, "did": did, "firmware": device.get("firmwareVersion")})

    async def async_step_reauth(self, entry_data):
        self.reauth_entry = self._get_reauth_entry()
        return await self.async_step_user()


class G400OptionsFlow(config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        registry = er.async_get(self.hass)
        # Store the ONVIF unique ID, not the entity ID, so renames are safe.
        choices = {"": "—"}
        for entity in registry.entities.values():
            if (entity.platform == "onvif" and entity.domain == "button"
                    and (entity.device_class or entity.original_device_class) == ButtonDeviceClass.RESTART
                    and not entity.disabled):
                choices[entity.unique_id] = entity.name or entity.original_name or entity.entity_id
                choices[entity.unique_id] += f" ({entity.entity_id})"
        errors = {}
        if user_input is not None:
            if user_input.get("onvif_restart", "") not in choices:
                errors["onvif_restart"] = "invalid_restart"
            else:
                return self.async_create_entry(title="", data=user_input)
        schema = {
            vol.Required(key, default=self.config_entry.options.get(key, 0)):
                vol.All(vol.Coerce(int), vol.Range(min=-120, max=120))
            for key in ("sunrise_offset", "sunset_offset")
        }
        selected = self.config_entry.options.get("onvif_restart", "")
        schema[vol.Required("onvif_restart", default=selected if selected in choices else "")] = vol.In(choices)
        return self.async_show_form(step_id="init", data_schema=vol.Schema(schema), errors=errors)
