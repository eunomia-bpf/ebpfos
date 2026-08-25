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
                                             "emit-device-byte",
                                             "install-device-root",
                                             "install-irq-root",
                                             "install-process-root",
                                             "rearm-irq-root",
                                             "rollback-irq-root",
                                             "rollback-device-root",
                                             "rollback-process-root",
                                             "rollback-root"}:
            raise SyscallRootError("invalid or duplicate syscall method")
        expected = {"action", "id", "operation"}
        if method["operation"] == "constant":
            expected |= {"result", "target_epoch"}
            if not isinstance(method.get("result"), int) or \
                    not isinstance(method.get("target_epoch"), int) or \
                    method["target_epoch"] <= 0:
                raise SyscallRootError("invalid constant syscall method")
        if method["action"] == "install-irq-root":
            expected |= {"handler_slot_id", "installer_slot_id",
                         "observer_slot_id", "portal_broadcast_slot_id",
                         "pulse_armed",
                         "pulse_installer_slot_id", "pulse_observer_slot_id",
                         "pulse_resting", "routing_installer_slot_id",
                         "routing_observer_slot_id", "routing_old",
                         "routing_target", "vector"}
            if any(not isinstance(method.get(field), str) or
                   not re.fullmatch(r"0x[0-9a-f]{16}", method[field]) or
                   not int(method[field], 16)
                   for field in ("handler_slot_id", "installer_slot_id",
                                 "observer_slot_id", "pulse_installer_slot_id",
                                 "pulse_observer_slot_id",
                                 "portal_broadcast_slot_id",
                                 "routing_installer_slot_id",
                                 "routing_observer_slot_id")) or \
                    not isinstance(method.get("vector"), int) or \
                    method["vector"] < 32 or method["vector"] > 255 or \
                    any(not isinstance(method.get(field), int) or
                        method[field] < 0 or method[field] > 0xffffffffffffffff
                        for field in ("pulse_armed", "pulse_resting",
                                      "routing_old", "routing_target")) or \
                    method["pulse_armed"] == method["pulse_resting"] or \
                    method["routing_old"] == method["routing_target"]:
                raise SyscallRootError("invalid generated machine-root slots")
        if method["action"] == "rearm-irq-root":
            expected |= {"pulse_armed", "pulse_installer_slot_id",
                         "pulse_observer_slot_id", "pulse_resting"}
            if (any(not isinstance(method.get(field), str) or
                    not re.fullmatch(r"0x[0-9a-f]{16}", method[field]) or
                    not int(method[field], 16)
                    for field in ("pulse_installer_slot_id",
                                  "pulse_observer_slot_id")) or
                    any(not isinstance(method.get(field), int) or
                        method[field] < 0 or method[field] > 0xffffffffffffffff
                        for field in ("pulse_armed", "pulse_resting")) or
                    method["pulse_armed"] == method["pulse_resting"]):
                raise SyscallRootError("invalid generated IRQ rearm action")
        if method["action"] == "rollback-irq-root":
            expected |= {"resume_installer_slot_id", "resume_operand"}
            if (not isinstance(method.get("resume_installer_slot_id"), str) or
                    not re.fullmatch(r"0x[0-9a-f]{16}",
                                     method["resume_installer_slot_id"]) or
                    not int(method["resume_installer_slot_id"], 16) or
                    not isinstance(method.get("resume_operand"), int) or
                    method["resume_operand"] < 0 or
                    method["resume_operand"] > 0xffffffffffffffff):
                raise SyscallRootError("invalid generated IRQ resume action")
        if method["action"] in {"install-process-root",
                                "rollback-process-root"}:
            expected.update({"mmu_observer_slot_id", "mmu_reloader_slot_id",
                             "process_slot_id"})
            process_slots = [method.get(field) for field in
                             ("process_slot_id", "mmu_observer_slot_id",
                              "mmu_reloader_slot_id")]
            if (any(not isinstance(slot, str) or
                    not re.fullmatch(r"0x[0-9a-f]{16}", slot) or
                    not int(slot, 16) for slot in process_slots) or
                    len(set(process_slots)) != len(process_slots)):
                raise SyscallRootError(
                    "invalid generated process/MMU root slots")
        if method["action"] in {"emit-device-byte", "install-device-root",
                                "rollback-device-root"}:
            expected.add("device_slot_id")
            if (not isinstance(method.get("device_slot_id"), str) or
                    not re.fullmatch(r"0x[0-9a-f]{16}",
                                     method["device_slot_id"]) or
                    not int(method["device_slot_id"], 16)):
                raise SyscallRootError("invalid generated device root slot")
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

    actions = {"none": 0, "commit-staged": 1, "rollback-root": 2,
               "rollback-irq-root": 3, "install-irq-root": 4,
               "rearm-irq-root": 5, "install-process-root": 6,
               "rollback-process-root": 7, "install-device-root": 8,
               "emit-device-byte": 9, "rollback-device-root": 10}

    def immediate(item: object) -> str:
        return f"{item} ll" if isinstance(item, str) else str(item)

    def emit_words(result: int | None, method: dict | None) -> None:
        if result is not None:
            lines.extend((f"\tr7 = {result}", "\t*(u64 *)(r6 + 176) = r7"))
        words: list[object] = [
            actions[method["action"]] if method else 0,
            method.get("target_epoch", 0) if method else 0,
            method.get("device_slot_id",
                       method.get("process_slot_id",
                       method.get("observer_slot_id",
                                  method.get("resume_installer_slot_id", 0))))
            if method else 0,
            method.get("mmu_observer_slot_id",
                       method.get("installer_slot_id",
                                  method.get("resume_operand", 0)))
            if method else 0,
            method.get("mmu_reloader_slot_id",
                       method.get("handler_slot_id", 0)) if method else 0,
            method.get("vector", 0) if method else 0,
            method.get("portal_broadcast_slot_id", 0) if method else 0,
            method.get("routing_observer_slot_id", 0) if method else 0,
            method.get("routing_installer_slot_id", 0) if method else 0,
            method.get("routing_old", 0) if method else 0,
            method.get("routing_target", 0) if method else 0,
            method.get("pulse_observer_slot_id", 0) if method else 0,
            method.get("pulse_installer_slot_id", 0) if method else 0,
            method.get("pulse_resting", 0) if method else 0,
            method.get("pulse_armed", 0) if method else 0,
        ]
        for index, word in enumerate(words, 1):
            lines.extend((f"\tr7 = {immediate(word)}",
                          f"\t*(u64 *)(r6 + {176 + index * 8}) = r7"))
        lines.extend((
            "\tr7 = 0",
            "\t*(u32 *)(r6 + 168) = r7",
            "\tr7 = 128",
            "\t*(u32 *)(r6 + 172) = r7",
            "\tr0 = 0",
            "\texit",
        ))

    emit_words(value["interface"]["unknown_result"], None)
    for index, method in enumerate(value["methods"]):
        lines.append(f"method_{index}:")
        if method["operation"] == "add-args-u64":
            if profile == "forward-v1":
                lines.extend(("\tr8 = *(u64 *)(r6 + 40)",
                              "\tr7 = *(u64 *)(r6 + 48)", "\tr8 += r7"))
            else:
                lines.extend(("\tr8 = *(u64 *)(r6 + 48)",
                              "\tr7 = *(u64 *)(r6 + 40)", "\tr8 += r7"))
            lines.append("\t*(u64 *)(r6 + 176) = r8")
            emit_words(None, method)
        else:
            emit_words(method["result"], method)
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
