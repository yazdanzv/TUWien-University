"""Hand-calculated checks for the active dashboard's period measures."""

import math
import unittest

import pandas as pd

from src.data.measures import decoupling_label, endpoint_changes, indexed_trends, percentage_change


def fixture():
    """A country with a missing year and a missing GDP endpoint."""
    return pd.DataFrame({
        "iso_code": ["AAA", "AAA", "AAA"],
        "country": ["Test A", "Test A", "Test A"],
        "year": [2000, 2002, 2003],
        "gdp": [100, 150, None],
        "co2": [100, 80, 90],
        "consumption_co2": [110, 90, 100],
    })


class MeasureTests(unittest.TestCase):
    def test_hand_calculated_changes_and_selected_baseline(self):
        table = fixture()
        changes = endpoint_changes(table, 2000, 2002).iloc[0]
        self.assertEqual(changes.gdp_change_pct, 50)
        self.assertEqual(changes.co2_change_pct, -20)
        self.assertEqual(changes.decoupling, "Absolute decoupling")
        self.assertEqual(changes.accounting_gap_change_mt, 0)
        trend = indexed_trends(table, "co2", 2002, 2003)
        self.assertEqual(trend["index"].tolist(), [100, 112.5])
        trend = indexed_trends(table, "co2", 2000, 2002)
        self.assertEqual(trend["index"].iloc[0], 100)
        self.assertTrue(pd.isna(trend["index"].iloc[1]))
        self.assertEqual(trend["index"].iloc[2], 80)

    def test_missing_endpoints_never_use_nearby_year(self):
        table = fixture()
        changes = endpoint_changes(table, 2001, 2002).iloc[0]
        self.assertFalse(changes.q1_available)
        self.assertTrue(pd.isna(changes.gdp_change_pct))
        self.assertEqual(changes.decoupling, "Unavailable")
        self.assertTrue(indexed_trends(table, "co2", 2001, 2003)["index"].isna().all())
        self.assertFalse(endpoint_changes(table, 2002, 2003).q1_available.any())

    def test_invalid_baselines_and_periods(self):
        for start, end in [(0, 10), (-1, 10), (None, 10), (10, None), (10, -1), (10, float("inf"))]:
            self.assertTrue(math.isnan(percentage_change(start, end)))
        self.assertEqual(percentage_change(10, 0), -100)
        table = fixture()
        with self.assertRaises(ValueError):
            endpoint_changes(table, 2002, 2002)
        with self.assertRaises(ValueError):
            indexed_trends(table, "co2", 2003, 2000)

    def test_classifications_use_unrounded_values(self):
        for gdp, co2, label in [
            (10, 5, "Relative decoupling"),
            (10, 0, "GDP growth with flat emissions"),
            (0, -5, "GDP not growing"),
            (10, 10, "Equal GDP and emissions growth"),
            (10, 11, "Emissions growing faster than GDP"),
            (10, -1e-10, "Absolute decoupling"),
        ]:
            self.assertEqual(decoupling_label(gdp, co2), label)


if __name__ == "__main__":
    unittest.main()
