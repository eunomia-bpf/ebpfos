#!/usr/bin/env python3
"""Candidate ownership stays a review row until the owner is established."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def write(path, records):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0], delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def main():
    image = Path(sys.argv[1])
    ownership = ROOT / "experiments/m3-components/field-ownership.tsv"
    field = next(row for row in rows(ownership)
                 if row["object_type"] == "uprobe_task" and
                 row["field"] == "signal_denied")
    assert field["status"] == "single_source_candidate"
    with tempfile.TemporaryDirectory(dir=ROOT / ".build") as temporary:
        work = Path(temporary)
        tool = work / "cut-authority"
        subprocess.run(["sh", str(ROOT / "tools/componentizer/imports/build-cut-register.sh"),
                        str(tool)], check=True)
        functions = work / "functions.tsv"
        write(functions, [dict(id="10733", function="uprobe_deny_signal",
                               source="kernel-src/kernel/events/uprobes.c",
                               unit="test.bc")])
        for status in ("single_source_candidate", "owned"):
            fields = work / (status + ".tsv")
            write(fields, [{**field, "status": status}])
            review = work / (status + "-review.tsv")
            load = work / (status + "-load")
            subprocess.run([str(tool), "--field-declarations", str(image),
                            str(functions), str(fields), str(review), str(load),
                            "RAW_TRACEPOINT"], check=True)
            candidates = rows(review)
            assert candidates and all(row["ownership_status"] == status
                                      for row in candidates)
            index = rows(load / "programs.tsv")
            if status == "owned":
                assert len(index) == 1 and index[0]["id"] == "10733"
                assert (load / index[0]["declarations"]).read_text().strip()
            else:
                assert index == []
        tracing_load = work / "tracing-load"
        subprocess.run([str(tool), "--field-declarations", str(image),
                        str(functions), str(work / "owned.tsv"),
                        str(work / "tracing-review.tsv"), str(tracing_load),
                        "TRACING"], check=True)
        assert rows(work / "tracing-review.tsv")[0]["program_type"] == "TRACING"
        assert len(rows(tracing_load / "programs.tsv")) == 1
    print("candidate review is not a grant; owned field emits one program declaration")


if __name__ == "__main__":
    main()
