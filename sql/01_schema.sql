-- Four tables. Flights point to airlines and airports by foreign key.
-- Weather is matched to flights by time, in 02_views.sql.
DROP MATERIALIZED VIEW IF EXISTS flight_weather;
DROP TABLE IF EXISTS flights, weather_observations, airports, airlines, pipeline_runs;

CREATE TABLE airlines (
    airline_code  VARCHAR(3) PRIMARY KEY,
    airline_name  TEXT NOT NULL
);

CREATE TABLE airports (
    airport_code  CHAR(3) PRIMARY KEY,
    city          TEXT NOT NULL
);

CREATE TABLE weather_observations (
    observed_at    TIMESTAMPTZ PRIMARY KEY,
    visibility_mi  REAL CHECK (visibility_mi >= 0),
    ceiling_ft     INTEGER CHECK (ceiling_ft >= 0),   -- NULL = no cloud ceiling reported
    wind_kt        REAL,
    temp_f         REAL,
    precip_in      REAL
);

CREATE TABLE flights (
    flight_id       BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    flight_date     DATE NOT NULL,                    -- San Francisco local date
    airline_code    VARCHAR(3) NOT NULL REFERENCES airlines,
    flight_number   INTEGER NOT NULL,
    dest_code       CHAR(3) NOT NULL REFERENCES airports,
    scheduled_dep   TIMESTAMPTZ NOT NULL,
    dep_delay_min   REAL,                             -- NULL when cancelled
    cancelled       BOOLEAN NOT NULL,
    distance_mi     INTEGER,
    UNIQUE (airline_code, flight_number, dest_code, scheduled_dep),
    CHECK (cancelled OR dep_delay_min IS NOT NULL)
);
CREATE INDEX flights_scheduled_dep_idx ON flights (scheduled_dep);

-- Records whether the loaded data is real or demo.
CREATE TABLE pipeline_runs (
    run_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    source  TEXT NOT NULL CHECK (source IN ('real', 'demo'))
);
