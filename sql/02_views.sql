-- One row per flight, with the weather known ONE HOUR BEFORE scheduled departure.
-- Using later weather would leak information a traveler could not have had.
CREATE MATERIALIZED VIEW flight_weather AS
SELECT
    f.flight_id, f.flight_date, f.airline_code, a.airline_name, f.dest_code, p.city AS dest_city,
    f.distance_mi, f.cancelled, f.dep_delay_min,
    f.dep_delay_min >= 15                                                        AS is_late,
    EXTRACT(HOUR   FROM f.scheduled_dep AT TIME ZONE 'America/Los_Angeles')::int AS dep_hour,
    EXTRACT(ISODOW FROM f.flight_date)::int                                      AS day_of_week,
    w.visibility_mi, w.ceiling_ft, w.wind_kt, w.temp_f, w.precip_in,
    CASE
        WHEN w.visibility_mi IS NULL                      THEN 'Unknown'
        WHEN w.visibility_mi < 3 OR w.ceiling_ft < 1000   THEN 'Low cloud or fog'
        WHEN w.visibility_mi <= 5 OR w.ceiling_ft <= 3000 THEN 'Marginal'
        ELSE 'Clear'
    END AS conditions
FROM flights f
JOIN airlines a USING (airline_code)
JOIN airports p ON p.airport_code = f.dest_code
LEFT JOIN LATERAL (
    SELECT * FROM weather_observations o
    WHERE o.observed_at <= f.scheduled_dep - INTERVAL '1 hour'
      AND o.observed_at >  f.scheduled_dep - INTERVAL '3 hours'
    ORDER BY o.observed_at DESC
    LIMIT 1
) w ON TRUE;

CREATE INDEX flight_weather_conditions_idx ON flight_weather (conditions);
