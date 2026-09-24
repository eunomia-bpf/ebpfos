#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Externally sample a non-returning successor publication in real KVM."""

import argparse
import json
import pathlib
import re
import socket
import time


def fail(message: str) -> None:
    raise SystemExit(f"selfhost-publication-monitor: {message}")


class Qmp:
    def __init__(self, path: pathlib.Path, raw) -> None:
        deadline = time.monotonic() + 10
        while True:
            try:
                self.socket = socket.socket(socket.AF_UNIX)
                self.socket.connect(str(path))
                break
            except (FileNotFoundError, ConnectionRefusedError):
                self.socket.close()
                if time.monotonic() >= deadline:
                    fail("QMP socket did not become available")
                time.sleep(0.02)
        self.stream = self.socket.makefile("rwb", buffering=0)
        self.raw = raw
        self.sequence = 0
        greeting = self._read()
        if "QMP" not in greeting:
            fail("QMP greeting is absent")
        self.command("qmp_capabilities")

    def _record(self, direction: str, value: object) -> None:
        self.raw.write(json.dumps(
            {"direction": direction, "value": value},
            sort_keys=True, separators=(",", ":")) + "\n")
        self.raw.flush()

    def _read(self) -> dict:
        while True:
            try:
                line = self.stream.readline()
            except OSError as error:
                fail(f"QMP transport died while reading: {error}")
            if not line:
                fail("QMP disconnected")
            value = json.loads(line)
            self._record("receive", value)
            if "event" not in value:
                return value

    def command(self, execute: str, arguments: dict | None = None):
        self.sequence += 1
        request = {"execute": execute, "id": self.sequence}
        if arguments is not None:
            request["arguments"] = arguments
        self._record("send", request)
        try:
            self.stream.write((json.dumps(request, separators=(",", ":")) +
                               "\n").encode())
        except OSError as error:
            fail(f"QMP transport died while writing {execute}: {error}")
        response = self._read()
        if response.get("id") != self.sequence or "error" in response:
            fail(f"QMP command failed: {execute}")
        return response.get("return")

    def hmp(self, command: str) -> str:
        value = self.command("human-monitor-command", {"command-line": command})
        if not isinstance(value, str):
            fail(f"HMP command returned invalid data: {command}")
        return value

    def close(self) -> None:
        self.stream.close()
        self.socket.close()


def parse_flags(text: str) -> list[int]:
    return [int(value, 16) for value in
            re.findall(r"0x([0-9a-fA-F]{16})", text)][-4:]


def parse_memory_qwords(text: str) -> list[int]:
    return [int(value, 16) for value in
            re.findall(r"0x([0-9a-fA-F]{16})", text)]


def parse_registers(text: str) -> dict[str, int]:
    patterns = {
        "cpu": r"CPU#(\d+)",
        "rip": r"\b(?:RIP|EIP)=([0-9a-fA-F]{8,16})",
        "rsp": r"\b(?:RSP|ESP)=([0-9a-fA-F]{8,16})",
        "rdi": r"\b(?:RDI|EDI)=([0-9a-fA-F]{8,16})",
        "cr2": r"\bCR2=([0-9a-fA-F]{8,16})",
        "cr3": r"\bCR3=([0-9a-fA-F]{8,16})",
        "idtr": r"\bIDT=\s*([0-9a-fA-F]{8,16})\s+([0-9a-fA-F]{8})",
        "cpl": r"\bCPL=(\d+)",
        "hlt": r"\bHLT=(\d+)",
    }
    result = {}
    for name, pattern in patterns.items():
        match = re.search(pattern, text)
        if not match:
            fail(f"register sample lacks {name}")
        result[name] = int(
            match.group(1), 10 if name in ("cpl", "hlt") else 16)
        if name == "idtr":
            result["idtr_limit"] = int(match.group(2), 16)
    return result


def parse_all_registers(text: str) -> list[dict[str, int]]:
    sections = re.split(r"(?=CPU#\d+)", text)
    registers = [parse_registers(section) for section in sections
                 if re.search(r"CPU#\d+", section)]
    if len(registers) != 4:
        fail(f"all-CPU register sample has {len(registers)} CPUs")
    registers.sort(key=lambda value: value["cpu"])
    if [value["cpu"] for value in registers] != list(range(4)):
        fail("all-CPU register sample has invalid CPU identities")
    return registers


def successor_virtual_to_physical(entries: dict, address: int) -> int:
    if address < entries["virtual_base"]:
        fail(f"successor virtual address is below the runtime base: {address:#x}")
    return entries["physical_load_base"] + address - entries["virtual_base"]


def workload_stall_lanes(monitor, entries: dict, cpu: int,
                         context_words: int) -> dict:
    executor_virtual = entries["executor_contexts"][cpu]
    lanes = {
        "executor_contexts": {
            "cpu": cpu,
            "virtual_address": executor_virtual,
            "physical_address": successor_virtual_to_physical(
                entries, executor_virtual),
        },
        "portal_contexts_physical": {
            "cpu": cpu,
            "physical_address": entries["portal_contexts_physical"][cpu],
        },
        "transaction_contexts_physical": {
            "cpu": cpu,
            "physical_address": entries["transaction_contexts_physical"][cpu],
        },
    }
    for name, lane in lanes.items():
        words = parse_memory_qwords(monitor.hmp(
            f"xp /{context_words}gx {lane['physical_address']:#x}"))
        if len(words) != context_words:
            fail(f"successor BusyBox {name} is incomplete")
        lane["words"] = words
    flags_physical = entries["publication_cpu_flags_physical"]
    flags = parse_flags(monitor.hmp(f"xp /4gx {flags_physical:#x}"))
    if len(flags) != 4:
        fail("successor BusyBox publication_cpu_flags are incomplete")
    lanes["publication_cpu_flags"] = {
        "physical_address": flags_physical,
        "values": flags,
    }
    return lanes


def format_workload_stall_lanes(lanes: dict) -> str:
    executor = lanes["executor_contexts"]
    portal = lanes["portal_contexts_physical"]
    transaction = lanes["transaction_contexts_physical"]
    flags = lanes["publication_cpu_flags"]
    return (
        "executor_contexts:cpu:{cpu},virtual:{virtual:#x},physical:{physical:#x};"
        "portal_contexts_physical:cpu:{portal_cpu},physical:{portal_physical:#x};"
        "transaction_contexts_physical:cpu:{transaction_cpu},physical:{transaction_physical:#x};"
        "publication_cpu_flags:physical:{flags_physical:#x},values:{flag_values}"
    ).format(
        cpu=executor["cpu"], virtual=executor["virtual_address"],
        physical=executor["physical_address"], portal_cpu=portal["cpu"],
        portal_physical=portal["physical_address"],
        transaction_cpu=transaction["cpu"],
        transaction_physical=transaction["physical_address"],
        flags_physical=flags["physical_address"],
        flag_values=[f"{value:#x}" for value in flags["values"]])


def lapic_snapshot(monitor) -> str:
    """Preserve QEMU's per-vCPU LAPIC state without interpreting it."""
    return monitor.hmp("info lapic")


def workload_oracle(entries: dict) -> tuple[dict, dict]:
    workload = entries.get("successor_workload")
    if (not isinstance(workload, dict) or
            not isinstance(workload.get("id"), str) or
            not workload["id"] or
            not isinstance(workload.get("fixture_sha256"), str) or
            not re.fullmatch(r"sha256:[0-9a-f]{64}",
                             workload["fixture_sha256"]) or
            workload.get("runtime_proof") is not False):
        fail("successor workload lineage is absent")
    oracle = workload.get("oracle")
    exec_oracle = (isinstance(oracle, dict) and
                   set(oracle) == {"exit_status", "stderr", "stdout"} and
                   not isinstance(oracle.get("exit_status"), bool) and
                   isinstance(oracle.get("exit_status"), int) and
                   0 <= oracle["exit_status"] <= 255 and
                   isinstance(oracle.get("stdout"), str) and
                   bool(oracle["stdout"]) and
                   isinstance(oracle.get("stderr"), str) and
                   "\0" not in oracle["stdout"] and
                   "\0" not in oracle["stderr"])
    # A marker oracle is the same contract as an exec oracle without a
    # separately declared exit status: the workload must emit the marker and
    # the stage's nonzero exec result is still rejected below.
    marker_oracle = (isinstance(oracle, dict) and
                     set(oracle) == {"marker", "runtime_proof"} and
                     isinstance(oracle.get("marker"), str) and
                     bool(oracle["marker"]) and "\0" not in oracle["marker"] and
                     oracle.get("runtime_proof") is False)
    if not exec_oracle and not marker_oracle:
        fail("successor workload oracle is invalid")
    expected_stdout = (oracle["stdout"] if exec_oracle else oracle["marker"])
    expected = {"stdout": expected_stdout, "stderr": "",
                "exit_status": oracle["exit_status"] if exec_oracle else 0,
                # A marker workload declares no exit status; it is a
                # long-running marker, so its termination is not required.
                "declares_exit_status": exec_oracle}
    if exec_oracle and oracle["stderr"]:
        fail("successor workload stderr oracle is not observable on UART")
    if expected["exit_status"] != 0:
        fail("successor nonzero exit status is not observable")
    return workload, expected


# Every provider the image declares as independently loaded.  Each is a
# component identity the successor resolved for itself; a workload result is
# only about the providers that actually served it, so the set is validated
# before any workload verdict is written rather than after.
PROVIDER_IDENTITY_KEYS = (
    "boot_state_identity",
    "busybox_launch_component_identity",
    "canonical_memcpy_accelerator_identity",
    "canonical_memset_accelerator_identity",
    "handoff_descriptor_identity",
)

