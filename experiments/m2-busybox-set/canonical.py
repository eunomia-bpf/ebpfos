#!/usr/bin/env python3
"""Use the one trace, linked IR, and guest image for BusyBox set rounds."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil


LANE = Path(__file__).resolve().parent


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def retain_input(path, expected, cached):
    """Keep a verified copy when the source is on temporary storage."""
    if path.is_file():
        if digest(path) != expected:
            raise SystemExit(f"canonical input differs: {path}")
        if not cached.is_file() or digest(cached) != expected:
            cached.parent.mkdir(parents=True, exist_ok=True)
            temporary = cached.with_name(f"{cached.name}.{os.getpid()}.tmp")
            try:
                shutil.copyfile(path, temporary)
                if digest(temporary) != expected:
                    raise SystemExit(f"canonical input changed while copying: {path}")
                temporary.replace(cached)
            finally:
                temporary.unlink(missing_ok=True)
    if not cached.is_file() or digest(cached) != expected:
        raise SystemExit(f"canonical input unavailable: {path} or {cached}")
    return cached


def selection(manifest_path=None):
    manifest_path = Path(manifest_path) if manifest_path else LANE / "canonical.json"
    manifest = json.loads(manifest_path.read_text())
    with (manifest_path.parent / manifest["functions"]).open(newline="") as stream:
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
    parser.add_argument("--cache-dir", type=Path,
                        help="retain the image and IR outside temporary storage")
    args = parser.parse_args()
    manifest, names = selection()
    for label, path in (("image", args.image), ("ir", args.ir)):
        expected = manifest[label + "_sha256"]
        if args.cache_dir:
            cached = args.cache_dir / ("image.bzImage" if label == "image" else "linked-ir.bc")
            retain_input(path, expected, cached)
        elif digest(path) != expected:
            raise SystemExit(f"{label} differs from the canonical matching-image set")
    if args.functions_out:
        args.functions_out.write_text("".join(name + "\n" for name in names))
    print(f"canonical={len(names)} image={manifest['image_sha256']} "
          f"ir={manifest['ir_sha256']}")


if __name__ == "__main__":
    main()
