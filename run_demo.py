"""Create the local environment on first launch and run the Water Fairness demo."""

import os
import subprocess
import sys
import venv
from pathlib import Path


def main() -> int:
    """Start the simulation app from an extracted release, without a Codex account."""
    root = Path(__file__).resolve().parent
    os.chdir(root)
    env = root / ".venv"
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file():
        print("Creating the demo environment...", flush=True)
        venv.create(env, with_pip=True)
    marker = env / "water-fairness-installed"
    manifest = (root / "pyproject.toml").read_bytes()
    if not marker.exists() or marker.read_bytes() != manifest:
        subprocess.run([str(python), "-m", "pip", "install", "-e", "."], check=True)
        marker.write_bytes(manifest)
    return subprocess.call([str(python), "-m", "scripts.demo", *sys.argv[1:]])


if __name__ == "__main__":
    raise SystemExit(main())
