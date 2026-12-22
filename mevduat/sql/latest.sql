-- Latest value of every series.
WITH ranked AS (
    SELECT s.code, s.name, s.kind, s.bucket, o.day, o.value,
           ROW_NUMBER() OVER (PARTITION BY s.code ORDER BY o.day DESC) AS rn
    FROM series s
    JOIN observation o ON o.code = s.code
)
SELECT code, name, kind, bucket, day, value
FROM ranked
WHERE rn = 1
ORDER BY kind, code;
