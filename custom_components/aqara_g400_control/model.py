"""Pure helpers for interpreting the verified cloud resource batch."""
from .api import LED_RID, Period, AqaraError
from .const import RSSI_RID, REBOOT_RID


def bounded_int(value, minimum, maximum=None):
    try:
        n = int(value)
        if n < minimum or (maximum is not None and n > maximum):
            return None
        return n
    except (TypeError, ValueError):
        return None


def parse_batch(values):
    try:
        led = int(values[LED_RID])
        Period.decode(led)
    except (KeyError, TypeError, ValueError):
        raise AqaraError("Missing or invalid LED resource") from None
    return {
        "led": led,
        "rssi": bounded_int(values.get(RSSI_RID), -100, 0),
        "reboot_count": bounded_int(values.get(REBOOT_RID), 0),
    }


def firmware_latest(installed, entries):
    """Match offers to installed version; never guess ambiguous offers."""
    if not installed:
        return None
    offers = []
    for item in entries:
        upgrade = item.get("upgradeFirmware")
        if isinstance(upgrade, dict) and upgrade.get("firmwareVersion"):
            offers.append((item.get("firmwareVersion"), upgrade["firmwareVersion"]))
    if not offers:
        return installed
    matching = {latest for current, latest in offers if current == installed}
    if len(matching) == 1:
        return matching.pop()
    if len(offers) == 1 and not offers[0][0]:
        return offers[0][1]
    return None


def manual_value(current, mode):
    period = Period.decode(current)
    if mode == "on":
        return Period(period.start, period.end, False).encode()
    if mode == "off":
        return Period(0, 1439, True).encode()
    if mode == "custom":
        return current
    raise ValueError("Invalid manual mode")


def led_mode(value, automatic):
    if value is None:
        return None
    if automatic:
        return "auto"
    p = Period.decode(value)
    if not p.enabled:
        return "on"
    return "off" if (p.start, p.end) == (0, 1439) else "custom"
