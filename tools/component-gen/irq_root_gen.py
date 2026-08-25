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
                       "format_version", "interface", "probe_vectors",
                       "portal", "vector_domain"} or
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
    operation_by_name = {
        item.get("name"): item for item in operations.get("operations", [])
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    }
    operation = operation_by_name.get(completion["semantic"])
    if (operation is None or operation.get("native_ir") != [
                {"op": "load-operand-u64"},
                {"op": "write-model-specific-register",
                 "register": "x2apic-eoi", "source": "value"},
                {"bits": 0, "op": "clear-low-bits"},
                {"op": "return"}]):
        raise IrqRootError("IRQ completion KOperation is unbound")
    portal = value["portal"]
    if (not isinstance(portal, dict) or set(portal) != {
            "broadcast_operand", "broadcast_semantic", "pulse_install",
            "pulse_observe", "restore", "vector"} or
            portal["vector"] != 245 or
            portal["broadcast_operand"] != 0xC00F5 or
            portal["broadcast_semantic"] !=
            "irq.portal-broadcast-allbutself" or
            portal["restore"] != {
                "action": "install",
                "input_register": 7,
                "output_register": 0,
                "register_family": "descriptor-table-register",
                "register_selector": "idtr",
                "semantic": "irq.install-idtr-root",
            } or
            portal["pulse_observe"] != {
                "action": "observe",
                "input_register": 7,
                "output_register": 0,
                "register_family": "model-specific-register",
                "register_selector": "x2apic-tmcct",
                "semantic": "timer.observe-x2apic-tmcct",
            } or
            portal["pulse_install"] != {
                "action": "install",
                "input_register": 7,
                "output_register": 0,
                "register_family": "model-specific-register",
                "register_selector": "x2apic-tmict",
                "semantic": "timer.install-x2apic-tmict",
            }):
        raise IrqRootError("IRQ control portal is not canonical")
    broadcast_operation = operation_by_name.get(portal["broadcast_semantic"])
    restore_operation = operation_by_name.get(portal["restore"]["semantic"])
    pulse_observe_operation = operation_by_name.get(
        portal["pulse_observe"]["semantic"])
    pulse_install_operation = operation_by_name.get(
        portal["pulse_install"]["semantic"])
    if (broadcast_operation is None or
            broadcast_operation.get("native_ir") != [
                {"op": "load-operand-u64"},
                {"op": "write-model-specific-register",
                 "register": "x2apic-icr-allbutself", "source": "value"},
                {"bits": 0, "op": "clear-low-bits"},
                {"op": "return"}] or
            restore_operation is None or
            restore_operation.get("native_ir") != [
                {"op": "load-operand-u64"},
                {"op": "write-descriptor-table-register",
                 "register": "idtr", "source": "value"},
                {"op": "read-descriptor-table-register",
                 "register": "idtr"},
                {"bits": 0, "op": "clear-low-bits"},
                {"op": "return"}] or
            pulse_observe_operation is None or
            pulse_observe_operation.get("native_ir") != [
                {"op": "read-model-specific-register",
                 "register": "x2apic-tmcct"},
                {"bits": 0, "op": "clear-low-bits"},
                {"op": "return"}] or
            pulse_install_operation is None or
            pulse_install_operation.get("native_ir") != [
                {"op": "load-operand-u64"},
                {"op": "write-model-specific-register",
                 "register": "x2apic-tmict", "source": "value"},
                {"bits": 0, "op": "clear-low-bits"},
                {"op": "return"}]):
        raise IrqRootError("IRQ control portal KOperations are unbound")
    domain = value["vector_domain"]
    if (not isinstance(domain, dict) or set(domain) != {
            "completion_exempt", "first", "gate_dpl", "last", "operation",
            "ownership"} or
            domain["first"] != 32 or domain["last"] != 255 or
            domain["gate_dpl"] != 0 or
            domain["operation"] != "echo-vector-u64" or
            domain["ownership"] != "exclusive-generated-root" or
            domain["completion_exempt"] != [255] or
            portal["vector"] in domain["completion_exempt"]):
        raise IrqRootError("IRQ vector domain is not the universal x86 domain")
    probes = value["probe_vectors"]
    if (not isinstance(probes, list) or not probes or
            probes != sorted(probes, key=lambda item: item.get("id", -1))):
        raise IrqRootError("IRQ probe vector table is empty or unsorted")
    identities = set()
    for probe in probes:
        if (not isinstance(probe, dict) or set(probe) != {"id", "source"} or
                not isinstance(probe["id"], int) or
                probe["id"] < domain["first"] or probe["id"] > domain["last"] or
                probe["id"] in identities or not isinstance(probe["source"], str) or
                not probe["source"]):
            raise IrqRootError("invalid or duplicate IRQ probe vector")
        identities.add(probe["id"])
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
        "\tif r9 != 24 goto fault",
        "\tr9 = *(u32 *)(r6 + 36)",
        "\tif r9 < 8 goto fault",
    ))
    domain = value["vector_domain"]
    lines.extend((
        f"\tif r7 < {domain['first']} goto fault",
        f"\tif r7 > {domain['last']} goto fault",
        "\tif r8 != r7 goto fault",
        "\tr9 = *(u32 *)(r6 + 44)",
        f"\tif r7 == {value['portal']['vector']} goto portal",
    ))
    for vector in domain["completion_exempt"]:
        lines.append(f"\tif r7 == {vector} goto complete")
    lines.extend((
        "acknowledge:",
        "\tr7 = 0",
        "\t.byte " + ", ".join(
            f"0x{byte:02x}" for byte in hardware_root_gen.sidecar_bytes(
                hardware_root_gen.payload({"operation": value["completion"]}))),
        "\tcall bpf_ebpfos_kprog_machine_register",
        "\tif r0 != r7 goto fault",
        "complete:",
        "\tr7 = 0",
        "\t*(u32 *)(r6 + 168) = r7",
        "\tr7 = 8",
        "\t*(u32 *)(r6 + 172) = r7",
        "\t*(u64 *)(r6 + 176) = r8",
        "\tr0 = 0",
        "\texit",
    ))
    lines.extend((
        "portal:",
        "\tif r9 == 0 goto acknowledge",
        "\tr7 = *(u64 *)(r6 + 56)",
        "\tif r7 == 0 goto fault",
        "\tif r9 == 1 goto portal_restore",
        "\tif r9 == 2 goto portal_pulse_observe",
        "\tif r9 == 3 goto portal_pulse_install",
        "\tgoto fault",
        "portal_restore:",
        "\tr7 = *(u64 *)(r6 + 48)",
        "\tr9 = r7",
        "\t.byte " + ", ".join(
            f"0x{byte:02x}" for byte in hardware_root_gen.sidecar_bytes(
                hardware_root_gen.payload({
                    "operation": value["portal"]["restore"]}))),
        "\tcall bpf_ebpfos_kprog_machine_register",
        "\tif r0 != r9 goto fault",
        "\tgoto acknowledge",
        "portal_pulse_observe:",
        "\tr7 = *(u64 *)(r6 + 48)",
        "\tr9 = r7",
        "\t.byte " + ", ".join(
            f"0x{byte:02x}" for byte in hardware_root_gen.sidecar_bytes(
                hardware_root_gen.payload({
                    "operation": value["portal"]["pulse_observe"]}))),
        "\tcall bpf_ebpfos_kprog_machine_register",
        "\tif r0 != r9 goto fault",
        "\tgoto acknowledge",
        "portal_pulse_install:",
        "\tr7 = *(u64 *)(r6 + 48)",
        "\tr9 = r7",
        "\t.byte " + ", ".join(
            f"0x{byte:02x}" for byte in hardware_root_gen.sidecar_bytes(
                hardware_root_gen.payload({
                    "operation": value["portal"]["pulse_install"]}))),
        "\tcall bpf_ebpfos_kprog_machine_register",
        "\tif r0 != r9 goto fault",
        "\tgoto acknowledge",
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
