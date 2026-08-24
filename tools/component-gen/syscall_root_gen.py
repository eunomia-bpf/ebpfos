#!/usr/bin/env python3
"""Generate a mapless canonical-BPF syscall component from a typed table."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys


class SyscallRootError(ValueError):
    pass


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def definition(path: pathlib.Path) -> dict:
    raw = path.read_bytes()
    value = json.loads(raw)
    if not isinstance(value, dict) or raw != canonical(value):
        raise SyscallRootError("syscall root table is not canonical JSON")
    if set(value) != {"artifact_kind", "component_id", "format_version",
                     "interface", "methods"} or \
            value["artifact_kind"] != "ebpfos-generated-syscall-root" or \
            value["format_version"] != 1 or \
            not isinstance(value["component_id"], str) or not value["component_id"]:
        raise SyscallRootError("invalid syscall root table envelope")
    interface = value["interface"]
    if not isinstance(interface, dict) or set(interface) != {
            "context", "section", "unknown_result"} or \
            interface["context"] != "ebpfos-component-call-v1" or \
            not re.fullmatch(r"syscall/[a-z0-9_]+", interface["section"]) or \
            not isinstance(interface["unknown_result"], int):
        raise SyscallRootError("invalid syscall root interface")
    methods = value["methods"]
    if not isinstance(methods, list) or not methods:
        raise SyscallRootError("syscall method table is empty")
    identities = set()
    for method in methods:
        if not isinstance(method, dict) or not isinstance(method.get("id"), int) or \
                method["id"] <= 0 or method["id"] in identities or \
                method.get("operation") not in {"add-args-u64", "constant"} or \
                method.get("action") not in {"none", "commit-staged",
                                             "install-irq-root",
                                             "rollback-irq-root", "rollback-root"}:
            raise SyscallRootError("invalid or duplicate syscall method")
        expected = {"action", "id", "operation"}
        if method["operation"] == "constant":
            expected |= {"result", "target_epoch"}
            if not isinstance(method.get("result"), int) or \
                    not isinstance(method.get("target_epoch"), int) or \
                    method["target_epoch"] <= 0:
                raise SyscallRootError("invalid constant syscall method")
        if method["action"] == "install-irq-root":
            expected |= {"gate_dpl", "handler_slot_id", "installer_slot_id",
                         "observer_slot_id", "vector"}
            if any(not isinstance(method.get(field), str) or
                   not re.fullmatch(r"0x[0-9a-f]{16}", method[field]) or
                   not int(method[field], 16)
                   for field in ("handler_slot_id", "installer_slot_id",
                                 "observer_slot_id")) or \
                    not isinstance(method.get("vector"), int) or \
                    method["vector"] < 32 or method["vector"] > 255 or \
                    method.get("gate_dpl") not in {0, 3}:
                raise SyscallRootError("invalid generated machine-root slots")
        if set(method) != expected:
            raise SyscallRootError("non-canonical syscall method fields")
        identities.add(method["id"])
    return value


def assembly(value: dict, profile: str) -> bytes:
    if profile not in {"forward-v1", "reverse-v1"}:
        raise SyscallRootError("unsupported generated code profile")
    lines = [
        "/* Generated canonical-BPF syscall component. */",
        f'.section "{value["interface"]["section"]}", "ax", @progbits',
        ".globl ebpfos_generated_syscall_component",
        "ebpfos_generated_syscall_component:",
        "\tr6 = r1",
        "\tr7 = *(u64 *)(r6 + 8)",
    ]
    for index, method in enumerate(value["methods"]):
        lines.append(f"\tif r7 == {method['id']} goto method_{index}")
    lines.extend((
        f"\tr8 = {value['interface']['unknown_result']}",
        "\tr9 = 0",
        "\tr7 = 0",
        "\tr5 = 0",
        "\tr4 = 0",
        "\tr3 = 0",
        "\tr2 = 0",
        "\tr1 = 0",
        "\tgoto finish",
    ))
    actions = {"none": 0, "commit-staged": 1, "rollback-root": 2,
               "rollback-irq-root": 3, "install-irq-root": 4}
    for index, method in enumerate(value["methods"]):
        lines.append(f"method_{index}:")
        if method["operation"] == "add-args-u64":
            if profile == "forward-v1":
                lines.extend(("\tr8 = *(u64 *)(r6 + 40)",
                              "\tr7 = *(u64 *)(r6 + 48)", "\tr8 += r7"))
            else:
                lines.extend(("\tr8 = *(u64 *)(r6 + 48)",
                              "\tr7 = *(u64 *)(r6 + 40)", "\tr8 += r7"))
            lines.extend(("\tr9 = 0", "\tr7 = 0", "\tr5 = 0", "\tr4 = 0",
                          "\tr3 = 0", "\tr2 = 0", "\tr1 = 0"))
        else:
            lines.extend((f"\tr8 = {method['result']}",
                          f"\tr9 = {actions[method['action']]}",
                          f"\tr7 = {method['target_epoch']}",
                          "\tr5 = " + method.get(
                              "observer_slot_id", "0x0000000000000000") + " ll",
                          "\tr4 = " + method.get(
                              "installer_slot_id", "0x0000000000000000") + " ll",
                          "\tr3 = " + method.get(
                              "handler_slot_id", "0x0000000000000000") + " ll",
                          f"\tr2 = {method.get('vector', 0)}",
                          f"\tr1 = {method.get('gate_dpl', 0)}"))
        lines.append("\tgoto finish")
    lines.extend((
        "finish:",
        "\t*(u32 *)(r6 + 168) = 0",
        "\t*(u32 *)(r6 + 172) = 64",
        "\t*(u64 *)(r6 + 176) = r8",
        "\t*(u64 *)(r6 + 184) = r9",
        "\t*(u64 *)(r6 + 192) = r7",
        "\t*(u64 *)(r6 + 200) = r5",
        "\t*(u64 *)(r6 + 208) = r4",
        "\t*(u64 *)(r6 + 216) = r3",
        "\t*(u64 *)(r6 + 224) = r2",
        "\t*(u64 *)(r6 + 232) = r1",
        "\tr0 = 0",
        "\texit",
    ))
    return ("\n".join(lines) + "\n").encode("ascii")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table", type=pathlib.Path, required=True)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    try:
        args.output.write_bytes(assembly(definition(args.table), args.profile))
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        print(f"syscall-root-gen: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
