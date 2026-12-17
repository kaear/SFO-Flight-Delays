-- Q7. Late departures by month.
SELECT to_char(flight_date, 'YYYY-MM') AS month, COUNT(*) AS flights,
       ROUND(100 * AVG(is_late::int), 1) AS late_pct,
       COUNT(*) FILTER (WHERE conditions = 'Low cloud or fog') AS foggy_flights
FROM flight_weather
WHERE NOT cancelled
GROUP BY 1
ORDER BY 1;
