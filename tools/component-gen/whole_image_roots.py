#!/usr/bin/env python3
"""Derive a fail-closed source-first root-candidate plan from an exact inventory."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from collections import Counter
from typing import Any, Iterator, Sequence

import whole_image


FORMAT_VERSION = 1


class RootPlanError(ValueError):
    """A deterministic candidate-plan validation failure."""


def fail(message: str) -> None:
    raise RootPlanError(message)


def records(path: pathlib.Path) -> Iterator[dict[str, Any]]:
    try:
        with path.open("r", encoding="ascii") as source:
            for number, line in enumerate(source, 1):
                value = json.loads(line)
                if (
                    not isinstance(value, dict)
                    or whole_image.canonical_bytes(value).decode("ascii") != line
                ):
                    fail(f"non-canonical record at {path.name}:{number}")
                yield value
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise RootPlanError(f"cannot read {path}: {exc}") from exc


def inventory(directory: pathlib.Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    manifest_path = directory / "whole-image.manifest.json"
    manifest = whole_image.load_json(manifest_path)
    if (
        manifest_path.read_bytes() != whole_image.canonical_bytes(manifest)
        or manifest.get("format_version") != whole_image.FORMAT_VERSION
        or manifest.get("coverage_schema") != "source-first-provenance-v3"
        or manifest.get("publication_ready") is not False
        or manifest.get("runtime_generated_roots_only") is not False
        or manifest.get("execution_proof_complete") is not False
    ):
        fail("inventory is not an exact incomplete source-first manifest")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, dict):
        fail("inventory has no artifact closure")
    for name in ("entities.ndjson", "roots.ndjson"):
        record = artifacts.get(name)
        path = directory / name
        if (
            not isinstance(record, dict)
            or record.get("file") != name
            or record.get("sha256") != whole_image.sha256_file(path)
            or record.get("bytes") != path.stat().st_size
        ):
            fail(f"inventory artifact identity mismatch: {name}")

    roots = list(records(directory / "roots.ndjson"))
    if len(roots) != artifacts["roots.ndjson"].get("records"):
        fail("inventory root record count mismatch")
    entity_ids = {root.get("entity_id") for root in roots if root.get("entity_id")}
    entity_bindings: dict[str, dict[str, Any]] = {}
    entity_records = 0
    for entity in records(directory / "entities.ndjson"):
        entity_records += 1
        entity_id = entity.get("id")
        if entity_id not in entity_ids:
            continue
        if entity_id in entity_bindings:
            fail(f"duplicate root entity {entity_id}")
        classification = entity.get("classification")
        if (
            not isinstance(classification, dict)
            or whole_image.bind_classification(classification, entity) != classification
        ):
            fail(f"root entity lacks classification {entity_id}")
        entity_bindings[entity_id] = classification
    if entity_records != artifacts["entities.ndjson"].get("records"):
        fail("inventory entity record count mismatch")
    if set(entity_bindings) != entity_ids:
        fail("inventory roots reference missing entities")

    seen = set()
    for root in roots:
        root_id = root.get("id")
        classification = root.get("classification")
        if (
            not isinstance(root_id, str)
            or root_id in seen
            or root.get("candidate_kind") != "inventory-root-candidate"
            or root.get("publication_eligible") is not False
            or not isinstance(classification, dict)
            or classification.get("binding_sha256") is None
            or not isinstance(root.get("kinds"), list)
        ):
            fail(f"malformed inventory root candidate {root_id!r}")
        entity_id = root.get("entity_id")
        if entity_id is not None and entity_bindings[entity_id] != classification:
            fail(f"root/entity provenance differs for {root_id}")
        seen.add(root_id)
    return manifest, roots


def build(directory: pathlib.Path) -> dict[str, Any]:
    manifest, roots = inventory(directory)
    classification_inputs = manifest.get("classification_inputs")
    if not isinstance(classification_inputs, dict):
        fail("inventory lacks classification input provenance")
    source_inputs = classification_inputs.get("source_components")
    kop_inputs = classification_inputs.get("explicit_koperations")
    if not isinstance(source_inputs, list) or not isinstance(kop_inputs, list):
        fail("inventory classification input lists are malformed")
    source_bindings = set()
    for record in source_inputs:
        if not isinstance(record, dict) or not isinstance(record.get("entity_ids"), list):
            fail("source classification input is malformed")
        source_bindings.update(
            (record.get("manifest_sha256"), record.get("component_id"), entity_id)
            for entity_id in record["entity_ids"]
        )
    kop_bindings = set()
    for record in kop_inputs:
        if not isinstance(record, dict) or not isinstance(record.get("operations"), list):
            fail("KOperation classification input is malformed")
        if not all(isinstance(operation, dict) for operation in record["operations"]):
            fail("KOperation operation input is malformed")
        kop_bindings.update(
            whole_image.canonical_bytes(operation)
            for operation in record["operations"]
        )
    counts = Counter()
    planned = []
    for root in roots:
        classification = root["classification"]
        source = classification["classification_source"]
        kind = classification["kind"]
        if source in {
            "source-component-package-v1", "source-state-package-v2"
        } and kind == "canonical-bpf":
            provenance = classification["provenance"]
            if (
                (
                    provenance.get("manifest_sha256"),
                    provenance.get("component_id"),
                    root["entity_id"],
                )
                not in source_bindings
            ):
                fail(f"source root lacks an exact package input {root['id']}")
            plan_kind = (
                "source-llvm-canonical-bpf-state"
                if source == "source-state-package-v2"
                else "source-llvm-canonical-bpf"
            )
            counts["canonical_bpf_planned"] += 1
        elif source == "explicit-koperation-certificate-v1" and kind == "koperation":
            if whole_image.canonical_bytes(classification["provenance"]) not in kop_bindings:
                fail(f"KOperation root lacks an exact operation input {root['id']}")
            plan_kind = "explicit-koperation-derived-cache"
            counts["koperation_explicit"] += 1
        else:
            continue
        planned.append(
            {
                "id": whole_image.stable_id(
                    "root-plan-candidate", root["id"], classification["binding_sha256"]
                ),
                "root_id": root["id"],
                "entity_id": root["entity_id"],
                "plan_kind": plan_kind,
                "classification_binding_sha256": classification["binding_sha256"],
                "classification_source": source,
                "proof_status": classification["proof_status"],
                "runtime_root_binding": False,
                "publication_slot_generated": False,
            }
        )
    planned.sort(key=lambda value: value["id"])
    inventory_counts = manifest["counts"]
    unresolved = (
        inventory_counts["source_unresolved"]
        + inventory_counts["binary_only_unresolved"]
    )
    if unresolved <= 0:
        fail("root planner requires an honest unresolved boundary in this stage")
    if not counts["canonical_bpf_planned"] or not counts["koperation_explicit"]:
        fail("root planner requires exact source and explicit KOperation candidates")
    return {
        "artifact_kind": "ebpfos-whole-image-root-candidate-plan",
        "format_version": FORMAT_VERSION,
        "inventory": {
            "manifest_sha256": whole_image.sha256_file(
                directory / "whole-image.manifest.json"
            ),
            "entities_sha256": manifest["artifacts"]["entities.ndjson"]["sha256"],
            "roots_sha256": manifest["artifacts"]["roots.ndjson"]["sha256"],
        },
        "counts": {
            "inventory_root_candidates": len(roots),
            "canonical_bpf_planned": counts["canonical_bpf_planned"],
            "koperation_explicit": counts["koperation_explicit"],
            "source_unresolved": inventory_counts["source_unresolved"],
            "binary_only_unresolved": inventory_counts["binary_only_unresolved"],
            "required_unproved": inventory_counts["required_unproved"],
            "unknown": inventory_counts["unknown"],
            "runtime_root_bindings": 0,
            "publication_slots": 0,
        },
        "planned_candidates": planned,
        "runtime_root_bindings": [],
        "publication_slots": [],
        "publication_ready": False,
        "generated_roots_only": False,
        "boundary": {
            "candidates": "ELF/BTF/symbol reachability candidates are not runtime or hardware roots",
            "source": "only exact source/LLVM component packages form canonical-BPF plan candidates",
            "koperation": "only exact declarative generator/spec/certificate/assembly bindings form KOperation plan candidates",
            "unresolved": "unresolved source or binary entities prohibit publication slots and bundles",
        },
    }


def write_plan(directory: pathlib.Path, output: pathlib.Path) -> dict[str, Any]:
    if output.exists():
        fail(f"output already exists: {output}")
    plan = build(directory)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(whole_image.canonical_bytes(plan))
    return plan


def verify_plan(directory: pathlib.Path, path: pathlib.Path) -> dict[str, Any]:
    actual = path.read_bytes()
    value = whole_image.load_json(path)
    expected = build(directory)
    if actual != whole_image.canonical_bytes(value) or value != expected:
        fail("root candidate plan differs from exact source-first inventory")
    return value


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("generate", "verify"))
    parser.add_argument("--inventory", required=True, type=pathlib.Path)
    parser.add_argument("--plan", required=True, type=pathlib.Path)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        plan = (
            write_plan(args.inventory.resolve(), args.plan.resolve())
            if args.command == "generate"
            else verify_plan(args.inventory.resolve(), args.plan.resolve())
        )
    except (OSError, json.JSONDecodeError, whole_image.WholeImageError, RootPlanError) as exc:
        print(f"whole-image-root-plan: {exc}", file=sys.stderr)
        return 2
    counts = plan["counts"]
    print(
        "WHOLE_IMAGE_ROOT_PLAN_PASS "
        f"candidates={counts['inventory_root_candidates']} "
        f"canonical_bpf_planned={counts['canonical_bpf_planned']} "
        f"koperation_explicit={counts['koperation_explicit']} "
        f"source_unresolved={counts['source_unresolved']} "
        f"binary_only_unresolved={counts['binary_only_unresolved']} "
        "runtime_roots=0 publication_slots=0 publication_ready=0"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
