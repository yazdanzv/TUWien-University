"""Country-year measures using the requested years and observed values."""

import math

import pandas as pd


def _period(start_year: int, end_year: int) -> None:
    if start_year >= end_year:
        raise ValueError("Select an end year later than the start year")


def percentage_change(start: float, end: float) -> float:
    """A positive baseline is required. Missing/invalid endpoints stay missing."""
    if pd.isna(start) or pd.isna(end):
        return float("nan")
    if not math.isfinite(start) or not math.isfinite(end) or start <= 0 or end < 0:
        return float("nan")
    return 100 * (end - start) / start


def decoupling_label(gdp_change: float, co2_change: float) -> str:
    """Descriptive labels from unrounded values, with no significance threshold."""
    if not math.isfinite(gdp_change) or not math.isfinite(co2_change):
        return "Unavailable"
    if gdp_change <= 0:
        return "GDP not growing"
    if co2_change < 0:
        return "Absolute decoupling"
    if co2_change == 0:
        return "GDP growth with flat emissions"
    if co2_change < gdp_change:
        return "Relative decoupling"
    if co2_change == gdp_change:
        return "Equal GDP and emissions growth"
    return "Emissions growing faster than GDP"


def endpoint_changes(table: pd.DataFrame, start_year: int, end_year: int) -> pd.DataFrame:
    """Keep every country, including those without both exact endpoints."""
    _period(start_year, end_year)
    if table.duplicated(["iso_code", "year"]).any():
        raise ValueError("Duplicate country-year keys")
    metrics = ["gdp", "co2", "consumption_co2"]
    countries = table[["iso_code", "country"]].drop_duplicates("iso_code").set_index("iso_code")
    start = table.loc[table.year.eq(start_year)].set_index("iso_code")[metrics].reindex(countries.index)
    end = table.loc[table.year.eq(end_year)].set_index("iso_code")[metrics].reindex(countries.index)
    result = countries.assign(start_year=start_year, end_year=end_year)
    for metric in metrics:
        result[f"{metric}_change_pct"] = [
            percentage_change(first, last) for first, last in zip(start[metric], end[metric])
        ]
    result["accounting_gap_change_mt"] = (
        (end["consumption_co2"] - end["co2"]) - (start["consumption_co2"] - start["co2"])
    )
    result["q1_available"] = result[["gdp_change_pct", "co2_change_pct"]].notna().all(axis=1)
    result["decoupling"] = [
        decoupling_label(gdp, co2)
        for gdp, co2 in zip(result["gdp_change_pct"], result["co2_change_pct"])
    ]
    return result.reset_index()


def indexed_trends(table: pd.DataFrame, metric: str, start_year: int, end_year: int) -> pd.DataFrame:
    """Create an explicit year grid; absent/intermediate observations remain gaps."""
    _period(start_year, end_year)
    if table.duplicated(["iso_code", "year"]).any():
        raise ValueError("Duplicate country-year keys")
    rows = []
    for iso, group in table.groupby("iso_code", sort=False):
        series = group.set_index("year")[metric].reindex(range(start_year, end_year + 1))
        baseline = series.loc[start_year]
        valid_base = pd.notna(baseline) and math.isfinite(baseline) and baseline > 0
        for year, value in series.items():
            valid = valid_base and pd.notna(value) and math.isfinite(value) and value >= 0
            rows.append({"iso_code": iso, "country": group.iloc[0]["country"],
                         "year": year, "metric": metric, "baseline_year": start_year,
                         "index": 100 * (value / baseline) if valid else float("nan")})
    return pd.DataFrame(rows)


def intensity_changes(table: pd.DataFrame, start_year: int, end_year: int) -> pd.DataFrame:
    """Rank the change in territorial CO₂ per unit of estimated real GDP."""
    _period(start_year, end_year)
    start = table.loc[table.year.eq(start_year), ["iso_code", "country", "carbon_intensity"]]
    end = table.loc[table.year.eq(end_year), ["iso_code", "carbon_intensity"]]
    pairs = start.merge(end, on="iso_code", suffixes=("_start", "_end"), validate="one_to_one")
    pairs["change_pct"] = [
        percentage_change(first, last)
        for first, last in zip(pairs.carbon_intensity_start, pairs.carbon_intensity_end)
    ]
    return pairs.dropna(subset=["change_pct"]).sort_values(["change_pct", "iso_code"])
