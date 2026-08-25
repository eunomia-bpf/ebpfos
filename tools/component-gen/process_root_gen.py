#!/usr/bin/env python3
"""Generate the bounded process-tree execution component."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys


class ProcessRootError(ValueError):
    pass


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) +
            "\n").encode()


def definition(path: pathlib.Path) -> dict:
    raw = path.read_bytes()
    value = json.loads(raw)
    if not isinstance(value, dict) or raw != canonical(value):
        raise ProcessRootError("process root table is not canonical JSON")
    if (set(value) != {"artifact_kind", "component_id", "decision",
                       "format_version", "interface", "operations"} or
            value["artifact_kind"] != "ebpfos-generated-process-root" or
            value["format_version"] != 1 or
            not isinstance(value["component_id"], str) or
            not value["component_id"]):
        raise ProcessRootError("invalid process root table envelope")
    interface = value["interface"]
    if (not isinstance(interface, dict) or
            set(interface) != {"context", "section"} or
            interface["context"] != "ebpfos-component-call-v1" or
            not isinstance(interface["section"], str) or
            not re.fullmatch(r"syscall/[a-z0-9_]+", interface["section"])):
        raise ProcessRootError("invalid process root interface")
    if value["decision"] != {
            "action": "continue-current",
            "max_cpus": 4,
            "max_tasks": 4,
            "requires": ["stable-task-object", "stable-mm-object",
                         "stable-mmu-root", "owner-process-tree-authority",
                         "bounded-task-set",
                         "per-cpu-run-to-completion-authority",
                         "zero-context-switch-growth", "zero-return-work"]}:
        raise ProcessRootError("process decision is not the bounded policy")
    if value["operations"] != [
            {"id": 1, "name": "syscall-return-authorized-task"},
            {"id": 2, "name": "irq-return-authorized-task"}]:
        raise ProcessRootError("process operations are not canonical")
    return value


def assembly(value: dict, profile: str) -> bytes:
    if profile not in {"forward-v1", "reverse-v1"}:
        raise ProcessRootError("unsupported generated code profile")
    lines = [
        "/* Generated canonical-BPF process execution component. */",
        f'.section "{value["interface"]["section"]}", "ax", @progbits',
        ".globl ebpfos_generated_process_component",
        "ebpfos_generated_process_component:",
        "\tr6 = r1",
        "\tr7 = *(u64 *)(r6 + 8)",
        "\tif r7 == 1 goto operation_ok",
        "\tif r7 != 2 goto fault",
        "operation_ok:",
        "\tr7 = *(u32 *)(r6 + 32)",
        "\tif r7 != 128 goto fault",
        "\tr7 = *(u32 *)(r6 + 36)",
        "\tif r7 < 16 goto fault",
    ]
    checks = [
        ("\tr7 = *(u64 *)(r6 + 40)",
         "\tr8 = *(u64 *)(r6 + 16)", "\tif r7 != r8 goto fault"),
        ("\tr8 = *(u64 *)(r6 + 48)", "\tif r8 == 0 goto fault"),
        ("\tr8 = *(u64 *)(r6 + 56)", "\tif r8 != 0 goto fault"),
        ("\tr8 = *(u64 *)(r6 + 64)", "\tif r8 == 0 goto fault"),
        ("\tr8 = *(u64 *)(r6 + 72)", "\tif r8 == 0 goto fault"),
        ("\tr8 = *(u64 *)(r6 + 80)", "\tif r8 == 0 goto fault"),
        ("\tr8 = *(u64 *)(r6 + 120)", "\tif r8 != 4 goto fault",
         "\tr9 = *(u64 *)(r6 + 112)", "\tif r9 > r8 goto fault"),
        ("\tr8 = *(u64 *)(r6 + 160)", "\tif r8 != 4 goto fault",
         "\tr9 = *(u64 *)(r6 + 128)", "\tif r9 >= r8 goto fault"),
        ("\tr8 = *(u64 *)(r6 + 144)",
         "\tr9 = *(u64 *)(r6 + 152)", "\tif r8 != r9 goto fault"),
    ]
    for check in checks if profile == "forward-v1" else reversed(checks):
        lines.extend(check)
    lines.extend((
        "\tr7 = *(u64 *)(r6 + 40)",
        "\tr8 = *(u64 *)(r6 + 80)",
        "\tif r7 == r8 goto authority_ok",
        "\tr9 = *(u64 *)(r6 + 88)",
        "\tif r9 == r8 goto authority_ok",
        "\tr9 = *(u64 *)(r6 + 96)",
        "\tif r9 != r8 goto fault",
        "authority_ok:",
        "\tr9 = *(u64 *)(r6 + 104)",
        "\tif r9 != 0 goto capacity_ok",
        "\tr9 = *(u64 *)(r6 + 112)",
        "\tr7 = *(u64 *)(r6 + 120)",
        "\tif r9 >= r7 goto fault",
        "capacity_ok:",
        "\tr7 = *(u64 *)(r6 + 40)",
        "\tr8 = *(u64 *)(r6 + 136)",
        "\tif r8 == 0 goto cpu_authority_ok",
        "\tif r8 != r7 goto fault",
        "cpu_authority_ok:",
        "\tr7 = *(u64 *)(r6 + 16)",
        "\tr8 = 1",
        "\t*(u64 *)(r6 + 176) = r8",
        "\t*(u64 *)(r6 + 184) = r7",
        "\tr8 = 0",
        "\t*(u32 *)(r6 + 168) = r8",
        "\tr8 = 16",
        "\t*(u32 *)(r6 + 172) = r8",
        "\tr0 = 0",
        "\texit",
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
        print(f"process-root-gen: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
