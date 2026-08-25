#!/usr/bin/env python3
"""Generate the minimal UART8250 PIO device-root component."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import struct
import sys


class DeviceRootError(ValueError):
    pass


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) +
            "\n").encode()


def load(path: pathlib.Path) -> dict:
    raw = path.read_bytes()
    value = json.loads(raw)
    if not isinstance(value, dict) or raw != canonical(value):
        raise DeviceRootError(f"non-canonical JSON object: {path}")
    return value


def definition(path: pathlib.Path, operation_path: pathlib.Path) -> dict:
    value = load(path)
    if (set(value) != {"artifact_kind", "component_id", "device",
                       "format_version", "interface", "operation"} or
            value["artifact_kind"] != "ebpfos-generated-device-root" or
            value["format_version"] != 1 or
            value["component_id"] != "device.console-uart8250"):
        raise DeviceRootError("invalid device root table envelope")
    interface = value["interface"]
    if (not isinstance(interface, dict) or
            set(interface) != {"context", "section"} or
            interface["context"] != "ebpfos-component-call-v1" or
            not isinstance(interface["section"], str) or
            not re.fullmatch(r"syscall/[a-z0-9_]+", interface["section"])):
        raise DeviceRootError("invalid device root interface")
    if value["device"] != {"dma": "not-required", "io_port": 0x3f8,
                           "transport": "pio", "width_bits": 8}:
        raise DeviceRootError("device root is not the fixed PIO console")
    if value["operation"] != {"id": 1, "name": "emit-byte",
                              "semantic": "device.emit-uart8250-byte"}:
        raise DeviceRootError("device root operation drifted")
    operations = json.loads(operation_path.read_bytes())
    operation = next((item for item in operations.get("operations", [])
                      if item.get("name") == value["operation"]["semantic"]),
                     None)
    if (operations.get("architecture") != "x86_64" or
            operations.get("format_version") != 1 or operation is None or
            operation.get("capabilities") != ["device.pio.uart8250.write"] or
            operation.get("effects") != ["device.console.byte.emit"] or
            operation.get("shadow_source") != "component-root-input"):
        raise DeviceRootError("device root KOperation binding drifted")
    return value


def sidecar_bytes(payload: int) -> bytes:
    return struct.pack("<BBhi", 0xb7, (payload & 0xf) | (3 << 4),
                       (payload >> 4) & 0xffff, payload >> 20)


def assembly(value: dict, profile: str) -> bytes:
    if profile not in {"forward-v1", "reverse-v1"}:
        raise DeviceRootError("unsupported generated code profile")
    payload = 4 | (6 << 4) | (1 << 12) | (3 << 20)
    sidecar = ", ".join(f"0x{byte:02x}" for byte in sidecar_bytes(payload))
    checks = [
        ("\tr7 = *(u32 *)(r9 + 0)", "\tif r7 != 1 goto fault"),
        ("\tr7 = *(u32 *)(r9 + 4)", "\tif r7 != 0 goto fault"),
        ("\tr7 = *(u64 *)(r9 + 16)", "\tif r7 == 0 goto fault"),
        ("\tr7 = *(u32 *)(r9 + 32)", "\tif r7 != 8 goto fault"),
        ("\tr7 = *(u32 *)(r9 + 36)", "\tif r7 < 8 goto fault"),
    ]
    lines = [
        "/* Generated canonical-BPF UART8250 device component. */",
        f'.section "{value["interface"]["section"]}", "ax", @progbits',
        ".globl ebpfos_generated_device_component",
        "ebpfos_generated_device_component:",
        "\tr9 = r1",
        "\tr7 = *(u64 *)(r9 + 8)",
        f"\tif r7 != {value['operation']['id']} goto fault",
    ]
    for check in checks if profile == "forward-v1" else reversed(checks):
        lines.extend(check)
    lines.extend((
        "\tr6 = *(u64 *)(r9 + 40)",
        "\tif r6 > 255 goto fault",
        f"\t.byte {sidecar}",
        "\tcall bpf_ebpfos_kprog_machine_register",
        "\tif r0 != r6 goto fault",
        "\t*(u64 *)(r9 + 176) = r0",
        "\tr7 = 0",
        "\t*(u32 *)(r9 + 168) = r7",
        "\tr7 = 8",
        "\t*(u32 *)(r9 + 172) = r7",
        "\tr0 = 0",
        "\texit",
        "fault:",
        "\tr7 = 536870934",
        "\t*(u32 *)(r9 + 168) = r7",
        "\tr7 = 0",
        "\t*(u32 *)(r9 + 172) = r7",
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
        value = definition(args.table, args.koperation_spec)
        args.output.write_bytes(assembly(value, args.profile))
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        print(f"device-root-gen: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
