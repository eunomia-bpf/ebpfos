#!/usr/bin/env python3
"""Bind an exact KOperation entity to raw whole-image runtime evidence."""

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
    "return_abi", "semantic_sha256", "verifier_admission",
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
        manifest.get("format_version") != 1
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
            values = operation[key]
            if (not isinstance(values, list) or not values
                    or values != sorted(set(values))
                    or not all(isinstance(value, str) and value for value in values)):
                fail(f"operation {name} has invalid {key}")
        ids.add(op_id)
        names.add(name)
    if operations != sorted(operations, key=lambda item: item["id"]):
        fail("generated operations are not sorted")
    return whole_image.sha256_file(path), operations


def operation_entity(
    directory: pathlib.Path, operation: Mapping[str, Any], args: argparse.Namespace
) -> tuple[dict[str, Any], dict[str, Any]]:
    symbol_name = "ebpfos_koperation_native_" + "".join(
        character if character.isalnum() else "_" for character in operation["name"]
    )
    vmlinux = pathlib.Path(args.vmlinux).resolve()
    extracted = pathlib.Path(args.extracted_vmlinux).resolve()
    with whole_image.ElfImage(vmlinux, "vmlinux") as full:
        symbols = [symbol for symbol in full.symbols
                   if symbol["name"] == symbol_name
                   and symbol["type"] == whole_image.STT_FUNC
                   and symbol["section_index"] < len(full.sections)]
        if len(symbols) != 1:
            fail(f"generated symbol {symbol_name!r} is not unique")
        symbol = symbols[0]
        section = full.sections[symbol["section_index"]]
        if not section["flags"] & whole_image.SHF_EXECINSTR or section["flags"] & whole_image.SHF_WRITE:
            fail("generated symbol is not immutable executable text")
        raw = full.bytes_at(section, symbol["address"], symbol["size"])
        full_build_id = build_id(full)
        aliases = sorted({candidate["name"] for candidate in full.symbols
                          if candidate["type"] == whole_image.STT_FUNC
                          and candidate["section_index"] == symbol["section_index"]
                          and candidate["address"] == symbol["address"]
                          and candidate["size"] == symbol["size"]})
    with whole_image.ElfImage(extracted, "bzImage-vmlinux") as image:
        containing = [section for section in image.executable_sections()
                      if section["address"] <= symbol["address"]
                      and symbol["address"] + symbol["size"]
                      <= section["address"] + section["size"]]
        if len(containing) != 1:
            fail("generated symbol address is absent from extracted bzImage vmlinux")
        extracted_raw = image.bytes_at(containing[0], symbol["address"], symbol["size"])
        extracted_build_id = build_id(image)
    if full_build_id != extracted_build_id or raw != extracted_raw:
        fail("full and bzImage vmlinux generated function images differ")
    body_size = operation["native_body_size"]
    if (body_size > len(raw)
            or hashlib.sha256(raw[:body_size]).hexdigest()
            != operation["native_bytes_sha256"]):
        fail("vmlinux semantic bytes differ from generated native IR")

    source_sha = whole_image.sha256_file(vmlinux)
    entity_id = whole_image.stable_id(
        "vmlinux", "function", section["name"], symbol["address"], symbol["size"]
    )
    expected = {
        "id": entity_id, "image": "vmlinux", "source_sha256": source_sha,
        "kind": "function", "section": section["name"],
        "address": symbol["address"], "size": symbol["size"],
        "sha256": whole_image.sha256_bytes(raw), "aliases": aliases,
        "root_kinds": ["external-code"],
        "classification": whole_image.classification(
            whole_image.EM_X86_64, "function", ["code.execute"]),
    }
    entity = next((item for item in whole_image.lines(directory / "entities.ndjson")
                   if item.get("id") == entity_id), None)
    if entity is None or any(entity.get(key) != value for key, value in expected.items()):
        fail("exact generated entity is absent or differs from vmlinux")
    if entity["classification"]["proof_status"] != "equivalence-proof-required":
        fail("generated entity is not an outstanding KOperation obligation")
    manifest = load(directory / "whole-image.manifest.json", "whole-image manifest")
    return ({
        "entity_id": entity_id,
        "entity_sha256": expected["sha256"],
        "source_image": "vmlinux",
        "source_sha256": source_sha,
        "symbol": symbol_name,
        "section": expected["section"],
        "address": expected["address"],
        "size": expected["size"],
        "classification": "koperation",
        "inventory_proof_status": "equivalence-proof-required",
        "proof_status": "proved",
        "native_body_offset": 0,
        "native_body_size": body_size,
        "native_body_sha256": operation["native_bytes_sha256"],
        "entities_artifact_sha256": manifest["artifacts"]["entities.ndjson"]["sha256"],
    }, {
        "gnu_build_id": full_build_id,
        "extracted_vmlinux_sha256": whole_image.sha256_file(extracted),
        "full_entity_sha256": expected["sha256"],
        "extracted_entity_sha256": whole_image.sha256_bytes(extracted_raw),
    })


