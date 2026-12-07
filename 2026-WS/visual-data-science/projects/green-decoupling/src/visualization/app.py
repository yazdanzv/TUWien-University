"""Green Decoupling research dashboard and linked Dash controls."""

import sys
from functools import partial
from pathlib import Path

import pandas as pd
from dash import Dash, Input, Output, State, ctx, dcc, html, no_update

from src.data.measures import endpoint_changes
from src.data.merged import CARBON_INTENSITY_UNIT, GDP_UNIT, load_merged_data
from src.visualization.figures import (
    ABSOLUTE, NO_DATA, OTHER, PANEL_HEIGHT, TRADE_X, TRADE_Y, TREND_HEIGHT,
    country_colors, empty_figure, gap_figure, intensity_ranking, map_figure, paired_figure,
    scatter_figure, source_figure, structural_figure, trade_figure, trend_figure,
)


ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
DATA_NAME = "green_growth_merged.csv"
DEFAULT_FOCUS = "GBR"
DEFAULT_START = 1990
DEFAULT_END = 2021
DEFAULT_GRAPH_CONFIG = {
    "displaylogo": False,
    "responsive": True,
    "scrollZoom": False,
    "modeBarButtonsToRemove": ["toImage", "sendChartToCloud", "lasso2d", "select2d"],
}
DEFAULT_VIEW = "growth"
DEFAULT_SOURCE_MODE = "amount"
DEFAULT_FOOTPRINT_UNIT = "per-capita"
DEFAULT_TRADE_X = "gdp_per_capita_ppp"
DEFAULT_TRADE_Y = "trade_openness_pct"

GROWTH_CHARTS = {
    "growth-scatter": "Growth scatter",
    "world-map": "World map",
    "indexed-trend": "Country trend",
    "intensity-ranking": "Carbon-intensity ranking",
    "structural-trends": "Energy and economic structure",
    "source-trend": "Fuel breakdown",
}
FOOTPRINT_CHARTS = {
    "accounting-pairs": "Territorial and consumption CO₂",
    "accounting-gap": "Net imported CO₂",
    "trade-scatter": "Trade and demographics",
}
CHART_IDS = (*GROWTH_CHARTS, *FOOTPRINT_CHARTS)
CHART_HEIGHTS = (PANEL_HEIGHT, PANEL_HEIGHT, TREND_HEIGHT, 408, 408, 360, 410, 410, 390)
TABLE_COLUMNS = (
    ("country", "Country"), ("year", "Year"), ("gdp", "Estimated GDP"),
    ("co2", "Territorial CO₂ (Mt)"), ("consumption_co2", "Consumption CO₂ (Mt)"),
    ("accounting_gap_mt", "Net imported CO₂ (Mt)"),
    ("carbon_intensity", f"Carbon intensity ({CARBON_INTENSITY_UNIT})"),
    ("renewable_energy_pct", "Renewables (%)"),
    ("manufacturing_gdp_pct", "Manufacturing (% of GDP)"),
    ("services_gdp_pct", "Services (% of GDP)"),
    ("coal_co2_per_capita", "Coal CO₂ (t/person)"),
    ("oil_co2_per_capita", "Oil CO₂ (t/person)"),
    ("gas_co2_per_capita", "Gas CO₂ (t/person)"),
    ("other_co2_per_capita", "Other CO₂ (t/person)"),
    ("imports_gdp_pct", "Imports (% of GDP)"),
    ("exports_gdp_pct", "Exports (% of GDP)"),
    ("population_density", "Population density (people/km²)"),
)


def load_data():
    return load_merged_data(ROOT / "data" / DATA_NAME)


def selected_rows(table, focus, comparisons, start, end):
    if start is None or end is None or start >= end:
        return table.iloc[:0]
    return table.loc[
        table.iso_code.isin([focus, *(comparisons or [])]) & table.year.between(start, end)
    ]


