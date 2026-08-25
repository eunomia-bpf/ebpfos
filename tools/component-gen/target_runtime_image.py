#!/usr/bin/env python3
"""Bind a source-component package to the minimal target runtime root."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import shutil
import struct
import sys
import tempfile

import device_root_gen
import hardware_root_gen
import irq_root_gen
import process_root_gen
import syscall_root_gen


class ImageError(ValueError):
    pass


def fail(message: str) -> None:
    raise ImageError(message)


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def sha256_bytes(value: bytes) -> str:
    return "sha256:" + hashlib.sha256(value).hexdigest()


def load(path: pathlib.Path) -> dict:
    try:
        value = json.loads(path.read_bytes())
    except (OSError, json.JSONDecodeError) as error:
        fail(f"cannot read canonical JSON {path}: {error}")
    if not isinstance(value, dict) or path.read_bytes() != canonical(value):
        fail(f"non-canonical JSON object: {path}")
    return value


def stable_u64(*parts: str) -> int:
    digest = hashlib.sha256(b"\0".join(part.encode() for part in parts)).digest()
    value = int.from_bytes(digest[:8], "little")
    return value or 1


def digest_initializer(value: str) -> str:
    raw = bytes.fromhex(value.removeprefix("sha256:"))
    return ", ".join(f"0x{byte:02x}" for byte in raw)


def elf_text_sizes(path: pathlib.Path) -> tuple[int, int]:
    data = path.read_bytes()
    if (len(data) < 64 or data[:4] != b"\x7fELF" or data[4:6] != b"\x02\x01"):
        fail(f"native nucleus object is not ELF64 little-endian: {path}")
    e_type, e_machine = struct.unpack_from("<HH", data, 16)
    shoff = struct.unpack_from("<Q", data, 40)[0]
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", data, 58)
    if (e_type != 1 or e_machine != 62 or shentsize != 64 or not shnum or
            shstrndx >= shnum or shoff + shnum * shentsize > len(data)):
        fail(f"native nucleus object ELF identity or section table is invalid: {path}")
    string_header = struct.unpack_from("<IIQQQQIIQQ", data,
                                       shoff + shstrndx * shentsize)
    string_offset, string_size = string_header[4], string_header[5]
    if string_offset + string_size > len(data):
        fail(f"native nucleus object string table is out of bounds: {path}")
    strings = data[string_offset:string_offset + string_size]
    text_sizes = []
    executable_size = 0
    for index in range(shnum):
        header = struct.unpack_from("<IIQQQQIIQQ", data,
                                    shoff + index * shentsize)
        name_offset = header[0]
        if name_offset >= len(strings):
            fail(f"native nucleus object section name is out of bounds: {path}")
        end = strings.find(b"\0", name_offset)
        if end < 0:
            fail(f"native nucleus object section name is unterminated: {path}")
        if header[2] & 4:
            executable_size += header[5]
        if strings[name_offset:end] == b".text":
            text_sizes.append(header[5])
    if len(text_sizes) != 1 or not executable_size:
        fail(f"native nucleus object has no executable text: {path}")
    return text_sizes[0] or executable_size, executable_size


def source_package(package: pathlib.Path) -> dict:
    manifest_path = package / "source-component.manifest.json"
    contract_path = package / "contract.json"
    component_object = package / "source-component.bpf.o"
    for path in (manifest_path, contract_path, component_object):
        if not path.is_file() or path.is_symlink():
            fail(f"input must be a regular non-symlink file: {path}")
    manifest = load(manifest_path)
    contract = load(contract_path)
    artifacts = manifest.get("artifacts")
    if (manifest.get("artifact_kind") != "ebpfos-source-component-package" or
            not isinstance(artifacts, dict) or
            artifacts.get("source-component.bpf.o", {}).get("sha256") != sha256(component_object) or
            artifacts.get("contract.json", {}).get("sha256") != sha256(contract_path)):
        fail("source component package identity mismatch")
    dispatch = contract.get("dispatch")
    call = dispatch.get("component_call") if isinstance(dispatch, dict) else None
    profile = manifest.get("inputs", {}).get("codegen_profile") \
        if isinstance(manifest.get("inputs"), dict) else None
    if isinstance(profile, dict):
        profile_identity = {key: profile.get(key) for key in
                            ("id", "target", "clang_flags", "semantics")}
    else:
        profile_identity = None
    if (contract.get("implementation") != "canonical-bpf" or
            not isinstance(call, dict) or
            call.get("publication") != "executor-root-generated-binding-required" or
            not isinstance(call.get("section"), str) or not call["section"].startswith("syscall/") or
            not isinstance(call.get("interface_sha256"), str) or
            not isinstance(profile_identity, dict) or
            not isinstance(profile_identity["id"], str) or not profile_identity["id"] or
            profile_identity["target"] != "bpf" or
            profile_identity["semantics"] != "canonical-bpf-v1" or
            not isinstance(profile_identity["clang_flags"], list) or
            not all(isinstance(flag, str) and flag for flag in
                    profile_identity["clang_flags"]) or
            profile.get("binding_sha256") != sha256_bytes(canonical(profile_identity))):
        fail("component does not expose a generated syscall call interface")
    component_id = manifest.get("component_id")
    if not isinstance(component_id, str) or not component_id:
        fail("component identity is absent")
    return {"package": package, "manifest": manifest, "contract": contract,
            "call": call, "component_id": component_id,
            "object": component_object, "object_sha256": sha256(component_object),
            "profile": profile_identity,
            "profile_sha256": profile["binding_sha256"]}


def build(package_a: pathlib.Path, package_b: pathlib.Path,
          nucleus_objects: list[pathlib.Path], lineage_path: pathlib.Path,
          hardware_root_object: pathlib.Path, hardware_root_table: pathlib.Path,
          koperation_spec: pathlib.Path, hardware_kfunc_btf_id: int,
          donor_lstar_address: int, syscall_object_a: pathlib.Path,
          syscall_object_b: pathlib.Path, syscall_table: pathlib.Path,
          irq_object_a: pathlib.Path, irq_object_b: pathlib.Path,
          irq_table: pathlib.Path, irq_entry_descriptor_sha256: str,
          process_object_a: pathlib.Path, process_object_b: pathlib.Path,
          process_table: pathlib.Path,
          device_object_a: pathlib.Path, device_object_b: pathlib.Path,
          device_table: pathlib.Path,
          output: pathlib.Path) -> dict:
    if not nucleus_objects:
        fail("native nucleus object set is empty")
    nucleus = []
    names = set()
    for path in sorted(nucleus_objects, key=lambda item: item.name):
        if not path.is_file() or path.is_symlink():
            fail(f"input must be a regular non-symlink file: {path}")
        if path.name in names:
            fail(f"duplicate native nucleus object name: {path.name}")
        names.add(path.name)
        text_size, executable_size = elf_text_sizes(path)
        nucleus.append({"object": f"kernel/ebpfos/{path.name}",
                        "sha256": sha256(path),
                        "text_bytes": text_size,
                        "executable_bytes": executable_size})
    lineage = load(lineage_path)
    identity = [{"object": item["object"], "sha256": item["sha256"]}
                for item in nucleus]
    nucleus_sha = sha256_bytes(canonical(identity))
    lineage_nucleus = lineage.get("diagnostic_native_nucleus")
    seed_nucleus = lineage.get("seed_native_nucleus")
    if (lineage.get("artifact_kind") != "ebpfos-target-tiny-config-lineage" or
            not isinstance(lineage_nucleus, dict) or
            not isinstance(seed_nucleus, dict) or
            lineage_nucleus.get("objects") != identity or
            lineage_nucleus.get("object_set_sha256") != nucleus_sha or
            seed_nucleus.get("koperation_executor") != "GENERATED_PRESENT"):
        fail("native nucleus objects do not match canonical diagnostic lineage")
    for path in (hardware_root_object, hardware_root_table, koperation_spec,
                 syscall_object_a, syscall_object_b, syscall_table,
                 irq_object_a, irq_object_b, irq_table,
                 process_object_a, process_object_b, process_table,
                 device_object_a, device_object_b, device_table):
        if not path.is_file() or path.is_symlink():
            fail(f"input must be a regular non-symlink file: {path}")
    if not hardware_kfunc_btf_id or not donor_lstar_address:
        fail("hardware-root kernel identities are absent")
    try:
        irq_entry_descriptor = bytes.fromhex(irq_entry_descriptor_sha256)
    except ValueError:
        fail("generated IRQ entry descriptor SHA-256 is invalid")
    if len(irq_entry_descriptor) != 32:
        fail("generated IRQ entry descriptor SHA-256 is invalid")
    hardware = hardware_root_gen.definition(hardware_root_table,
                                            koperation_spec)
    syscall = syscall_root_gen.definition(syscall_table)
    irq = irq_root_gen.definition(irq_table, koperation_spec)
    process = process_root_gen.definition(process_table)
    device = device_root_gen.definition(device_table, koperation_spec)
    variant_a = source_package(package_a)
    variant_b = source_package(package_b)
    identity_inputs = ("source_sha256", "command_sha256", "config_sha256",
                       "spec_sha256", "kernel_vmlinux_sha256")
    if (variant_a["component_id"] != variant_b["component_id"] or
            variant_a["call"]["interface_sha256"] !=
            variant_b["call"]["interface_sha256"] or
            variant_a["call"]["section"] != variant_b["call"]["section"] or
            any(variant_a["manifest"]["inputs"].get(key) !=
                variant_b["manifest"]["inputs"].get(key)
                for key in identity_inputs) or
            variant_a["contract"].get("exports") !=
            variant_b["contract"].get("exports") or
            variant_a["contract"].get("state_schema") !=
            variant_b["contract"].get("state_schema")):
        fail("codegen variants do not share one exact source/interface identity")
    if (variant_a["profile_sha256"] == variant_b["profile_sha256"] or
            variant_a["object_sha256"] == variant_b["object_sha256"]):
        fail("codegen variants are not distinct canonical BPF images")
    component_id = variant_a["component_id"]
    call = variant_a["call"]
    slot_id = stable_u64("ebpfos-target-runtime-slot-v1", component_id,
                         call["interface_sha256"])
    nucleus_text_size = sum(item["text_bytes"] for item in nucleus)
    nucleus_executable_size = sum(item["executable_bytes"] for item in nucleus)
    syscall_interface_sha = sha256(syscall_table)
    syscall_slot_id = stable_u64("ebpfos-syscall-root-slot-v1",
                                 syscall["component_id"], syscall_interface_sha)
    syscall_sha_a = sha256(syscall_object_a)
    syscall_sha_b = sha256(syscall_object_b)
    if syscall_sha_a == syscall_sha_b or syscall_slot_id == slot_id:
        fail("generated syscall component variants are not distinct")
    irq_interface_sha = sha256(irq_table)
    irq_slot_id = stable_u64("ebpfos-irq-root-slot-v1",
                             irq["component_id"], irq_interface_sha)
    irq_sha_a = sha256(irq_object_a)
    irq_sha_b = sha256(irq_object_b)
    if (irq_sha_a == irq_sha_b or
            irq_slot_id in {slot_id, syscall_slot_id}):
        fail("generated IRQ component variants are not distinct")
    process_interface_sha = sha256(process_table)
    process_slot_id = stable_u64("ebpfos-process-root-slot-v1",
                                 process["component_id"],
                                 process_interface_sha)
    process_sha_a = sha256(process_object_a)
    process_sha_b = sha256(process_object_b)
    if (process_sha_a == process_sha_b or
            process_slot_id in {slot_id, syscall_slot_id, irq_slot_id}):
        fail("generated process component variants are not distinct")
    device_interface_sha = sha256(device_table)
    device_slot_id = stable_u64("ebpfos-device-root-slot-v1",
                                device["component_id"],
                                device_interface_sha)
    device_sha_a = sha256(device_object_a)
    device_sha_b = sha256(device_object_b)
    if (device_sha_a == device_sha_b or
            device_slot_id in {slot_id, syscall_slot_id, irq_slot_id,
                               process_slot_id}):
        fail("generated device component variants are not distinct")
    variants = []
    for label, variant in (("A", variant_a), ("B", variant_b)):
        variants.append({
            "label": label,
            "object": f"source-component-{label.lower()}.bpf.o",
            "object_sha256": variant["object_sha256"],
            "codegen_profile": variant["profile"],
            "codegen_profile_sha256": variant["profile_sha256"],
        })
    hardware_object_sha = sha256(hardware_root_object)
    hardware_roles = []
    hardware_slots = set()
    for role in hardware["executable_roles"]:
        operation = role["operation"]
        hardware_slot_id = stable_u64("ebpfos-machine-root-slot-v1", role["id"],
                                      role["runtime_schema"],
                                      role["semantic_sha256"].hex())
        if hardware_slot_id in hardware_slots or hardware_slot_id in {
                slot_id, syscall_slot_id, irq_slot_id, process_slot_id,
                device_slot_id}:
            fail("generated machine-root slot identity collides")
        hardware_slots.add(hardware_slot_id)
        expected_operand = donor_lstar_address if (
            operation["register_family"] == "model-specific-register" and
            operation["register_selector"] == "lstar" and
            operation["action"] == "observe") else 0
        hardware_roles.append({
            "id": role["id"],
            "slot_id": f"0x{hardware_slot_id:016x}",
            "program_section": role["program_section"],
            "register_family": operation["register_family"],
            "register_selector": operation["register_selector"],
            "action": operation["action"],
            "semantic_sha256": "sha256:" + role["semantic_sha256"].hex(),
            "expected_operand": f"0x{expected_operand:016x}",
        })
    hardware_by_id = {role["id"]: role for role in hardware_roles}
    irq_install_method = next(
        (method for method in syscall["methods"]
         if method["action"] == "install-irq-root"), None)
    irq_rearm_method = next(
        (method for method in syscall["methods"]
         if method["action"] == "rearm-irq-root"), None)
    irq_rollback_method = next(
        (method for method in syscall["methods"]
         if method["action"] == "rollback-irq-root"), None)
    process_install_method = next(
        (method for method in syscall["methods"]
         if method["action"] == "install-process-root"), None)
    process_rollback_method = next(
        (method for method in syscall["methods"]
         if method["action"] == "rollback-process-root"), None)
    device_methods = [
        method for method in syscall["methods"]
        if method["action"] in {"emit-device-byte", "install-device-root",
                                "rollback-device-root"}
    ]
    irq_domain = irq["vector_domain"]
    irq_probe_ids = {probe["id"] for probe in irq["probe_vectors"]}
    if (irq_install_method is None or
            irq_rearm_method is None or irq_rollback_method is None or
            hardware_by_id.get("irq.idt-observer", {}).get("slot_id") !=
            irq_install_method.get("observer_slot_id") or
            hardware_by_id.get("irq.idt-installer", {}).get("slot_id") !=
            irq_install_method.get("installer_slot_id") or
            irq_install_method.get("handler_slot_id") !=
            f"0x{irq_slot_id:016x}" or
            irq_install_method.get("vector") not in irq_probe_ids or
            hardware_by_id.get("irq.portal-broadcast", {}).get("slot_id") !=
            irq_install_method.get("portal_broadcast_slot_id") or
            hardware_by_id.get("irq.apic-observer", {}).get("slot_id") !=
            irq_install_method.get("routing_observer_slot_id") or
            hardware_by_id.get("irq.apic", {}).get("slot_id") !=
            irq_install_method.get("routing_installer_slot_id") or
            hardware_by_id.get("timer.clock-observer", {}).get("slot_id") !=
            irq_install_method.get("pulse_observer_slot_id") or
            hardware_by_id.get("timer.clock", {}).get("slot_id") !=
            irq_install_method.get("pulse_installer_slot_id") or
            hardware_by_id.get("timer.resume", {}).get("slot_id") !=
            irq_rollback_method.get("resume_installer_slot_id") or
            irq_rollback_method.get("resume_operand") !=
            irq_install_method.get("routing_old") or
            any(irq_rearm_method.get(field) != irq_install_method.get(field)
                for field in ("pulse_armed", "pulse_installer_slot_id",
                              "pulse_observer_slot_id", "pulse_resting"))):
        fail("generated syscall action is not bound to the IRQ root")
    if (process_install_method is None or process_rollback_method is None or
            process_install_method.get("process_slot_id") !=
            f"0x{process_slot_id:016x}" or
            process_rollback_method.get("process_slot_id") !=
            f"0x{process_slot_id:016x}" or
            any(method.get("mmu_observer_slot_id") !=
                hardware_by_id.get("memory.vm-observer", {}).get("slot_id") or
                method.get("mmu_reloader_slot_id") !=
                hardware_by_id.get("memory.vm", {}).get("slot_id")
                for method in (process_install_method,
                               process_rollback_method))):
        fail("generated syscall action is not bound to the process/MMU roots")
    if (len(device_methods) != 4 or
            {method["action"] for method in device_methods} != {
                "emit-device-byte", "install-device-root",
                "rollback-device-root"} or
            any(method.get("device_slot_id") !=
                f"0x{device_slot_id:016x}" for method in device_methods) or
            sorted(method["target_epoch"] for method in device_methods
                   if method["action"] == "emit-device-byte") != [1, 2]):
        fail("generated syscall action is not bound to the device root")
    record = {
        "artifact_kind": "ebpfos-target-runtime-image",
        "format_version": 1,
        "component": {
            "id": component_id,
            "implementation": "canonical-bpf",
            "call_section": call["section"],
            "interface_sha256": call["interface_sha256"],
            "variants": variants,
        },
        "root_table": {
            "format": "immutable-rcu-slot-bundle-v1",
            "slots": [{"slot_id": f"0x{slot_id:016x}",
                       "component": component_id,
                       "image_identity": "loader-asserted-sha256+kernel-checked-bpf-tag"},
                      {"slot_id": f"0x{syscall_slot_id:016x}",
                       "component": syscall["component_id"],
                       "image_identity": "loader-asserted-sha256+kernel-checked-bpf-tag"},
                      {"slot_id": f"0x{irq_slot_id:016x}",
                       "component": irq["component_id"],
                       "image_identity": "loader-asserted-sha256+kernel-checked-bpf-tag"},
                      {"slot_id": f"0x{process_slot_id:016x}",
                       "component": process["component_id"],
                       "image_identity": "loader-asserted-sha256+kernel-checked-bpf-tag"},
                      {"slot_id": f"0x{device_slot_id:016x}",
                       "component": device["component_id"],
                       "image_identity": "loader-asserted-sha256+kernel-checked-bpf-tag"}] +
                      [{"slot_id": role["slot_id"], "component": role["id"],
                        "image_identity": "loader-asserted-sha256+kernel-checked-bpf-tag"}
                       for role in hardware_roles],
            "publication": "expected-epoch-rcu-pointer-swap",
        },
        "generated_syscall_root": {
            "component": syscall["component_id"],
            "slot_id": f"0x{syscall_slot_id:016x}",
            "section": syscall["interface"]["section"],
            "interface_sha256": syscall_interface_sha,
            "variants": [
                {"label": "A", "profile": "forward-v1",
                 "object": "syscall-root-a.bpf.o", "object_sha256": syscall_sha_a},
                {"label": "B", "profile": "reverse-v1",
                 "object": "syscall-root-b.bpf.o", "object_sha256": syscall_sha_b},
            ],
            "methods": syscall["methods"],
            "publication": "same-immutable-rcu-slot-bundle",
        },
        "generated_irq_root": {
            "component": irq["component_id"],
            "slot_id": f"0x{irq_slot_id:016x}",
            "section": irq["interface"]["section"],
            "interface_sha256": irq_interface_sha,
            "entry_descriptor_sha256":
                "sha256:" + irq_entry_descriptor_sha256,
            "probe_vectors": irq["probe_vectors"],
            "vector_domain": irq_domain,
            "variants": [
                {"label": "A", "profile": "forward-v1",
                 "object": "irq-root-a.bpf.o", "object_sha256": irq_sha_a},
                {"label": "B", "profile": "reverse-v1",
                 "object": "irq-root-b.bpf.o", "object_sha256": irq_sha_b},
            ],
            "publication": "same-immutable-rcu-slot-bundle",
        },
        "generated_process_root": {
            "component": process["component_id"],
            "slot_id": f"0x{process_slot_id:016x}",
            "section": process["interface"]["section"],
            "interface_sha256": process_interface_sha,
            "operations": process["operations"],
            "decision": process["decision"],
            "variants": [
                {"label": "A", "profile": "forward-v1",
                 "object": "process-root-a.bpf.o",
                 "object_sha256": process_sha_a},
                {"label": "B", "profile": "reverse-v1",
                 "object": "process-root-b.bpf.o",
                 "object_sha256": process_sha_b},
            ],
            "publication": "same-immutable-rcu-slot-bundle",
        },
        "generated_device_root": {
            "component": device["component_id"],
            "slot_id": f"0x{device_slot_id:016x}",
            "section": device["interface"]["section"],
            "interface_sha256": device_interface_sha,
            "device": device["device"],
            "operation": device["operation"],
            "variants": [
                {"label": "A", "profile": "forward-v1",
                 "object": "device-root-a.bpf.o",
                 "object_sha256": device_sha_a},
                {"label": "B", "profile": "reverse-v1",
                 "object": "device-root-b.bpf.o",
                 "object_sha256": device_sha_b},
            ],
            "publication": "same-immutable-rcu-slot-bundle",
        },
        "generated_machine_roots": {
            "object": "hardware-root.bpf.o",
            "object_sha256": hardware_object_sha,
            "table_sha256": sha256(hardware_root_table),
            "koperation_spec_sha256": sha256(koperation_spec),
            "kfunc": "bpf_ebpfos_kprog_machine_register",
            "kfunc_btf_id": hardware_kfunc_btf_id,
            "roles": hardware_roles,
            "publication": "same-immutable-rcu-slot-bundle",
        },
        "replacement": {
            "slot_id": f"0x{slot_id:016x}",
            "epoch_1": "A",
            "epoch_2": "B",
            "same_source_and_interface": True,
            "semantic_basis": "same-source-same-interface-two-codegen-profiles",
            "runtime_vectors_checked": 8,
        },
        "native_nucleus": {
            "objects": nucleus,
            "object_set_sha256": nucleus_sha,
            "config_lineage_sha256": sha256(lineage_path),
            "text_bytes": nucleus_text_size,
            "executable_bytes": nucleus_executable_size,
        },
        "boundary": {
            "donor_handoff": "NOT_PERFORMED",
            "image_digest_attestation": "loader-asserted-not-kernel-attested",
            "roles_closed": 0,
            "native_fallback": 0,
        },
    }
    stage = pathlib.Path(tempfile.mkdtemp(prefix=".target-runtime-", dir=output.parent))
    try:
        shutil.copyfile(variant_a["object"], stage / "source-component-a.bpf.o")
        shutil.copyfile(variant_b["object"], stage / "source-component-b.bpf.o")
        shutil.copyfile(hardware_root_object, stage / "hardware-root.bpf.o")
        shutil.copyfile(syscall_object_a, stage / "syscall-root-a.bpf.o")
        shutil.copyfile(syscall_object_b, stage / "syscall-root-b.bpf.o")
        shutil.copyfile(irq_object_a, stage / "irq-root-a.bpf.o")
        shutil.copyfile(irq_object_b, stage / "irq-root-b.bpf.o")
        shutil.copyfile(process_object_a, stage / "process-root-a.bpf.o")
        shutil.copyfile(process_object_b, stage / "process-root-b.bpf.o")
        shutil.copyfile(device_object_a, stage / "device-root-a.bpf.o")
        shutil.copyfile(device_object_b, stage / "device-root-b.bpf.o")
        (stage / "runtime-root.json").write_bytes(canonical(record))
        header = "\n".join((
            "/* Deterministically generated by target_runtime_image.py. */",
            "#ifndef EBPFOS_TARGET_RUNTIME_GENERATED_H",
            "#define EBPFOS_TARGET_RUNTIME_GENERATED_H",
            f'#define EBPFOS_TARGET_RUNTIME_COMPONENT_ID "{component_id}"',
            f'#define EBPFOS_TARGET_RUNTIME_CALL_SECTION "{call["section"]}"',
            f"#define EBPFOS_TARGET_RUNTIME_SLOT_ID 0x{slot_id:016x}ULL",
            f'#define EBPFOS_TARGET_RUNTIME_IMAGE_A_SHA256 "{variant_a["object_sha256"]}"',
            f'#define EBPFOS_TARGET_RUNTIME_IMAGE_B_SHA256 "{variant_b["object_sha256"]}"',
            f'#define EBPFOS_TARGET_RUNTIME_PROFILE_A "{variant_a["profile"]["id"]}"',
            f'#define EBPFOS_TARGET_RUNTIME_PROFILE_B "{variant_b["profile"]["id"]}"',
            f'#define EBPFOS_TARGET_RUNTIME_INTERFACE_SHA256 "{call["interface_sha256"]}"',
            f'#define EBPFOS_TARGET_RUNTIME_NUCLEUS_SHA256 "{nucleus_sha}"',
            f"#define EBPFOS_TARGET_RUNTIME_NUCLEUS_TEXT_BYTES {nucleus_text_size}U",
            f"#define EBPFOS_TARGET_RUNTIME_NUCLEUS_BYTES {nucleus_executable_size}U",
            f"#define EBPFOS_TARGET_RUNTIME_NUCLEUS_OBJECTS {len(nucleus)}U",
            "static const unsigned char ebpfos_target_runtime_image_a_digest[32] = {",
            f"    {digest_initializer(variant_a['object_sha256'])}",
            "};",
            "static const unsigned char ebpfos_target_runtime_image_b_digest[32] = {",
            f"    {digest_initializer(variant_b['object_sha256'])}",
            "};",
            "#endif",
            "",
        ))
        (stage / "target-runtime.generated.h").write_text(header, encoding="ascii")
        hardware_header = [
            "/* Deterministically generated machine-root bindings. */",
            "#ifndef EBPFOS_TARGET_HARDWARE_ROOT_GENERATED_H",
            "#define EBPFOS_TARGET_HARDWARE_ROOT_GENERATED_H",
            "struct ebpfos_target_hardware_root_binding {",
            "    const char *id;",
            "    const char *section;",
            "    const char *register_family;",
            "    const char *register_selector;",
            "    unsigned long long slot_id;",
            "    unsigned long long expected_operand;",
            "    unsigned int action;",
            "};",
            f"#define EBPFOS_TARGET_HARDWARE_ROOT_COUNT {len(hardware_roles)}U",
            f"#define EBPFOS_TARGET_HARDWARE_ROOT_KFUNC_BTF_ID {hardware_kfunc_btf_id}U",
            f'#define EBPFOS_TARGET_HARDWARE_ROOT_OBJECT_SHA256 "{hardware_object_sha}"',
            "static const unsigned char ebpfos_target_hardware_root_image_digest[32] = {",
            f"    {digest_initializer(hardware_object_sha)}",
            "};",
            "static const struct ebpfos_target_hardware_root_binding",
            "ebpfos_target_hardware_roots[EBPFOS_TARGET_HARDWARE_ROOT_COUNT] = {",
        ]
        actions = {"reload": 1, "observe": 2, "install": 3}
        for role in hardware_roles:
            hardware_header.extend((
                "    {",
                f'        .id = "{role["id"]}",',
                f'        .section = "{role["program_section"]}",',
                f'        .register_family = "{role["register_family"]}",',
                f'        .register_selector = "{role["register_selector"]}",',
                f'        .slot_id = {role["slot_id"]}ULL,',
                f'        .expected_operand = {role["expected_operand"]}ULL,',
                f'        .action = {actions[role["action"]]}U,',
                "    },",
            ))
        hardware_header.extend(("};", "#endif", ""))
        (stage / "hardware-root.generated.h").write_text(
            "\n".join(hardware_header), encoding="ascii")
        action_methods = {method["action"]: method for method in syscall["methods"]}
        device_emit_methods = sorted(
            (method for method in syscall["methods"]
             if method["action"] == "emit-device-byte"),
            key=lambda method: method["target_epoch"])
        syscall_header = "\n".join((
            "/* Deterministically generated syscall-root bindings. */",
            "#ifndef EBPFOS_TARGET_SYSCALL_ROOT_GENERATED_H",
            "#define EBPFOS_TARGET_SYSCALL_ROOT_GENERATED_H",
            f'#define EBPFOS_TARGET_SYSCALL_ROOT_COMPONENT "{syscall["component_id"]}"',
            f'#define EBPFOS_TARGET_SYSCALL_ROOT_SECTION "{syscall["interface"]["section"]}"',
            f"#define EBPFOS_TARGET_SYSCALL_ROOT_SLOT_ID 0x{syscall_slot_id:016x}ULL",
            f"#define EBPFOS_TARGET_SYSCALL_PING_NR {action_methods['none']['id']}ULL",
            f"#define EBPFOS_TARGET_SYSCALL_COMMIT_NR {action_methods['commit-staged']['id']}ULL",
            f"#define EBPFOS_TARGET_SYSCALL_ROLLBACK_NR {action_methods['rollback-root']['id']}ULL",
            f"#define EBPFOS_TARGET_SYSCALL_IRQ_INSTALL_NR {action_methods['install-irq-root']['id']}ULL",
            f"#define EBPFOS_TARGET_SYSCALL_IRQ_ROLLBACK_NR {action_methods['rollback-irq-root']['id']}ULL",
            f"#define EBPFOS_TARGET_SYSCALL_IRQ_REARM_NR {action_methods['rearm-irq-root']['id']}ULL",
            f"#define EBPFOS_TARGET_SYSCALL_PROCESS_INSTALL_NR {action_methods['install-process-root']['id']}ULL",
            f"#define EBPFOS_TARGET_SYSCALL_PROCESS_ROLLBACK_NR {action_methods['rollback-process-root']['id']}ULL",
            f"#define EBPFOS_TARGET_SYSCALL_DEVICE_INSTALL_NR {action_methods['install-device-root']['id']}ULL",
            f"#define EBPFOS_TARGET_SYSCALL_DEVICE_EMIT_A_NR {device_emit_methods[0]['id']}ULL",
            f"#define EBPFOS_TARGET_SYSCALL_DEVICE_EMIT_B_NR {device_emit_methods[1]['id']}ULL",
            f"#define EBPFOS_TARGET_SYSCALL_DEVICE_ROLLBACK_NR {action_methods['rollback-device-root']['id']}ULL",
            f'#define EBPFOS_TARGET_SYSCALL_IMAGE_A_SHA256 "{syscall_sha_a}"',
            f'#define EBPFOS_TARGET_SYSCALL_IMAGE_B_SHA256 "{syscall_sha_b}"',
            "static const unsigned char ebpfos_target_syscall_image_a_digest[32] = {",
            f"    {digest_initializer(syscall_sha_a)}",
            "};",
            "static const unsigned char ebpfos_target_syscall_image_b_digest[32] = {",
            f"    {digest_initializer(syscall_sha_b)}",
            "};",
            "#endif",
            "",
        ))
        (stage / "syscall-root.generated.h").write_text(syscall_header,
                                                         encoding="ascii")
        irq_vector = irq_install_method["vector"]
        irq_header = "\n".join((
            "/* Deterministically generated IRQ-root bindings. */",
            "#ifndef EBPFOS_TARGET_IRQ_ROOT_GENERATED_H",
            "#define EBPFOS_TARGET_IRQ_ROOT_GENERATED_H",
            f'#define EBPFOS_TARGET_IRQ_ROOT_COMPONENT "{irq["component_id"]}"',
            f'#define EBPFOS_TARGET_IRQ_ROOT_SECTION "{irq["interface"]["section"]}"',
            f"#define EBPFOS_TARGET_IRQ_ROOT_SLOT_ID 0x{irq_slot_id:016x}ULL",
            f"#define EBPFOS_TARGET_IRQ_VECTOR {irq_vector}U",
            f"#define EBPFOS_TARGET_IRQ_GATE_DPL {irq_domain['gate_dpl']}U",
            f"#define EBPFOS_TARGET_IRQ_PORTAL_VECTOR {irq['portal']['vector']}U",
            f"#define EBPFOS_TARGET_IRQ_PORTAL_BROADCAST_OPERAND {irq['portal']['broadcast_operand']}ULL",
            f"#define EBPFOS_TARGET_IRQ_VECTOR_FIRST {irq_domain['first']}U",
            f"#define EBPFOS_TARGET_IRQ_VECTOR_LAST {irq_domain['last']}U",
            f"#define EBPFOS_TARGET_IRQ_VECTOR_COUNT {irq_domain['last'] - irq_domain['first'] + 1}U",
            f"#define EBPFOS_TARGET_IRQ_ROUTING_OLD {irq_install_method['routing_old']}ULL",
            f"#define EBPFOS_TARGET_IRQ_ROUTING_TARGET {irq_install_method['routing_target']}ULL",
            f"#define EBPFOS_TARGET_IRQ_PULSE_RESTING {irq_install_method['pulse_resting']}ULL",
            f"#define EBPFOS_TARGET_IRQ_PULSE_ARMED {irq_install_method['pulse_armed']}ULL",
            f'#define EBPFOS_TARGET_IRQ_IMAGE_A_SHA256 "{irq_sha_a}"',
            f'#define EBPFOS_TARGET_IRQ_IMAGE_B_SHA256 "{irq_sha_b}"',
            "static const unsigned char ebpfos_target_irq_image_a_digest[32] = {",
            f"    {digest_initializer(irq_sha_a)}",
            "};",
            "static const unsigned char ebpfos_target_irq_image_b_digest[32] = {",
            f"    {digest_initializer(irq_sha_b)}",
            "};",
            "static const unsigned char ebpfos_target_irq_entry_descriptor_digest[32] = {",
            f"    {digest_initializer('sha256:' + irq_entry_descriptor_sha256)}",
            "};",
            "#endif",
            "",
        ))
        (stage / "irq-root.generated.h").write_text(irq_header,
                                                     encoding="ascii")
        process_header = "\n".join((
            "/* Deterministically generated process-root bindings. */",
            "#ifndef EBPFOS_TARGET_PROCESS_ROOT_GENERATED_H",
            "#define EBPFOS_TARGET_PROCESS_ROOT_GENERATED_H",
            f'#define EBPFOS_TARGET_PROCESS_ROOT_COMPONENT "{process["component_id"]}"',
            f'#define EBPFOS_TARGET_PROCESS_ROOT_SECTION "{process["interface"]["section"]}"',
            f"#define EBPFOS_TARGET_PROCESS_ROOT_SLOT_ID 0x{process_slot_id:016x}ULL",
            f"#define EBPFOS_TARGET_PROCESS_SYSCALL_RETURN {process['operations'][0]['id']}ULL",
            f"#define EBPFOS_TARGET_PROCESS_IRQ_RETURN {process['operations'][1]['id']}ULL",
            f'#define EBPFOS_TARGET_PROCESS_IMAGE_A_SHA256 "{process_sha_a}"',
            f'#define EBPFOS_TARGET_PROCESS_IMAGE_B_SHA256 "{process_sha_b}"',
            "static const unsigned char ebpfos_target_process_image_a_digest[32] = {",
            f"    {digest_initializer(process_sha_a)}",
            "};",
            "static const unsigned char ebpfos_target_process_image_b_digest[32] = {",
            f"    {digest_initializer(process_sha_b)}",
            "};",
            "#endif",
            "",
        ))
        (stage / "process-root.generated.h").write_text(process_header,
                                                         encoding="ascii")
        device_header = "\n".join((
            "/* Deterministically generated device-root bindings. */",
            "#ifndef EBPFOS_TARGET_DEVICE_ROOT_GENERATED_H",
            "#define EBPFOS_TARGET_DEVICE_ROOT_GENERATED_H",
            f'#define EBPFOS_TARGET_DEVICE_ROOT_COMPONENT "{device["component_id"]}"',
            f'#define EBPFOS_TARGET_DEVICE_ROOT_SECTION "{device["interface"]["section"]}"',
            f"#define EBPFOS_TARGET_DEVICE_ROOT_SLOT_ID 0x{device_slot_id:016x}ULL",
            f"#define EBPFOS_TARGET_DEVICE_ROOT_METHOD {device['operation']['id']}ULL",
            f"#define EBPFOS_TARGET_DEVICE_ROOT_IO_PORT {device['device']['io_port']}U",
            f'#define EBPFOS_TARGET_DEVICE_IMAGE_A_SHA256 "{device_sha_a}"',
            f'#define EBPFOS_TARGET_DEVICE_IMAGE_B_SHA256 "{device_sha_b}"',
            "static const unsigned char ebpfos_target_device_image_a_digest[32] = {",
            f"    {digest_initializer(device_sha_a)}",
            "};",
            "static const unsigned char ebpfos_target_device_image_b_digest[32] = {",
            f"    {digest_initializer(device_sha_b)}",
            "};",
            "#endif",
            "",
        ))
        (stage / "device-root.generated.h").write_text(device_header,
                                                        encoding="ascii")
        if output.exists():
            fail(f"output already exists: {output}")
        stage.rename(output)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return record


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package-a", required=True)
    parser.add_argument("--package-b", required=True)
    parser.add_argument("--nucleus-object", action="append", required=True)
    parser.add_argument("--config-lineage", required=True)
    parser.add_argument("--hardware-root-object", required=True)
    parser.add_argument("--hardware-root-table", required=True)
    parser.add_argument("--koperation-spec", required=True)
    parser.add_argument("--hardware-kfunc-btf-id", type=int, required=True)
    parser.add_argument("--donor-lstar-address", type=lambda value: int(value, 0),
                        required=True)
    parser.add_argument("--syscall-object-a", required=True)
    parser.add_argument("--syscall-object-b", required=True)
    parser.add_argument("--syscall-table", required=True)
    parser.add_argument("--irq-object-a", required=True)
    parser.add_argument("--irq-object-b", required=True)
    parser.add_argument("--irq-table", required=True)
    parser.add_argument("--irq-entry-descriptor-sha256", required=True)
    parser.add_argument("--process-object-a", required=True)
    parser.add_argument("--process-object-b", required=True)
    parser.add_argument("--process-table", required=True)
    parser.add_argument("--device-object-a", required=True)
    parser.add_argument("--device-object-b", required=True)
    parser.add_argument("--device-table", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    try:
        record = build(pathlib.Path(args.package_a).resolve(),
                       pathlib.Path(args.package_b).resolve(),
                       [pathlib.Path(path).resolve()
                        for path in args.nucleus_object],
                       pathlib.Path(args.config_lineage).resolve(),
                       pathlib.Path(args.hardware_root_object).resolve(),
                       pathlib.Path(args.hardware_root_table).resolve(),
                       pathlib.Path(args.koperation_spec).resolve(),
                       args.hardware_kfunc_btf_id, args.donor_lstar_address,
                       pathlib.Path(args.syscall_object_a).resolve(),
                       pathlib.Path(args.syscall_object_b).resolve(),
                       pathlib.Path(args.syscall_table).resolve(),
                       pathlib.Path(args.irq_object_a).resolve(),
                       pathlib.Path(args.irq_object_b).resolve(),
                       pathlib.Path(args.irq_table).resolve(),
                       args.irq_entry_descriptor_sha256,
                       pathlib.Path(args.process_object_a).resolve(),
                       pathlib.Path(args.process_object_b).resolve(),
                       pathlib.Path(args.process_table).resolve(),
                       pathlib.Path(args.device_object_a).resolve(),
                       pathlib.Path(args.device_object_b).resolve(),
                       pathlib.Path(args.device_table).resolve(),
                       pathlib.Path(args.output).resolve())
    except (ImageError, device_root_gen.DeviceRootError,
            hardware_root_gen.HardwareRootError,
            irq_root_gen.IrqRootError,
            process_root_gen.ProcessRootError,
            syscall_root_gen.SyscallRootError) as error:
        print(f"target-runtime-image: {error}", file=sys.stderr)
        return 2
    print("EBPFOS_TARGET_RUNTIME_IMAGE_PASS slots=%d variants=2 canonical_bpf=1 "
          "native_nucleus_objects=%d native_nucleus_bytes=%d "
          "image_digest_binding=loader-asserted" %
          (len(record["root_table"]["slots"]),
           len(record["native_nucleus"]["objects"]),
           record["native_nucleus"]["executable_bytes"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
