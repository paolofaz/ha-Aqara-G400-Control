"""Async client for the undocumented Aqara EU RPC; no push subscriptions."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import time
import uuid
from dataclasses import dataclass

import aiohttp
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding

SERVER = "https://rpc-ger.aqara.com"
PREFIX = "/app/v1.0/lumi"
# Published mobile-client signing parameters, not user credentials.
APP_ID = "7be1984f0556276133336839"
APP_KEY = "Jddz01kIORDYrBzqGYgpUXKBnIHfW8E3"
MODEL = "lumi.camera.agl013"
LED_RID = "14.21.85"
PUBLIC_KEY = b"""-----BEGIN PUBLIC KEY-----
MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQCG46slB57013JJs4Vvj5cVyMpR
9b+B2F+YJU6qhBEYbiEmIdWpFPpOuBikDs2FcPS19MiWq1IrmxJtkICGurqImRUt
4lP688IWlEmqHfSxSRf2+aH0cH8VWZ2OaZn5DWSIHIPBF2kxM71q8stmoYiV0oZs
rZzBHsMuBwA4LQdxBwIDAQAB
-----END PUBLIC KEY-----"""


class AqaraError(Exception):
    """Sanitized API failure."""


class AqaraAPIError(AqaraError):
    def __init__(self, code):
        self.code = str(code)
        super().__init__(f"Aqara API rejected request (code {self.code})")


class AqaraClient:
    def __init__(self, session, phone_id=None):
        self.session = session
        self.phone_id = phone_id or str(uuid.uuid4()).upper()
        self.token = None
        self.user_id = None
        self._lock = asyncio.Lock()

    @staticmethod
    def encrypt_password(password):
        key = serialization.load_pem_public_key(PUBLIC_KEY)
        digest = hashlib.md5(password.encode()).hexdigest().encode()
        return base64.b64encode(key.encrypt(digest, padding.PKCS1v15())).decode()

    async def _request(self, path, *, body=None, query="", authenticated=True):
        if authenticated and not self.token:
            raise AqaraError("Not authenticated")
        payload = json.dumps(body) if body is not None else ""
        nonce = hashlib.md5(str(uuid.uuid4()).encode()).hexdigest()
        timestamp = str(round(time.time() * 1000))
        token = self.token if authenticated else None
        source = f"Appid={APP_ID}&Nonce={nonce}&Time={timestamp}"
        if token:
            source += f"&Token={token}"
        source += f"&{payload if body is not None else query}&{APP_KEY}"
        headers = {
            "Appid": APP_ID, "Area": "EU", "Nonce": nonce,
            "Time": timestamp, "Sign": hashlib.md5(source.encode()).hexdigest(),
            "Content-Type": "application/json", "App-Version": "6.1.6",
            "Sys-Type": "1", "Lang": "en", "PhoneId": self.phone_id,
            "Phone-Model": "Home Assistant##Server", "User-Agent": "okhttp/4.12.0",
        }
        if token:
            headers["Token"] = token
            headers["Userid"] = self.user_id
        url = SERVER + PREFIX + path + (f"?{query}" if query else "")
        try:
            async with self._lock:
                async with self.session.request(
                    "POST" if body is not None else "GET", url, headers=headers,
                    data=payload if body is not None else None,
                    timeout=aiohttp.ClientTimeout(total=30), allow_redirects=False,
                ) as response:
                    if response.status != 200:
                        raise AqaraError(f"HTTP {response.status}")
                    result = await response.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
            raise AqaraError("Cloud request failed or invalid response") from None
        if not isinstance(result, dict):
            raise AqaraError("Unexpected response format")
        if str(result.get("code")) != "0":
            raise AqaraAPIError(result.get("code"))
        return result.get("result")

    async def login(self, email, password):
        encrypted = await asyncio.to_thread(self.encrypt_password, password)
        result = await self._request("/user/login", authenticated=False, body={
            "account": email, "encryptType": 2, "password": encrypted,
        })
        if not isinstance(result, dict) or not result.get("token") or not result.get("userId"):
            raise AqaraError("Login response missing credentials")
        self.token = result["token"]
        self.user_id = result["userId"]

    async def devices(self):
        result = await self._request("/app/position/device/query", query="size=300&startIndex=0")
        if not isinstance(result, dict) or not isinstance(result.get("devices"), list):
            raise AqaraError("Unexpected device list")
        return [d for d in result["devices"] if isinstance(d, dict)
                and d.get("model") == MODEL and d.get("did")]

    async def resources(self, did, ids):
        result = await self._request("/res/query/by/resourceId", body={
            "data": [{"options": ids, "subjectId": did}]
        })
        if not isinstance(result, list):
            raise AqaraError("Unexpected resource list")
        return {x["resourceId"]: x.get("value") for x in result
                if isinstance(x, dict) and x.get("resourceId") in ids
                and x.get("subjectId", did) == did and x.get("value") is not None}

    async def traits(self, did, paths):
        result = await self._request("/app/qlink/trait/read", body={
            "devices": [{"deviceId": did, "traits": [
                {"path": path, "needSubscribe": False} for path in paths
            ]}], "needParam": True,
        })
        if not isinstance(result, list) or not result or not isinstance(result[0], dict):
            raise AqaraError("Unexpected trait response")
        traits = result[0].get("traits")
        if not isinstance(traits, list):
            raise AqaraError("Unexpected trait list")
        return [x for x in traits if isinstance(x, dict) and x.get("path") in paths]

    async def firmware(self, did):
        result = await self._request("/ota/query/firmware", query="did=" + did)
        if not isinstance(result, list):
            raise AqaraError("Unexpected firmware response")
        return [x for x in result if isinstance(x, dict)]

    async def read_led(self, did):
        values = await self.resources(did, [LED_RID])
        try:
            value = int(values[LED_RID])
            Period.decode(value)
            return value
        except (KeyError, TypeError, ValueError):
            raise AqaraError("Missing or invalid LED resource") from None

    async def write_led(self, did, value):
        """Only verified LED resource. No automatic retries of writes."""
        Period.decode(value)
        await self._request("/res/write", body={
            "data": {LED_RID: str(value)}, "options": "", "subjectId": did,
            "version": "6.29", "viewId": "viewId=detail",
        })


@dataclass(frozen=True)
class Period:
    """Minutes since midnight; enabled means indicator suppression enabled."""
    start: int
    end: int
    enabled: bool

    def __post_init__(self):
        if not (0 <= self.start < 1440 and 0 <= self.end < 1440):
            raise ValueError("Invalid period")

    def encode(self):
        return (self.start << 12) | (self.end << 1) | int(not self.enabled)

    @classmethod
    def decode(cls, value):
        if not isinstance(value, int) or value < 0:
            raise ValueError("Invalid wire value")
        return cls(value >> 12, (value >> 1) & 0x7FF, not bool(value & 1))

    def as_dict(self):
        return {"enabled": self.enabled,
                "start": f"{self.start // 60:02d}:{self.start % 60:02d}",
                "end": f"{self.end // 60:02d}:{self.end % 60:02d}"}
