#!/usr/bin/env python3
"""Restore selected BPF objects from a completed full KVM load's payload."""

import argparse
import csv
import json
import os
from pathlib import Path
import re

from canonical import digest, selection


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def write(path, records):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, records[0].keys(), delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--full-load", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--audit", action="store_true",
                        help="check an existing restored table and its payload bytes")
    parser.add_argument("--reconcile-new-admissions", action="store_true",
                        help="accept additional complete guest admissions from this full load")
    parser.add_argument("--isolated-load", type=Path,
                        help="focused KVM load that admits one batch-conflicted object")
    parser.add_argument("--promote-id", help="object ID admitted in that focused load")
    args = parser.parse_args()
    if bool(args.isolated_load) != bool(args.promote_id):
        parser.error("--isolated-load and --promote-id must be used together")
    if args.reconcile_new_admissions and args.promote_id:
        parser.error("reconcile full-load admissions separately from a focused load")
    manifest, names = selection()
    coverage = rows(args.selection / "coverage.tsv")
    bindings = rows(args.selection / "bindings.tsv")
    loaded = rows(args.full_load / "coverage.tsv")
    if len(coverage) != len(bindings) or len(coverage) != len(names) or \
            {row["function"] for row in coverage} != set(names):
        raise SystemExit("selection differs from the canonical cohort")
    selected = {row["id"]: row for row in coverage
                if row["bpf_codegen"] == "pass"}
    if len(loaded) != len(selected) or \
            {row["id"] for row in loaded} != set(selected):
        raise SystemExit("full load does not contain every compiled object")
    by_binding = {row["id"]: row for row in bindings}
    guests = {}
    guest_logs = {}
    gains = []
    for row in loaded:
        expected = selected[row["id"]]
        gained = (args.reconcile_new_admissions and
                  expected["verified"] == "fail" and row["verified"] == "pass")
        if row["function"] != expected["function"] or \
                row["verified"] != expected["verified"] and not gained:
            raise SystemExit(f"guest verdict differs: {row['id']}")
        number = row["guest"]
        if number not in guests:
            guest = args.full_load / f"guest-{number}"
            data = (guest / "guest.log").read_text(errors="replace")
            if (guest / "qemu-exit-code.txt").read_text().strip() != "0" or \
                    (guest / "kernel-image.sha256").read_text().split()[0] != \
                    manifest["image_sha256"] or \
                    "F_GUEST_END" not in data or \
                    "smp: Brought up 1 node, 4 CPUs" not in data:
                raise SystemExit(f"incomplete or wrong-image guest: {guest}")
            guests[number] = (guest, {
                item["unit"]: item for item in json.loads(
                    (guest / "cases.json").read_text())})
            guest_logs[number] = data
        guest, cases = guests[number]
        case = cases.get(row["id"])
        binding = by_binding[row["id"]]
        if case is None or case["object"] != binding["object"] or \
                case["function"] != "unit" or case["mode"] != "closure":
            raise SystemExit(f"guest payload binding differs: {row['id']}")
        payload = guest / "rootfs/objects" / f"{row['id']}__unit__closure.o"
        if not payload.is_file():
            raise SystemExit(f"missing guest payload: {payload}")
        if row["verified"] == "pass":
            marker = f"{row['id']}__unit__closure"
            data = guest_logs[number]
            start = data.find(f"F_CASE_BEGIN {marker}")
            end = data.find(f"F_CASE_END {marker}", start + 1)
            case = data[start:end] if start >= 0 and end >= 0 else ""
            if not re.search(r"^LOAD_RESULT 0\s*$", case, re.M) or \
                    not re.search(rf"^F_CASE_RC {marker} 0\s*$", case, re.M):
                raise SystemExit(f"admitted case lacks complete guest evidence: {marker}")
        if gained:
            gains.append(row["id"])
    if args.promote_id:
        ident = args.promote_id
        isolated = rows(args.isolated_load / "coverage.tsv")
        if ident not in selected or selected[ident]["verified"] == "pass" or \
                len(isolated) != 1 or isolated[0]["id"] != ident or \
                isolated[0]["function"] != selected[ident]["function"] or \
                isolated[0]["verified"] != "pass":
            raise SystemExit("focused admission does not match a rejected root")
        guest = args.isolated_load / f"guest-{isolated[0]['guest']}"
        data = (guest / "guest.log").read_text(errors="replace")
        marker = f"{ident}__unit__closure"
        if (guest / "qemu-exit-code.txt").read_text().strip() != "0" or \
                (guest / "kernel-image.sha256").read_text().split()[0] != \
                manifest["image_sha256"] or \
                "smp: Brought up 1 node, 4 CPUs" not in data or \
                f"F_CASE_BEGIN {marker}" not in data or \
                f"F_CASE_RC {marker} 0" not in data or \
                f"F_CASE_END {marker}" not in data or \
                "LOAD_RESULT 0" not in data:
            raise SystemExit("focused admission lacks complete pinned KVM evidence")
        original = next(row for row in loaded if row["id"] == ident)
        source_guest = guests[original["guest"]][0]
        source = source_guest / "rootfs/objects" / f"{marker}.o"
        focused = guest / "rootfs/objects" / f"{marker}.o"
        if digest(source) != digest(focused):
            raise SystemExit("focused admission tested different object bytes")
    if not args.audit:
        args.out.mkdir(parents=True, exist_ok=False)
        (args.out / "objects").mkdir()
    for row in loaded:
        guest = guests[row["guest"]][0]
        payload = guest / "rootfs/objects" / f"{row['id']}__unit__closure.o"
        output = args.out / "objects" / f"{row['id']}.o"
        if args.audit:
            if not output.is_file() or digest(payload) != digest(output):
                raise SystemExit(f"restored payload differs: {row['id']}")
        else:
            os.link(payload, output)
        by_binding[row["id"]]["object"] = str(output.resolve())
    for ident in gains:
        selected[ident].update(guest_load="pass", verified="pass",
                               first_failure="")
        by_binding[ident].update(verified="pass", variant="guest_admitted")
    if args.promote_id:
        selected[args.promote_id].update(guest_load="pass", verified="pass",
                                        first_failure="")
        by_binding[args.promote_id].update(verified="pass",
                                            variant="isolated_guest_admitted")
    if args.audit:
        if rows(args.out / "coverage.tsv") != coverage or \
                rows(args.out / "bindings.tsv") != bindings:
            raise SystemExit("restored table differs from source guest verdicts")
    else:
        write(args.out / "coverage.tsv", coverage)
        write(args.out / "bindings.tsv", bindings)
    print(f"mode={'audit' if args.audit else 'restore'} "
          f"cohort={len(coverage)} restored={len(loaded)} "
          f"admitted={sum(row['verified'] == 'pass' for row in coverage)} "
          f"new_admissions={len(gains)} guests={len(guests)} "
          f"image={manifest['image_sha256']}")


if __name__ == "__main__":
    main()
