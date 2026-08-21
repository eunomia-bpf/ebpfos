#!/usr/bin/env python3
"""Aggregate exact KOperation entities and raw whole-image runtime evidence."""

from __future__ import annotations

import argparse
import hashlib
import pathlib
import re
import shlex
import struct
import sys
from typing import Any, Mapping, Sequence

import whole_image


FORMAT_VERSION = 1
COMMIT = re.compile(r"[0-9a-f]{40}")
GENERATOR_KEYS = {
    "architecture", "execution_proof_complete", "format_version",
    "native_fallbacks", "operations",
}
OPERATION_KEYS = {
    "architecture", "capabilities", "effects", "equivalence_obligation",
    "equivalence_sha256", "equivalence_status", "execution_proof_complete",
    "generator_proof_status", "id", "name", "native_body_size",
    "native_bytes_sha256", "native_source", "proof_template_sha256",
    "return_abi", "semantic_sha256", "verifier_admission", "native_trace",
}
EQUIVALENCE_KEYS = {
    "effect_commitment_u32", "effects_sha256", "native_ir_sha256",
    "native_trace_sha256", "postcondition_sha256", "precondition_sha256",
    "proof_ir_sha256", "result",
}
TRACE_KEYS = {
    "architecture_observations", "effects", "events", "postcondition",
    "precondition", "terminal_value",
}
CONTRACT_KEYS = {
    "artifact_kind", "format_version", "negative_evidence", "proofs", "runs",
}


class ProofError(ValueError):
    pass


def fail(message: str) -> None:
    raise ProofError(message)


def load(path: pathlib.Path, what: str, canonical: bool = True) -> dict[str, Any]:
    try:
        value = whole_image.load_json(path)
        wire = path.read_bytes()
    except (OSError, whole_image.WholeImageError) as error:
        raise ProofError(f"cannot read {what} {path}: {error}") from error
    if canonical and wire != whole_image.canonical_bytes(value):
        fail(f"{what} is not canonical JSON")
    return value


