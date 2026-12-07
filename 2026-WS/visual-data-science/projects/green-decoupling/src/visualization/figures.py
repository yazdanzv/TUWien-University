"""Plotly figures and chart colors for the dashboard."""

from math import asinh

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.data.measures import indexed_trends, intensity_changes
from src.data.merged import CARBON_INTENSITY_UNIT, FUEL_COLUMNS, GDP_UNIT, OTHER_CO2


ABSOLUTE = "#007A68"
OTHER = "#8093A6"
NO_DATA = "#D9E1E3"
FOCUS = "#182C2B"
COMPARISON_COLORS = ("#6D3AB2", "#B34131")
GDP = "#007A68"
TERRITORIAL = "#2868B2"
CONSUMPTION = "#B65027"
OUTLINE = "#FFFFFF"
RENEWABLE = "#007A68"
MANUFACTURING = "#A14B1B"
SERVICES = "#2868B2"
FUEL_SERIES = (
    (FUEL_COLUMNS[0], "Coal", "#475766"),
    (FUEL_COLUMNS[1], "Oil", "#B66D24"),
    (FUEL_COLUMNS[2], "Gas", "#337FB0"),
    (OTHER_CO2, "Other sources", "#8B6AA3"),
)
PAIR_METRICS = {
    "per-capita": ("co2_per_capita", "consumption_co2_per_capita", "t CO₂/person"),
    "total": ("co2", "consumption_co2", "Mt CO₂"),
}
TRADE_X = {
    "gdp_per_capita_ppp": "Real GDP per person (2021 PPP $)",
    "population_density": "Population density (people/km²)",
}
TRADE_Y = {
    "trade_openness_pct": "Imports + exports (% of GDP)",
    "imports_gdp_pct": "Imports (% of GDP)",
    "exports_gdp_pct": "Exports (% of GDP)",
    "renewable_energy_pct": "Renewable energy (% of final consumption)",
}
PANEL_HEIGHT = 340
TREND_HEIGHT = 380
SCATTER_SCALE = 35
SCATTER_TICKS = (-100, -50, 0, 50, 100, 250, 500, 1000, 3000, 10000)

TREND_SERIES = (
    ("gdp", "Estimated real GDP", GDP, "solid", GDP_UNIT),
    ("co2", "Territorial CO₂", TERRITORIAL, "dash", "Mt CO₂"),
    ("consumption_co2", "Consumption CO₂", CONSUMPTION, "dot", "Mt CO₂"),
)


def country_colors(codes):
    """Match the focus and comparison colors to the selection order."""
    return dict(zip(codes, (FOCUS, *COMPARISON_COLORS)))


def base_figure(height, figure=None):
    fig = go.Figure() if figure is None else figure
    fig.update_layout(
        template="plotly_white", height=height, margin=dict(l=58, r=20, t=16, b=55),
        font=dict(family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif",
                  size=12, color="#344054"),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(bgcolor="white", font_size=12),
    )
    fig.update_xaxes(gridcolor="#E9EEED", automargin=True, ticklabelstandoff=8)
    fig.update_yaxes(gridcolor="#E9EEED", automargin=True, ticklabelstandoff=4)
    return fig


def empty_figure(message, height=PANEL_HEIGHT):
    fig = base_figure(height)
    fig.add_annotation(text=message, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig


def map_figure(changes, focus, start, end, comparisons=()):
    """Fill selected countries with their selection colors."""
    highlights = country_colors([focus, *comparisons])
    selection_levels = {code: level for level, code in enumerate(highlights, start=1)}
    fig = base_figure(PANEL_HEIGHT)
    absolute = changes.decoupling.eq("Absolute decoupling")
    groups = (
        (changes.loc[absolute], ABSOLUTE, "GDP grew and territorial CO₂ fell"),
        (changes.loc[changes.q1_available & ~absolute], OTHER, "Other growth patterns"),
        (changes.loc[~changes.q1_available], NO_DATA, "Missing endpoint data"),
    )
    for group, color, label in groups:
        if group.empty:
            continue
        fills = [color, *highlights.values()]
        fig.add_trace(go.Choropleth(
            locations=group.iso_code.tolist(), locationmode="ISO-3",
            z=[selection_levels.get(code, 0) for code in group.iso_code],
            zmin=0, zmax=len(fills) - 1, colorscale=fills, showscale=False,
            text=group.country.tolist(), showlegend=False,
            marker_line_color=[highlights.get(code, OUTLINE) for code in group.iso_code],
            marker_line_width=[2.5 if code in highlights else 0.6 for code in group.iso_code],
            hovertemplate="<b>%{text}</b><br>" + label + "<extra></extra>",
        ))
    fig.update_geos(
        projection_type="natural earth", resolution=110, showframe=False,
        showcoastlines=False, showcountries=True, countrycolor=OUTLINE,
        showland=True, landcolor=NO_DATA, bgcolor="rgba(0,0,0,0)",
        lataxis_range=[-58, 84],
    )
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), uirevision=f"map-{start}-{end}")
    return fig


