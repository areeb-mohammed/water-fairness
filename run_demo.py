"""Launch the local demo from the extracted Water Fairness release."""

import argparse
import os
import socket
import subprocess
import time
import venv
import webbrowser
from http.client import HTTPConnection, HTTPException
from pathlib import Path

HOST = "127.0.0.1"


def running(port: int) -> bool:
    """Recognize the simulator without following redirects to other sites."""
    connection = HTTPConnection(HOST, port, timeout=1)
    try:
        connection.request("GET", "/")
        response = connection.getresponse()
        return response.status == 200 and b'id="schedule-lab"' in response.read(65536)
    except (OSError, HTTPException):
        return False
    finally:
        connection.close()


def free_port(preferred: int) -> int:
    """Keep unrelated listeners running when the preferred port is busy."""
    with socket.socket() as probe:
        try:
            probe.bind((HOST, preferred))
        except OSError:
            probe.bind((HOST, 0))
        return int(probe.getsockname()[1])


def open_demo(port: int, browser: bool) -> None:
    """Print a working link even if a default browser is unavailable."""
    url = f"http://{HOST}:{port}/"
    print(f"Water Fairness is ready at {url}", flush=True)
    if browser:
        webbrowser.open(url)


def main() -> int:
    """Install dependencies once and open the app after the server is ready."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    os.chdir(root)
    if not (root / "pyproject.toml").exists():
        raise SystemExit("Extract the entire release ZIP before running this file.")
    env = root / ".venv"
    last = env / "demo-port"
    preferred = int(os.environ.get("PORT", "8000"))
    if not args.check:
        saved = last.read_text().strip() if last.exists() else ""
        port = int(saved) if saved.isdigit() and "PORT" not in os.environ else preferred
        if running(port):
            open_demo(port, not args.no_browser)
            return 0
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file():
        print("Creating the demo environment...", flush=True)
        venv.create(env, with_pip=True)
    marker = env / "water-fairness-installed"
    manifest = (root / "pyproject.toml").read_bytes()
    if not marker.exists() or marker.read_bytes() != manifest:
        print("Installing dependencies. Keep this window open.", flush=True)
        subprocess.run([str(python), "-m", "pip", "install", "-e", "."], check=True)
        marker.write_bytes(manifest)
    command = [str(python), "-m", "scripts.demo"]
    if args.check:
        return subprocess.call([*command, "--check"])
    port = free_port(preferred)
    print(f"Starting local server on port {port}. Keep this window open.", flush=True)
    server = subprocess.Popen(
        command, env={**os.environ, "PORT": str(port), "WF_HOST": HOST}
    )
    try:
        while server.poll() is None:
            if running(port):
                last.write_text(str(port))
                open_demo(port, not args.no_browser)
                break
            time.sleep(0.4)
        return server.wait()
    except KeyboardInterrupt:
        if server.poll() is None:
            server.terminate()
        server.wait()
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
