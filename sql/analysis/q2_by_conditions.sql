-- Q2. How do delays and cancellations differ by weather? (Raw comparison: see Q3.)
SELECT conditions,
       COUNT(*)                                                                   AS scheduled_flights,
       ROUND(100 * AVG(cancelled::int), 1)                                        AS cancelled_pct,
       ROUND(100 * AVG(is_late::int) FILTER (WHERE NOT cancelled), 1)             AS late_pct,
       ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY dep_delay_min)
              FILTER (WHERE is_late AND NOT cancelled))::numeric, 0)              AS median_late_minutes
FROM flight_weather
GROUP BY conditions
ORDER BY conditions;