def compressed_change(value):
    """Keep the sign and zero while shrinking distances between large changes."""
    return asinh(value / SCATTER_SCALE)


def scatter_axis(values, title):
    low, high = min(values.min(), 0), max(values.max(), 0)
    if max(abs(low), abs(high)) <= SCATTER_SCALE:
        ticks = range(-30, 31, 10)
    else:
        ticks = SCATTER_TICKS
    labels = [tick for tick in ticks if low <= tick <= high]
    return dict(
        title=title, rangemode="tozero",
        tickvals=[compressed_change(label) for label in labels],
        ticktext=[f"{label:,}" for label in labels],
    )


def scatter_figure(changes, start, end, focus, comparisons):
    eligible = changes.loc[changes.q1_available]
    if eligible.empty:
        return empty_figure(f"No countries can be compared from {start} to {end}.<br>"
                            "GDP and territorial CO₂ are needed in both years.")
    fig = base_figure(PANEL_HEIGHT)
    highlights = country_colors([focus, *comparisons])
    absolute = eligible.decoupling.eq("Absolute decoupling")
    for group, color in [(eligible.loc[~absolute], OTHER), (eligible.loc[absolute], ABSOLUTE)]:
        if group.empty:
            continue
        labels = group.iso_code.where(group.iso_code.isin(highlights), "")
        fig.add_trace(go.Scatter(
            x=group.gdp_change_pct.map(compressed_change).tolist(),
            y=group.co2_change_pct.map(compressed_change).tolist(),
            mode="markers+text", text=labels.tolist(), textposition="top center",
            marker=dict(size=[14 if code in highlights else 8 for code in group.iso_code],
                        color=[highlights.get(code, color) for code in group.iso_code],
                        line=dict(color=[highlights.get(code, OUTLINE) for code in group.iso_code],
                                  width=[3 if code in highlights else 0.7 for code in group.iso_code])),
            customdata=group[["iso_code", "country", "decoupling", "gdp_change_pct",
                              "co2_change_pct"]].to_numpy().tolist(),
            showlegend=False, cliponaxis=False,
            hovertemplate=("<b>%{customdata[1]}</b><br>" + f"{start}–{end}<br>"
                           "Estimated GDP: %{customdata[3]:+.1f}%<br>"
                           "Territorial CO₂: %{customdata[4]:+.1f}%<br>"
                           "%{customdata[2]}<extra></extra>"),
        ))
    fig.add_hline(y=0, line_color="#687787", line_width=1, layer="below")
    fig.add_vline(x=0, line_color="#687787", line_width=1, layer="below")
    fig.update_xaxes(**scatter_axis(eligible.gdp_change_pct, "Estimated real GDP change (%)"))
    fig.update_yaxes(**scatter_axis(eligible.co2_change_pct, "Territorial CO₂ change (%)"))
    fig.update_layout(uirevision=f"scatter-{start}-{end}")
    return fig