def exact_keys(value: object, keys: set[str], what: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != keys:
        fail(f"{what} has unknown or missing fields")
    return value


def hash_value(value: object, what: str, prefix: bool = False) -> str:
    pattern = r"sha256:[0-9a-f]{64}" if prefix else r"[0-9a-f]{64}"
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        fail(f"{what} is not a SHA-256 identity")
    return value


def commit_value(value: object, what: str) -> str:
    if not isinstance(value, str) or not COMMIT.fullmatch(value):
        fail(f"{what} is not a full Git commit")
    return value


def strings(value: object, what: str, empty: bool = False) -> list[str]:
    if (
        not isinstance(value, list)
        or (not empty and not value)
        or value != sorted(set(value))
        or not all(isinstance(item, str) and item for item in value)
    ):
        fail(f"{what} is not a sorted unique string set")
    return value


def json_tree(value: object, what: str) -> None:
    """Reject values outside the deterministic integer/string JSON IR domain."""
    if value is None or isinstance(value, (bool, int, str)):
        return
    if isinstance(value, list):
        for item in value:
            json_tree(item, what)
        return
    if isinstance(value, dict) and all(isinstance(key, str) and key for key in value):
        for item in value.values():
            json_tree(item, what)
        return
    fail(f"{what} is outside the canonical trace value domain")


def trace_value(operation: Mapping[str, Any]) -> dict[str, Any]:
    """Validate the version-1 generic trace envelope, not semantic opcodes."""
    name = operation["name"]
    trace = exact_keys(operation.get("native_trace"), TRACE_KEYS,
                       f"operation {name} native trace")
    effects = strings(trace["effects"], f"operation {name} trace effects")
    strings(trace["architecture_observations"],
            f"operation {name} architecture observations", empty=True)
    if effects != operation["effects"]:
        fail(f"operation {name} trace effects differ from its contract")
    for key in ("precondition", "postcondition"):
        if not isinstance(trace[key], dict) or not trace[key]:
            fail(f"operation {name} has an invalid trace {key}")
        json_tree(trace[key], f"operation {name} trace {key}")
    events = trace["events"]
    if not isinstance(events, list) or not events:
        fail(f"operation {name} trace has no events")
    terminals = 0
    for index, event in enumerate(events):
        if (not isinstance(event, dict) or not event
                or not isinstance(event.get("op"), str) or not event["op"]):
            fail(f"operation {name} has a malformed trace event")
        json_tree(event, f"operation {name} trace event")
        if event["op"] == "return":
            if index != len(events) - 1 or "value" not in event:
                fail(f"operation {name} has an invalid trace terminator")
            terminals += 1
    if terminals != 1 or trace["terminal_value"] != events[-1]["value"]:
        fail(f"operation {name} trace terminal value is not exact")
    json_tree(trace["terminal_value"], f"operation {name} terminal value")
    obligation = exact_keys(operation["equivalence_obligation"], EQUIVALENCE_KEYS,
                            f"operation {name} equivalence obligation")
    if (not isinstance(obligation["effect_commitment_u32"], int)
            or not 0 <= obligation["effect_commitment_u32"] <= 0xFFFFFFFF
            or not isinstance(obligation["result"], str) or not obligation["result"]):
        fail(f"operation {name} has an invalid equivalence obligation")
    for key in EQUIVALENCE_KEYS - {"effect_commitment_u32", "result"}:
        hash_value(obligation[key], f"operation {name} {key}")
    bindings = {
        "effects_sha256": effects,
        "native_trace_sha256": trace,
        "precondition_sha256": trace["precondition"],
        "postcondition_sha256": trace["postcondition"],
    }
    for key, value in bindings.items():
        digest = hashlib.sha256(whole_image.canonical_bytes(value)).hexdigest()
        if obligation[key] != digest:
            fail(f"operation {name} {key} does not bind its trace")
    if operation["equivalence_sha256"] != hashlib.sha256(
            whole_image.canonical_bytes(obligation)).hexdigest():
        fail(f"operation {name} equivalence hash does not bind its obligation")
    return trace


def marker(lines: Sequence[str], prefix: str) -> dict[str, str]:
    matches = [line for line in lines if line.startswith(prefix + " ")]
    if len(matches) != 1:
        fail(f"expected exactly one {prefix} marker")
    fields: dict[str, str] = {}
    for item in matches[0].split()[1:]:
        if "=" not in item:
            fail(f"malformed {prefix} marker")
        key, value = item.split("=", 1)
        if not key or not value or key in fields:
            fail(f"duplicate or empty {prefix} field")
        fields[key] = value
    return fields


def build_id(image: whole_image.ElfImage) -> str:
    section = image.section_by_name.get(".notes")
    if section is None:
        fail(f"{image.image_id} has no ELF notes")
    notes = image.section_bytes(section)
    offset = 0
    values = []
    while offset < len(notes):
        if len(notes) - offset < 12:
            fail(f"{image.image_id} has truncated ELF notes")
        name_size, value_size, note_type = struct.unpack_from("<III", notes, offset)
        offset += 12
        name = notes[offset : offset + name_size]
        offset = (offset + name_size + 3) & ~3
        value = notes[offset : offset + value_size]
        offset = (offset + value_size + 3) & ~3
        if offset > len(notes):
            fail(f"{image.image_id} has truncated ELF notes")
        if note_type == 3 and name == b"GNU\0":
            values.append(value.hex())
    if len(values) != 1 or not values[0]:
        fail(f"{image.image_id} lacks one unique GNU build id")
    return values[0]


def inventory_identity(directory: pathlib.Path, args: argparse.Namespace) -> dict[str, Any]:
    path = directory / "whole-image.manifest.json"
    manifest = load(path, "whole-image manifest")
    if (
        manifest.get("format_version") not in {1, 2}
        or manifest.get("artifact_kind") != "ebpfos-whole-image-inventory"
        or manifest.get("classification_complete") is not True
        or manifest.get("execution_proof_complete") is not False
        or manifest.get("terminal_zero_donor_certificate") is not False
    ):
        fail("whole-image inventory has an invalid stage boundary")
    counts = manifest.get("counts")
    count_keys = {"total", "canonical_bpf", "koperation", "unknown", "roots"}
    if (
        not isinstance(counts, dict)
        or any(not isinstance(counts.get(key), int) for key in count_keys)
        or counts["total"] != counts["canonical_bpf"] + counts["koperation"]
        or counts["koperation"] <= 0
        or counts["roots"] <= 0
        or counts["unknown"] != 0
    ):
        fail("whole-image inventory counts are invalid")

    vmlinux = pathlib.Path(args.vmlinux).resolve()
    modules = pathlib.Path(args.modules_dir).resolve() if args.modules_dir else None
    actual = {
        image_id: whole_image.sha256_file(image)
        for image_id, image in whole_image.image_inputs(vmlinux, modules, None)
    }
    bpf = {
        "initramfs/" + member: whole_image.sha256_bytes(data)
        for member, data in whole_image.initramfs_bpf_blobs(pathlib.Path(args.initramfs))
    }
    actual.update(bpf)
    recorded = {
        item.get("id"): item.get("sha256")
        for item in manifest.get("inputs", [])
        if isinstance(item, dict)
    }
    if len(recorded) != len(manifest.get("inputs", [])) or actual != recorded:
        fail("inventory inputs differ from exact vmlinux/modules/initramfs BPF ELFs")
    initramfs = pathlib.Path(args.initramfs).resolve()
    archive = {
        "bpf_elf_members": len(bpf),
        "file": initramfs.name,
        "sha256": whole_image.sha256_file(initramfs),
    }
    if manifest.get("runtime_archive") != archive:
        fail("inventory does not bind the exact initramfs BPF closure")
    return {
        "manifest_sha256": whole_image.sha256_file(path),
        "counts": {key: counts[key] for key in sorted(count_keys)},
        "classification_complete": True,
        "execution_proof_complete": False,
        "terminal_zero_donor_certificate": False,
        "input_provenance": {
            "vmlinux_sha256": actual["vmlinux"],
            "bzimage_sha256": whole_image.sha256_file(pathlib.Path(args.bzimage)),
            "initramfs_sha256": archive["sha256"],
            "bpf_elf_members": len(bpf),
            "bpf_component_set_sha256": whole_image.sha256_bytes(
                whole_image.canonical_bytes(bpf)
            ),
        },
    }


def generator_operations(path: pathlib.Path) -> tuple[str, list[dict[str, Any]]]:
    certificate = exact_keys(load(path, "generator certificate"), GENERATOR_KEYS,
                             "generator certificate")
    operations = certificate["operations"]
    if (
        certificate["architecture"] != "x86_64"
        or certificate["format_version"] != 1
        or certificate["execution_proof_complete"] is not False
        or certificate["native_fallbacks"] != 0
        or not isinstance(operations, list)
        or not operations
    ):
        fail("generator certificate has an invalid stage boundary")
    ids: set[int] = set()
    names: set[str] = set()
    for operation in operations:
        exact_keys(operation, OPERATION_KEYS, "generated operation")
        op_id, name = operation["id"], operation["name"]
        if (
            not isinstance(op_id, int) or op_id <= 0 or op_id in ids
            or not isinstance(name, str) or not name or name in names
            or operation["architecture"] != "x86_64"
            or operation["execution_proof_complete"] is not False
            or operation["generator_proof_status"] != "bound-unproved"
            or operation["equivalence_status"] != "runtime-required"
            or operation["verifier_admission"] != "runtime-required"
            or operation["native_source"] != "generated-from-native-ir"
            or operation["return_abi"] != "kernel-rethunk"
            or not isinstance(operation["native_body_size"], int)
            or operation["native_body_size"] <= 0
        ):
            fail("generated operation has an invalid proof boundary")
        for key in ("equivalence_sha256", "native_bytes_sha256",
                    "proof_template_sha256", "semantic_sha256"):
            hash_value(operation[key], f"operation {name} {key}")
        for key in ("capabilities", "effects"):
            strings(operation[key], f"operation {name} {key}")
        trace_value(operation)
        ids.add(op_id)
        names.add(name)
    if operations != sorted(operations, key=lambda item: item["id"]):
        fail("generated operations are not sorted")
    return whole_image.sha256_file(path), operations


def operation_entities(
    directory: pathlib.Path, operations: Sequence[Mapping[str, Any]],
    args: argparse.Namespace,
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Resolve every generated target in one entities.ndjson streaming pass."""
    vmlinux = pathlib.Path(args.vmlinux).resolve()
    extracted = pathlib.Path(args.extracted_vmlinux).resolve()
    source_sha = whole_image.sha256_file(vmlinux)
    targets: dict[str, tuple[Mapping[str, Any], dict[str, Any], bytes]] = {}
    with (whole_image.ElfImage(vmlinux, "vmlinux") as full,
          whole_image.ElfImage(extracted, "bzImage-vmlinux") as image):
        full_build_id = build_id(full)
        extracted_build_id = build_id(image)
        if full_build_id != extracted_build_id:
            fail("full and bzImage vmlinux GNU build ids differ")
        symbols: dict[str, list[dict[str, Any]]] = {}
        aliases: dict[tuple[int, int, int], list[str]] = {}
        for symbol in full.symbols:
            if (symbol["type"] != whole_image.STT_FUNC
                    or symbol["section_index"] >= len(full.sections)):
                continue
            symbols.setdefault(symbol["name"], []).append(symbol)
            key = (symbol["section_index"], symbol["address"], symbol["size"])
            aliases.setdefault(key, []).append(symbol["name"])
        extracted_sections = image.executable_sections()
        for operation in operations:
            symbol_name = "ebpfos_koperation_native_" + "".join(
                character if character.isalnum() else "_"
                for character in operation["name"]
            )
            matches = symbols.get(symbol_name, [])
            if len(matches) != 1:
                fail(f"generated symbol {symbol_name!r} is not unique")
            symbol = matches[0]
            section = full.sections[symbol["section_index"]]
            if (not section["flags"] & whole_image.SHF_EXECINSTR
                    or section["flags"] & whole_image.SHF_WRITE):
                fail("generated symbol is not immutable executable text")
            raw = full.bytes_at(section, symbol["address"], symbol["size"])
            containing = [candidate for candidate in extracted_sections
                          if candidate["address"] <= symbol["address"]
                          and symbol["address"] + symbol["size"]
                          <= candidate["address"] + candidate["size"]]
            if len(containing) != 1:
                fail("generated symbol address is absent from extracted bzImage vmlinux")
            extracted_raw = image.bytes_at(
                containing[0], symbol["address"], symbol["size"])
            if raw != extracted_raw:
                fail("full and bzImage vmlinux generated function images differ")
            body_size = operation["native_body_size"]
            if (body_size > len(raw)
                    or hashlib.sha256(raw[:body_size]).hexdigest()
                    != operation["native_bytes_sha256"]):
                fail("vmlinux semantic bytes differ from generated native IR")
            entity_id = whole_image.stable_id(
                "vmlinux", "function", section["name"], symbol["address"], symbol["size"]
            )
            if entity_id in targets:
                fail("multiple operations resolve to one whole-image entity")
            key = (symbol["section_index"], symbol["address"], symbol["size"])
            expected = {
                "id": entity_id, "image": "vmlinux", "source_sha256": source_sha,
                "kind": "function", "section": section["name"],
                "address": symbol["address"], "size": symbol["size"],
                "sha256": whole_image.sha256_bytes(raw),
                "aliases": sorted(set(aliases[key])),
                "root_kinds": ["external-code"],
                "classification": whole_image.classification(
                    whole_image.EM_X86_64, "function", ["code.execute"]),
            }
            targets[entity_id] = (operation, expected, extracted_raw)

    manifest = load(directory / "whole-image.manifest.json", "whole-image manifest")
    artifact = manifest["artifacts"]["entities.ndjson"]
    path = directory / "entities.ndjson"
    if (path.stat().st_size != artifact["bytes"]
            or whole_image.sha256_file(path) != artifact["sha256"]):
        fail("entities artifact differs from its inventory identity")
    found: dict[str, dict[str, Any]] = {}
    found_ids: set[str] = set()
    records = 0
    for item in whole_image.lines(path):
        records += 1
        entity_id = item.get("id")
        if entity_id not in targets:
            continue
        if entity_id in found_ids:
            fail("duplicate target entity in whole-image inventory")
        operation, expected, extracted_raw = targets[entity_id]
        if any(item.get(key) != value for key, value in expected.items()):
            fail("exact generated entity is absent or differs from vmlinux")
        if item["classification"]["proof_status"] != "equivalence-proof-required":
            fail("generated entity is not an outstanding KOperation obligation")
        found[operation["name"]] = {
            "entity_id": entity_id, "entity_sha256": expected["sha256"],
            "source_image": "vmlinux", "source_sha256": source_sha,
            "symbol": "ebpfos_koperation_native_" + "".join(
                character if character.isalnum() else "_"
                for character in operation["name"]),
            "section": expected["section"], "address": expected["address"],
            "size": expected["size"], "classification": "koperation",
            "inventory_proof_status": "equivalence-proof-required",
            "proof_status": "proved", "native_body_offset": 0,
            "native_body_size": operation["native_body_size"],
            "native_body_sha256": operation["native_bytes_sha256"],
            "full_entity_sha256": expected["sha256"],
            "extracted_entity_sha256": whole_image.sha256_bytes(extracted_raw),
            "entities_artifact_sha256": artifact["sha256"],
        }
        found_ids.add(entity_id)
    if records != artifact["records"] or len(found) != len(targets):
        fail("target entity set is missing, duplicated, or incompletely scanned")
    return found, {
        "gnu_build_id": full_build_id,
        "extracted_vmlinux_sha256": whole_image.sha256_file(extracted),
    }


def contract_value(
    path: pathlib.Path, operations: Mapping[str, Mapping[str, Any]],
) -> tuple[str, dict[str, Any]]:
    contract = exact_keys(load(path, "runtime evidence contract"), CONTRACT_KEYS,
                          "runtime evidence contract")
    if (contract["artifact_kind"] != "ebpfos-koperation-runtime-evidence-contract"
            or contract["format_version"] != 1
            or not isinstance(contract["runs"], list)
            or not isinstance(contract["proofs"], list)
            or not isinstance(contract["negative_evidence"], list)):
        fail("runtime evidence contract has an invalid format")
    runs: set[str] = set()
    run_ids: set[str] = set()
    for run in contract["runs"]:
        exact_keys(run, {"id", "kind", "run_id"}, "runtime evidence run")
        if (not isinstance(run["id"], str) or not run["id"] or run["id"] in runs
                or not isinstance(run["run_id"], str) or not run["run_id"]
                or run["run_id"] in run_ids
                or run["kind"] not in {"clean", "coherent-negative"}):
            fail("runtime evidence contract has an invalid or duplicate run")
        runs.add(run["id"])
        run_ids.add(run["run_id"])
    if not runs or contract["runs"] != sorted(contract["runs"], key=lambda item: item["id"]):
        fail("runtime evidence runs are empty or unsorted")
    proofs: set[str] = set()
    for proof in contract["proofs"]:
        exact_keys(proof, {"fields", "marker", "operation", "run"},
                   "runtime operation proof")
        name = proof["operation"]
        if (name not in operations or name in proofs or proof["run"] not in runs
                or not isinstance(proof["marker"], str) or not proof["marker"]
                or not isinstance(proof["fields"], dict) or not proof["fields"]
                or not all(isinstance(key, str) and key
                           and isinstance(value, str) and value
                           for key, value in proof["fields"].items())):
            fail("runtime operation proof is missing, duplicate, or malformed")
        proofs.add(name)
    if (not proofs or contract["proofs"] != sorted(
            contract["proofs"], key=lambda item: operations[item["operation"]]["id"])):
        fail("runtime operation proofs are empty or unsorted")
    negatives: set[tuple[str, str]] = set()
    referenced_runs = {proof["run"] for proof in contract["proofs"]}
    for evidence in contract["negative_evidence"]:
        exact_keys(evidence, {"clean_run", "fields", "kind", "marker", "operation", "run"},
                   "runtime negative evidence")
        identity = (evidence["operation"], evidence["run"])
        if (evidence["operation"] not in proofs or identity in negatives
                or evidence["run"] not in runs or evidence["clean_run"] not in runs
                or evidence["kind"] != "pre-native-commitment-rejection"
                or not isinstance(evidence["marker"], str) or not evidence["marker"]
                or not isinstance(evidence["fields"], dict)
                or not all(isinstance(key, str) and key
                           and isinstance(value, str) and value
                           for key, value in evidence["fields"].items())):
            fail("runtime negative evidence is missing, duplicate, or malformed")
        required = {
            "clean_manifest": "1", "prepare_native_mismatch": "1",
            "invalid_proof_fd": "1", "drift_reject_delta": "1",
            "kernel_commitment": "REJECT", "proof_lookup": "NOT_REACHED",
            "proof_runtime": "0", "drift_attempt_delta": "0",
            "drift_commit_delta": "0", "transaction": "BURNED",
        }
        if any(evidence["fields"].get(key) != value for key, value in required.items()):
            fail("coherent negative evidence does not fail before native execution")
        negatives.add(identity)
        referenced_runs.update({evidence["run"], evidence["clean_run"]})
    if referenced_runs != runs:
        fail("runtime evidence contract has missing or unreferenced runs")
    return whole_image.sha256_file(path), contract


def run_evidence(
    results: pathlib.Path, run: Mapping[str, str], parent: str, kernel_commit: str,
) -> tuple[dict[str, Any], list[str]]:
    directory = results / run["run_id"]
    paths = {name: directory / name for name in
             ("status.json", "source.json", "kernel.json", "artifacts.json",
              "command.txt", "stdout.log")}
    status = exact_keys(load(paths["status.json"], "KVM status", False),
                        {"exit_code", "reason", "state"}, "KVM status")
    source = exact_keys(load(paths["source.json"], "source identity", False),
                        {"commit", "dirty", "repository", "run_id"}, "source identity")
    kernel = exact_keys(load(paths["kernel.json"], "kernel identity", False),
                        {"commit", "dirty", "release"}, "kernel identity")
    artifacts = exact_keys(load(paths["artifacts.json"], "image identity", False),
                           {"initramfs_sha256", "kernel_image_sha256"}, "image identity")
    if status != {"exit_code": 0, "reason": "", "state": "completed"}:
        fail("KVM run did not complete cleanly")
    if source != {"repository": "ebpfos", "run_id": run["run_id"],
                  "commit": parent, "dirty": False}:
        fail("KVM parent identity is stale or dirty")
    if (kernel.get("commit") != kernel_commit or kernel.get("dirty") is not False
            or not isinstance(kernel.get("release"), str)
            or kernel_commit[:12] not in kernel["release"]):
        fail("KVM kernel identity is stale or dirty")
    commit_value(source["commit"], "parent commit")
    commit_value(kernel["commit"], "kernel commit")
    for key in artifacts:
        hash_value(artifacts[key], key)
    try:
        command = shlex.split(paths["command.txt"].read_text(encoding="ascii"))
        lines = [line.rstrip("\r") for line in
                 paths["stdout.log"].read_text(encoding="utf-8").splitlines()]
    except (OSError, UnicodeError, ValueError) as error:
        raise ProofError(f"cannot read KVM command/stdout: {error}") from error
    def option(name: str) -> str:
        positions = [index for index, value in enumerate(command) if value == name]
        if len(positions) != 1 or positions[0] + 1 >= len(command):
            fail(f"run command lacks one unique {name} option")
        return command[positions[0] + 1]

    kernel_image = option("-kernel")
    initramfs = option("-initrd")
    append = option("-append")
    drift = append.split().count("ebpfos.koperation_expect_coherent_drift=1")
    try:
        command_kernel_sha = whole_image.sha256_file(pathlib.Path(kernel_image))
        command_initramfs_sha = whole_image.sha256_file(pathlib.Path(initramfs))
    except OSError as error:
        raise ProofError(f"cannot hash run command artifact: {error}") from error
    if (command.count("-enable-kvm") != 1 or option("-cpu") != "host"
            or option("-smp") != "4"
            or (run["kind"] == "clean" and drift != 0)
            or (run["kind"] == "coherent-negative" and drift != 1)
            or command_kernel_sha.removeprefix("sha256:") != artifacts["kernel_image_sha256"]
            or command_initramfs_sha.removeprefix("sha256:") != artifacts["initramfs_sha256"]
            or not any("Hypervisor detected: KVM" in line for line in lines)
            or not any("smp: Brought up 1 node, 4 CPUs" in line for line in lines)
            or not any(line.startswith("EBPFOS_RECOVERY_FORENSIC_PASS ") for line in lines)
            or lines.count("EBPFOS_TEST_PASS") != 1):
        fail("run lacks the real-KVM, 4-vCPU, E3, or terminal oracle")
    return ({
        "id": run["id"], "kind": run["kind"], "run_id": run["run_id"],
        "parent_commit": parent, "kernel_commit": kernel_commit,
        "kernel_release": kernel["release"], "real_kvm": True, "vcpus": 4,
        "status": "completed", "dirty": False,
        "kernel_image_sha256": artifacts["kernel_image_sha256"],
        "initramfs_sha256": artifacts["initramfs_sha256"],
        "raw_sha256": {name: whole_image.sha256_file(path) for name, path in paths.items()},
    }, lines)


def marker_evidence(
    spec: Mapping[str, Any], operation: Mapping[str, Any], lines: Sequence[str],
) -> dict[str, Any]:
    fields = marker(lines, spec["marker"])
    if fields != spec["fields"]:
        fail(f"{spec['marker']} differs from its declared evidence contract")
    required = {
        "operation": operation["name"],
        "semantic_sha256": operation["semantic_sha256"],
        "native_sha256": operation["native_bytes_sha256"],
        "equivalence_sha256": operation["equivalence_sha256"],
        "verifier": "ADMITTED",
    }
    if any(fields.get(key) != value for key, value in required.items()):
        fail("runtime proof marker differs from the generated operation")
    hash_value(fields.get("proof_sha256"), "runtime proof SHA")
    return {"marker": spec["marker"], "fields": fields, "run": spec["run"]}


def build_certificate(args: argparse.Namespace) -> dict[str, Any]:
    parent = commit_value(args.expected_parent, "expected parent")
    kernel = commit_value(args.expected_kernel, "expected kernel")
    manifest_dir = pathlib.Path(args.manifest_dir).resolve()
    inventory = inventory_identity(manifest_dir, args)
    generator_sha, operations = generator_operations(pathlib.Path(args.generator_certificate))
    by_name = {operation["name"]: operation for operation in operations}
    contract_sha, contract = contract_value(pathlib.Path(args.evidence_contract), by_name)
    selected = [by_name[proof["operation"]] for proof in contract["proofs"]]
    results = pathlib.Path(args.results_dir).resolve()
    run_specs = {run["id"]: run for run in contract["runs"]}
    run_records: dict[str, dict[str, Any]] = {}
    run_lines: dict[str, list[str]] = {}
    for run in contract["runs"]:
        record, lines = run_evidence(results, run, parent, kernel)
        run_records[run["id"]] = record
        run_lines[run["id"]] = lines
    provenance = inventory["input_provenance"]
    clean_runs = [record for record in run_records.values() if record["kind"] == "clean"]
    if not clean_runs:
        fail("runtime evidence contract has no clean run")
    for record in clean_runs:
        if (provenance["bzimage_sha256"].removeprefix("sha256:")
                != record["kernel_image_sha256"]
                or provenance["initramfs_sha256"].removeprefix("sha256:")
                != record["initramfs_sha256"]):
            fail("inventory artifacts differ from exact clean KVM run images")
    proof_runtime = []
    for spec, operation in zip(contract["proofs"], selected, strict=True):
        if run_specs[spec["run"]]["kind"] != "clean":
            fail("a proved operation must reference a clean run")
        proof_runtime.append(marker_evidence(spec, operation, run_lines[spec["run"]]))
    negatives = []
    for spec in contract["negative_evidence"]:
        run = run_records[spec["run"]]
        clean = run_records[spec["clean_run"]]
        if (run["kind"] != "coherent-negative" or clean["kind"] != "clean"
                or run["initramfs_sha256"] != clean["initramfs_sha256"]
                or run["kernel_image_sha256"] == clean["kernel_image_sha256"]):
            fail("coherent negative does not use the clean initramfs and drifted kernel")
        fields = marker(run_lines[spec["run"]], spec["marker"])
        if fields != spec["fields"]:
            fail("coherent negative marker differs from its declared contract")
        negatives.append({
            "operation": spec["operation"], "kind": spec["kind"],
            "run": spec["run"], "clean_run": spec["clean_run"],
            "marker": spec["marker"], "fields": fields,
        })
    entities, image_provenance = operation_entities(manifest_dir, selected, args)
    inventory["input_provenance"].update(image_provenance)
    total = inventory["counts"]["koperation"]
    proofs = []
    for operation, runtime in zip(selected, proof_runtime, strict=True):
        proofs.append({
            "architecture": operation["architecture"],
            "capabilities": operation["capabilities"], "effects": operation["effects"],
            "equivalence_obligation": operation["equivalence_obligation"],
            "equivalence_sha256": operation["equivalence_sha256"], "id": operation["id"],
            "name": operation["name"], "native_body_size": operation["native_body_size"],
            "native_bytes_sha256": operation["native_bytes_sha256"],
            "native_source": operation["native_source"], "native_trace": operation["native_trace"],
            "proof_status": "proved",
            "proof_template_sha256": operation["proof_template_sha256"],
            "return_abi": operation["return_abi"],
            "semantic_sha256": operation["semantic_sha256"],
            "entity": entities[operation["name"]], "runtime": runtime,
        })
    proved = len(proofs)
    return {
        "artifact_kind": "ebpfos-whole-image-koperation-certificate",
        "format_version": FORMAT_VERSION, "inventory": inventory,
        "generator_certificate_sha256": generator_sha,
        "evidence_contract_sha256": contract_sha,
        "runs": [run_records[run["id"]] for run in contract["runs"]],
        "operation_proofs": proofs, "negative_evidence": negatives,
        "counts": {"proved_operations": proved, "whole_image_koperation_entities": total,
                   "whole_image_entity_proofs_proved": proved,
                   "whole_image_entity_proofs_required": total - proved},
        "execution_proof_complete": False, "terminal_zero_donor_certificate": False,
        "boundary": {
            "proved": "the listed exact generated vmlinux entities on their clean real-KVM runs",
            "unproved": "all other whole-image entity/basic-block obligations, root takeover, and donor retirement",
        },
    }


def write_certificate(args: argparse.Namespace) -> dict[str, Any]:
    value = build_certificate(args)
    output = pathlib.Path(args.output).resolve()
    if output.exists() or not output.parent.is_dir():
        fail(f"proof output exists or has no parent: {output}")
    output.write_bytes(whole_image.canonical_bytes(value))
    return value


def verify_certificate(args: argparse.Namespace) -> dict[str, Any]:
    path = pathlib.Path(args.certificate).resolve()
    actual = load(path, "whole-image KOperation certificate")
    if actual != build_certificate(args):
        fail("certificate differs from exact inventory/runtime evidence")
    return actual


def reject_certificates(args: argparse.Namespace) -> dict[str, Any]:
    expected = build_certificate(args)
    for name in args.certificate:
        if load(pathlib.Path(name).resolve(), "mutant KOperation certificate") == expected:
            fail(f"mutant certificate unexpectedly matches exact evidence: {name}")
    return expected


def evidence_arguments(parser: argparse.ArgumentParser) -> None:
    for name in ("manifest-dir", "generator-certificate", "evidence-contract",
                 "results-dir", "vmlinux", "bzimage", "extracted-vmlinux",
                 "initramfs", "expected-parent", "expected-kernel"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--modules-dir")


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    bind = commands.add_parser("bind")
    verify = commands.add_parser("verify")
    reject = commands.add_parser("reject")
    evidence_arguments(bind)
    evidence_arguments(verify)
    evidence_arguments(reject)
    bind.add_argument("--output", required=True)
    verify.add_argument("--certificate", required=True)
    reject.add_argument("--certificate", required=True, action="append")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        if args.command == "bind":
            value = write_certificate(args)
        elif args.command == "verify":
            value = verify_certificate(args)
        else:
            value = reject_certificates(args)
    except (ProofError, whole_image.WholeImageError) as error:
        print(f"whole-image-proof: {error}", file=sys.stderr)
        return 2
    print("WHOLE_IMAGE_KOPERATION_PROOF "
          f"operations={value['counts']['proved_operations']} "
          f"entities={value['counts']['whole_image_entity_proofs_proved']} "
          f"required={value['counts']['whole_image_entity_proofs_required']} "
          f"runs={len(value['runs'])} global_execution_proof_complete=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
