-- Last attempt of every source, and the last time it was accepted.
WITH ranked AS (
    SELECT code, run_at, status, messages,
           ROW_NUMBER() OVER (PARTITION BY code ORDER BY id DESC)     AS rn,
           MAX(CASE WHEN status = 'ok' THEN run_at END) OVER (PARTITION BY code) AS last_ok
    FROM load_log
)
SELECT r.code, COALESCE(s.name, 'Banka bilançosu') AS name, r.run_at, r.status, r.messages, r.last_ok
FROM ranked r
LEFT JOIN series s ON s.code = r.code
WHERE r.rn = 1
ORDER BY r.code;
