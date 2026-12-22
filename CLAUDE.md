# Rules for this project

- Do not put arithmetic in `commentary.py` or in the page. All figures come from `pricing.py`, because the audit can only check numbers that were calculated in one place.
- Never store a series that has validation errors. EVDS returns the first week of January in two yearly answers; only exact copies may be merged.
- Compare rates only after `effective()`. Quoted overnight and term rates are not comparable.
- Show the change in margin, not its level. The model has no loan losses or required reserves, so the level looks far too high.
- The bank's balance sheet is an example. Every screen and document must say so.
- The balance sheet comes from `data/*.csv` through the pipeline. Never put bank figures in the code again: a second source of truth cannot be validated.
- `schema.sql` runs on every connection, so it must only create what is missing. Dropping a view there breaks parallel requests.
- `.env` holds the EVDS key. Never print it, log it or put it in a URL.

Commands: `.venv/bin/python -m mevduat.load`, `.venv/bin/uvicorn mevduat.api:app`, `.venv/bin/python -m pytest`, `.venv/bin/python -m mevduat.evaluate --models` (audit gate only, no model calls)
