"""Double-click with pythonw on Windows to open Review Desk."""
import ctypes
import http.client
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import webbrowser

ROOT = Path(__file__).resolve().parent
STATE = Path(os.environ.get("LOCALAPPDATA", ROOT)) / "ReviewDesk"
PORT = 8525
URL = f"http://127.0.0.1:{PORT}/review-desk/"
HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def ready(port, path, expected):
    client = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
    try:
        client.request("GET", path)
        response = client.getresponse()
        return response.status == 200 and expected in response.read(256)
    except (OSError, http.client.HTTPException):
        return False
    finally:
        client.close()


def launch():
    STATE.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    libs = [ROOT / "runtime" / d for d in ("mediaenv", "docdeps", "linkdeps")]
    if all(p.is_dir() for p in libs):
        env["PYTHONPATH"] = os.pathsep.join(map(str, libs))
    with (STATE / "startup.log").open("ab") as log:
        def start(args, **kwargs):
            return subprocess.Popen(args, cwd=ROOT, stdout=log, stderr=log, stdin=subprocess.DEVNULL,
                                    creationflags=HIDDEN, **kwargs)

        ollama = shutil.which("ollama.exe") or Path(os.environ.get("LOCALAPPDATA", ROOT)) / "Programs/Ollama/ollama.exe"
        if Path(ollama).is_file() and not ready(11434, "/api/version", b"version"):
            start([str(ollama), "serve"], env=dict(os.environ, OLLAMA_HOST="127.0.0.1:11434"))
        if not ready(PORT, "/review-desk/_stcore/health", b"ok"):
            child = start([sys.executable, "-B", "-m", "streamlit", "run", "dashboard.py",
                           "--theme.base=dark", "--theme.primaryColor=#f1b95c", "--theme.backgroundColor=#090f19", "--theme.secondaryBackgroundColor=#132434", "--global.developmentMode=false", "--server.address=127.0.0.1",
                           f"--server.port={PORT}", "--server.baseUrlPath=review-desk",
                           "--server.fileWatcherType=none", "--server.headless=true",
                           "--browser.gatherUsageStats=false"], env=env)
            for _ in range(120):
                time.sleep(0.5)
                if ready(PORT, "/review-desk/_stcore/health", b"ok"):
                    break
                if child.poll() is not None:
                    raise RuntimeError("Server failed to start. Check the dependencies and port 8525.")
            else:
                raise RuntimeError("Server startup timed out. Try opening Review Desk again.")
    for folder, relative in (("ProgramFiles(x86)", "Microsoft/Edge/Application/msedge.exe"),
                             ("ProgramFiles", "Google/Chrome/Application/chrome.exe")):
        browser = Path(os.environ.get(folder, ROOT)) / relative
        if browser.is_file():
            subprocess.Popen([str(browser), "--app=" + URL, "--window-size=1280,860"])
            return
    webbrowser.open(URL)


if __name__ == "__main__":
    try:
        launch()
    except Exception as exc:
        ctypes.windll.user32.MessageBoxW(0, f"{exc}\nStartup log: {STATE / 'startup.log'}", "Review Desk", 16)


