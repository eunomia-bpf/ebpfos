#!/usr/bin/env python3
"""Create coherent negative whole-image manifest mutants for the shell gate."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib


def wire(value: dict) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode(
        "ascii"
    )


def rewrite(path: pathlib.Path, transform) -> int:
    temporary = path.with_suffix(path.suffix + ".tmp")
    changed = 0
    with path.open("r", encoding="ascii") as source, temporary.open("wb") as target:
        for line in source:
            value = json.loads(line)
            value, did_change = transform(value, changed == 0)
            changed += int(did_change)
            target.write(wire(value))
    temporary.replace(path)
    return changed


def remove_root(path: pathlib.Path, root_id: str) -> int:
    temporary = path.with_suffix(path.suffix + ".tmp")
    changed = 0
    with path.open("r", encoding="ascii") as source, temporary.open("wb") as target:
        for line in source:
            value = json.loads(line)
            identifier = value.get("id", value.get("root_id"))
            if identifier == root_id:
                changed += 1
                continue
            target.write(wire(value))
    temporary.replace(path)
    return changed


def artifact(path: pathlib.Path) -> dict:
    digest = hashlib.sha256()
    records = 0
    with path.open("rb") as source:
        for line in source:
            digest.update(line)
            records += 1
    return {
        "file": path.name,
        "sha256": "sha256:" + digest.hexdigest(),
        "records": records,
        "bytes": path.stat().st_size,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode",
        choices=(
            "delete-classification",
            "delete-root",
            "wrong-symbol-entity",
            "wrong-state-region",
            "wrong-wax-executable-view",
            "wrong-relocation-owner",
        ),
    )
    parser.add_argument("directory")
    args = parser.parse_args()
    directory = pathlib.Path(args.directory)
    manifest_path = directory / "whole-image.manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="ascii"))
    if args.mode == "delete-classification":
        changed = rewrite(
            directory / "entities.ndjson",
            lambda value, first: (
                ({key: item for key, item in value.items() if key != "classification"}, True)
                if first
                else (value, False)
            ),
        )
        if changed != 1:
            raise SystemExit("classification mutant did not alter exactly one entity")
        manifest["artifacts"]["entities.ndjson"] = artifact(
            directory / "entities.ndjson"
        )
    elif args.mode == "wrong-symbol-entity":
        changed = rewrite(
            directory / "symbols.ndjson",
            lambda value, first: (
                ({**value, "entity_id": "sha256:" + "0" * 64}, True)
                if first and value.get("entity_id") is not None
                else (value, False)
            ),
        )
        if changed != 1:
            raise SystemExit("symbol mutant did not alter exactly one entity reference")
        manifest["artifacts"]["symbols.ndjson"] = artifact(
            directory / "symbols.ndjson"
        )
    elif args.mode in {"wrong-state-region", "wrong-wax-executable-view"}:
        origins = {
            "wrong-state-region": "allocatable-state-section",
            "wrong-wax-executable-view": "dual-use-writable-executable-section",
        }
        changed = rewrite(
            directory / "entities.ndjson",
            lambda value, first: (
                ({**value, "sha256": "sha256:" + "0" * 64}, True)
                if first and value.get("origin") == origins[args.mode]
                else (value, False)
            ),
        )
        if changed != 1:
            raise SystemExit(f"{args.mode} did not alter exactly one entity")
        manifest["artifacts"]["entities.ndjson"] = artifact(
            directory / "entities.ndjson"
        )
    elif args.mode == "wrong-relocation-owner":
        changed = rewrite(
            directory / "relocations.ndjson",
            lambda value, first: (
                (
                    {
                        **value,
                        "target_entity_id": value["source_entity_id"],
                        "target_image": value["image"],
                    },
                    True,
                )
                if first
                and value.get("runtime")
                and value.get("source_entity_id") != value.get("target_entity_id")
                else (value, False)
            ),
        )
        if changed != 1:
            raise SystemExit("relocation mutant did not alter exactly one owner")
        manifest["artifacts"]["relocations.ndjson"] = artifact(
            directory / "relocations.ndjson"
        )
    else:
        roots_path = directory / "roots.ndjson"
        with roots_path.open("r", encoding="ascii") as source:
            first = json.loads(next(source))
        root_id = first["id"]
        if remove_root(roots_path, root_id) != 1:
            raise SystemExit("root mutant did not remove exactly one root")
        if remove_root(directory / "portal-roots.ndjson", root_id) != 1:
            raise SystemExit("root mutant did not remove exactly one portal")
        manifest["counts"]["roots"] -= 1
        manifest["artifacts"]["roots.ndjson"] = artifact(roots_path)
        manifest["artifacts"]["portal-roots.ndjson"] = artifact(
            directory / "portal-roots.ndjson"
        )
    manifest_path.write_bytes(wire(manifest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
