-- Q3. Is it the fog, or just the time of day?
-- Fog is mostly a morning event and morning flights are usually the most punctual,
-- so a raw comparison can hide fog's effect. Here we compare foggy and clear flights
-- WITHIN each hour, then average the gaps, weighted by foggy flights per hour.
WITH by_hour AS (
    SELECT dep_hour,
           COUNT(*) FILTER (WHERE conditions = 'Low cloud or fog')             AS fog_n,
           COUNT(*) FILTER (WHERE conditions = 'Clear')                        AS clear_n,
           AVG(is_late::int) FILTER (WHERE conditions = 'Low cloud or fog')    AS fog_late,
           AVG(is_late::int) FILTER (WHERE conditions = 'Clear')               AS clear_late
    FROM flight_weather
    WHERE NOT cancelled
    GROUP BY dep_hour
)
SELECT SUM(fog_n)                                                              AS foggy_flights,
       ROUND(100 * SUM(fog_n * fog_late)   / SUM(fog_n), 1)                    AS late_pct_fog,
       ROUND(100 * SUM(fog_n * clear_late) / SUM(fog_n), 1)                    AS late_pct_clear_same_hours,
       ROUND(100 * SUM(fog_n * (fog_late - clear_late)) / SUM(fog_n), 1)       AS extra_late_points
FROM by_hour
WHERE fog_n >= 10 AND clear_n >= 10;
