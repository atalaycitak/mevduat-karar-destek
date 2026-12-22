-- The newest balance sheet: every item of the latest date.
SELECT day, item, amount, reprice_days
FROM balance
WHERE day = (SELECT MAX(day) FROM balance)
ORDER BY item;
