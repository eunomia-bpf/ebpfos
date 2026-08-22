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
                                  "operation", "provider_type_id", "role_type",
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
    if len(executable) != 1:
        raise HardwareRootError("first hardware transaction requires one executable role")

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
    role = executable[0]
    declared = role["operation"]
    exact(declared, {"action", "control_register", "input_register",
                     "output_register", "semantic"}, "hardware operation")
    operation = operation_by_name.get(declared["semantic"])
    if operation is None:
        raise HardwareRootError("hardware operation semantic is unbound")
    native = operation.get("native_ir")
    writes = [item for item in native if isinstance(item, dict) and
              item.get("op") == "write-control-register"] if isinstance(native, list) else []
    if (declared["action"] != "reload" or len(writes) != 1 or
            writes[0].get("register") != declared["control_register"] or
            declared["control_register"] != "cr3" or
            declared["input_register"] not in range(6, 10) or
            declared["output_register"] != 0):
        raise HardwareRootError("hardware operation is outside the generated backend")
    for field in ("capability_mask", "effect_mask", "provider_type_id",
                  "role_type", "runtime_schema"):
        if not isinstance(role[field], str) or not re.fullmatch(r"0x[0-9a-f]{16}", role[field]):
            raise HardwareRootError(f"hardware role {field} is not a canonical u64")
    if (not int(role["capability_mask"], 16) or
            not int(role["effect_mask"], 16) or
            not isinstance(role["method_id"], str) or
            not re.fullmatch(r"0x[0-9a-f]{8}", role["method_id"])):
        raise HardwareRootError("hardware role authority or method binding drift")
    result = dict(value)
    result["executable_role"] = role
    result["semantic_operation"] = operation
    result["semantic_sha256"] = hashlib.sha256(canonical(operation)).digest()
    return result


def semantic_set_sha256(value: dict[str, Any], capability: int, effect: int) -> bytes:
    state = hashlib.sha256()
    state.update(b"eBPFOS-kprog-semantic-set-v1\0")
    state.update(struct.pack("<QQ", capability, effect))
    state.update(value["semantic_sha256"])
    state.update(struct.pack("<I", 1))
    return state.digest()


def payload(value: dict[str, Any]) -> int:
    operation = value["executable_role"]["operation"]
    registers = {"cr3": 3}
    actions = {"reload": 1}
    return (1 | operation["input_register"] << 4 |
            operation["output_register"] << 8 |
            registers[operation["control_register"]] << 12 |
            actions[operation["action"]] << 16)


def sidecar_bytes(value: int) -> bytes:
    return struct.pack("<BBhi", 0xb7, (value & 0xf) | (3 << 4),
                       (value >> 4) & 0xffff, value >> 20)


def proof_bytes(value: dict[str, Any]) -> bytes:
    operation = value["executable_role"]["operation"]
    effect_tag = int.from_bytes(value["semantic_sha256"][:4], "little") & 0x7fffffff
    source = operation["input_register"]
    destination = operation["output_register"]

    def insn(code: int, dst: int, src: int = 0, immediate: int = 0) -> bytes:
        return struct.pack("<BBhi", code, dst | src << 4, 0, immediate)

    return (insn(0xbf, destination, source) +
            insn(0xa7, destination, immediate=effect_tag) +
            insn(0xa7, destination, immediate=effect_tag))


def assembly(value: dict[str, Any]) -> bytes:
    sidecar = ", ".join(f"0x{byte:02x}" for byte in sidecar_bytes(payload(value)))
    return ("""/* Generated from x86_64-kvm-virtio.hardware-roots.json. */
.section \"syscall/ebpfos_hardware_root_component\", \"ax\", @progbits
.globl ebpfos_hardware_root_component
ebpfos_hardware_root_component:
\tr7 = r1
\tr6 = *(u64 *)(r7 + 40)
\t.byte %s
\tcall bpf_ebpfos_kprog_control_register
\tif r0 s< 0 goto failure
\tr8 = r0
\t*(u32 *)(r7 + 168) = 0
\t*(u32 *)(r7 + 172) = 8
\t*(u64 *)(r7 + 176) = r8
\tr0 = 0
\texit
failure:
\t*(u32 *)(r7 + 168) = r0
\t*(u32 *)(r7 + 172) = 0
\tr0 = 0
\texit
""" % sidecar).encode("ascii")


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
