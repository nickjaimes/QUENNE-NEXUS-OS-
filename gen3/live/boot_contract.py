"""Single source of truth for the Phase IX firmware probe protocol."""
VERSION = "0.3.0-beta.6.2"
PREFIX = f"QUENNE_LIVE_BOOT_OK v{VERSION}"

def marker(firmware):
    if firmware not in ("bios", "uefi"):
        raise ValueError("Unknown firmware")
    return f"{PREFIX} firmware={firmware}".encode("ascii")
