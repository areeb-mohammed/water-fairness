"""Build a read-only Netlify directory from checked-in results only."""

import json
import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from scripts.netlify_maps import CACHE
from wf.networks import network_names
from wf.web import data
from wf.web.app import ROOT, app, templates

OUTPUT = Path(".venv/netlify-site")


def export_pages(target: Path) -> None:
    """Render the complete review UI without exposing writable routes or local decisions."""
    os.environ["WF_READ_ONLY"] = "1"
    templates.env.globals["hosted"] = True
    shutil.copytree(ROOT / "static", target / "static")
    with TemporaryDirectory(dir=target.parent) as isolated:
        data.RUNS = Path(isolated)
        with TestClient(app) as client:

            def save(route: str, path: str) -> None:
                response = client.get(route)
                response.raise_for_status()
                dest = target / path
                dest.parent.mkdir(exist_ok=True, parents=True)
                dest.write_bytes(response.content)

            save("/", "index.html")
            for csv in ("fixed", "draws", "scenarios"):
                save(f"/evidence/{csv}.csv", f"evidence/{csv}.csv")
            for name in network_names():
                save(f"/preview/{name}/1140", f"maps/{name}.txt")
            for entry in data.runs().values():
                routes = ["", "/compare", "/report", "/schedule"]
                if entry.method == "frozen":
                    routes.append("/scenarios")
                for suffix in routes:
                    path = f"runs/{entry.id}{suffix}"
                    save("/" + path, path + "/index.html")
    (target / "_headers").write_text(
        "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: no-referrer\n"
        "  Content-Security-Policy: default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'\n",
        encoding="utf-8",
    )


def publish_maps(target: Path) -> None:
    """Require all checked batches before deployment."""
    for town in network_names():
        for kind, count in (("slider", 48), ("draw", 200)):
            for start in range(0, count, 10):
                source = CACHE / f"{town}-{kind}-{start}.json"
                values = json.loads(source.read_text(encoding="utf-8"))
                if len(values) != min(10, count - start) or not all(
                    row["nodes"] for row in values
                ):
                    raise ValueError(f"Incomplete batch {source}")
                shutil.copyfile(source, target / "maps" / source.name)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages-only", action="store_true")
    parser.add_argument("--maps-only", action="store_true")
    args = parser.parse_args()
    if not args.maps_only:
        OUTPUT.mkdir(exist_ok=False)
        export_pages(OUTPUT)
    if not args.pages_only:
        publish_maps(OUTPUT)
    print(f"Exported to {OUTPUT}")
