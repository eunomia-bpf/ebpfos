#!/usr/bin/env python3
"""Regression for an observed omitted inline-assembly storage dependency."""
import argparse
import csv
import json
import subprocess
import tempfile
from pathlib import Path

parser = argparse.ArgumentParser(__doc__)
parser.add_argument("--tool", type=Path, required=True)
args = parser.parse_args()
fixture = Path(__file__).with_name("closure-asm-storage.ll")
with tempfile.TemporaryDirectory() as directory:
    out = Path(directory)
    results = {}
    for root in ("external_asm", "owned_asm"):
        result = subprocess.run([str(args.tool.resolve()), "--input", str(fixture),
            "--root", root, "--out", str(out / "closure.bc"),
            "--graph", str(out / "graph.tsv")], text=True, capture_output=True)
        results[root] = {"returncode": result.returncode, "stderr": result.stderr}
        if root == "external_asm":
            assert result.returncode != 0, "missing storage incorrectly admitted"
            assert "external storage dependency: missing_storage" in result.stderr
        else:
            assert result.returncode == 0, result.stderr
            rows = list(csv.DictReader((out / "graph.tsv").open(), delimiter="\t"))
            assert any(row["kind"] == "inline_assembly" for row in rows)
            subprocess.run(["opt-18", "-passes=verify", str(out / "closure.bc"),
                            "-disable-output"], check=True)
    print(json.dumps(results, indent=2))