def data_table(frame):
    return html.Div(html.Table([
        html.Caption(f"Estimated GDP is in {GDP_UNIT}."),
        html.Thead(html.Tr([html.Th(label, scope="col") for _, label in TABLE_COLUMNS])),
        html.Tbody([html.Tr([html.Td(
            "Unavailable" if pd.isna(row[column]) else
            f"{row[column]:,.2f}" if column not in {"country", "year"} else str(row[column])
        ) for column, _ in TABLE_COLUMNS]) for _, row in frame.iterrows()]),
    ]), className="table-scroll", role="region", tabIndex=0, **{"aria-label": "Selected country data"})


def country_summary(row, start, end):
    metrics = [
        ("Estimated real GDP", row.gdp_change_pct),
        ("Territorial CO₂", row.co2_change_pct),
        ("Consumption CO₂", row.consumption_co2_change_pct),
    ]
    facts = [
        html.Span([label, html.Strong("Unavailable" if pd.isna(value) else f"{value:+.1f}%")])
        for label, value in metrics
    ]
    gap = row.accounting_gap_change_mt
    if pd.isna(gap):
        gap_note = "Net imported CO₂ change unavailable for these endpoints."
    else:
        gap_note = f"Net imported CO₂ changed by {gap:+,.1f} Mt between the two years."
    return html.Div([
        html.Div([html.H2(row.country), html.P(f"{start}–{end} · {row.decoupling}")]),
        html.Div(facts, className="country-metrics"),
        html.P(gap_note, className="chart-note"),
    ], className="country-summary")


def field(label, component, class_name=""):
    return html.Div(
        [html.Label(label, id=f"label-{component.id}", htmlFor=component.id), component],
        className=f"field {class_name}",
    )


def chart_section(title, subtitle, graph_id, figure, config=None, *,
                  controls=None, status_id=None, status="", note=None, country=None):
    title_id = f"{graph_id}-title"
    description_id = f"{graph_id}-description"
    note_id = f"{graph_id}-note" if note else None
    heading = [title, html.Span(f" · {country}", id=f"{graph_id}-country")] if country else title
    return html.Section([
        html.H2(heading, id=title_id),
        html.P(subtitle, id=description_id, className="chart-description"),
        controls,
        # Keep a concrete host height when Plotly resizes inside WebKit.
        html.Div(dcc.Graph(id=graph_id, figure=figure, config=config or DEFAULT_GRAPH_CONFIG,
                           responsive=True, style={"height": f"{figure.layout.height}px"},
                           className="plot"),
                 role="group", **{"aria-labelledby": f"{title_id} {description_id}", "aria-describedby": note_id}),
        html.P(status, id=status_id, className="chart-note", **{"aria-live": "polite"}) if status_id else None,
        html.P(note, id=note_id, className="chart-note") if note else None,
    ], className="chart-section")


def choice(label, control_id, options, value):
    return field(label, dcc.Dropdown(
        [{"label": label, "value": key} for key, label in options.items()],
        value, id=control_id, clearable=False, searchable=False,
    ))


def chart_downloads(group_id, charts, hidden=False):
    return html.Div([
        html.Button(label, className="quiet-button png-export", **{"data-chart": chart_id})
        for chart_id, label in charts.items()
    ], id=group_id, className="chart-downloads", hidden=hidden)


