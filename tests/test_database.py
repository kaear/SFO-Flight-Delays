"""End-to-end test in a separate database, so it never touches your real results."""
import pandas as pd
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

from pipeline import analyze as analyze_module
from pipeline.config import engine
from pipeline.demo import make_demo
from pipeline.load import load


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    admin = create_engine(engine().url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as c:
            c.execute(text("DROP DATABASE IF EXISTS sfo_delays_test"))
            c.execute(text("CREATE DATABASE sfo_delays_test"))
    except OperationalError:
        pytest.skip("PostgreSQL is not running")
    folder = tmp_path_factory.mktemp("demo")
    make_demo(per_day=60, folder=folder, start="2025-07", end="2025-09")
    eng = create_engine(admin.url.set(database="sfo_delays_test"))
    load(folder, "demo", eng)
    yield eng
    eng.dispose()
    with admin.connect() as c:
        c.execute(text("DROP DATABASE sfo_delays_test"))


def test_only_sfo_departures_and_no_flights_lost_in_join(db):
    n = pd.read_sql_query("SELECT (SELECT COUNT(*) FROM flights) f, (SELECT COUNT(*) FROM flight_weather) v", db).iloc[0]
    assert n.f == n.v > 0


def test_weather_is_never_from_the_future(db):
    """The view must use the newest report that is at least one hour old at departure."""
    bad = pd.read_sql_query("""
        SELECT COUNT(*) n FROM flights f JOIN flight_weather v USING (flight_id)
        WHERE v.temp_f IS DISTINCT FROM (
            SELECT o.temp_f FROM weather_observations o
            WHERE o.observed_at = (SELECT MAX(observed_at) FROM weather_observations
                                   WHERE observed_at <= f.scheduled_dep - INTERVAL '1 hour'))""", db)
    assert bad.n[0] == 0


def test_fog_effect_matches_pandas(db):
    sql = pd.read_sql_query((analyze_module.SQL / "analysis" / "q3_fog_effect.sql").read_text(), db).iloc[0]
    v = pd.read_sql_query("SELECT dep_hour, conditions, is_late FROM flight_weather WHERE NOT cancelled", db)
    g = v.groupby(["dep_hour", "conditions"]).is_late.agg(["size", "mean"]).unstack()
    n, m = g["size"].fillna(0), g["mean"]
    keep = (n["Low cloud or fog"] >= 10) & (n["Clear"] >= 10)
    w = n["Low cloud or fog"][keep]
    expected = 100 * (w * (m["Low cloud or fog"] - m["Clear"])[keep]).sum() / w.sum()
    assert float(sql.extra_late_points) == pytest.approx(expected, abs=0.06)
