# Green Decoupling

TU Wien Visual Data Science, winter semester 2026/27 · Group 16

This dashboard asks where economies grew while territorial CO₂ fell, whether
those cuts held after accounting for emissions embodied in trade, and how they
coincided with changes in renewables, fuel use, and economic structure.

- **Growth & transitions** links a world map, a GDP-versus-CO₂ scatter, and
  indexed country trends. The overview count shows how many territorial cuts
  also appeared in consumption-based emissions. A carbon-intensity ranking,
  structural trends, and fuel breakdown help explain what changed.
- **Footprints & trade** compares matched territorial and consumption emissions
  in the selected end year, shows the net imported CO₂ trend, and links trade
  and renewable energy measures to real GDP per person and population density.

Both views share the same country and year controls. The default period is
1990–2021.

## Dashboard screenshots

The screenshots show the United Kingdom compared with Sweden and Germany over
1990–2021.

![Growth and transitions dashboard with the world map, growth scatterplot, and indexed trends](docs/screenshots/growth-overview.png)

- [Energy and economic structure](docs/screenshots/energy-and-structure.png)
- [Footprints and trade](docs/screenshots/footprints-and-trade.png)

## Run on macOS

Open Terminal in the extracted `green-decoupling` folder. Use Python 3.12.
The tested Apple Silicon setup uses the pinned dependency file below.

```sh
python3.12 -m venv ../.green-decoupling-venv
../.green-decoupling-venv/bin/python -m pip install -r config/requirements-macos-arm64.lock.txt
```

On other Mac architectures, use `requirements.txt` as the install input. To
start the app after setup, run the following from the same folder.

```sh
../.green-decoupling-venv/bin/python -B src/visualization/desktop.py
```

The launcher opens its own macOS window and stops when the window closes. The
CSV and map geometry ship in this folder. The app serves them locally. Keeping
the Python environment in the parent directory keeps it out of the source ZIP.

## Data and methods

`data/green_growth_merged.csv` combines [Our World in Data CO₂ data](https://github.com/owid/co2-data)
and [World Bank indicators](https://databank.worldbank.org/source/world-development-indicators).
Estimated real GDP is PPP GDP per person multiplied by population. Carbon
intensity uses territorial kilograms of CO₂ divided by that same GDP estimate.
The fuel breakdown uses coal, oil, and gas CO₂ per person plus the remainder
of territorial emissions per person. The [Plotly world geometry](https://github.com/plotly/plotly.js/blob/v4.1.1/dist/topojson/world_110m.json)
is bundled with the dashboard.

The dashboard uses observed values for selected years, leaves gaps where data
are missing, and reports consumption coverage alongside the overview count.
The comparison describes observed changes and accounting differences.

## Project files

| Path | Purpose |
| --- | --- |
| `data/green_growth_merged.csv` | Dashboard data |
| `src/data/` | Loading and calculations |
| `src/visualization/app.py` | Layout, filters, and chart interactions |
| `src/visualization/figures.py` | Charts, colors, and chart labels |
| `src/visualization/assets/` | Interface styles, local map geometry, and exports |
| `src/visualization/desktop.py` | Desktop launcher and smoke test |
| `config/` | Apple Silicon dependency lock and desktop build script |
| `tests/` | Data and dashboard checks |

## Review and release

This folder is the source version for group review. Zip the `green-decoupling`
folder itself. Run the tests from inside the folder after setting up the
environment.

```sh
../.green-decoupling-venv/bin/python -B -m unittest discover -s tests -v
../.green-decoupling-venv/bin/python -B src/visualization/desktop.py --smoke-report ../green-decoupling-macos-smoke.json
```

Executable packaging and release verification follow group review.
