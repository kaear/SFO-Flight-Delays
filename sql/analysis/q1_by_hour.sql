-- Q1. When in the day do SFO departures run late?
SELECT dep_hour,
       COUNT(*)                              AS flights,
       ROUND(100 * AVG(is_late::int), 1)     AS late_pct
FROM flight_weather
WHERE NOT cancelled
GROUP BY dep_hour
ORDER BY dep_hour;
