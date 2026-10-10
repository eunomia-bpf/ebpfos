#!/usr/bin/env python3
"""Inventory retained experiment data without following links or copying inputs.

This is report orchestration, not part of the compiler. Review and publication
of analyses, and removal of raw data, remain separate operations.
"""

import argparse
import csv
import datetime as dt
import os
import json
from pathlib import Path
import re
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/history/data"
FIELDS = ["run", "bytes", "allocated_bytes", "date", "date_source", "lane",
          "analysis", "extract", "raw_status", "references", "mtime_utc",
          "freed_bytes"]


def utc(timestamp):
    return dt.datetime.fromtimestamp(timestamp, dt.timezone.utc).isoformat()


def run_date(name, timestamp):
    match = re.search(r"(?<!\d)(20\d{2})-?([01]\d)-?([0-3]\d)(?:T(\d{6})Z)?", name)
    if match:
        year, month, day, time = match.groups()
        return f"{year}-{month}-{day}" + (f"T{time[:2]}:{time[2:4]}:{time[4:]}Z" if time else ""), "name"
    return utc(timestamp), "raw mtime (run date unknown)"


def references():
    result = subprocess.run(["git", "grep", "-n", "-I", "results/", "HEAD", "--", "*.md"],
                            cwd=ROOT, capture_output=True, text=True)
    found = {}
    for line in result.stdout.splitlines():
        parts = line.split(":", 3)
        if len(parts) != 4 or parts[1].startswith("docs/history/data/"):
            continue
        document = parts[1]
        for name in re.findall(r"results/([^/\s`\"'<>),;]+)", parts[3]):
            found.setdefault(name.rstrip("."), set()).add(document)
    return found


def inventory():
    DATA.mkdir(parents=True, exist_ok=True)
    previous = {}
    path = DATA / "inventory.csv"
    if path.exists():
        with path.open(newline="") as source:
            previous = {row["run"]: row for row in csv.DictReader(source)}
    paths = sorted((ROOT / "results").iterdir())
    present = {path.name for path in paths}
    for name, row in previous.items():
        if name not in present and not row["raw_status"].startswith("deleted"):
            row["raw_status"] = "missing since prior inventory (removed outside DA)"
    # du does not follow symlinks. A WK writer can remove intermediates during
    # this read; its changing size is an observation, not a completed-run size.
    sizes = subprocess.run(["du", "-s", "-B1", "--", *map(str, paths)],
                           capture_output=True, text=True)
    allocated = {}
    for line in sizes.stdout.splitlines():
        size, name = line.split("\t", 1)
        allocated[Path(name).name] = int(size)
    if sizes.stderr:
        print(sizes.stderr, end="")
    refs = references()
    for path in paths:
        stat = path.lstat()
        date, source = run_date(path.name, stat.st_mtime)
        base = re.sub(r"\.tar\.(?:gz|xz)$", "", path.name)
        documents = sorted(refs.get(path.name, set()) | refs.get(base, set()))
        lane = path.name.split("-")[0].upper()
        status = ("retained WK (excluded from cleanup)" if lane == "WK" or path.name.startswith(".wk")
                  else "dangling link" if path.is_symlink() and not path.exists()
                  else "retained link (target not inventoried)" if path.is_symlink()
                  else "retained archive" if path.name.endswith((".tar.gz", ".tar.xz"))
                  else "retained directory" if path.is_dir() else "retained file")
        row = dict(zip(FIELDS, [path.name, str(stat.st_size) if not path.is_dir() or path.is_symlink() else "",
                               str(allocated.get(path.name, 0)), date, source, lane, "", "", status,
                               ";".join(documents), utc(stat.st_mtime), "0"]))
        if path.name in previous:
            for key in ("analysis", "extract", "freed_bytes"):
                row[key] = previous[path.name][key]
        previous[path.name] = row
    write(previous.values())


