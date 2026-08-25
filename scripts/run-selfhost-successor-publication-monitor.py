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
    required = ("cr3", "idt", "cpu_root_entry", "cpu_stack_tops",
                "publication_cpu_flags_physical")
    if any(name not in entries for name in required):
        fail("runtime entry points are incomplete")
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
            fail("publication was not armed")
        flag_command = f"xp /4gx {entries['publication_cpu_flags_physical']:#x}"
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            flags = parse_flags(monitor.hmp(flag_command))
            if flags == [2, 2, 2, 2]:
                break
            if any(value not in (0, 1, 2) for value in flags):
                fail(f"successor root reported failure flags: {flags}")
            time.sleep(0.01)
        else:
            fail("canonical post-publication execution did not complete")
        for sample_index in range(args.samples):
            status = monitor.command("query-status")
            if not isinstance(status, dict) or status.get("status") != "running":
                fail("VM is not running after publication")
            flags = parse_flags(monitor.hmp(flag_command))
            if flags != [2, 2, 2, 2]:
                fail("successor publication flags changed during sampling")
            cpus = []
            all_registers = parse_all_registers(
                monitor.hmp("info registers -a"))
            for cpu, registers in enumerate(all_registers):
                if (registers["cpu"] != cpu or registers["rdi"] != cpu or
                        registers["cr3"] != entries["cr3"] or
                        registers["idtr"] != entries["idt"] or
                        registers["idtr_limit"] != 4095 or
                        registers["rsp"] != entries["cpu_stack_tops"][cpu] or
                        registers["rip"] < entries["cpu_root_entry"] or
                        registers["rip"] >= entries["cpu_root_entry"] + 4096 or
                        registers["hlt"] != 1):
                    fail(f"CPU {cpu} is outside the successor root")
                cpus.append(registers)
            samples.append({"index": sample_index, "flags": flags,
                            "status": status["status"], "cpus": cpus})
            time.sleep(0.1)
        oracle = {
            "artifact_kind": "ebpfos-successor-publication-kvm-oracle",
            "format_version": 1,
            "business_oracle": "PASS",
            "scope": "bounded-compiled-cpu-root-publication",
            "root_publication": "FOUR_CPU_SUCCESSOR_OWNED",
            "canonical_post_publication_execution": "PASS",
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
              "donor_entry_observations=0 native_fallback=0 execution_ready=0")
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