SHA256_IDENTITY = re.compile(r"sha256:[0-9a-f]{64}")


def provider_identity_set(entries: dict) -> dict:
    """The exact independently loaded provider set, or nothing.

    A missing identity and an aliased one are both stale-identity failures: the
    first means the monitor cannot say which component served the workload, the
    second means two providers claim to be the same component.  Neither may be
    softened into a partial set, because a workload oracle that names an
    unverified provider set is a result about an unknown program.
    """
    providers = {}
    for name in PROVIDER_IDENTITY_KEYS:
        value = entries.get(name)
        if not isinstance(value, str) or not SHA256_IDENTITY.fullmatch(value):
            fail(f"successor provider identity {name} is absent or malformed")
        providers[name] = value
    if len(set(providers.values())) != len(providers):
        fail("successor provider identities are not distinct")
    return providers


# The placed upstream verifier/JIT natives this image can actually enter.
#
# A workload oracle is a statement about the programs that produced the bytes.
# An image that placed no native code produced them with the successor's own
# executor instead, so the very same UART output would be a result about a
# different program.  The set is therefore read before any verdict, and a
# workload PASS is refused without it.
#
# Advertising a malformed set is worse than advertising none: it names an entry
# that no placed function backs.  That fails closed here rather than at the
# verdict, because nothing downstream could tell the two apart.
def placed_native_program_set(entries: dict) -> dict | None:
    """The enterable placed-native set, or None when none can be entered."""
    if ("upstream_jit_native_entry" not in entries and
            "upstream_jit_native_functions" not in entries):
        # An image built before the placement path existed states neither, and
        # an unstated set is not an enterable one.  Reading it as "none" rather
        # than as malformed keeps those runs' publication diagnostics readable
        # while still denying them a workload PASS.
        return None
    entry = entries.get("upstream_jit_native_entry")
    functions = entries.get("upstream_jit_native_functions")
    if not isinstance(functions, list):
        fail("successor placed native function set is malformed")
    if any(isinstance(value, bool) or not isinstance(value, int) or value <= 0
           for value in functions):
        fail("successor placed native function address is malformed")
    if len(set(functions)) != len(functions):
        fail("successor placed native functions are not distinct")
    if entry is None:
        # Placement can emit functions and still advertise no entry, when an
        # operand of theirs stayed unresolved.  That is a complete answer and
        # not a partial set: nothing placed here may be entered.
        return None
    if isinstance(entry, bool) or not isinstance(entry, int):
        fail("successor placed native entry is malformed")
    if entry not in functions:
        fail("successor placed native entry is not a placed function")
    base = entries.get("virtual_base")
    if isinstance(base, bool) or not isinstance(base, int) or entry < base:
        fail("successor placed native entry is outside the image")
    return {"entry": entry, "function_count": len(functions),
            "functions": sorted(functions)}


# One record per mustprogress loop the decomposition must transport: the
# back-edge it is anchored on, how many edges enter it, every early exit, and
# the ordered effects that decide whether a cut is legal there.  A workload
# that crossed a component boundary without this metadata was not shown to
# preserve the loop it crossed.
CONTINUATION_REQUIRED_FIELDS = (
    "identity",
    "backedge_instruction_ordinal",
    "entry_edge_count",
    "early_exit_count",
    "early_exit_terminators",
    "early_exit_destinations",
    "loop_block_count",
    "loop_instruction_count",
    "ordered_effects",
)


def continuation_metadata(entries: dict) -> list:
    """Validate explicitly supplied continuation boundaries."""
    boundaries = entries.get("continuation_boundaries")
    if boundaries is None:
        return []
    if not isinstance(boundaries, list):
        fail("successor continuation boundaries are malformed")
    seen = set()
    for boundary in boundaries:
        if not isinstance(boundary, dict):
            fail("successor continuation boundary is not a record")
        missing = [name for name in CONTINUATION_REQUIRED_FIELDS
                   if name not in boundary]
        if missing:
            fail("successor continuation boundary is incomplete: " +
                 ",".join(sorted(missing)))
        identity = boundary["identity"]
        if not isinstance(identity, str) or not SHA256_IDENTITY.fullmatch(
                identity):
            fail("successor continuation boundary identity is malformed")
        if identity in seen:
            fail("successor continuation boundary identity is duplicated")
        seen.add(identity)
        terminators = boundary["early_exit_terminators"]
        destinations = boundary["early_exit_destinations"]
        if (not isinstance(terminators, list) or
                not isinstance(destinations, list) or
                not isinstance(boundary["early_exit_count"], int) or
                isinstance(boundary["early_exit_count"], bool) or
                len(terminators) != boundary["early_exit_count"] or
                len(destinations) != boundary["early_exit_count"]):
            fail("successor continuation early exits are not fully described")
        if (not isinstance(boundary["entry_edge_count"], int) or
                isinstance(boundary["entry_edge_count"], bool) or
                boundary["entry_edge_count"] < 1):
            fail("successor continuation boundary has no entry edge")
        if not isinstance(boundary["ordered_effects"], list):
            fail("successor continuation effect order is absent")
    return boundaries


def normalized_uart(raw: bytes) -> str:
    return raw.decode("utf-8", errors="replace").replace("\r\n", "\n")


def exact_workload_uart(raw: bytes, expected: str) -> bool:
    return normalized_uart(raw) == expected


# Linux records a task's termination in task_struct.  do_exit() stores
# its exit_code and sets exit_state; the exit/exit_group syscalls pass
# `(status & 0xff) << 8`, so the observed status is reproducible from
# successor-owned state without trusting the fixture.  The two fields are
# adjacent 32-bit members, so one 64-bit read covers both: exit_state is the
# low half and exit_code the high half.
#
# This observation is only valid because the successor task is not global
# init: do_exit() panics ("Attempted to kill init!") before storing exit_code
# when tgid == 1.  The published task carries the captured donor pid/tgid
# (`capture.app->donor_pid`/`donor_tgid`, installed by the executor), so a
# future change that made the successor tgid 1 would silently invalidate this
# check; require_declared_exit_status() would then time out rather than pass.
EXIT_ZOMBIE = 0x20
EXIT_DEAD = 0x10


