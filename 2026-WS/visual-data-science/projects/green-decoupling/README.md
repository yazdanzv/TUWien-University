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

## Download the app

<a href="https://github.com/yazdanzv/TUWien-University/releases/tag/green-decoupling-v1.0.0">
  <img src="config/icons/green-decoupling.svg" width="72" height="72" alt="Green Decoupling app icon">
</a>

| Platform | Download | Open |
| --- | --- | --- |
| 🍎 macOS · Apple Silicon | [Download macOS ZIP](https://github.com/yazdanzv/TUWien-University/releases/download/green-decoupling-v1.0.0/GreenDecoupling-macOS-Apple-Silicon.zip) | Unzip and open `GreenDecoupling.app`. |
| 🪟 Windows · x64 | [Download Windows EXE](https://github.com/yazdanzv/TUWien-University/releases/download/green-decoupling-v1.0.0/GreenDecoupling-windows-x64.exe) | Run the executable. If WebView2 is missing, the app installs it on first launch using an internet connection. |

The macOS build is ad hoc signed and has no Apple notarization. If macOS blocks
the first launch, use **System Settings → Privacy & Security → Open Anyway**
after verifying you downloaded it from this repository's release.

## Watch the dashboard

The captioned walkthrough compares the United Kingdom, Sweden, and Germany.
It shows how to select countries, change the analysis period, read both tabs,
and export the selected data or a chart.

Choose a video to play it inline.

<details name="dashboard-videos" open>
<summary>Full dashboard walkthrough (1:08)</summary>

https://github.com/user-attachments/assets/6d8b9d24-23d8-4cdb-8cdd-39349a596064

[Download the full walkthrough (MP4)](https://github.com/yazdanzv/TUWien-University/releases/download/green-decoupling-v1.0.0/GreenDecoupling-walkthrough.mp4)

</details>

<details name="dashboard-videos">
<summary>Growth &amp; transitions (0:34)</summary>

https://github.com/user-attachments/assets/9e1af0e1-55e5-43a5-bc55-06acec5bcabb

[Download Growth & transitions (MP4)](https://github.com/yazdanzv/TUWien-University/releases/download/green-decoupling-v1.0.0/GreenDecoupling-growth-and-transitions.mp4)

</details>

<details name="dashboard-videos">
<summary>Footprints &amp; trade (0:34)</summary>

https://github.com/user-attachments/assets/48dee19f-6d0b-45ea-b068-a0318ccd6def

[Download Footprints & trade (MP4)](https://github.com/yazdanzv/TUWien-University/releases/download/green-decoupling-v1.0.0/GreenDecoupling-footprints-and-trade.mp4)

</details>

## Dashboard screenshots

### Growth & transitions

The map and scatterplot show countries where GDP rose while territorial CO₂
fell. The indexed trends compare each selected country against its own
start-year baseline.

![Growth and transitions showing the world map, growth scatterplot, and indexed trends for the UK, Sweden, and Germany](docs/screenshots/growth-overview.png)

[View the carbon-intensity ranking and structural and fuel trends](docs/screenshots/energy-and-structure.png).

### Footprints & trade

The paired chart compares territorial and consumption-based CO₂ in the selected
end year. The line chart shows their difference for each selected country
over time.

![Footprints and trade tab showing paired emissions, net imported CO₂ trends, and trade openness](docs/screenshots/footprints-and-trade.png)

The lower scatterplot lets you switch either axis. Here it compares population
density with renewable energy share in 2021.

![Trade, energy and demographics scatterplot with population density on the horizontal axis and renewable energy share on the vertical axis](docs/screenshots/trade-renewables.png)

## Run from source on macOS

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

For a browser preview from the same folder, run
`../.green-decoupling-venv/bin/python -B -m src.visualization.app --port 8050`
and open [the local dashboard](http://127.0.0.1:8050).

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

## Test and build

Run the tests from the project folder after setting up the Python environment.

```sh
../.green-decoupling-venv/bin/python -B -m unittest discover -s tests -v
../.green-decoupling-venv/bin/python -B src/visualization/desktop.py --smoke-report ../green-decoupling-macos-smoke.json
```

Run `python config/build_desktop.py` in the project environment on the target
operating system. PyInstaller writes the macOS app or Windows executable to
`dist/`. The GitHub Actions Windows build also runs the desktop smoke test on
the packaged executable.
