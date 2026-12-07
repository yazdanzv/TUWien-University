"""Run the local dashboard in a desktop window, with native CSV/PNG save dialogs."""

import argparse
import base64
import json
import os
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path

# PyInstaller windowed builds have no standard streams on Windows.
startup_log = os.environ.get("GREEN_DECOUPLING_STARTUP_LOG")
if startup_log:
    sys.stdout = sys.stderr = open(startup_log, "w", encoding="utf-8", buffering=1)

# Direct execution and frozen builds use the same package imports.
if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from werkzeug.serving import make_server
from src.visualization.app import create_app


@contextmanager
def local_server(app):
    server = make_server("127.0.0.1", 0, app.server, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


class SaveBridge:
    """Explicit file saves only; the renderer never writes application data."""

    def __init__(self, smoke_directory=None):
        self.window = None
        self.smoke_directory = smoke_directory

    def save_file(self, filename, content, base64_encoded=False):
        filename = Path(filename).name
        if Path(filename).suffix.lower() not in {".csv", ".png"}:
            raise ValueError("Only CSV and PNG exports are supported")
        if self.smoke_directory is not None:
            # Automated smoke runs use a caller-specified output directory only.
            self.smoke_directory.mkdir(parents=True, exist_ok=True)
            destination = self.smoke_directory / filename
        else:
            import webview
            result = self.window.create_file_dialog(webview.FileDialog.SAVE, save_filename=filename)
            if not result:
                return {"saved": False}
            destination = Path(result[0] if isinstance(result, (tuple, list)) else result)
        contents = base64.b64decode(content, validate=True) if base64_encoded else content.encode("utf-8")
        destination.write_bytes(contents)
        return {"saved": True, "filename": destination.name}


def check_desktop_interaction(window, report_path):
    """Exercise rendered callbacks, map resources, layout, and exports."""
    report = {"passed": False, "platform": sys.platform}

    def evaluate(expression):
        return window.evaluate_js(expression)

    def wait_for(expression, description):
        deadline = time.monotonic() + 35
        while time.monotonic() < deadline:
            result = evaluate(expression)
            if result:
                return result
            time.sleep(0.2)
        raise RuntimeError(f"Timed out: {description}")

    layouts = []

    def check_layout(stage, count):
        expression = """(() => {
            const plots = [...document.querySelectorAll('.plot')].filter(plot => !plot.closest('[hidden]'));
            return document.documentElement.scrollWidth <= innerWidth + 2 &&
                plots.length === EXPECTED_COUNT && plots.every(plot => {
                    const drawing = plot.querySelector('.svg-container');
                    if (!drawing) return false;
                    const host = plot.getBoundingClientRect(), svg = drawing.getBoundingClientRect();
                    const section = plot.closest('.chart-section').getBoundingClientRect();
                    return host.height >= 330 && svg.height <= host.height + 2 &&
                        svg.width <= host.width + 2 && svg.bottom <= section.bottom + 2;
                });
        })()""".replace("EXPECTED_COUNT", str(count))
        wait_for(expression, f"charts contained in panels: {stage}")
        layouts.append(stage)

    try:
        if not window.events.loaded.wait(timeout=30):
            raise RuntimeError("Desktop page did not load")
        wait_for("document.querySelectorAll('#world-map path.choroplethlocation').length > 100",
                 "world geometry rendered")
        wait_for("""(() => {
            const trend = document.querySelector('#indexed-trend .js-plotly-plot');
            return trend?.data?.length === 3 && trend.data.every(line =>
                line.x[0] === 1990 && line.x.at(-1) === 2021 && line.y[0] === 100);
        })()""", "initial three-series trend")
        check_layout("initial growth view", 6)
        evaluate("""window.dash_clientside.set_props('world-map',
            {clickData:{points:[{location:'USA'}]}})""")
        wait_for("document.getElementById('summary').innerText.includes('United States')",
                 "map selection updates the country and trend")
        evaluate("""window.dash_clientside.set_props('growth-scatter',
            {clickData:{points:[{customdata:['SWE']}]}})""")
        wait_for("document.getElementById('summary').innerText.includes('Sweden')",
                 "scatter selection updates the country and map")
        evaluate("window.dash_clientside.set_props('start-year', {value:2000})")
        wait_for("""(() => {
            const trend = document.querySelector('#indexed-trend .js-plotly-plot');
            return trend.data.every(line => line.x[0] === 2000 && line.y[0] === 100);
        })()""", "start year change rebases the trend")
        evaluate("window.dash_clientside.set_props('source-units', {value:'share'})")
        wait_for("""document.querySelector('#source-trend .js-plotly-plot').layout.yaxis.title.text
                 .includes('Share')""", "fuel display changes to shares")
        evaluate("window.dash_clientside.set_props('view', {value:'footprints'})")
        wait_for("!document.getElementById('footprints-panel').hidden", "footprints view shown")
        check_layout("footprints and trade view", 3)
        wait_for("""document.querySelector('#accounting-pairs .js-plotly-plot').data.some(
                 trace => trace.customdata?.some(row => row[0] === 'SWE'))""",
                 "paired view retains the focus country")
        evaluate("window.dash_clientside.set_props('footprint-unit', {value:'total'})")
        wait_for("""document.querySelector('#accounting-gap .js-plotly-plot').layout.yaxis.title.text
                 .includes('Mt CO₂')""", "shared footprint unit")
        evaluate("window.dash_clientside.set_props('trade-x', {value:'population_density'})")
        wait_for("""document.querySelector('#trade-scatter .js-plotly-plot').layout.xaxis.title.text
                 .includes('Population density')""", "trade axis changes")
        evaluate("window.dash_clientside.set_props('end-year', {value:2024})")
        wait_for("document.getElementById('pair-status').textContent.includes('0 matched pairs')",
                 "2024 consumption observations remain unavailable")
        evaluate("document.getElementById('export-csv').click()")
        wait_for("document.getElementById('export-status').textContent.includes('.csv')", "CSV export")
        available = evaluate("({width: screen.availWidth, height: screen.availHeight})")
        sizes = [(800, 600),
                 (max(800, min(1380, available["width"])), max(600, min(900, available["height"])))]
        for width, height in sizes:
            window.resize(width, height)
            wait_for(f"Math.abs(innerWidth - {width}) < 20", "window resize applied")
            check_layout(f"footprints at {width}x{height}", 3)
        evaluate("document.getElementById('reset').click()")
        wait_for("""!document.getElementById('growth-panel').hidden &&
                 document.getElementById('summary').textContent.includes('United Kingdom')""",
                 "reset restores default view and country")
        evaluate("document.querySelector('[data-chart=world-map]').click()")
        wait_for("document.getElementById('export-status').textContent.includes('.png')", "map PNG export")
        for width, height in sizes:
            window.resize(width, height)
            wait_for(f"Math.abs(innerWidth - {width}) < 20", "window resize applied")
            check_layout(f"growth at {width}x{height}", 6)
        report["layout_checks"] = layouts
        external = evaluate("""performance.getEntriesByType('resource').map(e=>e.name)
            .filter(url=>/^https?:/.test(url) && new URL(url).origin!==location.origin)""")
        if external:
            raise RuntimeError(f"Unexpected external resources: {external}")
        report.update(passed=True, rendered_charts=9, external_resources=external,
                      checks=["local map", "shared country selection", "start year change",
                              "fuel shares", "paired units", "trade axes", "missing consumption",
                              "CSV export", "map export", "reset"])
    except Exception as error:
        report["error"] = str(error)
        report["layout_checks"] = layouts
        if window.events.loaded.is_set():
            try:
                report["geometry"] = evaluate("""({viewport:innerWidth, page:document.documentElement.scrollWidth,
                    plots:[...document.querySelectorAll('.plot')].map(p=>({
                        id:p.id, host:p.getBoundingClientRect().toJSON(),
                        drawing:p.querySelector('.svg-container')?.getBoundingClientRect().toJSON(),
                        section:p.closest('.chart-section').getBoundingClientRect().toJSON()
                    }))})""")
            except Exception:
                pass
    finally:
        destination = Path(report_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(report, indent=2) + "\n")
        window.destroy()


def webview2_installed():
    import winreg

    key = r"SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    for hive, view in (
        (winreg.HKEY_CURRENT_USER, 0),
        (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_32KEY),
        (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_64KEY),
    ):
        try:
            with winreg.OpenKey(hive, key, access=winreg.KEY_READ | view) as runtime:
                version, _ = winreg.QueryValueEx(runtime, "pv")
        except OSError:
            continue
        if version and version != "0.0.0.0":
            return True
    return False