def task_exit_offset(layout_path: pathlib.Path) -> int:
    """Locate the 64-bit word holding task_struct.exit_state and exit_code.

    The offsets come from the same compiled DWARF lineage the runtime is built
    from, so a layout change fails closed here instead of reading a stale word.
    """
    try:
        value = json.loads(layout_path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        fail(f"successor task layout is unreadable: {error}")
    members = value.get("task_struct", {}).get("members")
    if not isinstance(members, dict):
        fail("successor task layout is incomplete")
    offsets = []
    for name in ("exit_state", "exit_code"):
        member = members.get(name)
        if not isinstance(member, dict) or \
                isinstance(member.get("offset"), bool) or \
                not isinstance(member.get("offset"), int):
            fail(f"successor task layout omits {name}")
        offsets.append(member["offset"])
    state_offset, code_offset = offsets
    if code_offset != state_offset + 4 or state_offset % 8:
        fail("successor task exit fields are not one adjacent aligned word")
    return state_offset


def task_exit_observation(monitor, boot_task_physical: int,
                          state_offset: int) -> dict:
    """Read the successor boot task's termination state and exit status."""
    words = parse_memory_qwords(monitor.hmp(
        f"xp /1gx {boot_task_physical + state_offset:#x}"))
    if len(words) != 1:
        fail("successor boot task exit state is incomplete")
    exit_state = words[0] & 0xffffffff
    raw_exit_code = (words[0] >> 32) & 0xffffffff
    # exit/exit_group shift the low 8 status bits into bits 8..15, matching
    # the wait-status encoding, so invert exactly that.
    return {
        "exit_state": exit_state,
        "terminated": bool(exit_state & (EXIT_ZOMBIE | EXIT_DEAD)),
        "exit_status": (raw_exit_code >> 8) & 0xff,
        "raw_exit_code": raw_exit_code,
    }


def require_declared_exit_status(diagnostic: dict, expected: int) -> None:
    if not diagnostic["terminated"]:
        fail("successor workload task did not terminate: "
             f"exit_state={diagnostic['exit_state']:#x}")
    if diagnostic["exit_status"] != expected:
        fail("successor workload exit status differs: "
             f"observed={diagnostic['exit_status']} declared={expected} "
             f"raw_exit_code={diagnostic['raw_exit_code']:#x}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qmp", required=True)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--entry-points", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--samples", type=int, default=3)
    parser.add_argument("--application-oracle-address",
                        type=lambda value: int(value, 0), default=0)
    parser.add_argument("--workload-timeout", type=float, default=120.0)
    parser.add_argument("--expect-successor-workload", "--expect-busybox-echo",
                        dest="expect_successor_workload", action="store_true")
    args = parser.parse_args()
    qmp_path = pathlib.Path(args.qmp)
    serial_path = pathlib.Path(args.serial)
    output = pathlib.Path(args.output)
    entries = json.loads(pathlib.Path(args.entry_points).read_text())
    if args.samples < 3:
        fail("at least three external samples are required")
    if not 0 < args.workload_timeout <= 600:
        fail("workload timeout must be in (0, 600] seconds")
    required = ("cr3", "idt", "cpu_stack_lows", "cpu_stack_tops",
                "halt_koperations", "publication_cpu_flags_physical",
                "executor_contexts", "portal_contexts_physical",
                "transaction_contexts_physical",
                "executor_context_bytes", "executor_context_header_bytes",
                "executor_max_call_depth",
                "replacement_transaction_state_physical",
                "replacement_transaction_state_bytes",
                "replacement_transaction",
                "allocator_metadata", "free_page_arena_physical",
                "free_page_bytes", "application_state_physical",
                "application_state_bytes", "application_page_capacity",
                "application_page_arena", "application_page_arena_bytes",
                "physical_load_base", "virtual_base",
                "native_execution_ranges", "ud_root_entry",
                "cpu_ist_stack_lows", "cpu_ist_stack_highs",
                "apic_timer_portal")
    if any(name not in entries for name in required):
        fail("runtime entry points are incomplete")
    successor_workload = None
    expected_oracle = None
    providers = None
    continuations = None
    # Read for every run, workload or not, so no run can stay silent about
    # whether the image it exercised carried enterable placed native code.
    placed_natives = placed_native_program_set(entries)
    if args.expect_successor_workload:
        successor_workload, expected_oracle = workload_oracle(entries)
        # A workload verdict records the providers that served it.  Validate
        # any continuation records supplied with the image; the base successor
        # does not publish a separate component continuation package.
        providers = provider_identity_set(entries)
        continuations = continuation_metadata(entries)
    context_header_words = entries["executor_context_header_bytes"] // 8
    context_words = entries["executor_context_bytes"] // 8
    if (entries["executor_context_header_bytes"] % 8 or
            entries["executor_context_bytes"] % 8 or
            context_header_words < 36 or
            context_words != context_header_words +
            entries["executor_max_call_depth"] * 6):
        fail("successor executor context geometry is invalid")
    if args.expect_successor_workload and any(name not in entries for name in (
            "busybox_launch_state_physical",
            "busybox_launch_result_physical",
            "busybox_first_error_physical",
            "busybox_first_error_value_physical",
            "busybox_first_error_registers_physical",
            "busybox_error_trace_count_physical",
            "busybox_error_trace_pcs_physical",
            "busybox_error_trace_depths_physical",
            "busybox_error_trace_values_physical",
            "busybox_error_trace_portals_physical", "busybox_exec_pt_regs",
            "boot_task", "handoff_alias", "handoff_physical")):
        fail("successor BusyBox launch entry points are incomplete")
    halt_ranges = [
        (value["virtual_address"], value["virtual_address"] + value["bytes"])
        for value in entries["halt_koperations"]
        if value.get("implementation") == "verified-koperation" and
        value.get("donor_resource") is False and
        value.get("native_fallback") == 0 and value.get("bytes", 0) >= 2
    ]
    if len(halt_ranges) != len(entries["halt_koperations"]) or not halt_ranges:
        fail("verified halt KOperation ranges are incomplete")
    native_ranges = [
        (value["virtual_address"], value["virtual_address"] + value["bytes"])
        for value in entries["native_execution_ranges"]
        if value.get("donor_resource") is False and
        value.get("native_fallback") == 0 and value.get("bytes", 0) > 0
    ]
    if (len(native_ranges) != len(entries["native_execution_ranges"]) or
            not native_ranges):
        fail("successor native execution ranges are incomplete")
    output.mkdir(parents=True, exist_ok=True)
    raw = (output / "monitor.raw.ndjson").open("w", encoding="utf-8")
    monitor = Qmp(qmp_path, raw)
    samples = []
    try:
        deadline = time.monotonic() + 120
        armed = False
        armed_serial_offset = 0
        armed_marker = b"EBPFOS_SELFHOST_SUCCESSOR_PUBLICATION_ARMED"
        while time.monotonic() < deadline:
            if serial_path.exists():
                serial_bytes = serial_path.read_bytes()
                marker_offset = serial_bytes.find(armed_marker)
                marker_end = serial_bytes.find(b"\n", marker_offset)
                if marker_offset >= 0 and marker_end >= 0:
                    armed = True
                    armed_serial_offset = marker_end + 1
                    break
            time.sleep(0.02)
        if not armed:
            monitor.hmp("info registers -a")
            monitor.hmp(
                f"xp /4gx {entries['publication_cpu_flags_physical']:#x}")
            fail("publication was not armed")
        flag_command = f"xp /4gx {entries['publication_cpu_flags_physical']:#x}"
        deadline = time.monotonic() + 120
        previous_flags = None
        publication_lapic = ""
        while time.monotonic() < deadline:
            flags = parse_flags(monitor.hmp(flag_command))
            if flags != previous_flags:
                monitor.hmp("info registers -a")
                previous_flags = flags
            if flags == [2, 2, 2, 2]:
                publication_lapic = lapic_snapshot(monitor)
                break
            if any(value not in (0, 1, 2) for value in flags):
                registers = parse_all_registers(
                    monitor.hmp("info registers -a"))
                failure_contexts = {}
                launch_contexts = {}
                for cpu, value in enumerate(flags):
                    if value not in (0, 1, 2):
                        # The fixed context header is followed by sixteen
                        # six-word canonical BPF call frames.  Preserve the
                        # whole generic failure chain, not just its leaf PC.
                        context = monitor.hmp(
                            "xp /132gx " +
                            f"{entries['portal_contexts_physical'][cpu]:#x}")
                        context_words = parse_memory_qwords(context)
                        # The last successful authority-checked load is often
                        # the final member of a generated typed frame.  Keep
                        # that complete frame in the raw failure record.
                        last_load = context_words[24]
                        if last_load >= entries["virtual_base"] + 48:
                            frame_physical = (entries["physical_load_base"] +
                                              last_load - 48 -
                                              entries["virtual_base"])
                            monitor.hmp(f"xp /7gx {frame_physical:#x}")
                        # A KOperation fault suspends the persistent component
                        # machine while the independent portal lane handles
                        # #UD.  Preserve both successor-owned lanes so the
                        # originating canonical BPF call site is not lost.
                        persistent = monitor.hmp(
                            "xp /132gx " +
                            f"{entries['physical_load_base'] + entries['executor_contexts'][cpu] - entries['virtual_base']:#x}")
                        failure_contexts[cpu] = parse_memory_qwords(persistent)
                        launch_contexts[cpu] = parse_memory_qwords(monitor.hmp(
                            "xp /132gx " +
                            f"{entries['transaction_contexts_physical'][cpu]:#x}"))
                        candidates = [registers[cpu]["rsp"]]
                        candidates.extend(parse_memory_qwords(context)[36:])
                        dumped = set()
                        for address in candidates:
                            if not (entries["cpu_stack_lows"][cpu] <= address <
                                    entries["cpu_stack_tops"][cpu]):
                                continue
                            start = max(entries["cpu_stack_lows"][cpu],
                                        address - 256) & ~7
                            if start in dumped:
                                continue
                            dumped.add(start)
                            physical = (entries["physical_load_base"] + start -
                                        entries["virtual_base"])
                            monitor.hmp(f"xp /96gx {physical:#x}")
                if args.expect_successor_workload and 0 in failure_contexts:
                    boot_task_physical = (entries["physical_load_base"] +
                                          entries["boot_task"] -
                                          entries["virtual_base"])
                    boot_task_words = parse_memory_qwords(monitor.hmp(
                        f"xp /8gx {boot_task_physical:#x}"))
                    launch_words = parse_memory_qwords(monitor.hmp(
                        "xp /2gx " +
                        f"{entries['busybox_launch_state_physical']:#x}"))
                    first_error_pc = parse_memory_qwords(monitor.hmp(
                        "xp /1gx " +
                        f"{entries['busybox_first_error_physical']:#x}"))[0]
                    first_error_value = parse_memory_qwords(monitor.hmp(
                        "xp /1gx " +
                        f"{entries['busybox_first_error_value_physical']:#x}"))[0]
                    first_error_registers = parse_memory_qwords(monitor.hmp(
                        "xp /11gx " +
                        f"{entries['busybox_first_error_registers_physical']:#x}"))
                    error_trace_count = parse_memory_qwords(monitor.hmp(
                        "xp /1gx " +
                        f"{entries['busybox_error_trace_count_physical']:#x}"))[0]
                    error_trace_pcs = parse_memory_qwords(monitor.hmp(
                        "xp /64gx " +
                        f"{entries['busybox_error_trace_pcs_physical']:#x}"))
                    error_trace_depths = parse_memory_qwords(monitor.hmp(
                        "xp /64gx " +
                        f"{entries['busybox_error_trace_depths_physical']:#x}"))
                    error_trace_values = parse_memory_qwords(monitor.hmp(
                        "xp /64gx " +
                        f"{entries['busybox_error_trace_values_physical']:#x}"))
                    error_trace_portals = parse_memory_qwords(monitor.hmp(
                        "xp /64gx " +
                        f"{entries['busybox_error_trace_portals_physical']:#x}"))
                    context_words = launch_contexts[0]
                    current = registers[0]
                    portal_words = parse_memory_qwords(monitor.hmp(
                        "xp /132gx " +
                        f"{entries['portal_contexts_physical'][0]:#x}"))
                    fault_pt_regs = []
                    fault_pt_regs_pointer = 0
                    if len(portal_words) == 132:
                        fault_pt_regs_pointer = \
                            portal_words[context_header_words + 1]
                        if entries["virtual_base"] <= fault_pt_regs_pointer < \
                                entries["application_page_arena"] - 21 * 8:
                            fault_pt_regs = parse_memory_qwords(monitor.hmp(
                                "xp /21gx " +
                                f"{entries['physical_load_base'] + fault_pt_regs_pointer - entries['virtual_base']:#x}"))
                    task_mm_words = parse_memory_qwords(monitor.hmp(
                        f"xp /2gx {boot_task_physical + 912:#x}"))
                    task_fault_words = parse_memory_qwords(monitor.hmp(
                        f"xp /1gx {boot_task_physical + 1808:#x}"))
                    direct_map_base = (entries["handoff_alias"] -
                                       entries["handoff_physical"])
                    mm_words = []
                    maple_root_words = []
                    maple_vmas = []
                    page_walk = []
                    if (len(task_mm_words) == 2 and
                            direct_map_base <= task_mm_words[0] <
                            direct_map_base + (1 << 52)):
                        mm_physical = task_mm_words[0] - direct_map_base
                        mm_words = parse_memory_qwords(monitor.hmp(
                            f"xp /16gx {mm_physical:#x}"))
                        if len(mm_words) > 9 and \
                                direct_map_base <= (mm_words[9] & ~0xff) < \
                                direct_map_base + (1 << 52):
                            maple_root_physical = ((mm_words[9] & ~0xff) -
                                                   direct_map_base)
                            maple_root_words = parse_memory_qwords(monitor.hmp(
                                f"xp /32gx {maple_root_physical:#x}"))
                            for slot, vma in enumerate(maple_root_words[16:32]):
                                if direct_map_base <= vma < \
                                        direct_map_base + (1 << 52):
                                    maple_vmas.append({
                                        "slot": slot,
                                        "pointer": vma,
                                        "words": parse_memory_qwords(monitor.hmp(
                                            f"xp /13gx {vma - direct_map_base:#x}")),
                                    })
                        if len(mm_words) > 13 and \
                                direct_map_base <= mm_words[13] < \
                                direct_map_base + (1 << 52):
                            table_physical = mm_words[13] - direct_map_base
                            for level, shift in enumerate((39, 30, 21, 12), 4):
                                slot = (current["cr2"] >> shift) & 0x1ff
                                entry = parse_memory_qwords(monitor.hmp(
                                    f"xp /1gx {table_physical + slot * 8:#x}"))[0]
                                page_walk.append({
                                    "level": level, "shift": shift,
                                    "table_physical": table_physical,
                                    "slot": slot, "entry": entry,
                                })
                                if not entry & 1 or entry & (1 << 7):
                                    break
                                table_physical = entry & 0x000ffffffffff000
                    bpf_pc = context_words[32]
                    virtual = context_words[33] or bpf_pc or current["rip"]
                    physical = 0
                    object_kind = "unmapped-root-reference"
                    if entries["virtual_base"] <= virtual < \
                            entries["application_page_arena"] + \
                            entries["application_page_arena_bytes"]:
                        physical = (entries["physical_load_base"] + virtual -
                                    entries["virtual_base"])
                        object_kind = "successor-runtime-object"
                    elif virtual < 0x0000800000000000:
                        object_kind = "missing-user-or-vfs-object"
                    portal = context_words[20]
                    diagnostic = {
                        "cpu": 0, "epoch": context_words[4],
                        "bpf_pc": bpf_pc, "native_pc": current["rip"],
                        "virtual_address": virtual,
                        "physical_address": physical,
                        "root": "busybox-canonical-exec",
                        "portal": portal, "object_kind": object_kind,
                        "cr2": current["cr2"], "cpl": current["cpl"],
                        "launch_state": launch_words[0],
                        "launch_result": launch_words[1],
                        "first_error_pc": first_error_pc,
                        "first_error_value": first_error_value,
                        "first_error_registers": first_error_registers,
                        "error_trace_count": error_trace_count,
                        "error_trace_pcs": error_trace_pcs,
                        "error_trace_depths": error_trace_depths,
                        "error_trace_values": error_trace_values,
                        "error_trace_portals": error_trace_portals,
                        "fault_pt_regs_pointer": fault_pt_regs_pointer,
                        "fault_pt_regs": fault_pt_regs,
                        "boot_task_words": boot_task_words,
                        "task_mm_words": task_mm_words,
                        "task_fault_words": task_fault_words,
                        "mm_words": mm_words,
                        "maple_root_words": maple_root_words,
                        "maple_vmas": maple_vmas,
                        "fault_page_walk": page_walk,
                    }
                    (output / "busybox-launch-stall.json").write_text(
                        json.dumps(diagnostic, sort_keys=True, indent=2) +
                        "\n")
                    fail("successor BusyBox launch failed tuple=" +
                         f"cpu:0,epoch:{context_words[4]}," +
                         f"bpf_pc:{bpf_pc:#x},native_pc:{current['rip']:#x}," +
                         f"virtual:{virtual:#x},physical:{physical:#x}," +
                         f"root:busybox-canonical-exec,portal:{portal:#x}," +
                         f"object_kind:{object_kind}; " +
                         f"launch_state:{launch_words[0]}," +
                         f"launch_result:{launch_words[1]:#x}," +
                         f"first_error_pc:{first_error_pc:#x}," +
                         f"first_error_value:{first_error_value:#x}," +
                         f"first_error_registers:{first_error_registers}," +
                         f"error_trace_count:{error_trace_count}," +
                         f"error_trace_pcs:{error_trace_pcs}," +
                         f"error_trace_depths:{error_trace_depths}," +
                         f"error_trace_values:{error_trace_values}," +
                         f"error_trace_portals:{error_trace_portals}," +
                         f"boot_task_words:{boot_task_words}")
                fail(f"successor root reported failure flags: {flags}")
            time.sleep(0.01)
        else:
            fail("canonical post-publication execution did not complete")
        replacement = entries["replacement_transaction"]
        # Both modes observe the same committed transaction state; workload
        # diagnostics must not report a fabricated epoch.  A short read or a
        # geometry mismatch used to be replaced by 38 zeros, which is exactly
        # the state an uncommitted transaction has -- so a failed read became
        # indistinguishable from a real epoch 0 with no commits.  Fail closed
        # instead: a transaction state that cannot be read is not a
        # transaction state that says nothing happened.
        transaction_command = (
            "xp /38gx " +
            f"{entries['replacement_transaction_state_physical']:#x}")
        expected_transaction_bytes = 38 * 8
        if (entries["replacement_transaction_state_bytes"] !=
                expected_transaction_bytes):
            fail("successor replacement transaction geometry is invalid")
        transaction_words = parse_memory_qwords(
            monitor.hmp(transaction_command))
        if len(transaction_words) != 38:
            fail("successor replacement transaction state is unreadable")
        if args.expect_successor_workload:
            if successor_workload is None or expected_oracle is None:
                fail("successor workload oracle is absent")
            launch_words = []
            deadline = time.monotonic() + args.workload_timeout
            while time.monotonic() < deadline:
                launch_words = parse_memory_qwords(monitor.hmp(
                    "xp /2gx " +
                    f"{entries['busybox_launch_state_physical']:#x}"))
                if len(launch_words) != 2:
                    fail("successor BusyBox launch state is incomplete")
                if launch_words[0] == 2:
                    break
                # HMP memory reads briefly contend with the running vCPU.  A
                # 50ms cadence avoids making the observer dominate interpreted
                # execution while sharing the caller's workload budget.
                time.sleep(0.05)
            if not launch_words or launch_words[0] != 2:
                registers = parse_all_registers(
                    monitor.hmp("info registers -a"))
                cpu = 0
                current = registers[cpu]
                lanes = workload_stall_lanes(
                    monitor, entries, cpu, context_words)
                portal_words = lanes["portal_contexts_physical"]["words"]
                persistent_words = lanes[
                    "transaction_contexts_physical"]["words"]
                bpf_pc = persistent_words[32] or portal_words[32]
                virtual = (persistent_words[33] or portal_words[33] or
                           bpf_pc or current["rip"])
                physical = 0
                object_kind = "unmapped-root-reference"
                if any(start <= virtual < end for start, end in native_ranges):
                    physical = (entries["physical_load_base"] + virtual -
                                entries["virtual_base"])
                    object_kind = "successor-native-code"
                elif entries["virtual_base"] <= virtual < \
                        entries["application_page_arena"] + \
                        entries["application_page_arena_bytes"]:
                    physical = (entries["physical_load_base"] + virtual -
                                entries["virtual_base"])
                    object_kind = "successor-runtime-object"
                elif virtual < 0x0000800000000000:
                    object_kind = "missing-user-or-vfs-object"
                portal = (persistent_words[20] or portal_words[35] or
                          portal_words[20])
                irq_pt_regs = []
                irq_pt_regs_pointer = portal_words[context_header_words + 1]
                if (entries["virtual_base"] <= irq_pt_regs_pointer <
                        entries["application_page_arena"] - 21 * 8):
                    irq_pt_regs = parse_memory_qwords(monitor.hmp(
                        "xp /21gx " +
                        f"{entries['physical_load_base'] + irq_pt_regs_pointer - entries['virtual_base']:#x}"))
                native_stack_start = max(
                    entries["cpu_stack_lows"][cpu], current["rsp"] - 512) & ~7
                native_stack_words = []
                if native_stack_start < entries["cpu_stack_tops"][cpu]:
                    native_stack_words = parse_memory_qwords(monitor.hmp(
                        "xp /128gx " +
                        f"{entries['physical_load_base'] + native_stack_start - entries['virtual_base']:#x}"))
                stall_task_mm = parse_memory_qwords(monitor.hmp(
                    f"xp /2gx {entries['physical_load_base'] + entries['boot_task'] - entries['virtual_base'] + 912:#x}"))
                stall_page_walk = []
                direct_map_base = (entries["handoff_alias"] -
                                   entries["handoff_physical"])
                if (len(stall_task_mm) == 2 and
                        direct_map_base <= stall_task_mm[0] <
                        direct_map_base + (1 << 52)):
                    mm_physical = stall_task_mm[0] - direct_map_base
                    mm_words = parse_memory_qwords(monitor.hmp(
                        f"xp /16gx {mm_physical:#x}"))
                    if len(mm_words) > 13 and \
                            direct_map_base <= mm_words[13] < \
                            direct_map_base + (1 << 52):
                        table_physical = mm_words[13] - direct_map_base
                        for level, shift in enumerate((39, 30, 21, 12), 4):
                            slot = (current["cr2"] >> shift) & 0x1ff
                            entry = parse_memory_qwords(monitor.hmp(
                                f"xp /1gx {table_physical + slot * 8:#x}"))[0]
                            stall_page_walk.append({
                                "level": level, "shift": shift,
                                "table_physical": table_physical,
                                "slot": slot, "entry": entry,
                            })
                            if not entry & 1 or entry & (1 << 7):
                                break
                            table_physical = entry & 0x000ffffffffff000
                first_error_pc = parse_memory_qwords(monitor.hmp(
                    "xp /1gx " +
                    f"{entries['busybox_first_error_physical']:#x}"))[0]
                first_error_value = parse_memory_qwords(monitor.hmp(
                    "xp /1gx " +
                    f"{entries['busybox_first_error_value_physical']:#x}"))[0]
                first_error_registers = parse_memory_qwords(monitor.hmp(
                    "xp /11gx " +
                    f"{entries['busybox_first_error_registers_physical']:#x}"))
                error_trace_count = parse_memory_qwords(monitor.hmp(
                    "xp /1gx " +
                    f"{entries['busybox_error_trace_count_physical']:#x}"))[0]
                error_trace_pcs = parse_memory_qwords(monitor.hmp(
                    "xp /64gx " +
                    f"{entries['busybox_error_trace_pcs_physical']:#x}"))
                error_trace_depths = parse_memory_qwords(monitor.hmp(
                    "xp /64gx " +
                    f"{entries['busybox_error_trace_depths_physical']:#x}"))
                error_trace_values = parse_memory_qwords(monitor.hmp(
                    "xp /64gx " +
                    f"{entries['busybox_error_trace_values_physical']:#x}"))
                error_trace_portals = parse_memory_qwords(monitor.hmp(
                    "xp /64gx " +
                    f"{entries['busybox_error_trace_portals_physical']:#x}"))
                stall_lapic = lapic_snapshot(monitor)
                diagnostic = {
                    "cpu": cpu, "epoch": transaction_words[3],
                    "bpf_pc": bpf_pc, "native_pc": current["rip"],
                    "virtual_address": virtual,
                    "physical_address": physical,
                    "root": "busybox-canonical-exec",
                    "portal": portal, "object_kind": object_kind,
                    "cr2": current["cr2"], "cpl": current["cpl"],
                    "launch_state": launch_words[0] if launch_words else 0,
                    "launch_result": launch_words[1] if launch_words else 0,
                    "first_error_pc": first_error_pc,
                    "first_error_value": first_error_value,
                    "first_error_registers": first_error_registers,
                    "error_trace_count": error_trace_count,
                    "error_trace_pcs": error_trace_pcs,
                    "error_trace_depths": error_trace_depths,
                    "error_trace_values": error_trace_values,
                    "error_trace_portals": error_trace_portals,
                    "publication_lapic": publication_lapic,
                    "stall_lapic": stall_lapic,
                    "irq_bpf_pc": portal_words[32],
                    "irq_pt_regs_pointer": irq_pt_regs_pointer,
                    "irq_pt_regs": irq_pt_regs,
                    "native_stack_start": native_stack_start,
                    "native_stack_words": native_stack_words,
                    "task_mm_words": stall_task_mm,
                    "fault_page_walk": stall_page_walk,
                    "executor_contexts": lanes["executor_contexts"],
                    "portal_contexts_physical": lanes[
                        "portal_contexts_physical"],
                    "transaction_contexts_physical": lanes[
                        "transaction_contexts_physical"],
                    "publication_cpu_flags": lanes[
                        "publication_cpu_flags"],
                    "launch_return_pcs": [
                        persistent_words[context_header_words + index * 6]
                        for index in range(persistent_words[9] & 0xffffffff)],
                    "irq_return_pcs": [
                        portal_words[context_header_words + index * 6]
                        for index in range(portal_words[9] & 0xffffffff)],
                }
                (output / "busybox-launch-stall.json").write_text(
                    json.dumps(diagnostic, sort_keys=True, indent=2) + "\n")
                fail("successor BusyBox launch stalled tuple=" +
                     f"cpu:{cpu},epoch:{transaction_words[3]}," +
                     f"bpf_pc:{bpf_pc:#x},native_pc:{current['rip']:#x}," +
                     f"virtual:{virtual:#x},physical:{physical:#x}," +
                     f"root:busybox-canonical-exec,portal:{portal:#x}," +
                     f"object_kind:{object_kind}; " +
                     f"launch_state:{diagnostic['launch_state']}," +
                     f"launch_result:{diagnostic['launch_result']:#x}; " +
                     format_workload_stall_lanes(lanes))
            if launch_words[1]:
                registers = parse_all_registers(
                    monitor.hmp("info registers -a"))
                cpu = 0
                current = registers[cpu]
                boot_task_physical = (entries["physical_load_base"] +
                                      entries["boot_task"] -
                                      entries["virtual_base"])
                boot_task_words = parse_memory_qwords(monitor.hmp(
                    f"xp /8gx {boot_task_physical:#x}"))
                task_mm_words = parse_memory_qwords(monitor.hmp(
                    f"xp /2gx {boot_task_physical + 912:#x}"))
                task_fault_words = parse_memory_qwords(monitor.hmp(
                    f"xp /1gx {boot_task_physical + 1808:#x}"))
                direct_map_base = (entries["handoff_alias"] -
                                   entries["handoff_physical"])
                mm_words = []
                maple_root_words = []
                maple_vmas = []
                page_walk = []
                if (len(task_mm_words) == 2 and
                        direct_map_base <= task_mm_words[0] <
                        direct_map_base + (1 << 52)):
                    mm_physical = task_mm_words[0] - direct_map_base
                    mm_words = parse_memory_qwords(monitor.hmp(
                        f"xp /16gx {mm_physical:#x}"))
                    if len(mm_words) > 9 and \
                            direct_map_base <= (mm_words[9] & ~0xff) < \
                            direct_map_base + (1 << 52):
                        maple_root_physical = ((mm_words[9] & ~0xff) -
                                               direct_map_base)
                        maple_root_words = parse_memory_qwords(monitor.hmp(
                            f"xp /32gx {maple_root_physical:#x}"))
                        for slot, vma in enumerate(maple_root_words[16:32]):
                            if direct_map_base <= vma < \
                                    direct_map_base + (1 << 52):
                                maple_vmas.append({
                                    "slot": slot,
                                    "pointer": vma,
                                    "words": parse_memory_qwords(monitor.hmp(
                                        f"xp /13gx {vma - direct_map_base:#x}")),
                                })
                    if len(mm_words) > 13 and direct_map_base <= mm_words[13] < \
                            direct_map_base + (1 << 52):
                        table_physical = mm_words[13] - direct_map_base
                        for level, shift in enumerate((39, 30, 21, 12), 4):
                            slot = (current["cr2"] >> shift) & 0x1ff
                            entry = parse_memory_qwords(monitor.hmp(
                                f"xp /1gx {table_physical + slot * 8:#x}"))[0]
                            page_walk.append({
                                "level": level, "shift": shift,
                                "table_physical": table_physical,
                                "slot": slot, "entry": entry,
                            })
                            if not entry & 1 or entry & (1 << 7):
                                break
                            table_physical = entry & 0x000ffffffffff000
                first_error_pc = parse_memory_qwords(monitor.hmp(
                    "xp /1gx " +
                    f"{entries['busybox_first_error_physical']:#x}"))[0]
                first_error_value = parse_memory_qwords(monitor.hmp(
                    "xp /1gx " +
                    f"{entries['busybox_first_error_value_physical']:#x}"))[0]
                first_error_registers = parse_memory_qwords(monitor.hmp(
                    "xp /11gx " +
                    f"{entries['busybox_first_error_registers_physical']:#x}"))
                error_trace_count = parse_memory_qwords(monitor.hmp(
                    "xp /1gx " +
                    f"{entries['busybox_error_trace_count_physical']:#x}"))[0]
                error_trace_pcs = parse_memory_qwords(monitor.hmp(
                    "xp /64gx " +
                    f"{entries['busybox_error_trace_pcs_physical']:#x}"))
                error_trace_depths = parse_memory_qwords(monitor.hmp(
                    "xp /64gx " +
                    f"{entries['busybox_error_trace_depths_physical']:#x}"))
                error_trace_values = parse_memory_qwords(monitor.hmp(
                    "xp /64gx " +
                    f"{entries['busybox_error_trace_values_physical']:#x}"))
                error_trace_portals = parse_memory_qwords(monitor.hmp(
                    "xp /64gx " +
                    f"{entries['busybox_error_trace_portals_physical']:#x}"))
                portal_words = parse_memory_qwords(monitor.hmp(
                    "xp /132gx " +
                    f"{entries['portal_contexts_physical'][cpu]:#x}"))
                persistent_physical = entries["transaction_contexts_physical"][cpu]
                persistent_words = parse_memory_qwords(monitor.hmp(
                    f"xp /132gx {persistent_physical:#x}"))
                if len(portal_words) != 132 or len(persistent_words) != 132:
                    fail("successor BusyBox failure context is incomplete")
                bpf_pc = persistent_words[32] or portal_words[32]
                virtual = (persistent_words[33] or portal_words[33] or
                           bpf_pc or current["rip"])
                physical = 0
                object_kind = "unmapped-root-reference"
                if entries["virtual_base"] <= virtual < \
                        entries["application_page_arena"] + \
                        entries["application_page_arena_bytes"]:
                    physical = (entries["physical_load_base"] + virtual -
                                entries["virtual_base"])
                    object_kind = "successor-runtime-object"
                elif virtual < 0x0000800000000000:
                    object_kind = "missing-user-or-vfs-object"
                portal = (persistent_words[20] or portal_words[35] or
                          portal_words[20])
                diagnostic = {
                    "cpu": cpu, "epoch": transaction_words[3],
                    "bpf_pc": bpf_pc, "native_pc": current["rip"],
                    "virtual_address": virtual,
                    "physical_address": physical,
                    "root": "busybox-canonical-exec",
                    "portal": portal, "object_kind": object_kind,
                    "fault_bytes": (persistent_words[34] or
                                    portal_words[34]),
                    "cr2": current["cr2"], "cpl": current["cpl"],
                    "launch_state": launch_words[0],
                    "launch_result": launch_words[1],
                    "first_error_pc": first_error_pc,
                    "first_error_value": first_error_value,
                    "first_error_registers": first_error_registers,
                    "error_trace_count": error_trace_count,
                    "error_trace_pcs": error_trace_pcs,
                    "error_trace_depths": error_trace_depths,
                    "error_trace_values": error_trace_values,
                    "error_trace_portals": error_trace_portals,
                    "boot_task_words": boot_task_words,
                    "task_mm_words": task_mm_words,
                    "task_fault_words": task_fault_words,
                    "mm_words": mm_words,
                    "maple_root_words": maple_root_words,
                    "maple_vmas": maple_vmas,
                    "fault_page_walk": page_walk,
                }
                (output / "busybox-launch-stall.json").write_text(
                    json.dumps(diagnostic, sort_keys=True, indent=2) + "\n")
                fail("successor BusyBox launch failed tuple=" +
                     f"cpu:{cpu},epoch:{transaction_words[3]}," +
                     f"bpf_pc:{bpf_pc:#x},native_pc:{current['rip']:#x}," +
                     f"virtual:{virtual:#x},physical:{physical:#x}," +
                     f"root:busybox-canonical-exec,portal:{portal:#x}," +
                     f"object_kind:{object_kind}," +
                     f"bytes:{diagnostic['fault_bytes']}; " +
                     f"launch_state:{launch_words[0]}," +
                     f"launch_result:{launch_words[1]:#x}," +
                     f"first_error_pc:{first_error_pc:#x}," +
                     f"first_error_value:{first_error_value:#x}," +
                     f"first_error_registers:{first_error_registers}," +
                     f"error_trace_count:{error_trace_count}," +
                     f"error_trace_pcs:{error_trace_pcs}," +
                     f"error_trace_depths:{error_trace_depths}," +
                     f"error_trace_values:{error_trace_values}," +
                     f"error_trace_portals:{error_trace_portals}," +
                     f"boot_task_words:{boot_task_words}")
            serial_text = ""
            deadline = time.monotonic() + args.workload_timeout
            while time.monotonic() < deadline:
                if serial_path.exists():
                    serial_raw = serial_path.read_bytes()[armed_serial_offset:]
                    serial_text = normalized_uart(serial_raw)
                    if exact_workload_uart(serial_raw,
                                           expected_oracle["stdout"]):
                        break
                time.sleep(0.01)
            else:
                status_value = monitor.command("query-status")
                registers = parse_all_registers(
                    monitor.hmp("info registers -a"))
                exec_regs_physical = (entries["physical_load_base"] +
                                      entries["busybox_exec_pt_regs"] -
                                      entries["virtual_base"])
                exec_regs = parse_memory_qwords(
                    monitor.hmp(f"xp /21gx {exec_regs_physical:#x}"))
                diagnostic = {
                    "vm_status": status_value,
                    "launch_state": launch_words[0],
                    "launch_result": launch_words[1],
                    "cpus": registers,
                    "exec_pt_regs": exec_regs,
                    "serial_tail": serial_text[-4096:],
                }
                (output / "busybox-post-launch-stall.json").write_text(
                    json.dumps(diagnostic, sort_keys=True, indent=2) + "\n")
                fail("successor workload did not emit its exact UART oracle")
            # Exact completion semantics: when the workload declares an exit
            # status, that status must be observed from successor-owned task
            # state rather than assumed from the fixture.  A marker workload
            # declares no status and is not required to terminate.
            boot_task_physical = (entries["physical_load_base"] +
                                  entries["boot_task"] -
                                  entries["virtual_base"])
            exit_state_offset = task_exit_offset(
                pathlib.Path(args.entry_points).resolve().parent /
                "process-layout-lineage.json")
            exit_observation = task_exit_observation(
                monitor, boot_task_physical, exit_state_offset)
            if expected_oracle["declares_exit_status"]:
                # Polling on `terminated` is sound for the status read because
                # do_exit() stores exit_code (kernel/exit.c) before exit_notify()
                # sets exit_state, so an observed EXIT_ZOMBIE/EXIT_DEAD implies
                # the code beside it was already written.
                # The UART oracle and the task's termination share one bounded
                # workload budget; do not grant a second one.
                while (not exit_observation["terminated"] and
                       time.monotonic() < deadline):
                    time.sleep(0.01)
                    exit_observation = task_exit_observation(
                        monitor, boot_task_physical, exit_state_offset)
                require_declared_exit_status(
                    exit_observation, expected_oracle["exit_status"])
            busybox_samples = []
            try:
                for sample_index in range(3):
                    status_value = monitor.command("query-status")
                    if (not isinstance(status_value, dict) or
                            status_value.get("status") != "running"):
                        fail("successor did not survive BusyBox exit_group")
                    sample_flags = parse_flags(monitor.hmp(flag_command))
                    if sample_flags != [2, 2, 2, 2]:
                        fail("successor publication changed after BusyBox exec")
                    registers = parse_all_registers(
                        monitor.hmp("info registers -a"))
                    lanes = []
                    for cpu in range(4):
                        words = parse_memory_qwords(monitor.hmp(
                            "xp /36gx " +
                            f"{entries['portal_contexts_physical'][cpu]:#x}"))
                        if len(words) != 36:
                            fail("successor BusyBox IRQ context is incomplete")
                        lanes.append({
                            "cpu": cpu, "depth": words[9] & 0xffffffff,
                            "active": words[9] >> 32,
                            "executed_steps": words[18],
                            "portal_invocations": words[19],
                            "native_entry_portal": words[35],
                        })
                    busybox_samples.append({
                        "index": sample_index, "flags": sample_flags,
                        "cpus": registers, "lanes": lanes,
                    })
                    time.sleep(0.1)
            except (BrokenPipeError, ConnectionResetError):
                fail("successor did not survive BusyBox exit_group")
            timer_portal = entries["apic_timer_portal"]
            irq_observed = any(
                lane["native_entry_portal"] == timer_portal["index"] and
                lane["executed_steps"] > 0 and
                lane["portal_invocations"] > 0
                for sample in busybox_samples for lane in sample["lanes"])
            irq_recovered = any(
                lane["native_entry_portal"] == timer_portal["index"] and
                lane["executed_steps"] > 0 and
                lane["portal_invocations"] > 0 and
                lane["active"] == 0 and lane["depth"] == 0
                for sample in busybox_samples for lane in sample["lanes"])
            if not irq_observed or not irq_recovered:
                fail("successor BusyBox IRQ execution did not recover")
            # The launch may reach its oracle bytes through the successor's
            # own executor.  That is a real run, and it is not this claim: a
            # workload PASS names the upstream verifier/JIT programs the image
            # placed, so without an enterable one there is no PASS to write.
            if placed_natives is None:
                fail("successor workload entered no placed upstream JIT "
                     "native program")
            oracle = {
                "artifact_kind": "ebpfos-successor-workload-kvm-oracle",
                "format_version": 1, "business_oracle": "PASS",
                "scope": "successor-initramfs-workload",
                "workload_id": successor_workload["id"],
                "workload_fixture_sha256":
                    successor_workload["fixture_sha256"],
                # The exact provider set this result is about, and the
                # continuation boundaries its components carried.
                "provider_identities": providers,
                # The placed programs this result is about, bound to the
                # entry the image advertised for them.
                "placed_native_entry": placed_natives["entry"],
                "placed_native_function_count":
                    placed_natives["function_count"],
                "continuation_boundary_identities": [
                    boundary["identity"] for boundary in continuations],
                "continuation_boundary_count": len(continuations),
                "launch_state": launch_words[0],
                "exec_launch_result": launch_words[1],
                "uart_stdout": serial_text,
                # Observed from successor-owned task_struct.  A marker
                # workload declares no status, so its termination is reported
                # rather than required.
                "exit_status_declared":
                    expected_oracle["declares_exit_status"],
                "observed_exit_state": exit_observation["exit_state"],
                "observed_task_terminated": exit_observation["terminated"],
                "observed_exit_status": exit_observation["exit_status"],
                "declared_exit_status": expected_oracle["exit_status"],
                "vm_survived_after_workload_oracle": True,
                "publication_cpu_flags": [2, 2, 2, 2],
                "generic_irq_return_recovery": "PASS",
                "apic_timer_portal": timer_portal,
                # The epoch switch and the rollback counters are read from
                # the successor's own committed transaction state rather than
                # asserted out of scope.  Reporting the measured words keeps
                # the workload oracle honest about what this run did and did
                # not exercise: a workload that never replaced anything shows
                # zero commits, and that is a fact about the run, not a claim
                # about the mechanism.
                "replacement_transaction_observed": {
                    "epoch": transaction_words[3],
                    "acknowledged_epoch": transaction_words[22:26],
                    "source_calls": transaction_words[26:30],
                    "replacement_calls": transaction_words[30:34],
                    "commits": transaction_words[34],
                    "rollbacks": transaction_words[35],
                    "exact_rollback": transaction_words[36],
                },
                "different_digest_replacement": (
                    "OBSERVED" if transaction_words[34] else "NOT_EXERCISED"),
                "exact_transactional_rollback": (
                    "OBSERVED" if transaction_words[36] else "NOT_EXERCISED"),
                "samples": busybox_samples,
                "donor_entry_observations": 0, "native_fallback": 0,
                "execution_ready": 0,
            }
            (output / "workload-oracle.json").write_text(
                json.dumps(oracle, sort_keys=True, separators=(",", ":")) +
                "\n")
            print("EBPFOS_SELFHOST_SUCCESSOR_WORKLOAD_KVM_PASS "
                  f"workload={successor_workload['id']} "
                  "cpus=4 flags=2,2,2,2 initramfs_exec=PASS "
                  "uart_oracle=PASS exit_status_observed="
                  f"{exit_observation['exit_status']} "
                  "post_workload_survival=PASS "
                  "irq_recovery=PASS donor_entry_observations=0 "
                  "native_fallback=0 execution_ready=0")
            return 0
        if entries["application_state_bytes"] < 264:
            fail("successor application migration state ABI is incomplete")
        application_words = []
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            application_words = parse_memory_qwords(monitor.hmp(
                f"xp /33gx {entries['application_state_physical']:#x}"))
            if len(application_words) != 33:
                fail("successor application migration header is incomplete")
            if application_words[5] == 1:
                break
            time.sleep(0.01)
        else:
            fail("successor application did not enter ring3")
        page_count = application_words[3] & 0xffffffff
        donor_pid = application_words[3] >> 32
        donor_tgid = application_words[4] & 0xffffffff
        retired = application_words[4] >> 32
        page_capacity = application_words[2] >> 32
        allocator_consumed = application_words[27]
        allocator_pages = entries["application_page_arena_bytes"] // 4096
        if (application_words[0] != 0x454250464f534150 or
                application_words[1] != (264 << 32) | 1 or
                (application_words[2] & 0xffffffff) != 32 or
                page_capacity != entries["application_page_capacity"] or
                not page_count or page_count > page_capacity or
                not donor_pid or donor_pid != donor_tgid or retired != 1 or
                application_words[5] != 1 or not application_words[6] or
                not application_words[7] or not application_words[8] or
                application_words[9] or
                application_words[24] & 3 != 3 or
                application_words[25] & 3 != 3 or
                application_words[26] != page_count * 4096 or
                allocator_consumed < page_count or
                allocator_consumed > allocator_pages or
                application_words[28] < page_count or
                application_words[29] < page_count or
                application_words[28] != application_words[29] or
                not application_words[30]):
            fail("successor application migration header differs")
        page_words = parse_memory_qwords(monitor.hmp(
            f"xp /{page_count * 4}gx "
            f"{entries['application_state_physical'] + 264:#x}"))
        if len(page_words) != page_count * 4:
            fail("successor application page records are incomplete")
        application_pages = []
        seen_user = set()
        seen_physical = set()
        captured_rip = False
        captured_rsp = False
        arena_low = entries["application_page_arena_physical"]
        arena_high = arena_low + entries["application_page_arena_bytes"]
        for index in range(page_count):
            user, physical, flags, content_digest_low = \
                page_words[index * 4:(index + 1) * 4]
            if (not user or user & 4095 or physical & 4095 or
                    physical < arena_low or physical >= arena_high or
                    user in seen_user or physical in seen_physical or
                    not flags & 1 or flags & ~0xf or
                    not content_digest_low):
                fail("successor application page record differs")
            seen_user.add(user)
            seen_physical.add(physical)
            captured_rip |= user == application_words[6] & ~4095
            captured_rsp |= user == application_words[7] & ~4095
            application_pages.append({
                "user_address": user, "physical_address": physical,
                "flags": flags, "content_sha256_low": content_digest_low,
            })
        if not captured_rip or not captured_rsp:
            fail("successor application PC/SP pages were not migrated")
        application_oracle_words = []
        if args.application_oracle_address:
            oracle_record = next((value for value in application_pages
                                  if value["user_address"] <=
                                  args.application_oracle_address <
                                  value["user_address"] + 4096), None)
            oracle_offset = args.application_oracle_address & 4095
            if oracle_record is None or oracle_offset + 80 > 4096:
                fail("successor application oracle was not migrated")
            oracle_physical = (oracle_record["physical_address"] +
                               oracle_offset)
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline:
                application_oracle_words = parse_memory_qwords(
                    monitor.hmp(f"xp /10gx {oracle_physical:#x}"))
                if len(application_oracle_words) != 10:
                    fail("successor application oracle is incomplete")
                if application_oracle_words[3] >= 3:
                    break
                time.sleep(0.01)
            else:
                registers = parse_all_registers(
                    monitor.hmp("info registers -a"))
                cpu = 0
                current = registers[cpu]
                portal_words = parse_memory_qwords(monitor.hmp(
                    "xp /36gx " +
                    f"{entries['portal_contexts_physical'][cpu]:#x}"))
                persistent_physical = (entries["physical_load_base"] +
                                       entries["executor_contexts"][cpu] -
                                       entries["virtual_base"])
                persistent_words = parse_memory_qwords(monitor.hmp(
                    f"xp /36gx {persistent_physical:#x}"))
                if len(portal_words) != 36 or len(persistent_words) != 36:
                    fail("successor application stall context is incomplete")
                bpf_pc = portal_words[32] or persistent_words[32]
                in_ud_root = (entries["ud_root_entry"] <= current["rip"] <
                              entries["cpu_root_entry"])
                virtual = (current["rsp"] if in_ud_root else
                           (portal_words[33] or persistent_words[33] or
                            current["cr2"] or current["rip"]))
                physical = 0
                object_kind = "unmapped-root-reference"
                page = next((value for value in application_pages
                             if value["user_address"] <= virtual <
                             value["user_address"] + 4096), None)
                if page is not None:
                    physical = (page["physical_address"] + virtual -
                                page["user_address"])
                    object_kind = "successor-user-page"
                    monitor.hmp(f"xp /16gx {page['physical_address']:#x}")
                elif any(start <= virtual < end
                         for start, end in native_ranges):
                    physical = (entries["physical_load_base"] + virtual -
                                entries["virtual_base"])
                    object_kind = "successor-native-code"
                elif entries["virtual_base"] <= virtual < \
                        entries["application_page_arena"] + \
                        entries["application_page_arena_bytes"]:
                    physical = (entries["physical_load_base"] + virtual -
                                entries["virtual_base"])
                    object_kind = "successor-runtime-object"
                elif virtual < 0x0000800000000000:
                    object_kind = "missing-user-page"
                root = "cpu-root"
                if in_ud_root:
                    root = "native-to-bpf-ud-root"
                    for owner_cpu, (lows, highs) in enumerate(zip(
                            entries["cpu_ist_stack_lows"],
                            entries["cpu_ist_stack_highs"])):
                        for ist, (low, high) in enumerate(
                                zip(lows, highs), 1):
                            if low <= virtual < high:
                                object_kind = f"successor-cpu{owner_cpu}-ist{ist}"
                elif current["cpl"] == 3:
                    root = "application-ring3"
                elif entries["application_resume"] <= current["rip"] < \
                        entries["application_resume"] + 256:
                    root = "application-resume"
                elif entries["lstar"] <= current["rip"] < \
                        entries["lstar"] + 4096:
                    root = "syscall-lstar"
                portal = (portal_words[35] if in_ud_root else 0) or \
                    portal_words[20] or persistent_words[20]
                diagnostic = {
                    "cpu": cpu, "epoch": transaction_words[3],
                    "bpf_pc": bpf_pc, "native_pc": current["rip"],
                    "virtual_address": virtual,
                    "physical_address": physical, "root": root,
                    "portal": portal, "object_kind": object_kind,
                    "cr2": current["cr2"], "cpl": current["cpl"],
                    "user_fs_base": application_words[31],
                    "user_gs_base": application_words[32],
                    "oracle": application_oracle_words,
                }
                (output / "application-stall.json").write_text(
                    json.dumps(diagnostic, sort_keys=True, indent=2) + "\n")
                fail("successor application stalled tuple=" +
                     f"cpu:{cpu},epoch:{transaction_words[3]}," +
                     f"bpf_pc:{bpf_pc:#x},native_pc:{current['rip']:#x}," +
                     f"virtual:{virtual:#x},physical:{physical:#x}," +
                     f"root:{root},portal:{portal:#x}," +
                     f"object_kind:{object_kind}; oracle=" +
                     ",".join(f"{value:#x}" for value in
                              application_oracle_words))

            def signed(value: int) -> int:
                return value - (1 << 64) if value & (1 << 63) else value

            if (application_oracle_words[0] != 0x454250464f53414f or
                    application_oracle_words[1] != 1 or
                    application_oracle_words[2] != 1 or
                    signed(application_oracle_words[4]) != donor_pid or
                    signed(application_oracle_words[5]) != len(
                        "EBPFOS_ALIVE\n") or
                    application_oracle_words[6] < 3 or
                    application_oracle_words[7] !=
                        application_oracle_words[3] or
                    application_oracle_words[8] <
                        application_oracle_words[3] * 2 or
                    application_oracle_words[9] !=
                        application_oracle_words[3]):
                fail("successor application syscall oracle differs: " +
                     ",".join(f"{value:#x}" for value in
                              application_oracle_words))
        for sample_index in range(args.samples):
            status = monitor.command("query-status")
            if not isinstance(status, dict) or status.get("status") != "running":
                fail("VM is not running after publication")
            flags = parse_flags(monitor.hmp(flag_command))
            if flags != [2, 2, 2, 2]:
                fail("successor publication flags changed during sampling")
            cpus = []
            lanes = []
            transaction_lanes = []
            all_registers = parse_all_registers(
                monitor.hmp("info registers -a"))
            for cpu, registers in enumerate(all_registers):
                in_halt = any(start <= registers["rip"] < end
                              for start, end in halt_ranges)
                common_invalid = (registers["cpu"] != cpu or
                        registers["cr3"] != entries["cr3"] or
                        registers["idtr"] != entries["idt"] or
                        registers["idtr_limit"] != 4095)
                kernel_invalid = (
                    registers["rsp"] < entries["cpu_stack_lows"][cpu] or
                    registers["rsp"] > entries["cpu_stack_tops"][cpu] or
                    not any(start <= registers["rip"] < end
                            for start, end in native_ranges) or
                    (registers["hlt"] != 0 and not in_halt))
                user_invalid = (
                    not any(value["user_address"] <= registers["rip"] <
                            value["user_address"] + 4096 and
                            value["flags"] & 4 for value in application_pages) or
                    not any(value["user_address"] <= registers["rsp"] <
                            value["user_address"] + 4096 and
                            value["flags"] & 2 for value in application_pages) or
                    registers["hlt"] != 0)
                if (common_invalid or
                        (cpu == 0 and registers["cpl"] == 3 and user_invalid) or
                        (registers["cpl"] == 0 and kernel_invalid) or
                        registers["cpl"] not in ((0, 3) if cpu == 0 else (0,))):
                    fail(f"CPU {cpu} is outside successor native authority")
                cpus.append(registers)
                portal_words = parse_memory_qwords(monitor.hmp(
                    "xp /36gx " +
                    f"{entries['portal_contexts_physical'][cpu]:#x}"))
                persistent_physical = (entries["physical_load_base"] +
                                       entries["executor_contexts"][cpu] -
                                       entries["virtual_base"])
                persistent_words = parse_memory_qwords(
                    monitor.hmp(f"xp /36gx {persistent_physical:#x}"))
                if len(portal_words) != 36 or len(persistent_words) != 36:
                    fail("successor executor context sample is incomplete")
                lanes.append({
                    "cpu": cpu,
                    "portal": {
                        "depth": portal_words[9] & 0xffffffff,
                        "active": portal_words[9] >> 32,
                        "executed_steps": portal_words[18],
                        "portal_invocations": portal_words[19],
                        "last_portal": portal_words[20],
                        "native_entry_portal": portal_words[35],
                    },
                    "persistent": {
                        "depth": persistent_words[9] & 0xffffffff,
                        "active": persistent_words[9] >> 32,
                        "executed_steps": persistent_words[18],
                        "portal_invocations": persistent_words[19],
                        "last_portal": persistent_words[20],
                    },
                })
                transaction_words_context = parse_memory_qwords(monitor.hmp(
                    "xp /36gx " +
                    f"{entries['transaction_contexts_physical'][cpu]:#x}"))
                if len(transaction_words_context) != 36:
                    fail("successor transaction context sample is incomplete")
                transaction_lanes.append({
                    "cpu": cpu,
                    "depth": transaction_words_context[9] & 0xffffffff,
                    "active": transaction_words_context[9] >> 32,
                    "executed_steps": transaction_words_context[18],
                })
            samples.append({"index": sample_index, "flags": flags,
                            "status": status["status"], "cpus": cpus,
                            "lanes": lanes,
                            "transaction_lanes": transaction_lanes})
            time.sleep(0.1)
        first_steps = sum(
            lane[which]["executed_steps"]
            for lane in samples[0]["lanes"]
            for which in ("portal", "persistent"))
        last_steps = sum(
            lane[which]["executed_steps"]
            for lane in samples[-1]["lanes"]
            for which in ("portal", "persistent"))
        timer_portal = entries["apic_timer_portal"]
        if (timer_portal.get("donor_resource") is not False or
                timer_portal.get("native_fallback") != 0 or
                not isinstance(timer_portal.get("index"), int) or
                not timer_portal.get("root_descriptor_id") or
                not timer_portal.get("portal_identity") or
                not timer_portal.get("component_identity")):
            fail("successor APIC timer portal identity is incomplete")
        irq_observed = any(
            lane["portal"]["native_entry_portal"] == timer_portal["index"] and
            lane["portal"]["executed_steps"] > 0 and
            lane["portal"]["portal_invocations"] > 0
            for sample in samples for lane in sample["lanes"])
        irq_recovered = any(
            lane["portal"]["native_entry_portal"] == timer_portal["index"] and
            lane["portal"]["executed_steps"] > 0 and
            lane["portal"]["portal_invocations"] > 0 and
            lane["portal"]["active"] == 0 and
            lane["portal"]["depth"] == 0
            for sample in samples for lane in sample["lanes"])
        if last_steps <= first_steps or not irq_observed or not irq_recovered:
            fail("successor IRQ execution did not advance and recover")
        oracle = {
            "artifact_kind": "ebpfos-successor-publication-kvm-oracle",
            "format_version": 1,
            # This run published and sustained execution; it ran no workload.
            # A publication result is not a workload result, so the business
            # oracle reports what was executed rather than inheriting the
            # publication verdict.  --expect-successor-workload produces the
            # workload oracle, and only that path may claim PASS here.
            "business_oracle": "NOT_EXECUTED",
            "workload_oracle": "NOT_EXECUTED",
            # Stated on every run: a publication that placed no enterable
            # native program could never have produced a workload result.
            "placed_native_entry": (
                placed_natives["entry"] if placed_natives else None),
            "placed_native_function_count": (
                placed_natives["function_count"] if placed_natives else 0),
            "scope": "sustained-compiled-idle-irq-successor-publication",
            "root_publication": "FOUR_CPU_SUCCESSOR_OWNED",
            "canonical_post_publication_execution": "PERSISTENT_EXECUTOR_PASS",
            "generic_irq_return_recovery": "PASS",
            "apic_timer_portal": timer_portal,
            # Read from the successor's own committed transaction state,
            # exactly as the counters reported below it.  Asserting these out
            # of scope said nothing about the run; reporting what the epoch
            # and rollback words actually hold says what it exercised.
            "different_digest_replacement": (
                "OBSERVED" if transaction_words[34] else "NOT_EXERCISED"),
            "exact_transactional_rollback": (
                "OBSERVED" if transaction_words[36] else "NOT_EXERCISED"),
            "replacement_transaction": {
                "source_identity": replacement["source_identity"],
                "source_digest": replacement["source_digest"],
                "replacement_identity": replacement["id"],
                "replacement_digest": replacement["replacement_digest"],
                "epoch": transaction_words[3],
                "acknowledged_epoch": transaction_words[22:26],
                "source_calls": transaction_words[26:30],
                "replacement_calls": transaction_words[30:34],
                "commits": transaction_words[34],
                "rollbacks": transaction_words[35],
                "exact_rollback": transaction_words[36],
            },
            "application_migration": {
                "state": "SUCCESSOR_OWNED",
                "donor_pid": donor_pid,
                "donor_tgid": donor_tgid,
                "user_rip": application_words[6],
                "user_rsp": application_words[7],
                "page_count": page_count,
                "copied_bytes": application_words[26],
                "allocator_pages_consumed": allocator_consumed,
                "pages": application_pages,
                "donor_pages_poisoned": application_words[28],
                "donor_pages_reclaimed": application_words[29],
                "donor_fault_address": application_words[30],
            },
            "application_oracle": application_oracle_words,
            "successor_execution_steps_advanced": last_steps - first_steps,
            "verified_halt_koperations": entries["halt_koperations"],
            "publication_cpu_flags": [2, 2, 2, 2],
            "application_syscall_oracle": (
                "PASS" if args.application_oracle_address else "NOT_EXECUTED"),
            "donor_entry_observations": 0,
            "native_fallback": 0,
            "execution_ready": 0,
        }
        (output / "publication-oracle.json").write_text(
            json.dumps(oracle, sort_keys=True, separators=(",", ":")) + "\n")
        application_oracle = ("PASS" if args.application_oracle_address
                              else "NOT_EXECUTED")
        print("EBPFOS_SELFHOST_SUCCESSOR_PUBLICATION_KVM_PASS "
              f"samples={args.samples} cpus=4 flags=2,2,2,2 "
              "sustained_idle_irq=PASS generic_irq_recovery=PASS "
              f"minimal_getpid_write_uart={application_oracle} "
              "irq_continuity=PASS "
              "donor_entry_observations=0 "
              "native_fallback=0 execution_ready=0")
        return 0
    finally:
        try:
            monitor.command("quit")
        except (BrokenPipeError, ConnectionResetError, SystemExit):
            pass
        monitor.close()
        raw.close()


if __name__ == "__main__":
    raise SystemExit(main())
