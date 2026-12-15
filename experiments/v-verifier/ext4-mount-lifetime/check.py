# SPDX-License-Identifier: GPL-2.0-only
"""Replay the captured mount and publication records without booting a guest."""
import csv
import gzip
import json
from pathlib import Path
import re
import struct
import sys


def events(trace):
    kept, written = re.search(r"entries-in-buffer/entries-written: (\d+)/(\d+)", trace).groups()
    assert kept == written
    rows = []
    for line in trace.splitlines():
        if not line or line.startswith("#"):
            continue
        pid, kind, fields = re.search(r"-(\d+)\s+\[.*?\d+\.\d+: (\w+): \((.*?)$", line).groups()
        if kind == "got" and not fields.startswith("ext4_fill_super+"):
            continue
        values = {k: int(v, 0) for k, v in re.findall(r"(\w+)=(-?\w+)", fields)}
        rows.append((kind, int(pid), values))
    return rows


def mounts(trace):
    rows = iter(events(trace))
    groups = []
    sequence = ("group_block", "group_bitmap", "group_table")

    def take(kind, pid=None, **expected):
        actual, task, values = next(rows)
        while actual.startswith("group_"):
            assert actual == sequence[len(groups) % len(sequence)]
            groups.append(actual)
            # The first event after a clear must never be another reader.
            assert live and (values["sb"], values["object"]) == live
            assert values["sbi"] == values["object"] and values["width"] in (32, 64)
            actual, task, values = next(rows)
        assert actual == kind and (pid is None or task == pid), (actual, kind)
        assert expected.items() <= values.items(), kind
        return task, values

    def failed(pid, sb, sbi, rc):
        nonlocal live
        take("fail_clear", pid, sb=sb, sbi=sbi)
        live = None
        take("fail_free", pid, sb=sb, sbi=0, object=sbi)
        take("finish", pid, rc=rc)

    live = None
    reuse = 0
    tasks = []
    for attempt in ("bad_magic", "short", "bad_option", "ok"):
        pid, first = take("resize", size=2048 if attempt == "short" else 4096)
        sb = first["sb"]
        take("start", pid, sb=sb)
        take("alloc_size", pid, sb=sb, bytes=2240)
        _, allocation = take("alloc_result", pid, sb=sb)
        _, attached = take("attached", pid, sb=sb, object=allocation["object"])
        sbi = attached["sbi"]
        assert sbi == attached["object"] != 0
        live = (sb, sbi)
        take("resize", pid, sb=sb, size=1024)
        _, read = take("got", pid)
        _, initial = take("initial", pid, sbi=sbi, bh=read["bh"], held=0)
        assert initial["es"] == initial["data"] != 0
        if attempt == "bad_magic":
            take("reject", pid, bh=read["bh"])
            failed(pid, sb, sbi, -22)
            continue
        take("replace", pid, bh=read["bh"])
        take("resize", pid, sb=sb, size=4096)
        _, second = take("got", pid)
        take("retry", pid, sbi=sbi, held=0, es=initial["es"], bh=second["bh"])
        if attempt == "short":
            # A block beyond the end of this device gives ERR_PTR(-ENOMEM).
            assert second["bh"] == (1 << 64) - 12
            failed(pid, sb, sbi, -12)
            continue
        _, reload = take("reload", pid, bh=second["bh"], sbi=sbi, held=0)
        assert reload["es"] == reload["data"] + 1024
        take("installed", pid, sbi=sbi, es=reload["es"], held=second["bh"])
        reuse += reload["es"] == initial["es"] and read["bh"] != second["bh"]
        tasks.append(pid)
        take("reader_arg", pid, sb=sb, sbi=sbi, arg=sbi)
        _, result = take("result", pid)
        if attempt == "bad_option":
            assert result["option"]
            take("abort_mount", pid, bh=second["bh"])
            failed(pid, sb, sbi, -22)
        else:
            assert not result["option"]
            take("finish", pid, rc=0)
            task, _ = take("put", sb=sb)
            take("unload", task, bh=second["bh"], sbi=sbi)
            take("clear_info", task, sbi=0)
            live = None
            take("put_free", task, sb=sb, sbi=0, object=sbi)
            take("done", task)
    assert groups and len(groups) % len(sequence) == 0
    assert next(rows, None) is None
    return tasks, reuse


