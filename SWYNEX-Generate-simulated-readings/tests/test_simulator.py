import sys
import unittest
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from simulator import load_input, generate_readings, validate_and_flag

class SimulatorTests(unittest.TestCase):
    def setUp(self):
        self.df = load_input(ROOT / "input" / "practice-data.csv")

    def test_generates_expected_number_and_timestamps(self):
        result = generate_readings(self.df, count=24, seed=42)
        self.assertEqual(len(result), 184)
        self.assertTrue(pd.to_datetime(result.timestamp, utc=True, errors="coerce").notna().all())

    def test_missing_measurement_is_flagged_not_filled(self):
        sample = self.df.head(1).copy()
        sample.loc[sample.index[0], "voltage"] = None
        result = validate_and_flag(sample)
        self.assertTrue(pd.isna(result.loc[0, "voltage"]))
        self.assertEqual(result.loc[0, "missing_fields"], "voltage")
        self.assertEqual(result.loc[0, "quality_flag"], "MISSING")

    def test_negative_watts_is_rejected(self):
        sample = self.df.head(1).copy()
        sample.loc[sample.index[0], "watts"] = -1
        with self.assertRaisesRegex(ValueError, "watts must be non-negative"):
            validate_and_flag(sample)

    def test_empty_input_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Input contains no readings"):
            validate_and_flag(self.df.iloc[0:0])

if __name__ == "__main__":
    unittest.main()
