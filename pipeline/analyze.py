"""Run every SQL question and save small result files that the dashboard reads."""
import json

import pandas as pd

from .config import PROCESSED, SQL


def analyze(eng):
    PROCESSED.mkdir(parents=True, exist_ok=True)
    for path in sorted((SQL / "analysis").glob("*.sql")):
        pd.read_sql_query(path.read_text(), eng).to_csv(PROCESSED / f"{path.stem}.csv", index=False)
        print(f"  {path.stem}")
    meta = pd.read_sql_query("""
        SELECT (SELECT source FROM pipeline_runs ORDER BY run_at DESC LIMIT 1) AS source,
               COUNT(*) AS flights, MIN(flight_date)::text AS first_date, MAX(flight_date)::text AS last_date,
               (100 * AVG(is_late::int) FILTER (WHERE NOT cancelled))::float AS late_pct
        FROM flight_weather""", eng).iloc[0].to_dict()
    (PROCESSED / "meta.json").write_text(json.dumps(meta, indent=2, default=lambda v: v.item()))