def trend_figure(table, start, end, codes):
    fig = base_figure(TREND_HEIGHT)
    comparing = len(codes) > 1
    highlights = country_colors(codes)
    for position, code in enumerate(codes):
        group = table.loc[table.iso_code.eq(code)]
        country = group.country.iloc[0]
        source = group.set_index("year")
        for metric, label, color, dash, unit in TREND_SERIES:
            trend = indexed_trends(group, metric, start, end)
            if trend["index"].isna().all():
                continue
            fig.add_trace(go.Scatter(
                x=trend.year.tolist(), y=trend["index"].tolist(), mode="lines+markers",
                line=dict(color=highlights[code] if comparing else color,
                          width=2.7 if position == 0 else 2, dash=dash),
                marker=dict(size=4 if comparing else 3,
                            symbol=("circle", "diamond", "square")[position]),
                name=f"{country} · {label}" if comparing else label,
                connectgaps=False, customdata=source[metric].reindex(trend.year).tolist(),
                hovertemplate=(f"<b>{country} · {label}</b><br>Year %{{x}}<br>"
                               f"Index: %{{y:,.1f}} ({start} = 100)<br>"
                               f"Observed: %{{customdata:,.1f}} {unit}<extra></extra>"),
            ))
    if not fig.data:
        return empty_figure(f"No selected GDP or CO₂ series has a usable value in {start}.<br>"
                            "An index needs a positive starting value to begin at 100.", TREND_HEIGHT)
    fig.add_hline(y=100, line_dash="dot", line_color="#687787", layer="below")
    fig.update_xaxes(title="Year", dtick=max(1, (end - start) // 6), range=[start, end])
    fig.update_yaxes(title=f"Index ({start} = 100)")
    fig.update_layout(
        uirevision=f"index-{start}-{end}-{'-'.join(codes)}",
        legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom"),
    )
    return fig


def paired_figure(table, year, codes, unit):
    """Reuse the paired dots and signed-gap ordering of the first prototype."""
    territorial, consumption, axis_unit = PAIR_METRICS[unit]
    observations = table.loc[table.year.eq(year)]
    snapshot = observations.dropna(subset=[territorial, consumption]).copy()
    if snapshot.empty:
        missing = [label for metric, label in [(territorial, "territorial"), (consumption, "consumption-based")]
                   if observations[metric].isna().all()]
        reason = (f"The dataset has no {' or '.join(missing)} CO₂ values in the selected unit for {year}."
                  if missing else f"No country has both CO₂ measures in the selected unit for {year}.")
        return empty_figure(f"No footprint comparison is available for {year}.<br>"
                            "Each country needs both CO₂ measures in that year.", 410), (
            f"0 matched pairs · {year}. {reason}"
        )
    snapshot["gap"] = snapshot[consumption] - snapshot[territorial]
    pairs = snapshot.sort_values(["gap", "iso_code"], ascending=[False, True])
    # Show the selected countries alongside both ends of the accounting gap.
    high = pairs.loc[pairs.gap.gt(0)].head(4)
    low = pairs.loc[pairs.gap.lt(0)].tail(4)
    selected = pairs.loc[pairs.iso_code.isin(codes)]
    shown_codes = set(pd.concat([selected, high, low]).iso_code)
    shown = pairs.loc[pairs.iso_code.isin(shown_codes)]
    if shown.empty:
        shown = pairs.head(8)

    fig = base_figure(410)
    highlights = country_colors(codes)
    for row in shown.itertuples():
        fig.add_trace(go.Scatter(
            x=[getattr(row, territorial), getattr(row, consumption)],
            y=[row.country, row.country], mode="lines",
            line=dict(color=highlights.get(row.iso_code, NO_DATA),
                      width=2.5 if row.iso_code in highlights else 2),
            hoverinfo="skip", showlegend=False,
        ))
    custom = shown[["iso_code", "country", territorial, consumption, "gap"]].to_numpy().tolist()
    for metric, label, symbol, color in [
        (territorial, "Territorial", "circle", TERRITORIAL),
        (consumption, "Consumption", "diamond", CONSUMPTION),
    ]:
        fig.add_trace(go.Scatter(
            x=shown[metric].tolist(), y=shown.country.tolist(), mode="markers", name=label,
            marker=dict(color=[highlights.get(code, color) for code in shown.iso_code], symbol=symbol,
                        size=[13 if code in highlights else 9 for code in shown.iso_code],
                        line=dict(width=[2 if code in highlights else 1 for code in shown.iso_code],
                                  color=[highlights.get(code, OUTLINE) for code in shown.iso_code])),
            customdata=custom,
            hovertemplate=(f"<b>%{{customdata[1]}}</b> · {year}<br>"
                           f"Territorial: %{{customdata[2]:,.2f}} {axis_unit}<br>"
                           f"Consumption: %{{customdata[3]:,.2f}} {axis_unit}<br>"
                           f"Consumption − territorial: %{{customdata[4]:+,.2f}} {axis_unit}<extra></extra>"),
        ))
    fig.update_yaxes(categoryorder="array", categoryarray=shown.country.tolist(),
                     autorange="reversed", showgrid=False)
    fig.update_xaxes(title=axis_unit, rangemode="tozero")
    fig.update_layout(
        uirevision=f"pairs-{year}-{unit}", margin=dict(l=115, r=20, t=34, b=55),
        legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom"),
    )
    status = f"{year} · {len(shown)} displayed of {len(pairs)} countries with both observations."
    if codes[0] not in shown_codes:
        status += f" The selected country is missing one or both CO₂ measures for {year}."
    return fig, status


def gap_figure(table, start, end, codes, unit):
    """Compare net imported CO₂ where both measures exist for a country-year."""
    territorial, consumption, axis_unit = PAIR_METRICS[unit]
    years = range(start, end + 1)
    fig = base_figure(410)
    plotted = []
    missing = []
    for code, color in country_colors(codes).items():
        country = table.loc[table.iso_code.eq(code)]
        name = country.country.iloc[0]
        group = country.set_index("year").reindex(years)
        values = group[consumption] - group[territorial]
        if values.isna().all():
            missing.append(name)
            continue
        plotted.append(values)
        fig.add_trace(go.Scatter(
            x=values.index.tolist(), y=values.tolist(), mode="lines+markers", name=name,
            line=dict(color=color, width=2.5), marker=dict(size=4), connectgaps=False,
            hovertemplate=(f"<b>{name}</b> · %{{x}}<br>"
                           f"Net imported CO₂: %{{y:+,.2f}} {axis_unit}<extra></extra>"),
        ))
    status = ""
    if missing:
        status = f"No matched CO₂ data for {', '.join(missing)} in {start}–{end}."
    if not plotted:
        heading = f"{missing[0]} · {start}–{end}" if len(missing) == 1 else f"{start}–{end}"
        return empty_figure(f"{heading}<br>No year has both territorial and consumption-based CO₂.", 410), status

    fig.add_hline(y=0, line_color=OTHER, line_width=1, layer="below")
    fig.update_xaxes(title="Year", range=[start, end], dtick=max(1, (end - start) // 6))
    low = min(0, *(series.min() for series in plotted))
    high = max(0, *(series.max() for series in plotted))
    padding = max(high - low, 1) * 0.06
    fig.update_yaxes(title=f"Consumption − territorial ({axis_unit})", range=[low - padding, high + padding])
    fig.update_layout(
        uirevision=f"gap-{'-'.join(codes)}-{start}-{end}-{unit}",
        showlegend=len(codes) > 1, legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom"),
    )
    return fig, status


def intensity_ranking(table, start, end, codes):
    ranking = intensity_changes(table, start, end)
    declining = ranking.loc[ranking.change_pct.lt(0)]
    leading = declining.head(8)
    shown = ranking.loc[ranking.iso_code.isin([*leading.iso_code, *codes])]
    if shown.empty:
        reason = ("A ranking needs usable carbon intensity in both years."
                  if ranking.empty else
                  "No countries reduced carbon intensity, and the selected countries lack usable values in both years.")
        return empty_figure(f"No countries to rank for {start}–{end}.", 408), (
            f"{len(ranking)} countries with valid endpoints · {start}–{end}. {reason}"
        )
    fig = base_figure(408)
    highlights = country_colors(codes)
    fig.add_trace(go.Bar(
        x=shown.change_pct.tolist(), y=shown.country.tolist(), orientation="h",
        marker_color=[highlights.get(row.iso_code, ABSOLUTE if row.change_pct < 0 else OTHER)
                      for row in shown.itertuples()],
        customdata=shown[["iso_code", "country", "carbon_intensity_start", "carbon_intensity_end"]].to_numpy().tolist(),
        text=[f"{value:+.1f}%" for value in shown.change_pct], textposition="outside", cliponaxis=False,
        hovertemplate=("<b>%{customdata[1]}</b><br>Change: %{x:+.1f}%<br>"
                       f"%{{customdata[2]:.3f}} → %{{customdata[3]:.3f}} {CARBON_INTENSITY_UNIT}<extra></extra>"),
    ))
    low, high = min(shown.change_pct.min(), 0), max(shown.change_pct.max(), 0)
    padding = max(high - low, 1) * 0.19
    fig.update_xaxes(title="Change in territorial CO₂ per unit of real GDP (%)",
                     range=[low - padding, high + padding])
    fig.update_yaxes(categoryorder="array", categoryarray=shown.country.tolist(),
                     autorange="reversed", showgrid=False)
    fig.update_layout(uirevision=f"intensity-rank-{start}-{end}", margin=dict(l=115, r=52, t=16, b=60))
    status = f"{len(declining)} of {len(ranking)} countries with valid endpoints reduced carbon intensity · {start}–{end}."
    if codes[0] not in set(ranking.iso_code):
        status += f" The selected country lacks usable carbon intensity in {start}, {end}, or both."
    return fig, status


def structural_figure(table, start, end, focus):
    country = table.loc[table.iso_code.eq(focus)]
    group = country.set_index("year").reindex(range(start, end + 1))
    series = (
        ("carbon_intensity", "Carbon intensity", GDP, "solid", 1, CARBON_INTENSITY_UNIT),
        ("renewable_energy_pct", "Renewable energy", RENEWABLE, "solid", 2, "% of final energy"),
        ("manufacturing_gdp_pct", "Manufacturing", MANUFACTURING, "dash", 2, "% of GDP"),
        ("services_gdp_pct", "Services", SERVICES, "dot", 2, "% of GDP"),
    )
    status = f"{country.country.iloc[0]} · {start}–{end}"
    if group[[metric for metric, *_ in series]].isna().all().all():
        return empty_figure(f"No structural observations for {start}–{end}.", 408), (
            f"{status}. Carbon intensity, renewables, manufacturing, and services are all missing in this period."
        )
    fig = base_figure(408, make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.11))
    endpoint_changes = []
    for metric, label, color, dash, row, unit in series:
        values = group[metric]
        fig.add_trace(go.Scatter(
            x=values.index.tolist(), y=values.tolist(), mode="lines+markers", name=label,
            line=dict(color=color, width=2.3, dash=dash), marker=dict(size=4),
            connectgaps=False, showlegend=row == 2,
            hovertemplate=f"{label}<br>Year %{{x}}: %{{y:,.2f}} {unit}<extra></extra>",
        ), row=row, col=1)
        if values.isna().all():
            endpoint_changes.append(f"{label} has no observations in this period")
        elif row == 2:
            missing_years = [str(year) for year in (start, end) if pd.isna(values.at[year])]
            if missing_years:
                endpoint_changes.append(f"{label} missing in {' and '.join(missing_years)}")
            else:
                change = values.at[end] - values.at[start]
                endpoint_changes.append(f"{label} {change:+.1f} pp")
    fig.update_xaxes(range=[start, end], dtick=max(1, (end-start)//6))
    fig.update_xaxes(title="Year", row=2, col=1)
    fig.update_yaxes(title=CARBON_INTENSITY_UNIT, rangemode="tozero", row=1, col=1)
    fig.update_yaxes(title="Share (%)", range=[0, 100], row=2, col=1)
    fig.update_layout(uirevision=f"structure-{focus}-{start}-{end}", margin=dict(l=72, r=20, t=44, b=46),
                      legend=dict(orientation="h", x=0, y=1.03, yanchor="bottom"))
    return fig, " · ".join([status, *endpoint_changes])


def source_figure(table, start, end, focus, mode):
    """Stack complete years only, splitting the stack at missing observations."""
    measures = [column for column, *_ in FUEL_SERIES]
    country = table.loc[table.iso_code.eq(focus)]
    years = range(start, end + 1)
    values = country.set_index("year")[measures].reindex(years)
    totals = values.sum(axis=1, min_count=len(measures))
    is_share = mode == "share"
    available = totals.gt(0) if is_share else totals.notna()
    if not available.any():
        name = country.country.iloc[0] if not country.empty else focus
        period = f"{start}–{end}"
        if is_share and totals.notna().any():
            reason = (f"{name} has complete fuel data in {period}, but none of those years have "
                      "a positive emissions total. A positive total is needed to calculate shares.")
        else:
            if country[measures].notna().all(axis=1).any():
                reason = f"{name} has complete fuel data in other years, but none in {period}."
            else:
                reason = f"The dataset has no complete fuel breakdown for {name} in any year."
            reason += " A complete year needs values for total territorial CO₂, coal, oil, and gas."
        heading = f"{name} · {period}<br>No usable fuel breakdown in the selected years."
        return empty_figure(heading, 360), reason
    plot = values.div(totals, axis=0).mul(100) if is_share else values
    axis_unit = "%" if is_share else "t CO₂/person"
    fig = base_figure(360)
    runs = available.ne(available.shift()).cumsum()
    first_run = runs.loc[available].iloc[0]
    for run, segment in plot.loc[available].groupby(runs.loc[available], sort=False):
        for metric, label, color in FUEL_SERIES:
            fig.add_trace(go.Scatter(
                x=segment.index.tolist(), y=segment[metric].tolist(), mode="lines",
                stackgroup=f"complete-{run}", line=dict(color=color, width=0.8), fillcolor=color,
                name=label, legendgroup=metric, showlegend=bool(run == first_run), connectgaps=False,
                hovertemplate=f"{label}<br>Year %{{x}}: %{{y:,.2f}} {axis_unit}<extra></extra>",
            ))
    fig.update_xaxes(title="Year", range=[start, end], dtick=max(1, (end-start)//6))
    fig.update_yaxes(title="Share of territorial CO₂ (%)" if is_share else "Territorial CO₂ (t/person)",
                     rangemode="tozero")
    if is_share:
        fig.update_yaxes(range=[0, 100])
    fig.update_layout(uirevision=f"sources-{focus}-{start}-{end}-{mode}", margin=dict(t=34),
                      legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom"))
    status = f"{int(available.sum())} of {len(years)} selected years have a complete breakdown."
    return fig, status


def trade_figure(table, year, x_metric, y_metric, focus, comparisons=()):
    snapshot = table.loc[table.year.eq(year)]
    x_available = snapshot[x_metric].gt(0)
    y_available = snapshot[y_metric].notna()
    visible = snapshot.loc[x_available & y_available]
    count = f"{len(visible)} of {len(snapshot)} countries with both selected measures · {year}."
    if visible.empty:
        x_label = f"“{TRADE_X[x_metric]}”"
        y_label = f"“{TRADE_Y[y_metric]}”"
        if not y_available.any():
            reason = f"The dataset contains no values for {y_label} in {year}."
        elif not x_available.any():
            reason = f"The horizontal axis needs positive values for {x_label}, and none are available for {year}."
        else:
            reason = f"No country has both a positive value for {x_label} and a value for {y_label} in {year}."
        return empty_figure(f"No countries to plot for {year}.", 390), f"{count} {reason}"
    fig = base_figure(390)
    fields = [
        ("gdp_per_capita_ppp", "Real GDP per person", " int’l $"),
        ("population_density", "Population density", " people/km²"),
        ("imports_gdp_pct", "Imports", "% of GDP"),
        ("exports_gdp_pct", "Exports", "% of GDP"),
        ("renewable_energy_pct", "Renewable energy", "%"),
        ("trade_openness_pct", "Imports + exports", "% of GDP"),
    ]
    highlights = country_colors([focus, *comparisons])
    hover = ["<b>%{customdata[1]}</b>", str(year)]
    custom = visible[["iso_code", "country"]].copy()
    for index, (column, label, suffix) in enumerate(fields, start=2):
        custom[column] = visible[column].map(
            lambda value: "Unavailable" if pd.isna(value) else f"{value:,.1f}{suffix}"
        )
        hover.append(f"{label}: %{{customdata[{index}]}}")
    fig.add_trace(go.Scatter(
        x=visible[x_metric].tolist(), y=visible[y_metric].tolist(),
        customdata=custom.to_numpy().tolist(),
        mode="markers+text", text=visible.iso_code.where(visible.iso_code.isin(highlights), "").tolist(),
        textposition="top center",
        marker=dict(color=[highlights.get(code, OTHER) for code in visible.iso_code],
                    size=[14 if code in highlights else 8 for code in visible.iso_code],
                    line=dict(color=[highlights.get(code, OUTLINE) for code in visible.iso_code],
                              width=[2 if code in highlights else 0.6 for code in visible.iso_code])),
        hovertemplate="<br>".join(hover) + "<extra></extra>", cliponaxis=False,
    ))
    fig.update_xaxes(title=f"{TRADE_X[x_metric]} · log scale", type="log", minorloglabels="none")
    fig.update_yaxes(title=TRADE_Y[y_metric], rangemode="tozero")
    fig.update_layout(uirevision=f"trade-{year}-{x_metric}-{y_metric}", showlegend=False)
    if not visible.iso_code.eq(focus).any():
        count += " Focus country has missing data for these axes."
    return fig, count
