CREATE TABLE IF NOT EXISTS series (
    code   TEXT PRIMARY KEY,
    name   TEXT NOT NULL,
    kind   TEXT NOT NULL CHECK (kind IN ('deposit_rate', 'loan_rate', 'overnight', 'deposit_volume')),
    bucket TEXT
);

CREATE TABLE IF NOT EXISTS observation (
    code  TEXT NOT NULL REFERENCES series(code),
    day   TEXT NOT NULL,              -- ISO date, so text order = time order
    value REAL NOT NULL,
    PRIMARY KEY (code, day)
);

CREATE TABLE IF NOT EXISTS balance (
    day          TEXT NOT NULL,
    item         TEXT NOT NULL,
    amount       REAL NOT NULL CHECK (amount > 0),   -- billion TL
    reprice_days INTEGER,                            -- loans only
    PRIMARY KEY (day, item)
);

CREATE TABLE IF NOT EXISTS load_log (
    id       INTEGER PRIMARY KEY,
    run_at   TEXT NOT NULL,
    code     TEXT NOT NULL,
    rows     INTEGER NOT NULL,
    status   TEXT NOT NULL CHECK (status IN ('ok', 'rejected')),
    messages TEXT NOT NULL
);

-- Weekly deposit rate next to the average overnight rate of the same week.
-- Deposit rates are dated on Fridays, so the week is the 7 days ending that day.
-- Not dropped and recreated: every connection runs this file, and another request could then find no view.
CREATE VIEW IF NOT EXISTS weekly_spread AS
SELECT s.bucket,
       d.day,
       d.value                AS deposit_rate,
       AVG(o.value)           AS overnight_rate,
       d.value - AVG(o.value) AS spread
FROM observation d
JOIN series s       ON s.code = d.code AND s.kind = 'deposit_rate'
JOIN observation o  ON o.code = 'TP.BISTTLREF.ORAN'
                   AND o.day >  date(d.day, '-7 days')
                   AND o.day <= d.day
GROUP BY s.bucket, d.day, d.value;
