#!/usr/bin/env python3
"""Focused evidence tests for successor workload-stall lane sampling."""

import importlib.util
import json
import pathlib
import sys


ROOT = pathlib.Path(__file__).resolve().parents[2]
RESULT = ROOT / "results/selfhost-successor-busybox-echo-kvm-ee7-x1"
sys.dont_write_bytecode = True
SPEC = importlib.util.spec_from_file_location(
    "run_selfhost_successor_publication_monitor",
    ROOT / "scripts/run-selfhost-successor-publication-monitor.py")
assert SPEC is not None and SPEC.loader is not None
MONITOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MONITOR)


def hmp_words(words: list[int]) -> str:
    return " ".join(f"0x{word:016x}" for word in words)


class Monitor:
    def __init__(self, responses: dict[str, str]) -> None:
        self.responses = responses
        self.commands = []

    def hmp(self, command: str) -> str:
        self.commands.append(command)
        return self.responses[command]


def main() -> int:
    entries = json.loads((RESULT / "runtime-entry-points.json").read_text())
    context_words = entries["executor_context_bytes"] // 8
    executor_virtual = entries["executor_contexts"][0]
    executor_physical = MONITOR.successor_virtual_to_physical(
        entries, executor_virtual)
    assert executor_physical == 43003904
    assert MONITOR.parse_memory_qwords(hmp_words([0x11, 0x22])) == [0x11, 0x22]
    assert MONITOR.parse_flags(hmp_words([0, 1, 2, 2])) == [0, 1, 2, 2]

    lapic_monitor = Monitor({"info lapic": "CPU[0]: LVT Timer = 0x10000\n"})
    assert MONITOR.lapic_snapshot(lapic_monitor) == (
        "CPU[0]: LVT Timer = 0x10000\n")
    assert lapic_monitor.commands == ["info lapic"]

    executor_command = f"xp /{context_words}gx {executor_physical:#x}"
    portal_command = (
        f"xp /{context_words}gx {entries['portal_contexts_physical'][0]:#x}")
    transaction_command = (
        f"xp /{context_words}gx "
        f"{entries['transaction_contexts_physical'][0]:#x}")
    flags_command = f"xp /4gx {entries['publication_cpu_flags_physical']:#x}"
    monitor = Monitor({
        executor_command: hmp_words([0x11] * context_words),
        portal_command: hmp_words([0x22] * context_words),
        transaction_command: hmp_words([0x33] * context_words),
        flags_command: hmp_words([0, 1, 2, 2]),
    })
    lanes = MONITOR.workload_stall_lanes(monitor, entries, 0, context_words)
    assert monitor.commands == [executor_command, portal_command,
                                transaction_command, flags_command]
    assert lanes["executor_contexts"] == {
        "cpu": 0, "virtual_address": executor_virtual,
        "physical_address": executor_physical,
        "words": [0x11] * context_words,
    }
    assert lanes["portal_contexts_physical"]["words"] == [0x22] * context_words
    assert lanes["transaction_contexts_physical"]["words"] == [0x33] * context_words
    assert lanes["publication_cpu_flags"] == {
        "physical_address": entries["publication_cpu_flags_physical"],
        "values": [0, 1, 2, 2],
    }
    assert MONITOR.format_workload_stall_lanes(lanes) == (
        f"executor_contexts:cpu:0,virtual:{executor_virtual:#x},"
        f"physical:{executor_physical:#x};"
        f"portal_contexts_physical:cpu:0,physical:"
        f"{entries['portal_contexts_physical'][0]:#x};"
        f"transaction_contexts_physical:cpu:0,physical:"
        f"{entries['transaction_contexts_physical'][0]:#x};"
        f"publication_cpu_flags:physical:"
        f"{entries['publication_cpu_flags_physical']:#x},"
        "values:['0x0', '0x1', '0x2', '0x2']")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