def recorded_symbol(data, entry, name):
    """Read the BPF symbol registered at the published entry in this x86-64 recording."""
    assert data.startswith(b"PERFILE2") and len(data) >= 56
    header, = struct.unpack_from("<Q", data, 8)
    pos, size = struct.unpack_from("<QQ", data, 40)
    end = pos + size
    assert 56 <= header <= pos <= end <= len(data)
    symbol = None
    while pos < end:
        assert end - pos >= 8
        kind, _, length = struct.unpack_from("<IHH", data, pos)
        assert 8 <= length <= end - pos
        if kind == 17:  # PERF_RECORD_KSYMBOL
            assert length > 24
            address, extent, category, flags = struct.unpack_from("<QIHH", data, pos + 8)
            if address == entry:
                # A single BPF registration, with no removal or address reuse.
                assert symbol is None and extent and category == 1 and flags == 0
                raw, nul, _ = data[pos + 24:pos + length].partition(b"\0")
                assert nul
                symbol = raw.decode("ascii")
                assert re.fullmatch(r"bpf_prog_[0-9a-f]{16}_" + re.escape(name), symbol)
        pos += length
    assert symbol is not None, "missing BPF symbol for the published entry"
    return symbol


def check_samples(samples, tasks, address, name, recording):
    expected = name + "+0x3"
    expected_origin = None
    if recording is not None:
        symbol = recorded_symbol(recording, int(address, 16), name)
        expected = symbol + "+0x0"
        expected_origin = f"({symbol})"
    assert samples.count("mem:") == len(tasks)
    hits = re.findall(r"busybox\s+(\d+)\s+\[.*?mem:0x(\w+):x:[ \t]*\n"
                      r"\s*(\w+) (\S+) (.*?)\n((?:[ \t]+.*\n)+)", samples)
    assert len(hits) == len(tasks)
    for task, (pid, site, ip, frame, origin, stack) in zip(tasks, hits):
        assert int(pid) == task and site == ip == address
        assert frame == expected, "sampled frame differs from the expected symbol"
        assert stack.count("get_tree_bdev_flags+") == 1
        if expected_origin is not None:
            assert origin == expected_origin, "sample origin differs from the registered symbol"
    return len(hits)


def check(out):
    if not __debug__:
        raise RuntimeError("Mount checks require assertions")

    def read(name):
        with gzip.open(out / "guest" / (name + ".gz"), "rt") as stream:
            return stream.read()

    assert int(read("launch.rc")) == 0
    with gzip.open(out / "guest/kernel.notes.gz") as stream:
        notes = stream.read()
    assert notes and notes.hex() == json.loads((out / "inputs.json").read_text())["notes"]
    publication = json.loads(read("publish.json"))
    name = "ext4_has_journal_option"
    assert publication["entry_tiers"] == {name: "verified"}
    assert publication["policy"] == "safe" and publication["scope"] == "global"
    active, = json.loads(read("active.list"))
    assert active["id"] == json.loads(read("rollback"))["rolled_back"] == publication["id"]
    assert active["kernel"]["count"] == 1 and not active["kernel"]["detached"]
    member, = active["kernel"]["members"]
    program = json.loads(read("program.json"))
    assert program["id"] == member["program_id"] > 0 and program["entry"] > 0
    assert json.loads(read("before.list")) == json.loads(read("after.list")) == []
    assert read("kernel.log").count("can't mount with commit=, fs mounted w/o journal") == 3
    assert int(read("sectors")) == 4
    assert read("kernel.log").count("Can't read superblock on 2nd try") == 3
    profile = read("profile").splitlines()
    assert profile
    for row in profile:
        probe, hits, missed = row.split()
        assert not int(missed)
        assert int(hits) == 0 if probe.startswith("desc_") else int(hits) > 0
    results = []
    for phase in ("before", "active", "after"):
        tasks, reuse = mounts(read(phase + ".trace"))
        sites = read(phase + ".sites").split()
        if phase == "before":
            native, = sites
        verified = phase == "active"
        assert sites == ([native, format(program["entry"], "x")] if verified else [native])
        assert len(set(sites)) == len(sites)
        recording = gzip.decompress((out / "guest/active.data.gz").read_bytes()) if verified else None
        hits = check_samples(read(phase + ".samples"), tasks, sites[-1], name, recording)
        body = "verified" if verified else "native"
        results.append((phase, len(tasks), reuse, body, hits))
    return results


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: check.py [JOB=]OUTPUT ...")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["job", "phase", "reloads", "same_address_new_buffer", "body", "hits"])
    for arg in sys.argv[1:]:
        job, sep, path = arg.partition("=")
        for row in check(Path(path if sep else arg)):
            writer.writerow([int(job) if sep else "", *row])
