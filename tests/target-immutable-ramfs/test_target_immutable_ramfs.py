#!/usr/bin/env python3
"""Focused tests for the successor immutable ramfs artifact generator."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
from typing import Any


ROOT = pathlib.Path(__file__).resolve().parents[2]
FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"
HOST_BUSYBOX = pathlib.Path(os.environ.get(
    "EBPFOS_TEST_BUSYBOX", "/usr/bin/busybox")).resolve()
CHROOT = pathlib.Path(os.environ.get(
    "EBPFOS_TEST_CHROOT",
    shutil.which("chroot") or "/usr/sbin/chroot")).resolve()
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tools/component-gen"))
SPEC = importlib.util.spec_from_file_location(
    "target_immutable_ramfs",
    ROOT / "tools/component-gen/target_immutable_ramfs.py")
assert SPEC is not None and SPEC.loader is not None
RAMFS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RAMFS)
MONITOR_SPEC = importlib.util.spec_from_file_location(
    "run_selfhost_successor_publication_monitor",
    ROOT / "scripts/run-selfhost-successor-publication-monitor.py")
assert MONITOR_SPEC is not None and MONITOR_SPEC.loader is not None
MONITOR = importlib.util.module_from_spec(MONITOR_SPEC)
MONITOR_SPEC.loader.exec_module(MONITOR)

import target_successor_runtime as RUNTIME  # noqa: E402


def canonical(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode(
        "ascii")


def sha256(value: bytes) -> str:
    return "sha256:" + hashlib.sha256(value).hexdigest()


def decode_newc(raw: bytes) -> list[dict[str, object]]:
    values = []
    offset = 0
    while True:
        assert raw[offset:offset + 6] == b"070701"
        fields = [int(raw[offset + 6 + index * 8:
                          offset + 14 + index * 8], 16)
                  for index in range(13)]
        offset += 110
        name_size = fields[11]
        assert name_size > 0 and raw[offset + name_size - 1] == 0
        name = raw[offset:offset + name_size - 1].decode("utf-8")
        offset += name_size
        offset = (offset + 3) & -4
        data = raw[offset:offset + fields[6]]
        assert len(data) == fields[6]
        offset += fields[6]
        offset = (offset + 3) & -4
        values.append({
            "inode": fields[0], "mode": fields[1], "links": fields[4],
            "name": name, "data": data,
        })
        if name == "TRAILER!!!":
            assert offset == len(raw)
            return values


def decode_pointer_vector(raw: bytes, address: int, base: int) -> list[int]:
    offset = address - base
    values = []
    while True:
        value = int.from_bytes(raw[offset:offset + 8], "little")
        offset += 8
        if value == 0:
            return values
        values.append(value)


def decode_cstring(raw: bytes, address: int, base: int) -> str:
    offset = address - base
    end = raw.index(0, offset)
    return raw[offset:end].decode("utf-8")


def write_input(directory: pathlib.Path, files: list[dict[str, object]]) -> pathlib.Path:
    path = directory / "ramfs-input.json"
    path.write_bytes(canonical({
        "artifact_kind": "ebpfos-immutable-ramfs-input",
        "files": files,
        "format_version": 1,
    }))
    return path


def build(input_path: pathlib.Path, output: pathlib.Path) -> dict[str, object]:
    return RAMFS.generate(argparse.Namespace(input=str(input_path), output=str(output)))


def expect_failure(input_path: pathlib.Path, output: pathlib.Path) -> None:
    try:
        build(input_path, output)
    except (RAMFS.RamfsError, RAMFS.source_component.SourceComponentError):
        assert not output.exists()
        return
    raise AssertionError("invalid immutable ramfs input was accepted")


def extract_newc(newc: bytes, destination: pathlib.Path) -> pathlib.Path:
    """Materialize a decoded newc archive, creating real hardlinks."""
    root = destination / "root"
    root.mkdir(parents=True)
    inodes: dict[int, pathlib.Path] = {}
    for entry in decode_newc(newc):
        name = entry["name"]
        if name == "TRAILER!!!":
            break
        target = root / ("." if name == "." else name)
        mode = entry["mode"]
        if mode & 0o170000 == 0o040000:
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if entry["inode"] in inodes and not entry["data"]:
            os.link(inodes[entry["inode"]], target)
            continue
        target.write_bytes(entry["data"])
        os.chmod(target, mode & 0o7777)
        inodes[entry["inode"]] = target
    return root


def run_busybox_oracle(workload: dict[str, object], root: pathlib.Path) -> None:
    """Run one declared workload against the archive's own root filesystem.

    PATH points at the extracted /bin, so an applet that the archive does not
    expose as its own path fails here exactly as it would in the successor.
    """
    execution = workload["exec"]
    oracle = workload["oracle"]
    assert isinstance(execution, dict) and isinstance(oracle, dict)
    environment = {item.split("=", 1)[0]: item.split("=", 1)[1]
                   for item in execution["env"]}
    busybox = root / "bin/busybox"
    assert busybox.is_file() and os.access(busybox, os.X_OK)
    argv = execution["argv"]
    command = [str(CHROOT), str(root), execution["path"]] + list(argv[1:])
    # Enter the archive root so absolute paths such as /hello and the
    # declared PATH=/bin resolve exactly as they do in the successor.

    result = subprocess.run(command, env=environment, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert result.returncode == oracle["exit_status"], workload["id"]
    assert result.stdout == oracle["stdout"], workload["id"]
    assert result.stderr == oracle["stderr"], workload["id"]


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="ebpfos-immutable-ramfs-test-") as raw:
        temporary = pathlib.Path(raw)
        hello_data = (FIXTURES / "hello").read_bytes()
        assert hello_data == b"EBPFOS_FILE_OK\n"
        assert len(hello_data) == 15
        inittab_data = (FIXTURES / "inittab").read_bytes()
        rc_data = (FIXTURES / "rcS").read_bytes()
        assert inittab_data == b"::sysinit:/etc/init.d/rcS\n"
        assert rc_data == (
            b"#!/bin/busybox sh\nset -eu\necho EBPFOS_INIT_OK\n")
        for name in ("hello", "inittab", "rcS", "ramfs-input.json"):
            shutil.copyfile(FIXTURES / name, temporary / name)
        assert HOST_BUSYBOX.is_file() and os.access(HOST_BUSYBOX, os.X_OK)
        busybox_data = HOST_BUSYBOX.read_bytes()
        assert busybox_data.startswith(b"\x7fELF")
        (temporary / "busybox").write_bytes(busybox_data)
        input_path = temporary / "ramfs-input.json"
        assert input_path.read_bytes() == canonical(json.loads(input_path.read_bytes()))
        first = temporary / "first"
        second = temporary / "second"
        manifest = build(input_path, first)
        build(input_path, second)
        cli_output = temporary / "cli"
        environment = os.environ.copy()
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        environment["TMPDIR"] = raw
        result = subprocess.run([
            sys.executable,
            str(ROOT / "tools/component-gen/target_immutable_ramfs.py"),
            "--input", str(input_path),
            "--output", str(cli_output),
        ], cwd=ROOT, env=environment, check=True, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert result.stdout == (
            "TARGET_IMMUTABLE_RAMFS_PASS files=%d bytes=%d "
            "donor_resource=false native_fallback=0\n" %
            (manifest["counts"]["files"], manifest["counts"]["data_bytes"]))
        assert result.stderr == ""

        assert manifest["artifact_kind"] == "ebpfos-target-immutable-ramfs"
        # /bin/cat, /bin/sh, /bin/wc and /init all name byte-identical
        # executable content, so the immutable image stores one BusyBox
        # extent and every alias shares it.
        assert manifest["counts"] == {
            "data_bytes": len(busybox_data) + len(hello_data) +
                          len(inittab_data) + len(rc_data),
            "directories": 4,
            "donor_resources": 0,
            "entries": 13,
            "files": 9,
            "native_fallback": 0,
            "unknown": 0,
        }
        assert manifest["boundary"]["donor_resource"] is False
        assert manifest["boundary"]["directories"] == "explicit"
        assert manifest["boundary"]["directory_mode"] == 0o555
        assert manifest["boundary"]["native_fallback"] == 0
        assert manifest["successor_ownership_complete"] is True
        for name in ("immutable-ramfs.bin", "immutable-ramfs.ndjson",
                     "immutable-ramfs.manifest.json"):
            assert (first / name).read_bytes() == (second / name).read_bytes()
            assert (first / name).read_bytes() == (cli_output / name).read_bytes()

        records = [json.loads(line) for line in
                   (first / "immutable-ramfs.ndjson").read_text().splitlines()]
        assert [value["path"] for value in records] == [
            "/", "/bin", "/bin/busybox", "/bin/cat", "/bin/echo",
            "/bin/sh", "/bin/wc",
            "/etc", "/etc/init.d", "/etc/init.d/rcS", "/etc/inittab",
            "/hello", "/init"]
        directory_records = [value for value in records
                             if value["kind"] == "directory"]
        regular_records = [value for value in records if value["kind"] == "regular"]
        assert [(value["path"], value["mode"]) for value in directory_records] == [
            ("/", 0o555), ("/bin", 0o555), ("/etc", 0o555),
            ("/etc/init.d", 0o555)]
        assert all(set(value) == {
            "donor_resource", "id", "immutable", "kind", "mode",
            "native_fallback", "owner", "path", "path_identity",
        } for value in directory_records)
        image = (first / "immutable-ramfs.bin").read_bytes()
        expected = {
            "/bin/busybox": (busybox_data, 0o555),
            "/etc/init.d/rcS": (rc_data, 0o555),
            "/etc/inittab": (inittab_data, 0o444),
            "/hello": (b"EBPFOS_FILE_OK\n", 0o444),
            "/init": (busybox_data, 0o555),
        }
        for record in regular_records:
            data, mode = expected.get(record["path"], (busybox_data, 0o555))
            begin = record["image_offset"]
            end = begin + record["size"]
            assert begin % 8 == 0
            assert image[begin:end] == data
            assert record["size"] == len(data)
            assert record["mode"] == mode
            assert record["content_identity"] == sha256(data)
        # Each alt-name applet aliases the /bin/busybox extent byte-for-byte.
        busybox_extent = next(
            (value["image_offset"], value["size"])
            for value in regular_records if value["path"] == "/bin/busybox")
        for path in ("/bin/cat", "/bin/echo", "/bin/sh", "/bin/wc"):
            alias = next(value for value in regular_records
                         if value["path"] == path)
            assert (alias["image_offset"], alias["size"]) == busybox_extent
            assert alias["content_identity"] == sha256(busybox_data)
        for record in records:
            path_identity = sha256(
                b"ebpfos-immutable-ramfs-path-v1\0" +
                record["path"].encode("utf-8"))
            assert record["path_identity"] == path_identity
            identity_input = {
                "artifact_kind": "ebpfos-immutable-ramfs-directory"
                if record["kind"] == "directory"
                else "ebpfos-immutable-ramfs-regular-file",
                "format_version": 1,
                "mode": record["mode"],
                "path_identity": path_identity,
            }
            if record["kind"] == "regular":
                identity_input["content_identity"] = record["content_identity"]
            assert record["id"] == sha256(canonical(identity_input))
        assert all(value["owner"] == "successor-immutable-ramfs" and
                   value["donor_resource"] is False and
                   value["native_fallback"] == 0 and value["immutable"] is True
                   for value in records)
        sources = {
            "/bin/busybox": "busybox", "/etc/init.d/rcS": "rcS",
            "/etc/inittab": "inittab", "/hello": "hello", "/init": "busybox",
        }
        expected_files = []
        for record in regular_records:
            entry = {
                "content_identity": record["content_identity"],
                "mode": record["mode"],
                "path": record["path"],
                "path_identity": record["path_identity"],
                "source": sources.get(record["path"], "busybox"),
            }
            if record["path"] in ("/bin/cat", "/bin/echo", "/bin/sh", "/bin/wc"):
                entry["link"] = "/bin/busybox"
            expected_files.append(entry)
        assert manifest["files"] == expected_files
        assert manifest["inputs"]["descriptor_sha256"] == sha256(
            input_path.read_bytes())
        assert manifest["inputs"]["generator_sha256"] == sha256(
            (ROOT / "tools/component-gen/target_immutable_ramfs.py").read_bytes())
        for name, metadata in manifest["artifacts"].items():
            payload = (first / name).read_bytes()
            assert metadata["bytes"] == len(payload)
            assert metadata["sha256"] == sha256(payload)
        assert manifest["artifacts"]["immutable-ramfs.ndjson"]["records"] == 13

        newc, initramfs_lineage = RUNTIME.successor_immutable_initramfs(first)
        second_newc, second_lineage = RUNTIME.successor_immutable_initramfs(second)
        assert newc == second_newc
        assert initramfs_lineage == second_lineage
        newc_records = decode_newc(newc)
        assert [value["name"] for value in newc_records] == [
            ".", "bin", "bin/busybox", "bin/cat", "bin/echo", "bin/sh",
            "bin/wc", "etc",
            "etc/init.d", "etc/init.d/rcS", "etc/inittab", "hello", "init",
            "TRAILER!!!"]
        expected_newc = {
            ".": (0o040555, b""), "bin": (0o040555, b""),
            "bin/busybox": (0o100555, busybox_data),
            "etc": (0o040555, b""), "etc/init.d": (0o040555, b""),
            "etc/init.d/rcS": (0o100555, rc_data),
            "etc/inittab": (0o100444, inittab_data),
            "hello": (0o100444, hello_data),
            "TRAILER!!!": (0, b""),
        }
        # Byte-identical immutable executables are one link group: the first
        # path carries the bytes and every alias is a zero-length entry that
        # the compiled initramfs maybe_link() turns into a real hardlink.
        alias_names = ("bin/cat", "bin/echo", "bin/sh", "bin/wc", "init")
        for name in alias_names:
            expected_newc[name] = (0o100555, b"")
        assert all((value["mode"], value["data"]) == expected_newc[value["name"]]
                   for value in newc_records)
        by_name = {value["name"]: value for value in newc_records}
        busybox_inode = by_name["bin/busybox"]["inode"]
        group = ("bin/busybox",) + alias_names
        assert [by_name[name]["inode"] for name in group] == \
            [busybox_inode] * len(group)
        assert [by_name[name]["links"] for name in group] == \
            [len(group)] * len(group)
        assert [by_name[name]["data"] for name in alias_names] == [b""] * len(alias_names)
        assert {value["name"]: value["links"] for value in newc_records
                if value["mode"] & 0o170000 == 0o040000} == {
                    ".": 4, "bin": 2, "etc": 3, "etc/init.d": 2}
        assert initramfs_lineage["ramfs_manifest_sha256"] == sha256(
            (first / "immutable-ramfs.manifest.json").read_bytes())
        assert initramfs_lineage["ramfs_image_sha256"] == sha256(
            (first / "immutable-ramfs.bin").read_bytes())
        assert initramfs_lineage["ramfs_table_sha256"] == sha256(
            (first / "immutable-ramfs.ndjson").read_bytes())
        assert initramfs_lineage["archive_sha256"] == sha256(newc)
        assert initramfs_lineage["source_sha256"] == sha256(busybox_data)
        assert initramfs_lineage["donor_resource"] is False
        assert initramfs_lineage["native_fallback"] == 0

        workloads_path = FIXTURES / "workloads.json"
        workloads = json.loads(workloads_path.read_bytes())
        assert workloads_path.read_bytes() == canonical(workloads)
        assert workloads == {
            "artifact_kind": "ebpfos-successor-workload-fixtures",
            "format_version": 1,
            "requirements": {
                "busybox_applets": ["cat", "echo", "init", "sh", "wc"],
                "busybox_shell_applet_resolution": "PATH-applet-link",
                "ramfs_paths": [
                    "/bin/busybox", "/bin/cat", "/bin/echo", "/bin/sh",
                    "/bin/wc",
                    "/etc/init.d/rcS", "/etc/inittab", "/hello", "/init"],
            },
            "runtime_proof": False,
            "workloads": [
                {
                    "exec": {"argv": ["busybox", "echo", "EBPFOS"],
                             "env": ["PATH=/bin"], "path": "/bin/busybox"},
                    "id": "busybox-echo",
                    "oracle": {"exit_status": 0, "stderr": "",
                               "stdout": "EBPFOS\n"},
                },
                {
                    "exec": {"argv": ["busybox", "cat", "/hello"],
                             "env": ["PATH=/bin"], "path": "/bin/busybox"},
                    "id": "busybox-cat-hello",
                    "oracle": {"exit_status": 0, "stderr": "",
                               "stdout": "EBPFOS_FILE_OK\n"},
                },
                {
                    "exec": {"argv": ["busybox", "sh", "-c",
                                       "echo EBPFOS; cat /hello"],
                             "env": ["PATH=/bin"], "path": "/bin/busybox"},
                    "id": "busybox-sh-cat-hello",
                    "oracle": {"exit_status": 0, "stderr": "",
                               "stdout": "EBPFOS\nEBPFOS_FILE_OK\n"},
                },
                {
                    "exec": {"argv": ["busybox", "sh", "-c",
                                       "cat /hello | wc -c"],
                             "env": ["PATH=/bin"], "path": "/bin/busybox"},
                    "id": "busybox-sh-pipeline-wc-hello",
                    "oracle": {"exit_status": 0, "stderr": "",
                               "stdout": "15\n"},
                },
                {
                    "exec": {"argv": ["/etc/init.d/rcS"],
                             "env": ["PATH=/bin"], "path": "/etc/init.d/rcS"},
                    "id": "successor-busybox-init",
                    "oracle": {"exit_status": 0, "stderr": "",
                               "stdout": "EBPFOS_INIT_OK\n"},
                },
            ],
        }
        listed = subprocess.run(
            [str(HOST_BUSYBOX), "--list"], check=True, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert listed.stderr == ""
        assert set(workloads["requirements"]["busybox_applets"]).issubset(
            set(listed.stdout.splitlines()))
        pipeline = next(value for value in workloads["workloads"]
                        if value["id"] == "busybox-sh-pipeline-wc-hello")
        assert pipeline["oracle"]["stdout"] == f"{len(hello_data)}\n"
        archive_root = extract_newc(newc, temporary / "archive")
        for workload in workloads["workloads"]:
            selected = RUNTIME.successor_workload_fixture(
                workloads_path, workload["id"])
            assert selected["exec"] == workload["exec"]
            assert selected["oracle"] == workload["oracle"]
            assert selected["runtime_proof"] is False
            launch_base = 0x100000
            launch_raw, launch_lineage = RUNTIME.successor_launch_vector(
                selected, launch_base)
            assert launch_lineage["runtime_proof"] is False
            assert launch_lineage["oracle"] == workload["oracle"]
            # Every declared workload must be acceptable to the KVM monitor,
            # including the marker-oracle one; guarding this behind a stdout
            # check is what previously hid a monitor/consumer mismatch.
            observed_workload, observed_oracle = MONITOR.workload_oracle({
                "successor_workload": launch_lineage})
            assert observed_workload == launch_lineage
            expected_stdout = workload["oracle"].get("stdout")
            if expected_stdout is None:
                assert workload["oracle"]["marker"] == \
                    observed_oracle["stdout"]
                assert observed_oracle["declares_exit_status"] is False
            else:
                assert observed_oracle["stdout"] == expected_stdout
                assert observed_oracle["declares_exit_status"] is True
                assert observed_oracle["exit_status"] == \
                    workload["oracle"]["exit_status"]
                assert MONITOR.normalized_uart(
                    expected_stdout.replace(
                        "\n", "\r\n").encode()) == expected_stdout
                uart = expected_stdout.replace("\n", "\r\n").encode()
                assert MONITOR.exact_workload_uart(uart, expected_stdout)
                assert not MONITOR.exact_workload_uart(
                    b"unexpected\r\n" + uart, expected_stdout)
            assert decode_cstring(
                launch_raw, launch_lineage["path_address"], launch_base) == \
                workload["exec"]["path"]
            argv = decode_pointer_vector(
                launch_raw, launch_lineage["argv_address"], launch_base)
            envp = decode_pointer_vector(
                launch_raw, launch_lineage["envp_address"], launch_base)
            assert [decode_cstring(launch_raw, value, launch_base)
                    for value in argv] == workload["exec"]["argv"]
            assert [decode_cstring(launch_raw, value, launch_base)
                    for value in envp] == workload["exec"]["env"]
            run_busybox_oracle(workload, archive_root)

        # The exit-status observation must drive the real reader: a fake QMP
        # monitor returns the exact task word, so a wrong half-word, a wrong
        # shift, or an inverted termination test fails here rather than
        # passing unnoticed.
        class FakeMonitor:
            def __init__(self, word: int) -> None:
                self.word = word
                self.commands: list[str] = []

            def hmp(self, command: str) -> str:
                self.commands.append(command)
                return "0000000000000000: 0x%016x" % self.word

        def observation(exit_state: int, exit_code: int) -> dict:
            fake = FakeMonitor((exit_code << 32) | exit_state)
            result = MONITOR.task_exit_observation(fake, 0x1000, 928)
            assert fake.commands == [f"xp /1gx {0x1000 + 928:#x}"]
            return result

        # Live task: not terminated, no status recorded yet.
        live = observation(0, 0)
        assert live["terminated"] is False and live["exit_status"] == 0
        # do_exit(): EXIT_ZOMBIE with the syscall's status encoding.
        zombie = observation(0x20, (0 & 0xff) << 8)
        assert zombie["terminated"] is True and zombie["exit_status"] == 0
        assert zombie["exit_state"] == 0x20
        # A non-zero status must survive the shift exactly.
        for status in (1, 7, 127, 255):
            value = observation(0x20, (status & 0xff) << 8)
            assert value["terminated"] is True
            assert value["exit_status"] == status
            # The raw code is kept so a mismatch can be diagnosed.
            assert value["raw_exit_code"] == (status & 0xff) << 8
        # EXIT_DEAD alone is still termination.
        assert observation(0x10, 0)["terminated"] is True
        # An interrupted-but-live task must not be read as terminated.
        assert observation(0x01, 0)["terminated"] is False

        # A declared status must be required, and a mismatch refused.
        MONITOR.require_declared_exit_status(zombie, 0)
        for diagnostic, declared in ((live, 0), (zombie, 1), (zombie, 3)):
            try:
                MONITOR.require_declared_exit_status(diagnostic, declared)
            except SystemExit:
                pass
            else:
                raise AssertionError(
                    f"unobserved/mismatched exit was accepted: {diagnostic} "
                    f"declared={declared}")

        # The offsets come from the compiled layout lineage and must fail
        # closed for a layout that cannot justify one aligned 64-bit read.
        layout = temporary / "layout.json"
        layout.write_text(json.dumps({
            "task_struct": {"members": {
                "exit_state": {"offset": 928},
                "exit_code": {"offset": 932}}}}, sort_keys=True))
        assert MONITOR.task_exit_offset(layout) == 928
        for broken in (
                # exit_code not adjacent to exit_state
                {"exit_state": {"offset": 928}, "exit_code": {"offset": 936}},
                # unaligned 64-bit read
                {"exit_state": {"offset": 4}, "exit_code": {"offset": 8}},
                # a missing member must fail closed
                {"exit_state": {"offset": 928}},
                # non-integer offset
                {"exit_state": {"offset": "928"}, "exit_code": {"offset": 932}}):
            bad = temporary / "layout-bad.json"
            bad.write_text(json.dumps(
                {"task_struct": {"members": broken}}, sort_keys=True))
            try:
                MONITOR.task_exit_offset(bad)
            except SystemExit:
                pass
            else:
                raise AssertionError(
                    f"unjustified task layout was accepted: {broken}")

        adapter = (ROOT / "tools/component-gen/target-successor-linux-console-adapter.ll").read_text()
        assert "c\"/bin/busybox\\00\"" not in adapter
        for name in (RUNTIME.LAUNCH_PATH_SYMBOL, RUNTIME.LAUNCH_ARGV_SYMBOL,
                     RUNTIME.LAUNCH_ENVP_SYMBOL):
            assert f"@{name} = global ptr null" in adapter
            assert f"load ptr, ptr @{name}" in adapter

        # Every declared workload must be executable by the launch adapter.
        # An ELF image needs init_elf_binfmt and a #! script such as
        # /etc/init.d/rcS needs init_script_binfmt; search_binary_handler()
        # matches only handlers that were actually registered, so a missing
        # registration makes the workload unsatisfiable rather than failing
        # loudly.  Assert both are called, not merely declared.
        for handler in ("init_elf_binfmt", "init_script_binfmt"):
            assert f"declare i32 @{handler}()" in adapter, handler
            assert f"call i32 @{handler}()" in adapter, handler

        duplicate = write_input(temporary, [
            {"mode": 0o444, "path": "/hello", "source": "hello"},
            {"mode": 0o444, "path": "/hello", "source": "busybox"},
        ])
        expect_failure(duplicate, temporary / "duplicate-output")

        traversal = write_input(temporary, [
            {"mode": 0o444, "path": "/etc/../hello", "source": "hello"},
        ])
        expect_failure(traversal, temporary / "traversal-output")

        source_traversal = write_input(temporary, [
            {"mode": 0o444, "path": "/hello", "source": "../hello"},
        ])
        expect_failure(source_traversal, temporary / "source-traversal-output")

        directory = temporary / "directory"
        directory.mkdir()
        non_regular = write_input(temporary, [
            {"mode": 0o444, "path": "/hello", "source": "directory"},
        ])
        expect_failure(non_regular, temporary / "directory-output")

        link = temporary / "hello-link"
        link.symlink_to("hello")
        symlink = write_input(temporary, [
            {"mode": 0o444, "path": "/hello", "source": "hello-link"},
        ])
        expect_failure(symlink, temporary / "symlink-output")

        conflict = write_input(temporary, [
            {"mode": 0o444, "path": "/bin", "source": "hello"},
            {"mode": 0o555, "path": "/bin/busybox", "source": "busybox"},
        ])
        expect_failure(conflict, temporary / "conflict-output")

        writable = write_input(temporary, [
            {"mode": 0o777, "path": "/hello", "source": "hello"},
        ])
        expect_failure(writable, temporary / "writable-output")

        boolean_mode = write_input(temporary, [
            {"mode": True, "path": "/hello", "source": "hello"},
        ])
        expect_failure(boolean_mode, temporary / "boolean-mode-output")

        valid_descriptor = write_input(temporary, [
            {"mode": 0o444, "path": "/hello", "source": "hello"},
        ])
        descriptor_link = temporary / "descriptor-link.json"
        descriptor_link.symlink_to(valid_descriptor.name)
        expect_failure(descriptor_link, temporary / "descriptor-link-output")

        noncanonical = temporary / "noncanonical.json"
        noncanonical.write_text(json.dumps({
            "artifact_kind": "ebpfos-immutable-ramfs-input",
            "files": [{"mode": 0o444, "path": "/hello", "source": "hello"}],
            "format_version": 1,
        }, indent=2) + "\n")
        expect_failure(noncanonical, temporary / "noncanonical-output")

        duplicate_key = temporary / "duplicate-key.json"
        duplicate_key.write_bytes(
            b'{"artifact_kind":"ebpfos-immutable-ramfs-input",'
            b'"artifact_kind":"ebpfos-immutable-ramfs-input",'
            b'"files":[{"mode":292,"path":"/hello","source":"hello"}],'
            b'"format_version":1}\n')
        expect_failure(duplicate_key, temporary / "duplicate-key-output")

        stable_input = write_input(temporary, [
            {"mode": 0o444, "path": "/hello", "source": "hello"},
        ])
        hello_metadata = (temporary / "hello").stat()
        original_read = RAMFS.os.read
        changed = False

        def change_source_during_read(descriptor: int, count: int) -> bytes:
            nonlocal changed
            data = original_read(descriptor, count)
            if (not changed and data and
                    RAMFS.os.fstat(descriptor).st_ino == hello_metadata.st_ino):
                changed = True
                os.utime(temporary / "hello", ns=(
                    hello_metadata.st_atime_ns,
                    hello_metadata.st_mtime_ns + 1_000_000_000))
            return data

        RAMFS.os.read = change_source_during_read
        try:
            expect_failure(stable_input, temporary / "changed-source-output")
        finally:
            RAMFS.os.read = original_read
        assert changed

    print("TARGET_IMMUTABLE_RAMFS_TEST_PASS exact_hello=PASS deterministic=PASS "
          "cli=PASS explicit_directories=PASS immutable_modes=PASS "
          "stable_inputs=PASS busybox_oracles=PASS "
          "newc_consumer=PASS generic_launch=PASS "
          "cat=PASS sh=PASS pipeline_wc=PASS init_fixture=PASS "
          "path_safety=PASS regular_only=PASS donor_resource=false "
          "native_fallback=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
