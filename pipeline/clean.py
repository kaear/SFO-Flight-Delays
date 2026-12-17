"""Turn raw files into tidy tables. Pure functions, so they are easy to test."""
import zipfile

import numpy as np
import pandas as pd

from .config import TIMEZONE

FLIGHT_COLUMNS = ["FlightDate", "Reporting_Airline", "Flight_Number_Reporting_Airline", "Origin", "Dest",
                  "DestCityName", "CRSDepTime", "DepDelay", "Cancelled", "Distance"]


def read_flights(path) -> pd.DataFrame:
    """Read one national BTS zip, keeping SFO departures only."""
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        with z.open(name) as f:
            chunks = pd.read_csv(f, usecols=FLIGHT_COLUMNS, dtype={"CRSDepTime": str},
                                 encoding="latin-1", chunksize=100_000)
            return pd.concat([c[c["Origin"] == "SFO"] for c in chunks], ignore_index=True)


def local_departure(dates, hhmm) -> pd.Series:
    """'2025-07-01' + '0935' -> timezone-aware timestamp. '2400' means midnight that night."""
    t = pd.to_numeric(hhmm)
    naive = pd.to_datetime(dates) + pd.to_timedelta(t // 100 * 60 + t % 100, unit="min")
    return naive.dt.tz_localize(TIMEZONE, ambiguous=np.ones(len(naive), bool), nonexistent="shift_forward")


def clean_flights(raw: pd.DataFrame) -> pd.DataFrame:
    df = pd.DataFrame({
        "flight_date": pd.to_datetime(raw["FlightDate"]).dt.date,
        "airline_code": raw["Reporting_Airline"],
        "flight_number": raw["Flight_Number_Reporting_Airline"].astype(int),
        "dest_code": raw["Dest"],
        "dest_city": raw["DestCityName"],
        "scheduled_dep": local_departure(raw["FlightDate"], raw["CRSDepTime"]),
        "dep_delay_min": pd.to_numeric(raw["DepDelay"]),
        "cancelled": pd.to_numeric(raw["Cancelled"]).eq(1),
        "distance_mi": pd.to_numeric(raw["Distance"]).astype("Int64"),
    })
    df.loc[df["cancelled"], "dep_delay_min"] = np.nan
    df = df[df["cancelled"] | df["dep_delay_min"].notna()]
    return df.drop_duplicates(["airline_code", "flight_number", "dest_code", "scheduled_dep"]).reset_index(drop=True)


def clean_weather(raw: pd.DataFrame) -> pd.DataFrame:
    """The ceiling is the lowest layer that covers most of the sky: broken, overcast or obscured."""
    layers = []
    for i in range(1, 5):
        is_ceiling = raw[f"skyc{i}"].astype("string").str.strip().isin(["BKN", "OVC", "VV"])
        layers.append(pd.to_numeric(raw[f"skyl{i}"], errors="coerce").where(is_ceiling))
    df = pd.DataFrame({
        "observed_at": pd.to_datetime(raw["valid"], utc=True),
        "visibility_mi": pd.to_numeric(raw["vsby"], errors="coerce"),
        "ceiling_ft": pd.concat(layers, axis=1).min(axis=1).round().astype("Int64"),
        "wind_kt": pd.to_numeric(raw["sknt"], errors="coerce"),
        "temp_f": pd.to_numeric(raw["tmpf"], errors="coerce"),
        "precip_in": pd.to_numeric(raw["p01i"], errors="coerce"),
    })
    # Without a visibility reading we cannot classify the conditions, so skip that report.
    df = df.dropna(subset=["visibility_mi"])
    return df.drop_duplicates("observed_at", keep="last").sort_values("observed_at").reset_index(drop=True)
