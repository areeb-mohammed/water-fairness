"""Rescore the recorded discovery programs after a hydraulic model revision."""

import json
from dataclasses import asdict

from scripts.results import REFERENCE
from wf.baselines import evaluate
from wf.candidate import run
from wf.candidate_input import network_info
from wf.optimise import ranking

if __name__ == "__main__":
    original = REFERENCE / "original-archive.json"
    current = REFERENCE / "archive.json"
    if not original.exists():
        original.write_bytes(current.read_bytes())
    archive = json.loads(original.read_text(encoding="utf-8"))
    network = archive["network"]
    info = network_info(network)
    archive["original_evaluations"] = archive["evaluations"]
    archive["recheck_evaluations"] = 1 + len(archive["archive"])
    archive["scoring_revision"] = (
        "Default INP demand patterns and fixed nominal storage"
    )
    accepted = []
    for row in archive["archive"]:
        candidate = REFERENCE / "candidates" / row["path"]
        result = evaluate(network, run(candidate, info, row["params"]))
        row["evaluation"] = asdict(result)
        if result.score:
            accepted.append((ranking(result), row))
    archive["archive"] = [row for _, row in accepted]
    archive["best"] = max(accepted, key=lambda entry: entry[0])[1] if accepted else None
    current.write_text(json.dumps(archive, indent=2) + "\n", encoding="utf-8")
    raw = REFERENCE.parents[1] / "d3-net1/reference/archive.json"
    if raw.exists():
        raw_archive = json.loads(raw.read_text(encoding="utf-8"))
        raw_archive["historical"] = True
        raw.write_text(json.dumps(raw_archive, indent=2) + "\n", encoding="utf-8")
    print(
        archive["best"]["evaluation"]["score"]
        if archive["best"]
        else "No accepted reference candidate"
    )