def render_dashboard(table, all_codes, focus, comparisons, start, end, reset_counter,
                     source_mode, footprint_unit, trade_x, trade_y):
    """Build the figures and their status messages from the active filters."""
    if focus not in all_codes:
        focus = DEFAULT_FOCUS
    if start is None or end is None or start >= end:
        note = "Choose a start year before the end year."
        return (*[empty_figure(note, height) for height in CHART_HEIGHTS], [], note, "", "", "", "", "", "", [])
    changes = endpoint_changes(table, start, end)
    row = changes.loc[changes.iso_code.eq(focus)].iloc[0]
    comparisons = [code for code in (comparisons or []) if code in all_codes and code != focus][:2]
    codes = [focus, *comparisons]
    ranking, ranking_status = intensity_ranking(table, start, end, codes)
    structure, structure_status = structural_figure(table, start, end, focus)
    sources, source_status = source_figure(table, start, end, focus, source_mode)
    pairs, pair_status = paired_figure(table, end, codes, footprint_unit)
    gap, gap_status = gap_figure(table, start, end, codes, footprint_unit)
    trade, trade_status = trade_figure(table, end, trade_x, trade_y, focus, comparisons)
    figures = (
        scatter_figure(changes, start, end, focus, comparisons),
        map_figure(changes, focus, start, end, comparisons),
        trend_figure(table, start, end, codes),
        ranking, structure, sources, pairs, gap, trade,
    )
    for figure in figures:
        figure.update_layout(uirevision=f"{figure.layout.uirevision}-reset-{reset_counter}")
    absolute = changes.decoupling.eq("Absolute decoupling")
    absolute_count = absolute.sum()
    coverage = f"{absolute_count} of {changes.q1_available.sum()} countries with valid endpoints grew while territorial CO₂ fell."
    consumption_changes = changes.loc[absolute, "consumption_co2_change_pct"].dropna()
    if not consumption_changes.empty:
        fell = consumption_changes.lt(0).sum()
        coverage += f" Consumption CO₂ also fell in {fell} of the {len(consumption_changes)} with data for both years."
    elif absolute_count:
        coverage += " No country in this group has consumption CO₂ data for both years."
    names = changes.set_index("iso_code").country
    country_key = [
        html.Li([html.Span(style={"background": color}, **{"aria-hidden": "true"}), names.at[code]])
        for code, color in country_colors(codes).items()
    ]
    return (*figures, country_summary(row, start, end), coverage, ranking_status, structure_status,
            source_status, pair_status, gap_status, trade_status, country_key)


