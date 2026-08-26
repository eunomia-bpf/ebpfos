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
        "cr3": r"\bCR3=([0-9a-fA-F]{16})",
        "idtr": r"\bIDT=\s*([0-9a-fA-F]{16})\s+([0-9a-fA-F]{8})",
        "hlt": r"\bHLT=(\d+)",
    }
    result = {}
    for name, pattern in patterns.items():
        match = re.search(pattern, text)
        if not match:
            fail(f"register sample lacks {name}")
        result[name] = int(match.group(1), 16 if name != "hlt" else 10)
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
                "physical_load_base", "virtual_base",
                "native_execution_ranges")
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
        if entries["replacement_transaction_state_bytes"] != \
                expected_transaction_bytes:
            fail("successor replacement transaction ABI differs")
        replacement = entries["replacement_transaction"]

        def digest_words(value: str) -> list[int]:
            raw = bytes.fromhex(value.removeprefix("sha256:"))
            if len(raw) != 32:
                fail("successor replacement digest is malformed")
            return [int.from_bytes(raw[index:index + 8], "little")
                    for index in range(0, 32, 8)]

        source_digest = digest_words(replacement["source_digest"])
        replacement_digest = digest_words(replacement["replacement_digest"])
        if source_digest == replacement_digest:
            fail("successor replacement digests do not differ")
        deadline = time.monotonic() + 120
        transaction_words = []
        while time.monotonic() < deadline:
            transaction_words = parse_memory_qwords(
                monitor.hmp(transaction_command))
            if len(transaction_words) != 38:
                fail("successor replacement transaction sample is incomplete")
            if transaction_words[37]:
                fail("successor replacement transaction reported failure")
            if transaction_words[2] == 4:
                break
            time.sleep(0.01)
        else:
            fail("successor replacement transaction did not roll back")
        if (transaction_words[0] != 0x454250464f535458 or
                transaction_words[1] != 1 or
                transaction_words[3] != 3 or
                transaction_words[4] != replacement["source_address"] or
                transaction_words[5] != replacement["source_address"] or
                transaction_words[6] != replacement["replacement_address"] or
                transaction_words[7:11] != source_digest or
                transaction_words[11:15] != replacement_digest or
                transaction_words[15] != replacement["source_address"] or
                transaction_words[16:20] != source_digest or
                transaction_words[20] != transaction_words[21] or
                transaction_words[22:26] != [3, 3, 3, 3] or
                any(not value for value in transaction_words[26:30]) or
                any(not value for value in transaction_words[30:34]) or
                transaction_words[34:37] != [1, 1, 1]):
            fail("successor replacement rollback state is not exact")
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
                if (registers["cpu"] != cpu or
                        registers["cr3"] != entries["cr3"] or
                        registers["idtr"] != entries["idt"] or
                        registers["idtr_limit"] != 4095 or
                        registers["rsp"] < entries["cpu_stack_lows"][cpu] or
                        registers["rsp"] > entries["cpu_stack_tops"][cpu] or
                        not any(start <= registers["rip"] < end
                                for start, end in native_ranges) or
                        (registers["hlt"] != 0 and not in_halt)):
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
        irq_observed = any(
            lane["portal"]["native_entry_portal"] > 0 and
            lane["portal"]["portal_invocations"] > 0
            for sample in samples for lane in sample["lanes"])
        irq_recovered = any(
            all(lane["portal"]["active"] == 0 and
                lane["portal"]["depth"] == 0 for lane in sample["lanes"])
            for sample in samples)
        if last_steps <= first_steps or not irq_observed or not irq_recovered:
            fail("successor IRQ execution did not advance and recover")
        if any(not lane["executed_steps"]
               for sample in samples for lane in sample["transaction_lanes"]):
            fail("successor replacement components did not execute on all CPUs")
        oracle = {
            "artifact_kind": "ebpfos-successor-publication-kvm-oracle",
            "format_version": 1,
            "business_oracle": "PASS",
            "scope": "sustained-compiled-idle-irq-successor-publication",
            "root_publication": "FOUR_CPU_SUCCESSOR_OWNED",
            "canonical_post_publication_execution": "PERSISTENT_EXECUTOR_PASS",
            "generic_irq_return_recovery": "PASS",
            "different_digest_replacement": "A_TO_B_PASS",
            "exact_transactional_rollback": "PASS",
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
              "different_digest_a_to_b=PASS exact_rollback=PASS "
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
