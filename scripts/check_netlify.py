"""Check every exported route, data batch and internal asset before release."""

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(".venv/netlify-site")


def check(root: Path) -> None:
    """Reject private files, broken references and incomplete demand coverage."""
    allowed = {".html", ".js", ".css", ".woff2", ".json", ".csv", ".txt"}
    pages = list(root.rglob("*.html"))
    batches = list((root / "maps").glob("*.json"))
    if len(pages) != 159 or len(batches) != 150:
        raise ValueError("Expected 159 rendered pages and 150 map batches")
    for path in root.rglob("*"):
        if not path.is_file() or path.name == "_headers":
            continue
        if path.suffix not in allowed or path.name == "approval.json":
            raise ValueError(f"Unexpected file in export: {path}")
    for path in pages:
        page = path.read_text(encoding="utf-8")
        if any(
            s in page
            for s in (
                'method="post"',
                "Simulation reviewed by",
                "127.0.0.1",
                "localhost:",
            )
        ):
            raise ValueError(f"Local-only content in {path}")
        for href in re.findall(r'(?:href|src)="(/[^"]*)"', page):
            target = root / urlsplit(href).path.lstrip("/")
            if not (target.is_file() or (target / "index.html").is_file()):
                raise ValueError(f"Broken link in {path}: {href}")
    total = sum(len(json.loads(path.read_text(encoding="utf-8"))) for path in batches)
    if total != 1488:
        raise ValueError(f"Expected 1488 maps, got {total}")
    print(f"Checked {len(pages)} pages and {total} maps")


if __name__ == "__main__":
    check(ROOT)
