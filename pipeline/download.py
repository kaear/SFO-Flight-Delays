"""Download real data: BTS flight records and SFO airport weather observations."""
import time

import pandas as pd
import requests

from .config import RAW

BTS = ("https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance"
       "_1987_present_{y}_{m}.zip")
WEATHER = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"


def _get(url, path, check, params=None):
    if path.exists():
        print(f"  already have {path.name}")
        return
    for attempt in range(1, 5):
        try:
            r = requests.get(url, params=params, timeout=300)
            r.raise_for_status()
            if not check(r.content):
                raise ValueError("the site did not return the expected file")
            part = path.with_suffix(".part")      # never leave a half-written file behind
            part.write_bytes(r.content)
            part.replace(path)
            print(f"  saved {path.name} ({len(r.content) / 1e6:.1f} MB)")
            return
        except (requests.RequestException, ValueError) as e:
            print(f"  attempt {attempt} failed for {path.name}: {e}")
            time.sleep(5 * attempt)
    raise SystemExit(f"Could not download {path.name}. Open this in a browser and save the file "
                     f"into data/raw as {path.name}, then run again:\n{requests.Request('GET', url, params=params).prepare().url}")


def download(start: str, end: str):
    """start and end are months such as 2025-07."""
    RAW.mkdir(parents=True, exist_ok=True)
    months = pd.period_range(start, end, freq="M")
    if len(months) == 0:
        raise SystemExit("The start month must not be after the end month.")
    for p in months:
        _get(BTS.format(y=p.year, m=p.month), RAW / f"flights_{p}.zip", lambda b: b[:2] == b"PK")
        # A one-day margin each side covers the UTC / San Francisco time difference.
        s, e = p.start_time - pd.Timedelta(days=1), (p + 1).start_time + pd.Timedelta(days=1)
        _get(WEATHER, RAW / f"weather_{p}.csv", lambda b: b.startswith(b"station,valid"), {
            "station": "SFO", "data": "vsby,skyc1,skyc2,skyc3,skyc4,skyl1,skyl2,skyl3,skyl4,sknt,tmpf,p01i",
            "sts": s.strftime("%Y-%m-%dT00:00:00Z"), "ets": e.strftime("%Y-%m-%dT00:00:00Z"),
            "tz": "UTC", "format": "onlycomma", "missing": "empty", "trace": "0.0001",
            "report_type": "3,4"})
        time.sleep(1)
