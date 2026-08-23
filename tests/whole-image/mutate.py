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


def rebind_classification(value: dict) -> dict:
    classification = value["classification"]
    core = {
        key: classification[key]
        for key in (
            "kind",
            "lowering",
            "proof_status",
            "classification_source",
            "effects",
            "capabilities",
            "provenance",
        )
    }
    subject = {
        key: value.get(key)
        for key in (
            "id",
            "image",
            "source_sha256",
            "kind",
            "section",
            "address",
            "size",
            "sha256",
        )
    }
    classification["binding_sha256"] = "sha256:" + hashlib.sha256(
        wire({"classification": core, "subject": subject})
    ).hexdigest()
    return value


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
            "ordinary-x86-koperation",
            "lost-classification-provenance",
            "forged-source-binding",
            "forged-koperation-binding",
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
                (
                    rebind_classification(
                        {**value, "sha256": "sha256:" + "0" * 64}
                    ),
                    True,
                )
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
    elif args.mode in {
        "ordinary-x86-koperation",
        "lost-classification-provenance",
        "forged-source-binding",
        "forged-koperation-binding",
    }:
        def mutate_classification(value: dict, first: bool) -> tuple[dict, bool]:
            classification = value.get("classification")
            if (
                args.mode == "forged-koperation-binding"
                and first
                and isinstance(classification, dict)
                and classification.get("classification_source")
                == "explicit-koperation-certificate-v1"
            ):
                classification["provenance"]["equivalence_sha256"] = (
                    "sha256:" + "0" * 64
                )
                return rebind_classification(value), True
            if (
                not first
                or value.get("kind") != "basic-block"
                or not isinstance(classification, dict)
                or classification.get("kind") != "source-recompile-required"
            ):
                return value, False
            if args.mode == "lost-classification-provenance":
                del classification["provenance"]
                return value, True
            if args.mode == "ordinary-x86-koperation":
                classification.update(
                    {
                        "kind": "koperation",
                        "lowering": "x86-instruction-lifter",
                        "proof_status": "equivalence-proof-required",
                        "classification_source": "forged-explicit-koperation",
                        "provenance": {
                            "elf_machine": "x86_64",
                            "operation_binding": "forged",
                        },
                    }
                )
            else:
                classification.update(
                    {
                        "kind": "canonical-bpf",
                        "lowering": "source-llvm-to-canonical-bpf",
                        "proof_status": "verifier-admission-required",
                        "classification_source": "source-component-package-v1",
                        "provenance": {
                            "component_id": "forged",
                            "manifest_sha256": "sha256:" + "0" * 64,
                        },
                    }
                )
            return rebind_classification(value), True

        changed = rewrite(directory / "entities.ndjson", mutate_classification)
        if changed != 1:
            raise SystemExit(f"{args.mode} did not alter exactly one native entity")
        manifest["artifacts"]["entities.ndjson"] = artifact(
            directory / "entities.ndjson"
        )
        if args.mode == "ordinary-x86-koperation":
            manifest["counts"]["source_unresolved"] -= 1
            manifest["counts"]["koperation_explicit"] += 1
        elif args.mode == "forged-source-binding":
            manifest["counts"]["source_unresolved"] -= 1
            manifest["counts"]["canonical_bpf"] += 1
    else:
        roots_path = directory / "roots.ndjson"
        with roots_path.open("r", encoding="ascii") as source:
            first = json.loads(next(source))
        root_id = first["id"]
        if remove_root(roots_path, root_id) != 1:
            raise SystemExit("root mutant did not remove exactly one root")
        if remove_root(directory / "portal-roots.ndjson", root_id) != 1:
            raise SystemExit("root mutant did not remove exactly one portal")
        manifest["counts"]["inventory_root_candidates"] -= 1
        manifest["artifacts"]["roots.ndjson"] = artifact(roots_path)
        manifest["artifacts"]["portal-roots.ndjson"] = artifact(
            directory / "portal-roots.ndjson"
        )
    manifest_path.write_bytes(wire(manifest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
