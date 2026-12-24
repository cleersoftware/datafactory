"""Data factory as a desktop app: the same pages in a window of their own.

    pip install -r requirements-desktop.txt
    python desktop/datafactory.py              a window
    python desktop/datafactory.py --browser    your normal browser instead

While it is open, Python and other programs can read the data from http://127.0.0.1:8765/api/...
Datasets are kept in the "Data factory" folder in your home folder, so they survive updates.
"""
import os
import socket
import subprocess
import sys
import threading
import urllib.request
import webbrowser
from pathlib import Path

PORT = 8765
ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))   # PyInstaller unpacks to _MEIPASS


def free_port():
    """Always the same port if possible, so links in people's scripts keep working."""
    for port in (PORT, PORT + 1, PORT + 2, 0):
        with socket.socket() as s:
            if os.name != "nt":
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", port))
                return s.getsockname()[1]
            except OSError:
                continue
    raise SystemExit("No free network port on this computer.")


def downloads_folder():
    """Where this computer keeps downloads. People can move it, and Linux translates its name."""
    try:
        if sys.platform == "win32":
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as key:
                return Path(os.path.expandvars(winreg.QueryValueEx(key, "{374DE290-123F-4565-9164-39C4925E467B}")[0]))
        if sys.platform.startswith("linux"):
            found = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True, timeout=5).stdout.strip()
            if found and Path(found) != Path.home():
                return Path(found)
    except (OSError, subprocess.SubprocessError):
        pass
    return Path.home() / "Downloads"


def is_running(url):
    try:
        with urllib.request.urlopen(url + "api/datasets", timeout=1) as answer:
            return answer.status == 200 and "json" in answer.headers["Content-Type"]
    except OSError:
        return False


def main():
    home = Path(os.environ.setdefault("DATAFACTORY_HOME", str(Path.home() / "Data factory")))
    home.mkdir(parents=True, exist_ok=True)
    if sys.stdout is None or sys.stderr is None:                 # windowed builds have no terminal
        sys.stdout = sys.stderr = open(home / "datafactory.log", "a", buffering=1, encoding="utf-8")
    os.environ["APP_ENV"] = "development"                        # one person, this computer only
    os.environ.pop("DATABASE_URL", None)
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))

    from werkzeug.serving import make_server

    from app import app

    in_window = "--browser" not in sys.argv
    already = f"http://127.0.0.1:{PORT}/"
    if not in_window and is_running(already):
        webbrowser.open(already)
        return
    port = free_port()
    url = f"http://127.0.0.1:{port}/"
    server = make_server("127.0.0.1", port, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"Data factory is running at {url}", flush=True)

    window = None
    if in_window:
        try:
            import webview

            app.config["DOWNLOADS_DIR"] = str(downloads_folder())
            webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
            window = webview.create_window("Data factory", url, width=1360, height=900, min_size=(420, 560))
            # A profile folder of its own keeps drafts and query history between starts.
            webview.start(private_mode=False, storage_path=str(home / "window"))
        except Exception as problem:                             # no web view on this computer: the browser does the same job
            print(f"No window available ({problem}). Opening the browser instead.", flush=True)
            window = None
    if window is None:
        if port != PORT and is_running(already):                 # opened twice: use the one that is running
            webbrowser.open(already)
            server.shutdown()
            return
        finished = threading.Event()
        app.config["QUIT"] = lambda: threading.Timer(.5, finished.set).start()   # the Quit button, once the reply is sent
        webbrowser.open(url)
        print("Quit at the bottom of the page stops it, or press Ctrl+C here.", flush=True)
        try:
            finished.wait()
        except KeyboardInterrupt:
            pass
    server.shutdown()


if __name__ == "__main__":
    main()
