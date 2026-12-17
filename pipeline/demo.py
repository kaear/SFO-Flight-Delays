"""Write INVENTED files in the same format as the real downloads, to test the pipeline offline.

Nothing here describes SFO. Never quote a number that came from demo data.
"""
import zipfile

import numpy as np
import pandas as pd

from .config import DEMO

DESTS = [("LAX", "Los Angeles, CA", 337), ("SEA", "Seattle, WA", 679), ("JFK", "New York, NY", 2586),
         ("ORD", "Chicago, IL", 1846), ("DEN", "Denver, CO", 967), ("LAS", "Las Vegas, NV", 414),
         ("SAN", "San Diego, CA", 447), ("BOS", "Boston, MA", 2704)]
CODES = ["UA", "AS", "DL", "AA", "WN", "OO"]


def make_demo(per_day=150, seed=7, folder=DEMO, start="2025-07", end="2026-06"):
    rng = np.random.default_rng(seed)
    folder.mkdir(parents=True, exist_ok=True)
    for old in [*folder.glob("flights_*.zip"), *folder.glob("weather_*.csv")]:
        old.unlink()
    for month in pd.period_range(start, end, freq="M"):
        hours = pd.date_range(month.start_time - pd.Timedelta(days=1),
                              (month + 1).start_time + pd.Timedelta(days=1), freq="h", tz="UTC") - pd.Timedelta(minutes=4)
        local = hours.tz_convert("America/Los_Angeles")
        days = pd.Series(local.date)
        foggy_day = days.map({d: rng.random() < 0.35 for d in days.unique()}).to_numpy()
        fog = foggy_day & (local.hour >= 4) & (local.hour <= 11)
        n = len(hours)
        wx = pd.DataFrame({"station": "SFO", "valid": hours.strftime("%Y-%m-%d %H:%M"),
                           "vsby": np.where(fog, rng.uniform(0.25, 4, n), 10).round(2),
                           "skyc1": np.where(fog, "OVC", "FEW"), "skyc2": "", "skyc3": "", "skyc4": "",
                           "skyl1": np.where(fog, rng.integers(2, 12, n) * 100, 20000),
                           "skyl2": "", "skyl3": "", "skyl4": "", "sknt": rng.integers(0, 22, n),
                           "tmpf": rng.normal(58, 6, n).round(), "p01i": 0.0})
        wx.to_csv(folder / f"weather_{month}.csv", index=False)

        fog_at = dict(zip(zip(local.date, local.hour), fog))
        n = per_day * month.days_in_month
        date = month.start_time + pd.to_timedelta(rng.integers(0, month.days_in_month, n), unit="D")
        hour, dest = rng.integers(6, 23, n), rng.integers(0, len(DESTS), n)
        is_fog = np.array([fog_at.get((d.date(), h), False) for d, h in zip(date, hour)])
        late = rng.random(n) < 0.10 + 0.012 * (hour - 6) + 0.18 * is_fog
        cancelled = rng.random(n) < 0.015
        delay = np.where(late, 15 + rng.exponential(35, n), rng.integers(-8, 15, n)).round()
        fl = pd.DataFrame({"FlightDate": date.strftime("%Y-%m-%d"), "Reporting_Airline": rng.choice(CODES, n),
                           "Flight_Number_Reporting_Airline": rng.integers(1, 5000, n), "Origin": "SFO",
                           "Dest": [DESTS[i][0] for i in dest], "DestCityName": [DESTS[i][1] for i in dest],
                           "CRSDepTime": [f"{h:02d}{m:02d}" for h, m in zip(hour, rng.integers(0, 60, n))],
                           "DepDelay": np.where(cancelled, np.nan, delay), "Cancelled": cancelled.astype(float),
                           "Distance": [float(DESTS[i][2]) for i in dest]})
        fl.loc[len(fl)] = {**fl.iloc[0].to_dict(), "Origin": "OAK"}    # must be filtered out
        with zipfile.ZipFile(folder / f"flights_{month}.zip", "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("demo.csv", fl.to_csv(index=False))
