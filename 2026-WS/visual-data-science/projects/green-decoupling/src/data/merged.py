"""Load country-year observations for the dashboard's active research views."""

import pandas as pd


FUEL_COLUMNS = ("coal_co2_per_capita", "oil_co2_per_capita", "gas_co2_per_capita")
OTHER_CO2 = "other_co2_per_capita"
VALUE_COLUMNS = (
    "population", "gdp_per_capita_ppp", "co2", "consumption_co2",
    "co2_per_capita", "consumption_co2_per_capita", *FUEL_COLUMNS,
    "renewable_energy_pct", "manufacturing_gdp_pct", "services_gdp_pct",
    "exports_gdp_pct", "imports_gdp_pct", "population_density",
)
GDP_UNIT = "constant 2021 international $"
CARBON_INTENSITY_UNIT = "kg CO₂ per PPP dollar"


def load_merged_data(path):
    table = pd.read_csv(path, dtype={"iso_code": "string"})
    required = {"country", "iso_code", "year", *VALUE_COLUMNS}
    if missing := required.difference(table.columns):
        raise ValueError(f"Missing columns in {path.name}: {', '.join(sorted(missing))}")
    if table[["country", "iso_code", "year"]].isna().any().any():
        raise ValueError(f"Missing country or year in {path.name}")
    if table.duplicated(["iso_code", "year"]).any():
        raise ValueError(f"Duplicate country-year keys in {path.name}")
    table[list(VALUE_COLUMNS)] = table[list(VALUE_COLUMNS)].apply(pd.to_numeric)
    population = table["population"].where(table["population"] > 0)
    per_capita = table["gdp_per_capita_ppp"].where(table["gdp_per_capita_ppp"] > 0)
    table["gdp"] = per_capita * population
    table["accounting_gap_mt"] = table["consumption_co2"] - table["co2"]
    table["carbon_intensity"] = table["co2"] * 1_000_000_000 / table["gdp"]
    table["trade_openness_pct"] = table["exports_gdp_pct"] + table["imports_gdp_pct"]
    fuel_sum = table[list(FUEL_COLUMNS)].sum(axis=1, min_count=len(FUEL_COLUMNS))
    residual = table["co2_per_capita"] - fuel_sum
    # Each input is rounded to 0.001 t/person in the merged file.
    table[OTHER_CO2] = residual.where(residual >= -0.00201).clip(lower=0)
    return table.sort_values(["iso_code", "year"]).reset_index(drop=True)
