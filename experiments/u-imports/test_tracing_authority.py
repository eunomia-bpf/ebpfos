#!/usr/bin/env python3
"""A non-sleepable tracing component keeps an unregistered native call in IR."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]


def table(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def main(image):
    with tempfile.TemporaryDirectory(dir=ROOT / ".build") as temporary:
        work = Path(temporary)
        tool = work / "cut-authority"
        subprocess.run(["sh", str(ROOT / "tools/componentizer/imports/build-cut-register.sh"),
                        str(tool)], check=True)
        bindings = work / "bindings.tsv"
        bindings.write_text("id\tcallee\tbinding\tnative_address\n"
                            "1\tget_random_u64\tnative_candidate\t0\n")
        functions = work / "functions.tsv"
        functions.write_text("id\tfunction\tsource\tunit\n"
                             "1\tget_random_u64\tlib/random.c\t1.bc\n")
        include, report, fallback = (work / name for name in
                                     ("imports.inc", "report.tsv", "fallback.tsv"))
        subprocess.run([str(tool), str(image), str(bindings), str(include),
                        str(report), "256", "--functions", str(functions),
                        "--fallback-targets", str(fallback),
                        "--program-type", "TRACING"], check=True)
        assert table(report)[0]["status"] == "program_type_not_registered"
        assert "BTF_ID_FLAGS" not in include.read_text()
        assert table(fallback) == [{"id": "1", "callee": "get_random_u64"}]
    print("tracing import withheld from sleepable set and compiled as source fallback")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
