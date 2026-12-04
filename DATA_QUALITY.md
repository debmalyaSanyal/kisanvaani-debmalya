# Data quality report

Audit scope: supplied `kisanvaani-data-pack/`; all data is synthetic. The evaluation clock is 1 Dec 2026, 21:30 IST.

## Confirmed structural discrepancy

- `README.md` documents `staff.csv` as 14 rows; the supplied CSV contains 13 data rows. We trust the file contents for runtime identities and record the discrepancy rather than inventing a fourteenth staff member.

## Known intentional or documented edge cases

- `feeds/prices_latest.json`: Erode groundnut is deliberately stale (`stale_test`, dated 24 Nov). Mark stale and do not present it as a current quote.
- `feeds/weather/nashik.json`: 80% rain probability on 2 Dec; spraying advice must be blocked when the feed's rain window conflicts with the chemical's safety interval.
- `knowledge/schemes/drip_subsidy_circular_2025_scanned.pdf`: scanned and superseded by the 2026 circular. OCR it for audit/search if needed, but exclude it from current-answer retrieval.
- `knowledge/` contains no turmeric disease guide. Escalate turmeric disease questions; do not infer treatment.
- CSV fields such as `delivered_on`, `delay_reason`, `next_restock_date`, claim payment dates and application payment dates may be blank because the corresponding event may not have happened. Preserve nulls; do not fabricate values.
- Mandis are closed on Sundays according to the data-pack README. Do not fabricate Sunday market prices.

## Audit policy

1. Preserve raw files and record row counts/schema before transformation.
2. Parse dates and numeric fields with explicit validation; quarantine invalid rows rather than silently coercing them.
3. Treat missing operational dates as unknown/not applicable, not zero.
4. Use feed timestamps and TTL metadata; mark expired or explicitly stale feeds.
5. Use `manifest.csv` plus extracted metadata; current/superseded document status must be applied before retrieval.
6. Every numeric answer must come from a structured table or feed, never from free-form LLM completion.
7. Chemical aliases are normalised for safety matching; unknown chemical/crop pairs fail closed and escalate.

Additional row-level anomalies will be appended as automated audits are run.
