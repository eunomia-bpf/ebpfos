# SPDX-License-Identifier: GPL-2.0-only
"""Replay the captured mount and publication records without booting a guest."""
import csv
import gzip
import json
from pathlib import Path
import re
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

    def take(kind, pid=None, **expected):
        actual, task, values = next(rows)
        assert actual == kind and (pid is None or task == pid), (actual, kind)
        assert expected.items() <= values.items(), kind
        return task, values

    reuse = 0
    tasks = []
    for attempt in ("bad_magic", "bad_option", "ok"):
        pid, first = take("resize", size=4096)
        sb = first["sb"]
        take("start", pid, sb=sb)
        take("resize", pid, sb=sb, size=1024)
        _, read = take("got", pid)
        _, initial = take("initial", pid, bh=read["bh"])
        assert initial["es"] == initial["data"] != 0
        if attempt == "bad_magic":
            take("reject", pid, bh=read["bh"])
            take("finish", pid, rc=-22)
            continue
        take("replace", pid, bh=read["bh"])
        take("resize", pid, sb=sb, size=4096)
        _, second = take("got", pid)
        sbi = initial["sbi"]
        _, reload = take("reload", pid, bh=second["bh"], sbi=sbi)
        assert sbi and reload["es"] == reload["data"] + 1024
        reuse += reload["es"] == initial["es"] and read["bh"] != second["bh"]
        tasks.append(pid)
        _, result = take("result", pid)
        if attempt == "bad_option":
            assert result["option"]
            take("abort_mount", pid, bh=second["bh"])
            take("finish", pid, rc=-22)
        else:
            assert not result["option"]
            take("finish", pid, rc=0)
            task, _ = take("put", sb=sb)
            take("unload", task, bh=second["bh"], sbi=sbi)
            take("clear_info", task, sbi=0)
            take("done", task)
    assert next(rows, None) is None
    return tasks, reuse


def check(out):
    if not __debug__:
        raise RuntimeError("Mount checks require assertions")

    def read(name):
        with gzip.open(out / "guest" / (name + ".gz"), "rt") as stream:
            return stream.read()

    assert int(read("launch.rc")) == 0
    publication = json.loads(read("publish.json"))
    name = "ext4_has_journal_option"
    assert publication["entry_tiers"] == {name: "verified"}
    assert publication["policy"] == "safe" and publication["scope"] == "global"
    active, = json.loads(read("active.list"))
    assert active["id"] == json.loads(read("rollback"))["rolled_back"] == publication["id"]
    assert active["kernel"]["count"] == 1 and not active["kernel"]["detached"]
    assert json.loads(read("before.list")) == json.loads(read("after.list")) == []
    assert read("kernel.log").count("can't mount with commit=, fs mounted w/o journal") == 3
    profile = read("profile").splitlines()
    assert profile
    for row in profile:
        _, hits, missed = row.split()
        assert int(hits) and not int(missed)
    results = []
    for phase in ("before", "active", "after"):
        tasks, reuse = mounts(read(phase + ".trace"))
        sites = read(phase + ".sites").split()
        assert len(sites) == (2 if phase == "active" else 1)
        samples = read(phase + ".samples")
        assert samples.count("mem:") == len(tasks)
        assert samples.count("get_tree_bdev_flags+") == len(tasks)
        assert len(set(sites)) == len(sites)
        hits = re.findall(r"busybox\s+(\d+)\s+\[.*?mem:0x(\w+):x:", samples)
        assert hits == [(str(pid), sites[-1]) for pid in tasks], phase
        body = "verified" if phase == "active" else "native"
        results.append((phase, len(tasks), reuse, body, len(hits)))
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
