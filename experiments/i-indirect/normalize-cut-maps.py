#!/usr/bin/env python3
"""Apply the generic map-emission repair to an existing cut selection.

Preserve the complete cohort and its compiler results. Only objects needing
map exports are replaced; KVM loading of the resulting selection is separate.
"""

import argparse
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/componentizer/whole_kernel"))
from normalize_map_exports import normalize, sections  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cut", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "objects").mkdir(exist_ok=True)
    rows = list(csv.DictReader((args.cut / "coverage.tsv").open(), delimiter="\t"))
    bindings = {row["id"]: row for row in csv.DictReader(
        (args.cut / "bindings.tsv").open(), delimiter="\t")}
    exports = []
    for row in rows:
        if row["bpf_codegen"] != "pass":
            continue
        binding = bindings[row["id"]]
        source = Path(binding["object"])
        output = (args.out / "objects" / (row["id"] + ".o")).resolve()
        names = normalize(source, output)
        if names:
            _, before = sections(source.read_bytes())
            _, after = sections(output.read_bytes())
            # Experiment diagnostic: detect accidental changes to the code or
            # map contents while repairing ELF/BTF export metadata.
            for name, (header, contents) in before.items():
                if header[2] & 4 or name in (".maps", "maps"):
                    assert after[name][1] == contents, (row["id"], name)
            binding["object"] = str(output)
            binding["choice"] = "map_exports"
            exports.append((row["id"], row["function"], ",".join(names)))
        else:
            output.unlink()
        row["verified"] = "not_run"
        row["guest_load"] = "not_run"
    for name, data in (("coverage.tsv", rows), ("bindings.tsv", list(bindings.values()))):
        with (args.out / name).open("w") as stream:
            writer = csv.DictWriter(stream, data[0].keys(), delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(data)
    with (args.out / "map-exports.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("id", "function", "maps"))
        writer.writerows(exports)
    print(f"cohort={len(rows)} compiled={len(bindings)} map_export_objects={len(exports)}")


if __name__ == "__main__":
    main()
