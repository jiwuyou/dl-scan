import os
from datetime import datetime


# Base directory of the min project
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Server config
SERVER_HOST = "127.0.0.1"
SERVER_PORT = 5100

# Paths
DATA_DIR = os.path.join(BASE_DIR, "data")
ARTIFACTS_DIR = os.path.join(DATA_DIR, "artifacts")
DB_PATH = os.path.join(DATA_DIR, "app.db")

# Defaults
DEFAULT_SCANNER_HOST = "HP30138B532153.local"
DEFAULT_DPI = 300
DEFAULT_MODE = "Color"  # Color | Grayscale | Binary
DEFAULT_FMT = "pdf"      # pdf | jpg | png

# Agent polling
AGENT_POLL_WAIT_SEC = 20

# Ensure base folders exist when imported
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(ARTIFACTS_DIR, exist_ok=True)


def now_ts() -> datetime:
    return datetime.utcnow()