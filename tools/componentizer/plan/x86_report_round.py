#!/usr/bin/env python3
"""Join a BPF codegen round with its real-KVM libbpf admission probe."""
import argparse
import collections
import csv
import json
import pathlib
import re


def guest_result(log):
    if "failed to find BTF for extern" in log:
        return "missing_extern_btf", "not_reached"
    if "unrecognized extern section" in log or "unsupported extern section" in log:
        return "unsupported_extern_section", "not_reached"
    if "missing BPF prog type" in log:
        return "missing_program_type", "not_reached"
    if "found 0 programs" in log or ("LOAD_RESULT 0" in log and "PROGRAM " not in log):
        return "no_program", "not_reached"
    if "VERIFIER_LOG_BEGIN" in log and "VERIFIER_LOG_END" in log:
        return "load_failed", "reached" if re.search(r"VERIFIER_LOG_BEGIN\s*\S", log) else "not_reached"
    if "LOAD_RESULT 0" in log and "PROGRAM " in log:
        return "loaded", "pass"
    return "guest_unknown", "unknown"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--round", type=pathlib.Path, required=True)
    parser.add_argument("--guest", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()
    log = args.guest.joinpath("guest.log").read_text(errors="replace")
    cases = json.loads(args.guest.joinpath("cases.json").read_text())
    segments = {}
    for match in re.finditer(r"^F_CASE_BEGIN (.+)\r?$", log, re.M):
        end = log.find("F_CASE_END " + match.group(1), match.end())
        segments[match.group(1)] = log[match.end():end if end >= 0 else len(log)]
    status = {}
    for case in cases:
        key = "__".join((case["unit"], case["function"], case["mode"]))
        if key not in segments:
            raise SystemExit(f"missing guest case {key}")
        component = pathlib.Path(case["object"]).parent.relative_to(
            args.round.joinpath("components").resolve()).as_posix()
        status[component] = guest_result(segments[key])
    with args.round.joinpath("coverage.tsv").open() as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    args.out.mkdir(parents=True, exist_ok=True)
    counts = collections.Counter()
    guest_counts = collections.Counter()
    with args.out.joinpath("coverage.tsv").open("w") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(("kind", "component", "sources", "requested_entries", "local_entries",
                         "codegen", "guest_loader", "verifier", "takeover", "stop_reason"))
        for row in rows:
            if row["codegen"] == "pass":
                loader, verifier = status[row["component"].replace(":", "_")]
                guest_counts[loader] += 1
                stop = loader
            else:
                loader, verifier, stop = "not_run", "not_run", row["stop_reason"]
            counts[stop] += 1
            writer.writerow((row["kind"], row["component"], row["sources"],
                             row["requested_entries"], row["local_entries"],
                             row["codegen"], loader, verifier, "not_run", stop))
    for name, counter in (("codegen-clusters.tsv", counts),
                          ("guest-clusters.tsv", guest_counts)):
        with args.out.joinpath(name).open("w") as file:
            writer = csv.writer(file, delimiter="\t", lineterminator="\n")
            writer.writerow(("stop_reason" if name.startswith("codegen") else "guest_loader_status",
                             "components"))
            writer.writerows(counter.most_common())
    print(f"components={len(rows)} codegen={sum(r['codegen'] == 'pass' for r in rows)} "
          f"verifier={sum(v == 'pass' for _, v in status.values())} takeover=0")


if __name__ == "__main__":
    main()
