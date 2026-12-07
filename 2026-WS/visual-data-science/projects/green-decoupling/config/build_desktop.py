"""Build Green Decoupling on the current macOS or Windows host."""

import os
import shutil
import subprocess
import sys
from urllib.request import urlretrieve
from pathlib import Path


def prepare_webview2_bootstrapper(root):
    """Fetch and verify Microsoft's installer for Windows machines that need WebView2."""
    installer = root / "build" / "MicrosoftEdgeWebView2Setup.exe"
    installer.parent.mkdir(parents=True, exist_ok=True)
    urlretrieve("https://go.microsoft.com/fwlink/p/?LinkId=2124703", installer)
    subprocess.run(
        [
            shutil.which("pwsh") or "powershell", "-NoProfile", "-NonInteractive", "-Command",
            "$ErrorActionPreference = 'Stop'; "
            "$signature = Get-AuthenticodeSignature -LiteralPath $env:GREEN_WEBVIEW2_INSTALLER; "
            "if ($signature.Status -ne 'Valid' -or "
            "$signature.SignerCertificate.Subject -notmatch 'CN=Microsoft Corporation') { exit 1 }",
        ],
        env={**os.environ, "GREEN_WEBVIEW2_INSTALLER": str(installer)}, check=True,
    )
    return installer


def main():
    root = Path(__file__).resolve().parents[1]
    if sys.platform not in {"darwin", "win32"}:
        raise SystemExit("Run this build on macOS or Windows; cross-compilation is not supported.")
    command = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--windowed", "--name", "GreenDecoupling",
        "--distpath", str(root / "dist"),
        "--workpath", str(root / "build" / "pyinstaller"),
        "--specpath", str(root / "build" / "spec"),
        "--collect-data", "dash", "--collect-data", "plotly",
        "--copy-metadata", "dash", "--copy-metadata", "plotly",
        "--paths", str(root),
        "--add-data", f"{root / 'data' / 'green_growth_merged.csv'}{os.pathsep}data",
        "--add-data", f"{root / 'src' / 'visualization' / 'assets'}{os.pathsep}src/visualization/assets",
    ]
    if sys.platform == "darwin":
        command.extend([
            "--onedir", "--hidden-import", "webview.platforms.cocoa",
            "--icon", str(root / "config" / "icons" / "GreenDecoupling.icns"),
            "--osx-bundle-identifier", "at.tuwien.greendecoupling",
        ])
    else:
        installer = prepare_webview2_bootstrapper(root)
        command.extend([
            "--onefile", "--hidden-import", "webview.platforms.edgechromium",
            "--icon", str(root / "config" / "icons" / "GreenDecoupling.ico"),
            "--add-data", f"{installer}{os.pathsep}runtime",
        ])
    command.append(str(root / "src" / "visualization" / "desktop.py"))
    subprocess.run(command, cwd=root, check=True)


if __name__ == "__main__":
    main()
