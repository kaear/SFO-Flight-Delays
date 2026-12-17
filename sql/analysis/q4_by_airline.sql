-- Q4. Which airlines are hit hardest by fog? Same within-hour comparison as Q3.
-- Groups with fewer than 100 foggy flights are left out: their rates jump around by chance.
WITH by_hour AS (
    SELECT airline_name, dep_hour,
           COUNT(*) FILTER (WHERE conditions = 'Low cloud or fog')             AS fog_n,
           COUNT(*) FILTER (WHERE conditions = 'Clear')                        AS clear_n,
           AVG(is_late::int) FILTER (WHERE conditions = 'Low cloud or fog')    AS fog_late,
           AVG(is_late::int) FILTER (WHERE conditions = 'Clear')               AS clear_late
    FROM flight_weather
    WHERE NOT cancelled
    GROUP BY airline_name, dep_hour
)
SELECT airline_name,
       SUM(fog_n)                                                              AS foggy_flights,
       ROUND(100 * SUM(fog_n * fog_late)   / SUM(fog_n), 1)                    AS late_pct_fog,
       ROUND(100 * SUM(fog_n * clear_late) / SUM(fog_n), 1)                    AS late_pct_clear_same_hours,
       ROUND(100 * SUM(fog_n * (fog_late - clear_late)) / SUM(fog_n), 1)       AS extra_late_points
FROM by_hour
WHERE fog_n > 0 AND clear_n > 0
GROUP BY airline_name
HAVING SUM(fog_n) >= 100
ORDER BY extra_late_points DESC;
