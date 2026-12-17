from __future__ import annotations

import os
import socket
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("LIFE_MAXXING_DATA_DIR", BASE_DIR / "data"))
DB_PATH = Path(os.environ.get("LIFE_MAXXING_DB_PATH", DATA_DIR / "life_maxxing.db"))
UPLOADS_DIR = DATA_DIR / "uploads"
TARSI_IMPORT_DIR = DATA_DIR / "imports" / "tarsi"
TARSI_PROCESSED_DIR = TARSI_IMPORT_DIR / "processed"

APPS_DIR = BASE_DIR / "apps"
COMMAND_CENTER_DIR = APPS_DIR / "command-center"
HABIT_TRACKER_DIR = APPS_DIR / "habit-tracker"

APP1_PORT = int(os.environ.get("LIFE_MAXXING_PORT_1", "8400"))
APP2_PORT = int(os.environ.get("LIFE_MAXXING_PORT_2", "8401"))

FOREX_FACTORY_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"


def ensure_directories() -> None:
    """Create runtime data and import directories if missing."""
    for folder in (
        DATA_DIR,
        UPLOADS_DIR,
        TARSI_IMPORT_DIR,
        TARSI_PROCESSED_DIR,
    ):
        folder.mkdir(parents=True, exist_ok=True)


def get_lan_ip() -> str:
    """Detect the local LAN IPv4 address for iPhone access."""
    for iface in ("en0", "en1"):
        try:
            res = subprocess.run(
                ["/usr/sbin/ipconfig", "getifaddr", iface],
                capture_output=True,
                text=True,
                timeout=1.5,
                check=False,
            )
            ip = res.stdout.strip()
            if ip:
                return ip
        except OSError:
            pass
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            ip = sock.getsockname()[0]
            if ip:
                return ip
    except OSError:
        pass
    return "127.0.0.1"
