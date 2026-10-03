#!/usr/bin/env python3
"""Use the one trace, linked IR, and guest image for BusyBox set rounds."""

import argparse
import csv
import hashlib
import json
from pathlib import Path


LANE = Path(__file__).resolve().parent


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def selection():
    manifest = json.loads((LANE / "canonical.json").read_text())
    with (LANE / manifest["functions"]).open(newline="") as stream:
        records = list(csv.DictReader(stream, delimiter="\t"))
    names = [row["function"] for row in records]
    if len(names) != manifest["count"] or len(set(names)) != len(names):
        raise SystemExit("canonical function count or uniqueness changed")
    if any(row["join"] != "exact" for row in records):
        raise SystemExit("canonical set contains an inexact trace join")
    if sum(int(row["events"]) for row in records) != manifest["trace_events"]:
        raise SystemExit("canonical trace event count changed")
    return manifest, names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--ir", type=Path, required=True)
    parser.add_argument("--functions-out", type=Path)
    args = parser.parse_args()
    manifest, names = selection()
    for label, path in (("image", args.image), ("ir", args.ir)):
        if digest(path) != manifest[label + "_sha256"]:
            raise SystemExit(f"{label} differs from the canonical matching-image set")
    if args.functions_out:
        args.functions_out.write_text("".join(name + "\n" for name in names))
    print(f"canonical={len(names)} image={manifest['image_sha256']} "
          f"ir={manifest['ir_sha256']}")


if __name__ == "__main__":
    main()
