"""Install project-specific profiles in the active Codex home."""

import os
from pathlib import Path
from shutil import copyfile

if __name__ == "__main__":
    destination = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    destination.mkdir(parents=True, exist_ok=True)
    for source in sorted(Path("codex-profiles").glob("*.config.toml")):
        target = destination / source.name
        if target.exists():
            if target.read_bytes() != source.read_bytes():
                raise SystemExit(f"Conflicting profile at {target}")
        else:
            copyfile(source, target)
        print(target)
