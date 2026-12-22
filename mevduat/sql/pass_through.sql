-- Pass-through (deposit beta): when the overnight rate moves by 1 point,
-- how many points does the deposit rate move over the same 4 weeks?
--   beta = covariance(deposit change, overnight change) / variance(overnight change)
--   r2   = how much of the deposit rate's movement this explains (0 = nothing, 1 = all)
WITH change AS (
    SELECT bucket,
           day,
           deposit_rate   - LAG(deposit_rate, 4)   OVER w AS d_dep,
           overnight_rate - LAG(overnight_rate, 4) OVER w AS d_on
    FROM weekly_spread
    WHERE day >= :since
    WINDOW w AS (PARTITION BY bucket ORDER BY day)
),
moments AS (
    SELECT bucket,
           COUNT(*)                                     AS weeks,
           AVG(d_dep * d_on) - AVG(d_dep) * AVG(d_on)   AS cov,
           AVG(d_on * d_on)   - AVG(d_on) * AVG(d_on)   AS var_on,
           AVG(d_dep * d_dep) - AVG(d_dep) * AVG(d_dep) AS var_dep
    FROM change
    WHERE d_dep IS NOT NULL
    GROUP BY bucket
)
SELECT bucket,
       weeks,
       cov / NULLIF(var_on, 0)                   AS beta,
       cov * cov / NULLIF(var_on * var_dep, 0)   AS r2
FROM moments
ORDER BY bucket;