def write(rows):
    rows = sorted(rows, key=lambda row: (row["date"], row["run"]))
    with (DATA / "inventory.csv").open("w", newline="") as target:
        writer = csv.DictWriter(target, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    freed = sum(int(row["freed_bytes"]) for row in rows)
    retained = sum(int(row["allocated_bytes"]) for row in rows
                   if not row["raw_status"].startswith(("deleted", "missing")))
    lines = ["# Retained result records", "",
             f"Inventory updated {utc(dt.datetime.now(dt.timezone.utc).timestamp())}. {len(rows)} entries.", "",
             f"Recorded raw storage: {retained:,} allocated bytes ({retained / 2**30:.3f} GiB). "
             f"Freed by this lane: {freed:,} allocated bytes ({freed / 2**30:.3f} GiB).", "",
             "One row per top-level results/ entry, oldest named run first. Dates come from names; "
             "mtime is used only when a name has no date. Archive mtime can be the compression date. "
             "Sizes use allocated bytes without following links; live sizes can change. "
             "The CSV also retains file bytes, mtime and committed reference candidates. "
             "A reference candidate is not yet a reviewed analysis. Blank analysis/extract cells mean pending review. "
             "WK data and link targets are excluded from cleanup. Raw younger than 24 hours is retained. "
             "Deleted rows remain in the inventory. See [inventory.csv](inventory.csv).", "",
             "| Run | Allocated bytes | Date | Lane / experiment | Analysis | CSV extract | Raw status |",
             "|---|---:|---|---|---|---|---|"]
    for row in rows:
        def links(value):
            return ", ".join(f"[{Path(p).name}](../../../{p})" for p in value.split(";") if p)
        lines.append(f"| {row['run']} | {int(row['allocated_bytes']):,} | {row['date']} | "
                     f"{row['lane']}: {row['run'].split('.tar.')[0]} | {links(row['analysis'])} | "
                     f"{links(row['extract'])} | {row['raw_status']} |")
    (DATA / "INDEX.md").write_text("\n".join(lines) + "\n")


def inspect(names):
    """Stream archive members; write a bounded diagnostic preview outside Git.

    No archive member is installed on disk. Large compiler inputs and images
    are skipped. The preview is for review, not automatically an analysis.
    """
    for name in names:
        path = ROOT / "results" / name
        members = []
        observations = []
        if path.is_symlink():
            observations.append((name, "link_target", os.readlink(path)))
        else:
            def read_member(member_name, size, source):
                members.append((member_name, size))
                base = Path(member_name).name.lower()
                if not base.endswith((".txt", ".log", ".json", ".csv", ".tsv", ".md", ".jsonl")):
                    return
                if any(part in {"build", "node_modules", ".git", "include", "src", "source"}
                       for part in Path(member_name).parts[:-1]):
                    return
                if size > 2_000_000:
                    observations.append((member_name, "large_text_not_read", str(size)))
                    return
                data = source().read()
                if b"\0" in data:
                    return
                content = data.decode("utf-8", errors="replace")
                # Tables and JSON are parsed in later reviewed extraction;
                # preserve a preview with explicit head/tail boundaries here.
                observations.append((member_name, "text", content if len(content) <= 12000
                                     else content[:6000] + "\n[preview omits middle]\n" + content[-6000:]))
            if path.name.endswith((".tar.gz", ".tar.xz")):
                with tarfile.open(path, "r|*") as archive:
                    for member in archive:
                        if member.isfile():
                            read_member(member.name, member.size, lambda: archive.extractfile(member))
            elif path.is_dir():
                for folder, directories, files in os.walk(path, followlinks=False):
                    directories[:] = [d for d in directories if not (Path(folder) / d).is_symlink()]
                    for filename in files:
                        item = Path(folder) / filename
                        if not item.is_symlink():
                            read_member(str(item.relative_to(ROOT / "results")), item.stat().st_size, lambda: item.open("rb"))
            else:
                read_member(name, path.stat().st_size, lambda: path.open("rb"))
        output = Path("/tmp") / ("ebpfos-da-" + name.replace("/", "_") + ".json")
        output.write_text(json.dumps({"run": name, "members": members, "observations": observations}, indent=2))
        print(name, len(members), "members;", len(observations), "text observations;", output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["inventory", "inspect"])
    parser.add_argument("runs", nargs="*")
    args = parser.parse_args()
    if args.command == "inventory":
        inventory()
    else:
        inspect(args.runs)
