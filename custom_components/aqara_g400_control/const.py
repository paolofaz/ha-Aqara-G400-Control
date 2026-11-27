"""Integration constants."""
DOMAIN = "aqara_g400_control"
PLATFORMS = ["select", "sensor", "update", "button", "binary_sensor"]
RSSI_RID = "8.0.2026"
REBOOT_RID = "8.0.2002"
AUTH_CODES = {"108", "109", "802", "804"}
LOGIN_AUTH_CODES = AUTH_CODES | {"810"}
# Optional known settings; reads only until their write semantics are validated.
OPTIONAL = {
    "dnd": "14.92.85",
    "infrared": "14.73.85",
    "rings": "14.47.85",
    "ringtone": "14.8.85",
    "tamper": "4.66.85",
    "rtsp": "4.180.85",
}
REBOOT_REASON_PATH = "1.176.33097"
