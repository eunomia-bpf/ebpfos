#!/usr/bin/env python3
"""Generate a mapless canonical-BPF IRQ component from a typed vector table."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

import hardware_root_gen


class IrqRootError(ValueError):
    pass


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) +
            "\n").encode()


def definition(path: pathlib.Path, operation_path: pathlib.Path) -> dict:
    raw = path.read_bytes()
    value = json.loads(raw)
    if not isinstance(value, dict) or raw != canonical(value):
        raise IrqRootError("IRQ root table is not canonical JSON")
    if (set(value) != {"artifact_kind", "completion", "component_id",
                       "format_version", "interface", "vectors"} or
            value["artifact_kind"] != "ebpfos-generated-irq-root" or
            value["format_version"] != 1 or
            not isinstance(value["component_id"], str) or
            not value["component_id"]):
        raise IrqRootError("invalid IRQ root table envelope")
    interface = value["interface"]
    if (not isinstance(interface, dict) or set(interface) != {
            "context", "section"} or
            interface["context"] != "ebpfos-component-call-v1" or
            not isinstance(interface["section"], str) or
            not re.fullmatch(r"syscall/[a-z0-9_]+", interface["section"])):
        raise IrqRootError("invalid IRQ root interface")
    completion = value["completion"]
    if (not isinstance(completion, dict) or set(completion) != {
            "action", "input_register", "output_register", "register_family",
            "register_selector", "semantic"} or
            completion != {
                "action": "install",
                "input_register": 7,
                "output_register": 0,
                "register_family": "model-specific-register",
                "register_selector": "x2apic-eoi",
                "semantic": "irq.ack-x2apic-eoi",
            }):
        raise IrqRootError("IRQ completion operation is not canonical")
    operations = json.loads(operation_path.read_bytes())
    if (not isinstance(operations, dict) or
            set(operations) != {"architecture", "format_version", "operations"} or
            operations.get("architecture") != "x86_64" or
            operations.get("format_version") != 1 or
            not isinstance(operations.get("operations"), list)):
        raise IrqRootError("invalid IRQ completion KOperation table")
    operation = next((item for item in operations.get("operations", [])
                      if isinstance(item, dict) and
                      item.get("name") == completion["semantic"]), None)
    if (operation is None or
            operation.get("native_ir") != [
                {"op": "load-operand-u64"},
                {"op": "write-model-specific-register",
                 "register": "x2apic-eoi", "source": "value"},
                {"bits": 0, "op": "clear-low-bits"},
                {"op": "return"}]):
        raise IrqRootError("IRQ completion KOperation is unbound")
    vectors = value["vectors"]
    if not isinstance(vectors, list) or not vectors:
        raise IrqRootError("IRQ vector table is empty")
    identities = set()
    for vector in vectors:
        if (not isinstance(vector, dict) or set(vector) != {
                "gate_dpl", "id", "operation"} or
                not isinstance(vector["id"], int) or
                vector["id"] < 32 or vector["id"] > 255 or
                vector["id"] in identities or
                vector["gate_dpl"] not in {0, 3} or
                vector["operation"] != "echo-vector-u64"):
            raise IrqRootError("invalid or duplicate IRQ vector")
        identities.add(vector["id"])
    if vectors != sorted(vectors, key=lambda item: item["id"]):
        raise IrqRootError("IRQ vectors are not sorted")
    return value


def assembly(value: dict, profile: str) -> bytes:
    if profile not in {"forward-v1", "reverse-v1"}:
        raise IrqRootError("unsupported generated code profile")
    lines = [
        "/* Generated canonical-BPF IRQ component. */",
        f'.section "{value["interface"]["section"]}", "ax", @progbits',
        ".globl ebpfos_generated_irq_component",
        "ebpfos_generated_irq_component:",
        "\tr6 = r1",
    ]
    if profile == "forward-v1":
        lines.extend(("\tr7 = *(u64 *)(r6 + 8)",
                      "\tr8 = *(u32 *)(r6 + 40)"))
    else:
        lines.extend(("\tr8 = *(u32 *)(r6 + 40)",
                      "\tr7 = *(u64 *)(r6 + 8)"))
    lines.extend((
        "\tr9 = *(u32 *)(r6 + 32)",
        "\tif r9 != 4 goto fault",
        "\tr9 = *(u32 *)(r6 + 36)",
        "\tif r9 < 8 goto fault",
    ))
    for index, vector in enumerate(value["vectors"]):
        lines.append(f"\tif r7 == {vector['id']} goto vector_{index}")
    lines.append("\tgoto fault")
    for index, vector in enumerate(value["vectors"]):
        lines.extend((
            f"vector_{index}:",
            f"\tif r8 != {vector['id']} goto fault",
            "\tr7 = 0",
            "\t.byte " + ", ".join(
                f"0x{byte:02x}" for byte in hardware_root_gen.sidecar_bytes(
                    hardware_root_gen.payload({"operation": value["completion"]}))),
            "\tcall bpf_ebpfos_kprog_machine_register",
            "\tif r0 != r7 goto fault",
            "\tr7 = 0",
            "\t*(u32 *)(r6 + 168) = r7",
            "\tr7 = 8",
            "\t*(u32 *)(r6 + 172) = r7",
            "\t*(u64 *)(r6 + 176) = r8",
            "\tr0 = 0",
            "\texit",
        ))
    lines.extend((
        "fault:",
        "\tr7 = 536870934",
        "\t*(u32 *)(r6 + 168) = r7",
        "\tr7 = 0",
        "\t*(u32 *)(r6 + 172) = r7",
        "\tr0 = 0",
        "\texit",
    ))
    return ("\n".join(lines) + "\n").encode("ascii")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table", type=pathlib.Path, required=True)
    parser.add_argument("--koperation-spec", type=pathlib.Path, required=True)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    try:
        args.output.write_bytes(assembly(
            definition(args.table, args.koperation_spec), args.profile))
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        print(f"irq-root-gen: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