def build_layout(country_options, years, initial, map_config):
    """Build the controls, chart panels, and data section."""
    charts = dict(zip(CHART_IDS, initial[:len(CHART_IDS)], strict=True))
    focus_name = next(option["label"] for option in country_options if option["value"] == DEFAULT_FOCUS)
    (summary, coverage, ranking_status, structure_status, source_status,
     pair_status, gap_status, trade_status, country_key) = initial[len(CHART_IDS):]
    return html.Main([
        dcc.Store(id="reset-counter", data=0), dcc.Store(id="export-payload"), dcc.Store(id="export-result"),
        html.Header([
            html.H1("Green Decoupling"),
            html.P("Where did economies grow while territorial CO₂ fell, and how did their consumption footprints change?",
                   className="intro"),
        ], className="page-header"),
        html.Div([
            field("Country", dcc.Dropdown(country_options, DEFAULT_FOCUS, id="focus-country", clearable=False),
                  "country-field"),
            field("Start year", dcc.Dropdown([year for year in years if year < DEFAULT_END], DEFAULT_START,
                  id="start-year", clearable=False, searchable=False)),
            field("End year", dcc.Dropdown([year for year in years if year > DEFAULT_START], DEFAULT_END,
                  id="end-year", clearable=False, searchable=False)),
            field("Compare countries", dcc.Dropdown(country_options, [], id="compare-countries", multi=True,
                  placeholder="Add up to two"), "comparison-field"),
            html.Button("Reset filters", id="reset", n_clicks=0, className="reset-button"),
        ], className="control-bar"),
        html.P(id="comparison-note", className="control-note", **{"aria-live": "polite"}),
        html.Ul(country_key, id="comparison-key", className="chart-key comparison-key",
                **{"aria-label": "Selected country colors"}),
        html.Fieldset([
            html.Legend("Dashboard view", className="visually-hidden"),
            dcc.RadioItems(
                [{"label": "Growth & transitions", "value": "growth"},
                 {"label": "Footprints & trade", "value": "footprints"}],
                DEFAULT_VIEW, id="view", className="view-options",
                inputClassName="view-input", labelClassName="view-option",
            ),
        ], className="view-switch"),
        html.Section([
            html.Div([
                html.P(coverage, id="growth-coverage", **{"aria-live": "polite"}),
                html.Ul([
                    html.Li([html.Span(style={"background": color}, **{"aria-hidden": "true"}), label])
                    for color, label in [(ABSOLUTE, "GDP up, CO₂ down"), (OTHER, "Other patterns"), (NO_DATA, "No data")]
                ], className="chart-key", **{"aria-label": "Decoupling colors for other countries"}),
            ], className="overview-note"),
            html.Div([
                chart_section("Growth and territorial CO₂", "Select a country to see its trend. Both axes compress large changes.",
                              "growth-scatter", charts["growth-scatter"]),
                chart_section("World map", "Select a country on the map. Hover to see its decoupling status.",
                              "world-map", charts["world-map"], map_config),
            ], className="overview-grid"),
            html.Div(id="summary", children=summary, **{"aria-live": "polite"}),
            chart_section("GDP and CO₂ over time",
                          "Index starts at 100 in the selected start year. Lines break at missing observations.",
                          "indexed-trend", charts["indexed-trend"]),
            html.H2("Energy and economic structure", className="section-heading"),
            html.Div([
                chart_section("Largest falls in carbon intensity",
                              "Eight largest declines and selected countries. Select a bar to see its trends.",
                              "intensity-ranking", charts["intensity-ranking"],
                              status_id="ranking-status", status=ranking_status),
                chart_section("Carbon intensity, renewables and industry",
                              "CO₂ per unit of real GDP (constant 2021 PPP dollars), plus renewable energy and sector shares.",
                              "structural-trends", charts["structural-trends"],
                              status_id="structure-status", status=structure_status, country=focus_name,
                              note="PPP stands for purchasing power parity. One 2021 PPP dollar "
                                   "represents what one U.S. dollar could buy in the U.S. in 2021."),
            ], className="overview-grid"),
            html.Div(chart_section(
                "Territorial CO₂ by source", "Coal, oil, gas and the remaining territorial CO₂.",
                "source-trend", charts["source-trend"],
                controls=html.Div(choice("Display", "source-units",
                                         {"amount": "Tonnes per person", "share": "Share of territorial CO₂"},
                                         DEFAULT_SOURCE_MODE), className="chart-controls"),
                status_id="source-status", status=source_status, country=focus_name,
            ), className="section-spacing"),
        ], id="growth-panel", **{"aria-label": "Growth and transitions"}),
        html.Section([
            html.Div([
                chart_section("Territorial and consumption CO₂",
                              "Selected countries and the largest gaps in the end year. "
                              "Circles show territorial CO₂ and diamonds show consumption CO₂.",
                              "accounting-pairs", charts["accounting-pairs"],
                              controls=html.Div(choice("Unit", "footprint-unit",
                                                       {"per-capita": "Tonnes per person", "total": "Million tonnes"},
                                                       DEFAULT_FOOTPRINT_UNIT), className="chart-controls"),
                              status_id="pair-status", status=pair_status),
                chart_section("Net imported CO₂ over time",
                              "Positive values mean consumption emissions exceed territorial emissions. "
                              "Lines break in years missing either measure.",
                              "accounting-gap", charts["accounting-gap"], status_id="gap-status", status=gap_status),
            ], className="overview-grid"),
            html.Div(chart_section(
                "Trade, energy and demographics",
                "End-year comparison. Switch axes to explore how trade and renewable energy vary with wealth and density.",
                "trade-scatter", charts["trade-scatter"],
                controls=html.Div([
                    choice("Horizontal axis", "trade-x", TRADE_X, DEFAULT_TRADE_X),
                    choice("Vertical axis", "trade-y", TRADE_Y, DEFAULT_TRADE_Y),
                ], className="chart-controls"),
                status_id="trade-status", status=trade_status,
            ), className="section-spacing"),
        ], id="footprints-panel", hidden=True, **{"aria-label": "Footprints and trade"}),
        html.Section([
            html.Div([
                html.H2("Data and methods"),
                html.Button("Download selected data", id="export-csv", n_clicks=0, className="reset-button"),
            ], className="chart-heading"),
            html.P(id="export-status", className="chart-note", **{"aria-live": "polite"}),
            html.Details([
                html.Summary("Download chart PNG"),
                chart_downloads("growth-downloads", GROWTH_CHARTS),
                chart_downloads("footprint-downloads", FOOTPRINT_CHARTS, hidden=True),
            ]),
            html.Details([html.Summary("Show data table"), html.Div(id="data-table")]),
            html.Details([
                html.Summary("Sources and definitions"),
                html.P(f"Total real GDP is estimated as GDP per person (PPP, {GDP_UNIT}) multiplied by population from the merged dataset. Carbon intensity uses territorial CO₂ in kilograms divided by that same GDP estimate."),
                html.P("Territorial CO₂ is emitted within a country’s borders. Consumption CO₂ adjusts for emissions embodied in trade. Net imported CO₂ is consumption minus territorial emissions. These patterns describe accounting and observed changes. Identifying causes requires additional evidence."),
                html.P("Absolute decoupling means estimated GDP rose while territorial CO₂ fell. Changes use the selected endpoints. The index is 100 × value divided by the selected start-year value. Missing observations appear as gaps or unavailable values."),
                html.P("The growth scatter uses a symmetric compressed scale. Axis labels and hover values show the original percentages."),
                html.P("Renewables are measured as a share of final energy consumption. Manufacturing and services are shares of GDP. Change in a share is shown in percentage points."),
                html.P("Other sources in the fuel breakdown are the territorial per-person total minus coal, oil and gas. Small negative remainders from rounding are displayed as zero. Each stack needs a complete year and shares use the displayed sum."),
                html.P("Data: green_growth_merged.csv, combining Our World in Data CO₂ data and World Bank World Development Indicators. World geometry: Plotly.js."),
            ], className="methods"),
        ], className="data-section"),
        html.Footer([
            html.Div("TU Wien · Visual Data Science · Group 16"),
            html.Div("Created by Yazdan Zandiyevakili and Ben Barth"),
        ]),
    ], className="app-shell")

