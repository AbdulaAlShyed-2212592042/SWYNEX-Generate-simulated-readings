#!/usr/bin/env python3
"""Deterministic synthetic energy-reading simulator for the SWYNEX practice task."""
from __future__ import annotations
import argparse
from pathlib import Path
import pandas as pd
import numpy as np

FIELDS = ["timestamp", "sensor_id", "watts", "voltage", "status"]
STATUSES = {"open", "pending", "closed"}
MEASUREMENTS = ["watts", "voltage"]

def load_input(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing_columns = [c for c in FIELDS if c not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {', '.join(missing_columns)}")
    return df[FIELDS].copy()

def validate_and_flag(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        raise ValueError("Input contains no readings.")
    out = df[FIELDS].copy()
    # Timestamps must be parseable; keep the supplied ISO-8601 text unchanged.
    parsed = pd.to_datetime(out["timestamp"], utc=True, errors="coerce")
    if parsed.isna().any():
        raise ValueError("Every timestamp must be a valid ISO-8601 date/time.")
    if out["sensor_id"].isna().any() or out["sensor_id"].astype(str).str.strip().eq("").any():
        raise ValueError("sensor_id must not be missing or blank.")
    if not out["status"].dropna().astype(str).str.lower().isin(STATUSES).all():
        raise ValueError("status must be one of: open, pending, closed.")
    for col in MEASUREMENTS:
        numeric = pd.to_numeric(out[col], errors="coerce")
        # Missing measurement values are retained and flagged, not imputed.
        invalid_text = out[col].notna() & numeric.isna()
        if invalid_text.any():
            raise ValueError(f"{col} must be numeric when supplied.")
        if (numeric.dropna() < 0).any():
            raise ValueError(f"{col} must be non-negative.")
        out[col] = numeric
    missing = out[FIELDS].isna()
    out["missing_fields"] = missing.apply(
        lambda row: "|".join(row.index[row].tolist()), axis=1
    )
    out["quality_flag"] = np.where(out["missing_fields"].eq(""), "COMPLETE", "MISSING")
    return out

def generate_readings(source: pd.DataFrame, count: int = 24, seed: int = 42) -> pd.DataFrame:
    if count < 0:
        raise ValueError("count must be zero or greater.")
    clean = validate_and_flag(source)
    if count == 0:
        return clean.assign(record_origin="supplied_input")
    rng = np.random.default_rng(seed)
    parsed = pd.to_datetime(clean["timestamp"], utc=True)
    next_time = parsed.max() + pd.Timedelta(hours=1)
    generated = []
    # Resample each sensor's supplied practice values; no external data or
    # invented physical calibration is introduced.
    sensor_ids = clean["sensor_id"].dropna().astype(str).drop_duplicates().tolist()
    for i in range(count):
        sensor = sensor_ids[i % len(sensor_ids)]
        pool = clean[clean["sensor_id"].astype(str).eq(sensor)]
        sample = pool.iloc[int(rng.integers(0, len(pool)))]
        generated.append({
            "timestamp": (next_time + pd.Timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sensor_id": sensor,
            "watts": sample["watts"],
            "voltage": sample["voltage"],
            "status": sample["status"],
        })
    generated_df = pd.DataFrame(generated, columns=FIELDS)
    combined = pd.concat([clean[FIELDS], generated_df], ignore_index=True)
    flagged = validate_and_flag(combined)
    flagged["record_origin"] = ["supplied_input"] * len(clean) + ["simulated_from_supplied_patterns"] * count
    return flagged

def main():
    parser = argparse.ArgumentParser(description="Generate timestamped synthetic energy readings.")
    parser.add_argument("--input", default="input/practice-data.csv")
    parser.add_argument("--output", default="output/simulated_readings.csv")
    parser.add_argument("--count", type=int, default=24, help="Number of additional hourly readings.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility.")
    args = parser.parse_args()
    source = load_input(args.input)
    result = generate_readings(source, args.count, args.seed)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output, index=False)
    print(f"Generated {args.count} additional readings; wrote {len(result)} total rows to {args.output}")
    print(f"Missing-value rows flagged: {(result['quality_flag'] == 'MISSING').sum()}")

if __name__ == "__main__":
    main()
