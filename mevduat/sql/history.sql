-- Weekly history of one maturity bucket, for the chart.
SELECT day, deposit_rate, overnight_rate, spread
FROM weekly_spread
WHERE bucket = :bucket AND day >= :since
ORDER BY day;
