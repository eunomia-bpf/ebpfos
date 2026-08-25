#!/usr/bin/env python3
"""Generate canonical BPF hardware-root programs from a declarative table."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import struct
from typing import Any


class HardwareRootError(ValueError):
    pass


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def exact(value: dict[str, Any], keys: set[str], label: str) -> None:
    if set(value) != keys:
        raise HardwareRootError(f"{label} fields differ: {sorted(set(value) ^ keys)}")


def load(path: pathlib.Path) -> dict[str, Any]:
    value = json.loads(path.read_bytes())
    if not isinstance(value, dict):
        raise HardwareRootError(f"{path} is not a JSON object")
    return value


def definition(path: pathlib.Path, operation_path: pathlib.Path) -> dict[str, Any]:
    value = load(path)
    exact(value, {"artifact_kind", "format_version", "object",
                  "role_upgrade_allowed", "roles", "runtime_boundary"},
          "hardware-root table")
    if (value["artifact_kind"] != "ebpfos-declarative-hardware-root-transaction" or
            value["format_version"] != 1 or value["object"] != "executor-root" or
            value["role_upgrade_allowed"] is not False or
            not isinstance(value["roles"], list) or not value["roles"]):
        raise HardwareRootError("invalid hardware-root table envelope")
    boundary = value["runtime_boundary"]
    exact(boundary, {"context", "hardware_root_claim", "roles_closed",
                     "transaction"}, "hardware-root boundary")
    if (boundary != {"context": "sleepable-only",
                     "hardware_root_claim": "not-made", "roles_closed": 0,
                     "transaction": "generic-executor-root-rcu-bundle"}):
        raise HardwareRootError("hardware-root boundary overclaims closure")

    executable = []
    ids: set[str] = set()
    for index, role in enumerate(value["roles"]):
        if not isinstance(role, dict):
            raise HardwareRootError(f"hardware role {index} is not an object")
        common = {"capabilities", "effects", "id", "ownership_status", "status"}
        if role.get("status") == "transaction-mechanism-executable":
            exact(role, common | {"capability_mask", "effect_mask", "method_id",
                                  "operation", "program_section", "provider_type_id", "role_type",
                                  "runtime_schema"}, f"hardware role {index}")
            executable.append(role)
        else:
            exact(role, common, f"hardware role {index}")
            if (role.get("status") != "required-unimplemented" or
                    role.get("ownership_status") != "linux-donor-active"):
                raise HardwareRootError("unimplemented hardware role status drift")
        if (not isinstance(role.get("id"), str) or not role["id"] or
                role["id"] in ids or
                not all(isinstance(items, list) and items and
                        all(isinstance(item, str) and item for item in items)
                        for items in (role.get("capabilities"), role.get("effects")))):
            raise HardwareRootError("invalid or duplicate hardware role identity")
        ids.add(role["id"])
    if not executable:
        raise HardwareRootError("hardware transaction has no executable roles")

    operations = load(operation_path)
    exact(operations, {"architecture", "format_version", "operations"},
          "KOperation specification")
    if (operations["architecture"] != "x86_64" or
            operations["format_version"] != 1 or
            not isinstance(operations["operations"], list)):
        raise HardwareRootError("invalid KOperation specification envelope")
    operation_by_name = {
        item.get("name"): item for item in operations["operations"]
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    }
    if len(operation_by_name) != len(operations["operations"]):
        raise HardwareRootError("duplicate or malformed KOperation identity")
    bound = []
    role_types: set[int] = set()
    methods: set[int] = set()
    sections: set[str] = set()
    for index, role in enumerate(executable):
        declared = role["operation"]
        exact(declared, {"action", "input_register", "output_register",
                         "register_family", "register_selector", "semantic"},
              "hardware operation")
        operation = operation_by_name.get(declared["semantic"])
        if operation is None:
            raise HardwareRootError("hardware operation semantic is unbound")
        native = operation.get("native_ir")
        family = declared["register_family"]
        selector = declared["register_selector"]
        read_op = f"read-{family}"
        write_op = f"write-{family}"
        reads = [item for item in native if isinstance(item, dict) and
                 item.get("op") == read_op] if isinstance(native, list) else []
        writes = [item for item in native if isinstance(item, dict) and
                  item.get("op") == write_op] if isinstance(native, list) else []
        action_shape_valid = (
            declared["action"] == "observe" and
            (len(reads), len(writes)) == (1, 0) or
            declared["action"] == "reload" and
            (len(reads), len(writes)) == (2, 1) or
            declared["action"] == "install" and
            len(writes) == 1 and len(reads) in {0, 1})
        if (family not in {"control-register", "descriptor-table-register",
                           "model-specific-register"} or
                not action_shape_valid or
                any(item.get("register") != selector for item in reads + writes) or
                (family == "control-register" and selector not in {"cr3", "cr4"}) or
                (family == "descriptor-table-register" and selector != "idtr") or
                (family == "model-specific-register" and selector not in {
                    "lstar", "x2apic-lvtt", "x2apic-tmcct",
                    "x2apic-tmict", "x2apic-icr-self",
                    "x2apic-icr-allbutself"}) or
                declared["input_register"] not in range(6, 10) or
                declared["output_register"] != 0):
            raise HardwareRootError("hardware operation is outside the generated backend")
        for field in ("capability_mask", "effect_mask", "provider_type_id",
                      "role_type", "runtime_schema"):
            if (not isinstance(role[field], str) or
                    not re.fullmatch(r"0x[0-9a-f]{16}", role[field])):
                raise HardwareRootError(f"hardware role {field} is not a canonical u64")
        role_type = int(role["role_type"], 16)
        method = int(role["method_id"], 16) if isinstance(role["method_id"], str) else 0
        section = role["program_section"]
        if (not int(role["capability_mask"], 16) or
                not int(role["effect_mask"], 16) or
                not re.fullmatch(r"0x[0-9a-f]{8}", role["method_id"]) or
                not isinstance(section, str) or
                not re.fullmatch(r"syscall/[a-z0-9_]+", section) or
                role_type in role_types or method in methods or section in sections):
            raise HardwareRootError("hardware role identity or authority drift")
        role_types.add(role_type)
        methods.add(method)
        sections.add(section)
        binding = dict(role)
        binding["semantic_operation"] = operation
        binding["semantic_sha256"] = hashlib.sha256(canonical(operation)).digest()
        binding["index"] = index
        bound.append(binding)
    result = dict(value)
    result["executable_roles"] = bound
    return result


def semantic_set_sha256(role: dict[str, Any], capability: int, effect: int) -> bytes:
    state = hashlib.sha256()
    state.update(b"eBPFOS-kprog-semantic-set-v1\0")
    state.update(struct.pack("<QQ", capability, effect))
    state.update(role["semantic_sha256"])
    state.update(struct.pack("<I", 1))
    return state.digest()


def payload(role: dict[str, Any]) -> int:
    operation = role["operation"]
    forms = {"control-register": 1, "model-specific-register": 2,
             "descriptor-table-register": 3}
    selectors = {"cr3": 3, "cr4": 4, "lstar": 1, "idtr": 1,
                 "x2apic-lvtt": 2, "x2apic-tmict": 3,
                 "x2apic-tmcct": 4, "x2apic-icr-self": 5,
                 "x2apic-eoi": 6, "x2apic-icr-allbutself": 7}
    actions = {"reload": 1, "observe": 2, "install": 3}
    return (forms[operation["register_family"]] |
            operation["input_register"] << 4 |
            operation["output_register"] << 8 |
            selectors[operation["register_selector"]] << 12 |
            actions[operation["action"]] << 20)


def sidecar_bytes(value: int) -> bytes:
    return struct.pack("<BBhi", 0xb7, (value & 0xf) | (3 << 4),
                       (value >> 4) & 0xffff, value >> 20)


def proof_bytes(role: dict[str, Any]) -> bytes:
    operation = role["operation"]
    effect_tag = int.from_bytes(role["semantic_sha256"][:4], "little") & 0x7fffffff
    source = operation["input_register"]
    destination = operation["output_register"]

    def insn(code: int, dst: int, src: int = 0, immediate: int = 0) -> bytes:
        return struct.pack("<BBhi", code, dst | src << 4, 0, immediate)

    return (insn(0xbf, destination, source) +
            insn(0xa7, destination, immediate=effect_tag) +
            insn(0xa7, destination, immediate=effect_tag))


def assembly(value: dict[str, Any]) -> bytes:
    output = ["/* Generated from x86_64-kvm-virtio.hardware-roots.json. */"]
    for role in value["executable_roles"]:
        operation = role["operation"]
        input_register = operation["input_register"]
        context_register = next(
            register for register in (6, 7, 9) if register != input_register)
        symbol = f"ebpfos_hardware_root_component_{role['index']}"
        failure = f"failure_{role['index']}"
        sidecar = ", ".join(
            f"0x{byte:02x}" for byte in sidecar_bytes(payload(role)))
        output.extend((
            f'.section "{role["program_section"]}", "ax", @progbits',
            f".globl {symbol}",
            f"{symbol}:",
            f"\tr{context_register} = r1",
            f"\tr{input_register} = *(u64 *)(r{context_register} + 40)",
            f"\t.byte {sidecar}",
            "\tcall bpf_ebpfos_kprog_machine_register",
            f"\tif r0 != r{input_register} goto {failure}",
            "\tr8 = r0",
            f"\t*(u32 *)(r{context_register} + 168) = 0",
            f"\t*(u32 *)(r{context_register} + 172) = 8",
            f"\t*(u64 *)(r{context_register} + 176) = r8",
            "\tr0 = 0",
            "\texit",
            f"{failure}:",
            f"\t*(u32 *)(r{context_register} + 168) = -116",
            f"\t*(u32 *)(r{context_register} + 172) = 0",
            "\tr0 = 0",
            "\texit",
        ))
    return ("\n".join(output) + "\n").encode("ascii")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table", type=pathlib.Path, required=True)
    parser.add_argument("--koperation-spec", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    try:
        args.output.write_bytes(assembly(definition(args.table, args.koperation_spec)))
    except (OSError, ValueError, KeyError) as error:
        print(f"hardware-root-gen: {error}", file=__import__("sys").stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