def ensure_webview2():
    if webview2_installed():
        return True
    installer = Path(sys._MEIPASS) / "runtime" / "MicrosoftEdgeWebView2Setup.exe"
    subprocess.run([str(installer), "/silent", "/install"], check=False)
    return webview2_installed()


def main():
    if sys.platform == "win32" and getattr(sys, "frozen", False) and not ensure_webview2():
        message = "Microsoft Edge WebView2 could not be installed. Connect to the internet and try again."
        if startup_log:
            print(message)
        else:
            from ctypes import windll

            windll.user32.MessageBoxW(None, message, "Green Decoupling", 0x10)
        return 1

    import webview
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke-report", type=Path, help="Check UI/callbacks/exports, write JSON and exit")
    args = parser.parse_args()
    if args.smoke_report:
        # Cocoa dialogs/WebKit may change the process working directory. Keep
        # the report and test exports anchored to the caller's original path.
        args.smoke_report = args.smoke_report.resolve()
    bridge = SaveBridge(args.smoke_report.parent / "smoke-exports" if args.smoke_report else None)
    with local_server(create_app()) as url:
        window = webview.create_window("Green Decoupling", url, width=1380, height=900,
                                       min_size=(800, 600))
        bridge.window = window
        window.expose(bridge.save_file)
        gui = "edgechromium" if sys.platform == "win32" else None
        if args.smoke_report:
            webview.start(check_desktop_interaction, (window, args.smoke_report), gui=gui)
        else:
            webview.start(gui=gui)
    if args.smoke_report:
        return 0 if json.loads(args.smoke_report.read_text())["passed"] else 1
    return 0


if __name__ == "__main__":
    try:
        exit_code = main()
    except Exception:
        if not startup_log:
            raise
        import traceback

        traceback.print_exc()
        exit_code = 1
    raise SystemExit(exit_code)