def run_evidence(
    directory: pathlib.Path, operation: Mapping[str, Any],
    parent: str, kernel_commit: str, run_id: str,
) -> dict[str, Any]:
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
    if source != {"repository": "ebpfos", "run_id": run_id,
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
    smp = command.index("-smp") if "-smp" in command else -1
    if ("-enable-kvm" not in command or smp < 0 or smp + 1 >= len(command)
            or command[smp + 1] != "4"
            or not any("Hypervisor detected: KVM" in line for line in lines)
            or not any("smp: Brought up 1 node, 4 CPUs" in line for line in lines)
            or not any(line.startswith("EBPFOS_RECOVERY_FORENSIC_PASS ") for line in lines)
            or lines.count("EBPFOS_TEST_PASS") != 1):
        fail("run lacks the real-KVM, 4-vCPU, E3, or terminal oracle")
    fixed_markers = {
        "EBPFOS_KOPERATION_FORGED_SHADOW_PASS": {
            "native_attempts": "0", "transaction": "BURNED", "verifier": "ADMITTED"},
        "EBPFOS_KOPERATION_FORGED_PROOF_PASS": {
            "exact_expansion": "REJECT", "native_attempts": "0", "same_shape": "1",
            "transaction": "BURNED", "verifier": "ADMITTED", "wrong_state": "1"},
        "EBPFOS_KOPERATION_EXECUTION_PASS": {
            "attempts": "1", "commits": "1", "native_shadow64": "EXACT",
            "proof_exact64": "BOUND", "rejects": "2", "return_abi": "kernel-rethunk",
            "simulator_low32": "EXACT", "transaction": "3", "verifier": "ADMITTED"},
    }
    for prefix, expected in fixed_markers.items():
        if marker(lines, prefix) != expected:
            fail(f"{prefix} differs from its exact contract")
    passed = marker(lines, "EBPFOS_KOPERATION_PASS")
    proof_sha = hash_value(passed.pop("proof_sha256", None), "runtime proof SHA")
    shadow = passed.pop("shadow", "")
    expected = {
        "attempts": "1", "commits": "1",
        "equivalence_sha256": operation["equivalence_sha256"],
        "native": "EXECUTED", "native_sha256": operation["native_bytes_sha256"],
        "native_shadow64": "EXACT", "operation": operation["name"],
        "proof_exact64": "BOUND", "rejects": "2", "return_abi": "kernel-rethunk",
        "semantic_sha256": operation["semantic_sha256"], "simulator": "EXECUTED",
        "simulator_low32": "EXACT", "transaction": "3", "verifier": "ADMITTED",
    }
    if passed != expected or not re.fullmatch(r"[0-9a-f]{16}", shadow) or int(shadow, 16) & 0xFFF:
        fail("KOperation success marker differs from generated/trusted state")
    return {
        "run_id": run_id, "parent_commit": parent, "kernel_commit": kernel_commit,
        "kernel_release": kernel["release"], "real_kvm": True, "vcpus": 4,
        "status": "completed", "dirty": False,
        "kernel_image_sha256": artifacts["kernel_image_sha256"],
        "initramfs_sha256": artifacts["initramfs_sha256"],
        "trusted_shadow": shadow, "proof_program_sha256": proof_sha,
        "verifier_admission": "admitted", "simulator_low32": "exact",
        "proof_exact64": "bound-by-exact-ldimm64-identity",
        "native_shadow64": "exact", "native_attempts": 1, "commits": 1,
        "burned_rejections": 2,
        "raw_sha256": {name: whole_image.sha256_file(path) for name, path in paths.items()},
    }


def build_certificate(args: argparse.Namespace) -> dict[str, Any]:
    parent = commit_value(args.expected_parent, "expected parent")
    kernel = commit_value(args.expected_kernel, "expected kernel")
    manifest_dir = pathlib.Path(args.manifest_dir).resolve()
    inventory = inventory_identity(manifest_dir, args)
    generator_sha, operations = generator_operations(pathlib.Path(args.generator_certificate))
    selected = [operation for operation in operations if operation["name"] == args.operation]
    if len(selected) != 1:
        fail(f"generated operation {args.operation!r} is not unique")
    operation = selected[0]
    entity, image_provenance = operation_entity(manifest_dir, operation, args)
    inventory["input_provenance"].update(image_provenance)
    evidence = run_evidence(pathlib.Path(args.run_dir), operation, parent, kernel,
                            args.expected_run_id)
    provenance = inventory["input_provenance"]
    if (provenance["bzimage_sha256"].removeprefix("sha256:")
            != evidence["kernel_image_sha256"]
            or provenance["initramfs_sha256"].removeprefix("sha256:")
            != evidence["initramfs_sha256"]):
        fail("inventory artifacts differ from exact KVM run images")
    total = inventory["counts"]["koperation"]
    proof = {
        "architecture": operation["architecture"],
        "capabilities": operation["capabilities"], "effects": operation["effects"],
        "equivalence_sha256": operation["equivalence_sha256"], "id": operation["id"],
        "name": operation["name"], "native_body_size": operation["native_body_size"],
        "native_bytes_sha256": operation["native_bytes_sha256"],
        "native_source": operation["native_source"], "proof_status": "proved",
        "proof_template_sha256": operation["proof_template_sha256"],
        "return_abi": operation["return_abi"],
        "semantic_sha256": operation["semantic_sha256"],
        "entity": entity, "evidence": evidence,
    }
    return {
        "artifact_kind": "ebpfos-whole-image-koperation-certificate",
        "format_version": FORMAT_VERSION, "inventory": inventory,
        "generator_certificate_sha256": generator_sha, "operation_proofs": [proof],
        "counts": {"proved_operations": 1, "whole_image_koperation_entities": total,
                   "whole_image_entity_proofs_proved": 1,
                   "whole_image_entity_proofs_required": total - 1},
        "execution_proof_complete": False, "terminal_zero_donor_certificate": False,
        "boundary": {
            "proved": "one exact generated vmlinux entity and operation on one clean real-KVM run",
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


def evidence_arguments(parser: argparse.ArgumentParser) -> None:
    for name in ("manifest-dir", "generator-certificate", "run-dir", "vmlinux",
                 "bzimage", "extracted-vmlinux", "initramfs", "operation",
                 "expected-parent", "expected-kernel", "expected-run-id"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--modules-dir")


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    bind = commands.add_parser("bind")
    verify = commands.add_parser("verify")
    evidence_arguments(bind)
    evidence_arguments(verify)
    bind.add_argument("--output", required=True)
    verify.add_argument("--certificate", required=True)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        value = write_certificate(args) if args.command == "bind" else verify_certificate(args)
    except (ProofError, whole_image.WholeImageError) as error:
        print(f"whole-image-proof: {error}", file=sys.stderr)
        return 2
    proof = value["operation_proofs"][0]
    print("WHOLE_IMAGE_KOPERATION_PROOF "
          f"operation={proof['name']} status=proved entity={proof['entity']['entity_id']} "
          f"parent={proof['evidence']['parent_commit']} kernel={proof['evidence']['kernel_commit']} "
          f"run={proof['evidence']['run_id']} global_execution_proof_complete=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
