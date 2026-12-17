import pandas as pd

from pipeline.clean import clean_flights, clean_weather, local_departure


def raw_flight(**changes):
    row = {"FlightDate": "2025-07-01", "Reporting_Airline": "UA", "Flight_Number_Reporting_Airline": 10,
           "Origin": "SFO", "Dest": "LAX", "DestCityName": "Los Angeles, CA", "CRSDepTime": "0935",
           "DepDelay": 20.0, "Cancelled": 0.0, "Distance": 337.0}
    return {**row, **changes}


def raw_weather(**changes):
    row = {"valid": "2025-07-01 15:56", "vsby": 10, "sknt": 5, "tmpf": 55, "p01i": 0,
           **{f"skyc{i}": None for i in range(1, 5)}, **{f"skyl{i}": None for i in range(1, 5)}}
    return pd.DataFrame([{**row, **changes}])


def test_departure_is_san_francisco_time():
    t = local_departure(pd.Series(["2025-07-01", "2025-01-01"]), pd.Series(["0935", "0935"]))
    assert [x.tz_convert("UTC").hour for x in t] == [16, 17]    # summer, then winter


def test_2400_is_midnight_that_night():
    t = local_departure(pd.Series(["2025-07-01"]), pd.Series(["2400"]))
    assert t[0] == pd.Timestamp("2025-07-02", tz="America/Los_Angeles")


def test_cancelled_flights_have_no_delay_and_duplicates_go():
    df = clean_flights(pd.DataFrame([raw_flight(), raw_flight(),
                                     raw_flight(Flight_Number_Reporting_Airline=11, Cancelled=1.0, DepDelay=None)]))
    assert len(df) == 2
    assert df.loc[df.cancelled, "dep_delay_min"].isna().all()


def test_ceiling_ignores_scattered_cloud():
    w = clean_weather(raw_weather(skyc1="SCT", skyl1=400, skyc2="BKN", skyl2=900, skyc3="OVC", skyl3=2000))
    assert w.ceiling_ft[0] == 900


def test_clear_sky_has_no_ceiling():
    assert clean_weather(raw_weather(skyc1="CLR")).ceiling_ft.isna()[0]


def test_report_without_visibility_is_dropped():
    assert clean_weather(raw_weather(vsby=None)).empty
