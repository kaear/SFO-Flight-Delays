-- Q6. Runway 1R closed, and FAA landing limits began, around March 30, 2026.
-- How did late departures change, and does fog still matter in each period?
WITH f AS (
    SELECT *, CASE WHEN flight_date < '2026-03-30' THEN '1 before' ELSE '2 after' END AS period
    FROM flight_weather WHERE NOT cancelled
), by_hour AS (
    SELECT period, dep_hour,
           COUNT(*) FILTER (WHERE conditions = 'Low cloud or fog')          AS fog_n,
           COUNT(*) FILTER (WHERE conditions = 'Clear')                     AS clear_n,
           AVG(is_late::int) FILTER (WHERE conditions = 'Low cloud or fog') AS fog_late,
           AVG(is_late::int) FILTER (WHERE conditions = 'Clear')            AS clear_late
    FROM f GROUP BY period, dep_hour
), fog AS (
    SELECT period, SUM(fog_n) AS foggy_flights,
           ROUND(100 * SUM(fog_n * fog_late)   / SUM(fog_n), 1) AS late_pct_fog,
           ROUND(100 * SUM(fog_n * clear_late) / SUM(fog_n), 1) AS late_pct_clear_same_hours
    FROM by_hour WHERE fog_n >= 10 AND clear_n >= 10 GROUP BY period
), totals AS (
    SELECT period, COUNT(*) AS flights, ROUND(100 * AVG(is_late::int), 1) AS late_pct_all
    FROM f GROUP BY period
)
SELECT * FROM totals LEFT JOIN fog USING (period) ORDER BY period;
