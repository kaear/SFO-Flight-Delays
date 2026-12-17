import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

RAW = ROOT / "data" / "raw"
DEMO = ROOT / "data" / "demo"
PROCESSED = ROOT / "data" / "processed"
SQL = ROOT / "sql"
TIMEZONE = "America/Los_Angeles"

AIRLINES = {
    "AA": "American", "AS": "Alaska", "B6": "JetBlue", "DL": "Delta", "F9": "Frontier",
    "G4": "Allegiant", "HA": "Hawaiian", "MQ": "Envoy", "NK": "Spirit", "OO": "SkyWest",
    "UA": "United", "WN": "Southwest", "YX": "Republic",
}


def engine():
    url = os.getenv("DATABASE_URL", "postgresql+psycopg://sfo:sfo@localhost:5432/sfo_delays")
    return create_engine(url)
