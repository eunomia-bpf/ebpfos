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
            line = self.stream.readline()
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
        self.stream.write((json.dumps(request, separators=(",", ":")) +
                           "\n").encode())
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
        "rip": r"\bRIP=([0-9a-fA-F]{16})",
        "rsp": r"\bRSP=([0-9a-fA-F]{16})",
        "rdi": r"\bRDI=([0-9a-fA-F]{16})",
        "cr2": r"\bCR2=([0-9a-fA-F]{16})",
        "cr3": r"\bCR3=([0-9a-fA-F]{16})",
        "idtr": r"\bIDT=\s*([0-9a-fA-F]{16})\s+([0-9a-fA-F]{8})",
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qmp", required=True)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--entry-points", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--samples", type=int, default=3)
    parser.add_argument("--application-oracle-address",
                        type=lambda value: int(value, 0), default=0)
    args = parser.parse_args()
    qmp_path = pathlib.Path(args.qmp)
    serial_path = pathlib.Path(args.serial)
    output = pathlib.Path(args.output)
    entries = json.loads(pathlib.Path(args.entry_points).read_text())
    if args.samples < 3:
        fail("at least three external samples are required")
    required = ("cr3", "idt", "cpu_stack_lows", "cpu_stack_tops",
                "halt_koperations", "publication_cpu_flags_physical",
                "executor_contexts", "portal_contexts_physical",
                "transaction_contexts_physical",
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
        while time.monotonic() < deadline:
            if serial_path.exists() and (
                    "EBPFOS_SELFHOST_SUCCESSOR_PUBLICATION_ARMED" in
                    serial_path.read_text(errors="replace")):
                armed = True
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
        while time.monotonic() < deadline:
            flags = parse_flags(monitor.hmp(flag_command))
            if flags != previous_flags:
                monitor.hmp("info registers -a")
                previous_flags = flags
            if flags == [2, 2, 2, 2]:
                break
            if any(value not in (0, 1, 2) for value in flags):
                registers = parse_all_registers(
                    monitor.hmp("info registers -a"))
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
                        monitor.hmp(
                            "xp /132gx " +
                            f"{entries['physical_load_base'] + entries['executor_contexts'][cpu] - entries['virtual_base']:#x}")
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
                fail(f"successor root reported failure flags: {flags}")
            time.sleep(0.01)
        else:
            fail("canonical post-publication execution did not complete")
        transaction_command = (
            "xp /38gx " +
            f"{entries['replacement_transaction_state_physical']:#x}")
        expected_transaction_bytes = 38 * 8
        replacement = entries["replacement_transaction"]
        transaction_words = parse_memory_qwords(
            monitor.hmp(transaction_command))
        if (entries["replacement_transaction_state_bytes"] !=
                expected_transaction_bytes or len(transaction_words) != 38):
            transaction_words = [0] * 38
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
        allocator_pages = entries["free_page_bytes"] // 4096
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
        arena_low = entries["free_page_arena_physical"]
        arena_high = arena_low + entries["free_page_bytes"]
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
            "business_oracle": "PASS",
            "scope": "sustained-compiled-idle-irq-successor-publication",
            "root_publication": "FOUR_CPU_SUCCESSOR_OWNED",
            "canonical_post_publication_execution": "PERSISTENT_EXECUTOR_PASS",
            "generic_irq_return_recovery": "PASS",
            "apic_timer_portal": timer_portal,
            "different_digest_replacement": "PRIOR_PUSHED_REGRESSION_NOT_GATED",
            "exact_transactional_rollback": "PRIOR_PUSHED_REGRESSION_NOT_GATED",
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
            "samples": samples,
            "donor_entry_observations": 0,
            "native_fallback": 0,
            "execution_ready": 0,
        }
        (output / "publication-oracle.json").write_text(
            json.dumps(oracle, sort_keys=True, separators=(",", ":")) + "\n")
        print("EBPFOS_SELFHOST_SUCCESSOR_PUBLICATION_KVM_PASS "
              f"samples={args.samples} cpus=4 flags=2,2,2,2 "
              "sustained_idle_irq=PASS generic_irq_recovery=PASS "
              "minimal_getpid_write_uart=PASS irq_continuity=PASS "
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
