"""Rebuild the database from the files in a folder."""
import pandas as pd
from sqlalchemy import text

from .clean import clean_flights, clean_weather, read_flights
from .config import AIRLINES, SQL


def load(folder, source: str, eng):
    flight_files, weather_files = sorted(folder.glob("flights_*.zip")), sorted(folder.glob("weather_*.csv"))
    if not flight_files or not weather_files:
        raise SystemExit(f"No data in {folder}. Run the download or demo step first.")
    months = [{f.stem.split("_")[1] for f in fs} for fs in (flight_files, weather_files)]
    if months[0] != months[1]:
        raise SystemExit(f"Flight and weather months do not match: {sorted(months[0] ^ months[1])}")

    flights = clean_flights(pd.concat([read_flights(f) for f in flight_files], ignore_index=True))
    weather = clean_weather(pd.concat([pd.read_csv(f, low_memory=False) for f in weather_files], ignore_index=True))

    codes = sorted(flights["airline_code"].unique())
    airlines = pd.DataFrame({"airline_code": codes, "airline_name": [AIRLINES.get(c, c) for c in codes]})
    airports = (flights[["dest_code", "dest_city"]].drop_duplicates("dest_code")
                .set_axis(["airport_code", "city"], axis=1))
    opts = dict(if_exists="append", index=False, method="multi", chunksize=2000)

    # One transaction: if anything fails, the previous database is left untouched.
    with eng.begin() as c:
        c.exec_driver_sql((SQL / "01_schema.sql").read_text())
        airlines.to_sql("airlines", c, **opts)
        airports.to_sql("airports", c, **opts)
        weather.to_sql("weather_observations", c, **opts)
        flights.drop(columns="dest_city").to_sql("flights", c, **opts)
        c.execute(text("INSERT INTO pipeline_runs (source) VALUES (:s)"), {"s": source})
        c.exec_driver_sql((SQL / "02_views.sql").read_text())
        matched = c.execute(text("SELECT AVG((conditions <> 'Unknown')::int) FROM flight_weather")).scalar()
    print(f"  loaded {len(flights):,} flights and {len(weather):,} weather reports; "
          f"{float(matched):.1%} of flights matched to weather")
    if matched < 0.9:
        print("  WARNING: many flights have no weather match. Check the weather files.")
