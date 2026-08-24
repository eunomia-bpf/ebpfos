#!/usr/bin/env python3
"""Generate a mapless canonical-BPF IRQ component from a typed vector table."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys


class IrqRootError(ValueError):
    pass


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) +
            "\n").encode()


def definition(path: pathlib.Path) -> dict:
    raw = path.read_bytes()
    value = json.loads(raw)
    if not isinstance(value, dict) or raw != canonical(value):
        raise IrqRootError("IRQ root table is not canonical JSON")
    if (set(value) != {"artifact_kind", "component_id", "format_version",
                       "interface", "vectors"} or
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
    parser.add_argument("--profile", required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    try:
        args.output.write_bytes(assembly(definition(args.table), args.profile))
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        print(f"irq-root-gen: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
