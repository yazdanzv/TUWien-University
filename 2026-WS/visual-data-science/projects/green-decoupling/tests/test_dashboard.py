"""Integration checks for merged data, linked controls, and local delivery."""

import base64
import io
import re
import socket
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

import pandas as pd

from src.data.measures import endpoint_changes
from src.visualization.app import create_app, load_data, selected_rows
from src.visualization.desktop import SaveBridge, local_server
from src.visualization.figures import COMPARISON_COLORS, FOCUS, source_figure, trend_figure


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.table = load_data()

    def call(self, marker, values, states=None, changed=None):
        key = next(key for key in self.app.callback_map if marker in key)
        callback = self.app.callback_map[key]
        outputs = callback["output"]
        output_payload = [{"id": output.component_id, "property": output.component_property}
                          for output in (outputs if isinstance(outputs, list) else [outputs])]
        payload = dict(
            output=key, outputs=output_payload if isinstance(outputs, list) else output_payload[0],
            inputs=[{**item, "value": values[item["id"]]} for item in callback["inputs"]],
            state=[{**item, "value": states[item["id"]]} for item in callback["state"]],
            changedPropIds=[changed or f"{callback['inputs'][0]['id']}.{callback['inputs'][0]['property']}"],
        )
        response = self.app.server.test_client().post("/_dash-update-component", json=payload)
        self.assertEqual(response.status_code, 200, response.data.decode()[:1000])
        return response.json["response"]

    def controls(self, **overrides):
        return {"focus-country": "GBR", "compare-countries": [], "start-year": 1990,
                "end-year": 2021, "reset-counter": 0, "source-units": "amount",
                "footprint-unit": "per-capita", "trade-x": "gdp_per_capita_ppp",
                "trade-y": "trade_openness_pct"} | overrides

    def test_real_http_assets_use_local_geometry(self):
        with local_server(self.app) as url:
            with urlopen(url, timeout=10) as response:
                page = response.read().decode()
            resources = re.findall(r'<(?:script|link)[^>]+(?:src|href)="([^"]+)"', page)
            self.assertTrue(resources)
            for resource in [*resources, "/assets/world_110m.json"]:
                self.assertFalse(urlsplit(resource).netloc, resource)
                with urlopen(url + resource, timeout=10) as response:
                    self.assertGreater(len(response.read()), 0)

    def test_real_values_and_shared_baseline(self):
        controls = self.controls(**{"focus-country": "USA", "start-year": 2000})
        figure = self.call("indexed-trend.figure", controls)["indexed-trend"]["figure"]
        usa = self.table.loc[self.table.iso_code.eq("USA")].set_index("year")
        self.assertEqual(len(figure["data"]), 3)
        for trace, metric in zip(figure["data"], ["gdp", "co2", "consumption_co2"], strict=True):
            self.assertEqual(trace["x"][0], 2000)
            self.assertEqual(trace["x"][-1], 2021)
            self.assertEqual(trace["y"][0], 100)
            self.assertAlmostEqual(trace["y"][-1], 100 * usa.at[2021, metric] / usa.at[2000, metric])
        self.assertAlmostEqual(usa.at[2021, "gdp"], usa.at[2021, "gdp_per_capita_ppp"] * usa.at[2021, "population"])

        changes = endpoint_changes(self.table, 1990, 2021).set_index("iso_code")
        self.assertLess(changes.at["USA", "co2_change_pct"], 0)
        self.assertGreater(changes.at["USA", "consumption_co2_change_pct"], 0)
        self.assertLess(changes.at["SWE", "co2_change_pct"], 0)
        self.assertLess(changes.at["SWE", "consumption_co2_change_pct"], 0)

    def test_missing_consumption_end_year_stays_missing(self):
        result = self.call("indexed-trend.figure", self.controls(**{"focus-country": "USA", "end-year": 2024}))
        trend = result["indexed-trend"]["figure"]["data"]
        self.assertIsNotNone(trend[1]["y"][-1])
        self.assertIsNone(trend[2]["y"][-1])
        usa = endpoint_changes(self.table, 1990, 2024).set_index("iso_code").loc["USA"]
        self.assertTrue(pd.isna(usa.consumption_co2_change_pct))
        self.assertTrue(pd.isna(usa.accounting_gap_change_mt))
        self.assertIn("0 matched pairs", result["pair-status"]["children"])
        self.assertIn("no consumption-based CO₂ values in the selected unit for 2024",
                      result["pair-status"]["children"])
        self.assertEqual(result["accounting-pairs"]["figure"]["data"], [])
        self.assertIn("No country in this group has consumption CO₂ data for both years.",
                      result["growth-coverage"]["children"])

    def test_overview_counts_only_matched_consumption_endpoints(self):
        for start, fell, matched in [(1990, 27, 39), (2000, 23, 34)]:
            with self.subTest(start=start):
                result = self.call("indexed-trend.figure", self.controls(**{"start-year": start}))
                coverage = result["growth-coverage"]["children"]
                self.assertIn(f"Consumption CO₂ also fell in {fell} of the {matched} with data for both years.",
                              coverage)

    def test_paired_snapshot_agrees_with_gap_trend_in_both_units(self):
        country = self.table.query("iso_code == 'GBR'").set_index("year")
        for unit, territorial, consumption in [
            ("per-capita", "co2_per_capita", "consumption_co2_per_capita"),
            ("total", "co2", "consumption_co2"),
        ]:
            with self.subTest(unit=unit):
                result = self.call("accounting-pairs.figure", self.controls(**{"footprint-unit": unit}))
                pairs = result["accounting-pairs"]["figure"]["data"]
                row = next(row for row in pairs[-1]["customdata"] if row[0] == "GBR")
                self.assertAlmostEqual(row[2], country.at[2021, territorial])
                self.assertAlmostEqual(row[3], country.at[2021, consumption])
                self.assertAlmostEqual(result["accounting-gap"]["figure"]["data"][0]["y"][-1], row[4])

    def test_gap_trend_shows_available_comparisons_and_names_missing_countries(self):
        controls = self.controls(**{"focus-country": "ERI", "compare-countries": ["SWE", "DEU"], "end-year": 2024})
        result = self.call("accounting-gap.figure", controls)
        lines = result["accounting-gap"]["figure"]["data"]
        self.assertEqual([line["name"] for line in lines], ["Sweden", "Germany"])
        self.assertIn("Eritrea in 1990–2024", result["gap-status"]["children"])
        for code, line in zip(["SWE", "DEU"], lines, strict=True):
            with self.subTest(country=code):
                country = self.table.query("iso_code == @code").set_index("year")
                self.assertEqual(line["x"][-2:], [2023, 2024])
                self.assertAlmostEqual(line["y"][-2], country.at[2023, "consumption_co2_per_capita"]
                                       - country.at[2023, "co2_per_capita"])
                self.assertIsNone(line["y"][-1])
                self.assertFalse(line["connectgaps"])

    def test_carbon_intensity_ranking_and_supporting_trends(self):
        controls = self.controls(**{"start-year": 2000, "focus-country": "DEU"})
        result = self.call("intensity-ranking.figure", controls)
        ranks = result["intensity-ranking"]["figure"]["data"][0]
        self.assertEqual(ranks["x"], sorted(ranks["x"]))
        germany = self.table.query("iso_code == 'DEU'").set_index("year")
        actual = 100 * (germany.at[2021, "carbon_intensity"] / germany.at[2000, "carbon_intensity"] - 1)
        self.assertAlmostEqual(ranks["x"][ranks["y"].index("Germany")], actual)
        structure = result["structural-trends"]["figure"]["data"]
        self.assertEqual(len(structure), 4)
        self.assertEqual(structure[2]["name"], "Manufacturing")
        self.assertAlmostEqual(structure[2]["y"][-1], germany.at[2021, "manufacturing_gdp_pct"])

    def test_fuel_stack_preserves_a_missing_year_and_reconciles_shares(self):
        table = self.table.copy()
        table.loc[table.iso_code.eq("GBR") & table.year.eq(2010), "oil_co2_per_capita"] = float("nan")
        figure, _ = source_figure(table, 2009, 2011, "GBR", "share")
        self.assertEqual(len({trace.stackgroup for trace in figure.data}), 2)
        self.assertTrue(all(2010 not in trace.x for trace in figure.data))
        for year in [2009, 2011]:
            self.assertAlmostEqual(sum(trace.y[0] for trace in figure.data if trace.x == (year,)), 100)

    def test_trade_chart_updates_axes_and_uses_the_actual_end_year(self):
        result = self.call("trade-scatter.figure", self.controls(**{
            "end-year": 2022, "trade-x": "population_density", "trade-y": "renewable_energy_pct",
        }))
        figure = result["trade-scatter"]["figure"]
        self.assertIn("Population density", figure["layout"]["xaxis"]["title"]["text"])
        expected = self.table.query("year == 2022 and population_density > 0").dropna(subset=["renewable_energy_pct"])
        self.assertEqual(len(figure["data"][0]["x"]), len(expected))
        self.assertEqual(set(row[0] for row in figure["data"][0]["customdata"]), set(expected.iso_code))

    def test_empty_charts_explain_which_observations_are_missing(self):
        controls = self.controls(**{"start-year": 2023, "end-year": 2024, "trade-y": "renewable_energy_pct"})
        result = self.call("trade-scatter.figure", controls)
        self.assertEqual(result["trade-scatter"]["figure"]["data"], [])
        self.assertIn("no values for “Renewable energy (% of final consumption)” in 2024",
                      result["trade-status"]["children"])
        self.assertIn("Renewable energy has no observations in this period",
                      result["structure-status"]["children"])
        self.assertTrue(result["structural-trends"]["figure"]["data"])

        result = self.call("indexed-trend.figure", self.controls(**{"focus-country": "ERI"}))
        for chart, explanation in [
            ("indexed-trend", "usable value in 1990"),
            ("accounting-gap", "No year has both territorial and consumption-based CO₂"),
            ("source-trend", "Eritrea · 1990–2021"),
        ]:
            with self.subTest(chart=chart):
                figure = result[chart]["figure"]
                self.assertEqual(figure["data"], [])
                self.assertIn(explanation, figure["layout"]["annotations"][0]["text"])
        self.assertIn("no complete fuel breakdown for Eritrea in any year", result["source-status"]["children"])
        self.assertIn("total territorial CO₂, coal, oil, and gas", result["source-status"]["children"])

        result = self.call("source-trend.figure", self.controls(**{"focus-country": "PNG", "start-year": 2000}))
        self.assertEqual(result["source-trend"]["figure"]["data"], [])
        self.assertIn("Papua New Guinea · 2000–2021",
                      result["source-trend"]["figure"]["layout"]["annotations"][0]["text"])
        self.assertIn("Papua New Guinea has complete fuel data in other years, but none in 2000–2021",
                      result["source-status"]["children"])
        result = self.call("source-trend.figure", self.controls(**{"focus-country": "PNG", "end-year": 1998}))
        self.assertTrue(result["source-trend"]["figure"]["data"])

    def test_country_clicks_comparison_limit_and_reset(self):
        inputs = {"focus-country": "GBR", "compare-countries": ["CHN", "USA", "IND"],
                  "growth-scatter": {"points": [{"customdata": ["SWE", "Sweden"]}]},
                  "world-map": {"points": [{"location": "USA"}]},
                  "intensity-ranking": {"points": [{"customdata": ["DEU"]}]},
                  "accounting-pairs": {"points": [{"customdata": ["FRA"]}]},
                  "trade-scatter": {"points": [{"customdata": ["CAN"]}]},
                  "reset": 0}
        states = {"reset-counter": 0}
        selected = self.call("focus-country.value", inputs, states, "world-map.clickData")
        self.assertEqual(selected["focus-country"]["value"], "USA")
        self.assertEqual(selected["compare-countries"]["value"], ["CHN", "IND"])
        selected = self.call("focus-country.value", inputs, states, "growth-scatter.clickData")
        self.assertEqual(selected["focus-country"]["value"], "SWE")
        for chart, code in [("intensity-ranking", "DEU"), ("accounting-pairs", "FRA"), ("trade-scatter", "CAN")]:
            selected = self.call("focus-country.value", inputs, states, f"{chart}.clickData")
            self.assertEqual(selected["focus-country"]["value"], code)
        limited = self.call("focus-country.value", inputs, states, "compare-countries.value")
        self.assertEqual(limited["compare-countries"]["value"], ["CHN", "USA"])
        reset = self.call("focus-country.value", inputs | {"reset": 1}, states, "reset.n_clicks")
        self.assertEqual(reset["focus-country"]["value"], "GBR")
        self.assertEqual(reset["compare-countries"]["value"], [])
        self.assertEqual(reset["start-year"]["value"], 1990)
        self.assertEqual(reset["end-year"]["value"], 2021)
        self.assertEqual(reset["reset-counter"]["data"], 1)
        updated = self.call("world-map.figure", self.controls(**{"focus-country": "SWE", "reset-counter": 1}))
        figure = updated["world-map"]["figure"]
        self.assertTrue(figure["layout"]["uirevision"].endswith("reset-1"))
        sweden = next(trace for trace in figure["data"] if "SWE" in trace["locations"])
        self.assertEqual(sweden["marker"]["line"]["width"][sweden["locations"].index("SWE")], 2.5)

    def test_comparison_colors_follow_the_selection_order_across_charts(self):
        for comparisons in (["SWE", "DEU"], ["DEU", "SWE"]):
            with self.subTest(comparisons=comparisons):
                controls = self.controls(**{"compare-countries": comparisons})
                result = self.call("world-map.figure", controls)
                key = result["comparison-key"]["children"]
                compared_names = ["Sweden", "Germany"] if comparisons[0] == "SWE" else ["Germany", "Sweden"]
                names = ["United Kingdom", *compared_names]
                self.assertEqual([item["props"]["children"][1] for item in key], names)
                for code, name, color in zip(["GBR", *comparisons], names, (FOCUS, *COMPARISON_COLORS), strict=True):
                    map_trace = next(t for t in result["world-map"]["figure"]["data"] if code in t["locations"])
                    level = map_trace["z"][map_trace["locations"].index(code)]
                    self.assertEqual(map_trace["colorscale"][level][1], color)
                    self.assertIn("GDP grew and territorial CO₂ fell", map_trace["hovertemplate"])

                    scatter = next(t for t in result["growth-scatter"]["figure"]["data"] if code in t["text"])
                    self.assertEqual(scatter["marker"]["color"][scatter["text"].index(code)], color)
                    self.assertIn("Absolute decoupling", scatter["customdata"][scatter["text"].index(code)])

                    trend = [t for t in result["indexed-trend"]["figure"]["data"] if t["name"].startswith(name + " ·")]
                    self.assertEqual({t["line"]["color"] for t in trend}, {color})
                    self.assertEqual({t["line"]["dash"] for t in trend}, {"solid", "dash", "dot"})

                    gap = next(t for t in result["accounting-gap"]["figure"]["data"] if t["name"] == name)
                    self.assertEqual(gap["line"]["color"], color)

                    bars = result["intensity-ranking"]["figure"]["data"][0]
                    self.assertEqual(bars["marker"]["color"][bars["y"].index(name)], color)
                    for dots in result["accounting-pairs"]["figure"]["data"][-2:]:
                        self.assertEqual(dots["marker"]["color"][dots["y"].index(name)], color)
                    trade = result["trade-scatter"]["figure"]["data"][0]
                    self.assertEqual(trade["marker"]["color"][trade["text"].index(code)], color)

    def test_csv_export_preserves_filters_and_missing(self):
        result = self.call("export-payload.data", {"export-csv": 1}, self.controls(**{"end-year": 2024}))
        payload = result["export-payload"]["data"]
        frame = pd.read_csv(io.StringIO(payload["content"]))
        self.assertEqual(set(frame.iso_code), {"GBR"})
        self.assertEqual((frame.year.min(), frame.year.max()), (1990, 2024))
        self.assertTrue(frame.loc[frame.year.eq(2024), "consumption_co2"].isna().all())
        growth = selected_rows(self.table, "GBR", ["USA", "CHN"], 2000, 2022)
        self.assertEqual(set(growth.iso_code), {"GBR", "USA", "CHN"})
        self.assertEqual(len(growth), 3 * 23)

    def test_export_bridge_writes_expected_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            bridge = SaveBridge(Path(directory))
            result = bridge.save_file("example.csv", "country,value\nTest,1\n")
            self.assertTrue(result["saved"])
            self.assertEqual((Path(directory) / "example.csv").read_text(), "country,value\nTest,1\n")
            png = b"\x89PNG\r\n\x1a\n"
            bridge.save_file("example.png", base64.b64encode(png).decode(), True)
            self.assertEqual((Path(directory) / "example.png").read_bytes(), png)
            with self.assertRaises(ValueError):
                bridge.save_file("unsupported.exe", "no")

    def test_missing_index_observations_remain_gaps(self):
        table = self.table.copy()
        table.loc[table.iso_code.eq("DEU") & table.year.eq(2000), "gdp"] = float("nan")
        fig = trend_figure(table, 1990, 2022, ["DEU"])
        self.assertTrue(pd.isna(fig.data[0].y[10]))
        self.assertFalse(fig.data[0].connectgaps)

    def test_server_releases_port(self):
        with local_server(self.app) as url:
            port = urlsplit(url).port
            with urlopen(url + "/_dash-layout", timeout=10) as response:
                self.assertEqual(response.status, 200)
        with socket.socket() as connection:
            connection.settimeout(1)
            self.assertNotEqual(connection.connect_ex(("127.0.0.1", port)), 0)


if __name__ == "__main__":
    unittest.main()
