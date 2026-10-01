#!/usr/bin/env python3
"""Reconstruct observed per-task locksets at exact E2 IR trace sites."""
import argparse
import collections
import csv
import pathlib
import re

from scale_report import write_tsv

LINE = re.compile(r"^\s*(.+?)-(\d+)\s+\[(\d+)\]\s+(\S+)\s+([\d.]+):\s+(.*)$")
SITE = re.compile(r"E2SITE:([^\s]+)")
MARK = re.compile(r"E2(?:OP|STRESS) (BEGIN|END) ([a-z0-9_]+)")
LOCK = re.compile(r"^lock_(acquire|acquired|release):\s+([0-9a-f]+)\s+(.*)$")


def side(module, cls, name):
    if "rcu_read_lock" in name:
        return "rcu"
    owner = {
        "pipe.c": ("pipe->", "pipe_mutex"),
        "splice.c": ("pipe->", "pipe_mutex"),
        "filemap.c": ("pipe->", "pipe_mutex"),
        "eventfd.c": ("ctx->",),
        "timerfd.c": ("ctx->",),
        "eventpoll.c": ("ep->", "epi->"),
        "af_unix.c": ("u->", "unix_sk", "unix_state_lock"),
        "shmem.c": ("info->",),
    }
    if (cls in {"pipe_inode_info", "pipe_buffer"} and "pipe->" in name) or \
       any(token in name for token in owner.get(module, ())):
        return "owner"
    if any(token in name for token in ("inode->", "mapping->", "file->", "sk->",
                                        "sock->", "folio->", "page->", "i_pages",
                                        "&f->", "&sb->", "sb_writers", "&mm->",
                                        "&ep->", "&pipe->")):
        return "core"
    return "unknown"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("console", type=pathlib.Path)
    parser.add_argument("output_dir", type=pathlib.Path)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    held = collections.defaultdict(lambda: collections.Counter())
    classes = collections.defaultdict(dict)
    pending_try = collections.defaultdict(dict)
    events = []
    phase = "setup"
    seen_begin = seen_end = False
    written = kept = None
    for text in args.console.open(errors="replace"):
        if "E2_TRACE_BEGIN" in text:
            seen_begin = True
        if "E2_TRACE_END" in text:
            seen_end = True
        if "entries-in-buffer/entries-written:" in text:
            match = re.search(r"entries-in-buffer/entries-written:\s*(\d+)/(\d+)", text)
            if match:
                kept, written = map(int, match.groups())
        match = LINE.match(text)
        if not match:
            continue
        _, pid, cpu, flags, timestamp, body = match.groups()
        marker = MARK.search(body) if "tracing_mark_write:" in body else None
        if marker:
            phase = marker.group(2) if marker.group(1) == "BEGIN" else "between"
        lock = LOCK.match(body)
        if lock:
            action, address, name = lock.groups()
            if action == "acquire":
                trylock = name.startswith("try ")
                if trylock:
                    name = name[4:]
                if name.startswith("read "):
                    name = name[5:]
                classes[pid][address] = name
                if trylock:
                    pending_try[pid][address] = name
                else:
                    held[pid][address] += 1
            elif action == "acquired":
                if address in pending_try[pid]:
                    held[pid][address] += 1
                    del pending_try[pid][address]
            elif action == "release":
                if held[pid][address]:
                    held[pid][address] -= 1
                    if not held[pid][address]:
                        del held[pid][address]
                pending_try[pid].pop(address, None)
            continue
        site = SITE.search(body)
        if not site:
            continue
        parts = site.group(1).split(":")
        if len(parts) not in {6, 9}:
            continue
        module, function, cls, field, direction, line = parts[:6]
        field_pointer, offset, size, base = "-", 0, 0, "-"
        if len(parts) == 9:
            offset, size = int(parts[6]), int(parts[7])
            field_pointer = parts[8]
            if size:
                try:
                    base = hex(int(field_pointer, 16) - offset)
                except ValueError:
                    pass
        locks = [(classes[pid].get(address, "<missing-acquire>"), address)
                 for address in held[pid]]
        lock_names = sorted({name for name, _ in locks})
        sides = sorted({side(module, cls, name) for name in lock_names})
        same, other = [], []
        for name, address in locks:
            relation = same if base != "-" and int(base, 16) <= int(address, 16) < int(base, 16) + size else other
            relation.append(f"{name}@{address}")
        events.append((phase, pid, cpu, timestamp, module, function, cls, field,
                       direction, line, field_pointer, offset, size, base,
                       ",".join(sorted(same)) or "-", ",".join(sorted(other)) or "-",
                       ",".join(lock_names) or "-",
                       ",".join(f"{name}@{address}" for name, address in sorted(locks)) or "-",
                       ",".join(sides) or "none", int("rcu" in sides),
                       int(flags[0] == "d"), flags[2], flags[3]))
    if not (seen_begin and seen_end and kept == written):
        raise RuntimeError(f"incomplete/lost trace: begin={seen_begin} end={seen_end} kept={kept} written={written}")
    header = ("phase", "pid", "cpu", "timestamp", "module", "function", "struct",
              "field", "direction", "source_line", "field_pointer", "field_offset",
              "struct_size", "object_base", "same_object_locks", "other_object_locks",
              "lock_classes", "lock_instances", "lock_sides", "rcu_read",
              "irq_disabled", "irq_context", "preempt_depth")
    write_tsv(args.output_dir / "events.tsv", header, events)
    groups = collections.defaultdict(list)
    for event in events:
        groups[event[4:10]].append(event)
    aggregates = []
    for key, observations in sorted(groups.items()):
        locksets = [set() if e[16] == "-" else set(e[16].split(",")) for e in observations]
        sidesets = [set() if e[18] == "none" else set(e[18].split(",")) for e in observations]
        instances = {item for e in observations if e[17] != "-" for item in e[17].split(",")}
        same_sets = [set() if e[14] == "-" else {x.split("@", 1)[0] for x in e[14].split(",")}
                     for e in observations]
        aggregates.append((*key, len(observations),
                           ",".join(sorted(set.intersection(*locksets))) or "-",
                           ",".join(sorted(set.union(*locksets))) or "-",
                           ",".join(sorted(set.intersection(*sidesets))) or "none",
                           ",".join(sorted(set.union(*sidesets))) or "none",
                           len(instances), sum(e[19] for e in observations),
                           sum(e[20] for e in observations),
                           sum(e[22] != "0" and e[22] != "." for e in observations),
                           sum(bool(s) for s in same_sets),
                           ",".join(sorted(set.intersection(*same_sets))) or "-"))
    write_tsv(args.output_dir / "sites.tsv",
              ("module", "function", "struct", "field", "direction", "source_line",
               "executions", "must_lock_classes", "observed_lock_classes",
               "must_lock_sides", "observed_lock_sides", "lock_instances",
               "rcu_read_executions", "irq_disabled_executions",
               "preempt_disabled_executions", "same_object_lock_executions",
               "must_same_object_lock_classes"), aggregates)
    print(f"{kept}/{written} trace entries; {len(events)} crossing executions; {len(aggregates)} observed sites")


if __name__ == "__main__":
    main()
