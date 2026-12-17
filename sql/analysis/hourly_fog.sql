-- Late rate by hour for foggy and clear conditions (feeds the main dashboard chart).
SELECT dep_hour, conditions, COUNT(*) AS flights,
       ROUND(100 * AVG(is_late::int), 1) AS late_pct
FROM flight_weather
WHERE NOT cancelled AND conditions IN ('Low cloud or fog', 'Clear')
GROUP BY dep_hour, conditions
HAVING COUNT(*) >= 10
ORDER BY dep_hour, conditions;
