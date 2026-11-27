"""Integration constants."""
DOMAIN = "aqara_g400_control"
PLATFORMS = ["select", "sensor", "update", "button"]
RSSI_RID = "8.0.2026"
REBOOT_RID = "8.0.2002"
AUTH_CODES = {"108", "109", "802", "804"}
LOGIN_AUTH_CODES = AUTH_CODES | {"810"}