def register_callbacks(app, table, all_codes, years, render):
    """Connect the existing live controls and exports to the dashboard."""
    @app.callback(
        Output("focus-country", "value"), Output("compare-countries", "value"),
        Output("comparison-note", "children"), Output("reset-counter", "data"),
        Output("start-year", "value"), Output("end-year", "value"),
        Output("view", "value"), Output("source-units", "value"), Output("footprint-unit", "value"),
        Output("trade-x", "value"), Output("trade-y", "value"),
        Input("focus-country", "value"), Input("compare-countries", "value"),
        Input("growth-scatter", "clickData"), Input("world-map", "clickData"),
        Input("intensity-ranking", "clickData"), Input("accounting-pairs", "clickData"),
        Input("trade-scatter", "clickData"),
        Input("reset", "n_clicks"),
        State("reset-counter", "data"), prevent_initial_call=True,
    )
    def select_country(focus, comparisons, scatter_click, map_click, rank_click, pair_click, trade_click,
                       _reset, counter):
        if ctx.triggered_id == "reset":
            return (DEFAULT_FOCUS, [], "", counter + 1, DEFAULT_START, DEFAULT_END, DEFAULT_VIEW,
                    DEFAULT_SOURCE_MODE, DEFAULT_FOOTPRINT_UNIT, DEFAULT_TRADE_X, DEFAULT_TRADE_Y)
        click = {
            "growth-scatter": scatter_click, "world-map": map_click, "intensity-ranking": rank_click,
            "accounting-pairs": pair_click, "trade-scatter": trade_click,
        }.get(ctx.triggered_id)
        if click and click.get("points"):
            point = click["points"][0]
            code = point.get("location") or (point.get("customdata") or [None])[0]
            if code in all_codes:
                focus = code
        comparisons = list(dict.fromkeys(code for code in (comparisons or []) if code in all_codes and code != focus))
        note = "Only the first two comparison countries are shown." if len(comparisons) > 2 else ""
        return focus, comparisons[:2], note, *([no_update] * 8)

    @app.callback(
        Output("start-year", "options"), Output("end-year", "options"),
        Input("start-year", "value"), Input("end-year", "value"),
    )
    def valid_year_options(start, end):
        return [year for year in years if end is None or year < end], [
            year for year in years if start is None or year > start
        ]

    @app.callback(
        Output("structural-trends-country", "children"), Output("source-trend-country", "children"),
        Input("focus-country", "value"),
    )
    def update_focus_chart_country(focus):
        code = focus if focus in all_codes else DEFAULT_FOCUS
        name = table.loc[table.iso_code.eq(code), "country"].iloc[0]
        suffix = f" · {name}"
        return suffix, suffix

    app.callback(
        *[Output(chart_id, "figure") for chart_id in CHART_IDS],
        Output("summary", "children"), Output("growth-coverage", "children"),
        Output("ranking-status", "children"), Output("structure-status", "children"),
        Output("source-status", "children"), Output("pair-status", "children"), Output("gap-status", "children"),
        Output("trade-status", "children"), Output("comparison-key", "children"),
        Input("focus-country", "value"), Input("compare-countries", "value"),
        Input("start-year", "value"), Input("end-year", "value"), Input("reset-counter", "data"),
        Input("source-units", "value"), Input("footprint-unit", "value"),
        Input("trade-x", "value"), Input("trade-y", "value"),
    )(render)

    app.clientside_callback(
        """function(view) {
            const growth = view === 'growth';
            requestAnimationFrame(() => requestAnimationFrame(() => window.dispatchEvent(new Event('resize'))));
            return [!growth, growth, !growth, growth];
        }""",
        Output("growth-panel", "hidden"), Output("footprints-panel", "hidden"),
        Output("growth-downloads", "hidden"), Output("footprint-downloads", "hidden"),
        Input("view", "value"),
    )

    @app.callback(Output("data-table", "children"), Input("focus-country", "value"),
                  Input("compare-countries", "value"), Input("start-year", "value"), Input("end-year", "value"))
    def update_data(focus, comparisons, start, end):
        return data_table(selected_rows(table, focus, comparisons, start, end))

    @app.callback(Output("export-payload", "data"), Input("export-csv", "n_clicks"),
                  State("focus-country", "value"), State("compare-countries", "value"),
                  State("start-year", "value"), State("end-year", "value"), prevent_initial_call=True)
    def export_csv(clicks, focus, comparisons, start, end):
        frame = selected_rows(table, focus, comparisons, start, end)
        return dict(filename=f"green-decoupling-{start}-{end}.csv",
                    content=frame.to_csv(index=False, na_rep=""), base64_encoded=False, request=clicks)

    app.clientside_callback("""function(payload) {
        if (!payload) return window.dash_clientside.no_update;
        window.saveDashboardFile(payload.filename, payload.content, payload.base64_encoded);
        return payload.request;
    }""", Output("export-result", "data"), Input("export-payload", "data"), prevent_initial_call=True)


def create_app():
    """Load the project data and assemble the Dash application."""
    table = load_data()
    countries = table[["iso_code", "country"]].drop_duplicates("iso_code").sort_values("country")
    country_options = [{"label": row.country, "value": row.iso_code} for row in countries.itertuples()]
    all_codes = set(countries.iso_code)
    years = sorted(table.loc[table.gdp.notna(), "year"].unique().tolist())
    app = Dash(__name__, title="Green Decoupling", serve_locally=True,
               assets_folder=str(ROOT / "src" / "visualization" / "assets"))
    map_config = DEFAULT_GRAPH_CONFIG | {"scrollZoom": True, "topojsonURL": app.get_asset_url("")}
    render = partial(render_dashboard, table, all_codes)
    initial = render(
        DEFAULT_FOCUS, [], DEFAULT_START, DEFAULT_END, 0,
        DEFAULT_SOURCE_MODE, DEFAULT_FOOTPRINT_UNIT, DEFAULT_TRADE_X, DEFAULT_TRADE_Y,
    )
    app.layout = build_layout(country_options, years, initial, map_config)
    register_callbacks(app, table, all_codes, years, render)
    return app


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8050)
    args = parser.parse_args()
    create_app().run(host="127.0.0.1", port=args.port, debug=False)
