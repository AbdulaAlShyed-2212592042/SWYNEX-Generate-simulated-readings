# Project Report — Generate Simulated Readings

## Result
The simulator reads the supplied 160-row practice dataset and appends 24 synthetic hourly records. The resulting CSV contains **184 rows** across the same five source fields, plus `missing_fields`, `quality_flag`, and `record_origin`.

## Demonstration
- The generated sequence begins one hour after the latest supplied timestamp.
- Simulated measurement/status values are resampled from the same sensor's supplied practice records using seed `42`.
- The supplied baseline has no missing cells, so the normal output contains zero missing-value flags.
- A separate controlled test removes `voltage`; the simulator retains the blank and marks the row `MISSING`.
- A negative `watts` test and an empty-input test are rejected.

See `evidence/readings-overview.png`, `output/sample-preview.csv`, `output/summary.json`, and the validation logs.

## Decisions and limitations
The data is fictional and for demonstration only. No physical energy model, electrical threshold, voltage unit, calibration, or live sensor connection is assumed. Missing values are flagged, never imputed. See `README.md` for full assumptions, setup, and reproducibility steps.
