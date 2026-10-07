#!/usr/bin/env python3
"""Private tag ABI diagnostics; LLVM parses and transforms the fixed IR fixture."""
import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--build", type=Path, default=ROOT / ".build/v-type-closures")
    parser.add_argument("--results", type=Path, required=True)
    args = parser.parse_args()
    build, run = args.build.resolve(), args.results.resolve()
    build.mkdir(parents=True, exist_ok=True)
    run.mkdir(parents=True, exist_ok=True)
    commands = []

    def command(label, argv):
        argv = [str(arg) for arg in argv]
        commands.append({"label": label, "argv": argv})
        (run / "private-unit-commands.json").write_text(json.dumps(commands, indent=2) + "\n")
        with (run / (label + ".log")).open("w") as log:
            subprocess.run(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)

    flags = subprocess.check_output(["llvm-config-18", "--cxxflags"], text=True).split()
    links = subprocess.check_output(["llvm-config-18", "--ldflags", "--system-libs",
        "--libs", "core", "passes", "analysis", "transformutils"], text=True).split()
    command("private-unit-build", ["clang++-18", "-O2", "-shared", "-fPIC", *flags,
        "-std=c++17", ROOT / "tools/componentizer/idioms/pointer_low_bits.cpp", *links,
        "-Wl,-z,defs", "-o", build / "pointer_low_bits.so"])
    fixture = ROOT / "experiments/v-verifier/private-tag-facts.ll"
    output = build / "private-tag-facts.bc"
    command("private-unit-transfer", ["opt-18", "-load-pass-plugin", build / "pointer_low_bits.so",
        "-passes=ebpfos-private-tag-facts,verify", fixture, "-o", output])
    assert (run / "private-unit-transfer.log").read_text().splitlines() == [
        "private_tag_facts read_tag field_offset=8 mask=3 callers=3",
        "private_tag_facts read_many field_offset=8 mask=7 callers=1",
        "private_tag_base decode_low decoders=1 callers=1",
        "private_tag_facts decode_low field_offset=8 mask=3 callers=1",
        "private_tag_facts decode_high field_offset=8 mask=3 callers=1",
        "PRIVATE_TAG_FACTS functions=4"]
    command("private-unit-idempotence", ["opt-18", "-load-pass-plugin", build / "pointer_low_bits.so",
        "-passes=ebpfos-private-tag-facts,verify", output, "-o", build / "private-tag-again.bc"])
    assert (run / "private-unit-idempotence.log").read_text().strip() == "PRIVATE_TAG_FACTS functions=0"
    driver = ROOT / "experiments/v-verifier/test_private_tag_facts.c"
    for label, source in (("original", fixture), ("candidate", output)):
        command("private-unit-build-" + label, ["clang-18", "-O2", driver, source,
            "-o", build / ("private-tag-" + label)])
        command("private-unit-run-" + label, [build / ("private-tag-" + label)])
    original = (run / "private-unit-run-original.log").read_text().splitlines()
    candidate = (run / "private-unit-run-candidate.log").read_text().splitlines()
    assert original == candidate and len(original) == 254
    summary = {"private_readers_transformed": 4, "supported_callers": 6,
        "cases": 254, "scalar_results": 1524, "differences": 0,
        "unsupported_reader_controls": 13, "idempotent": True,
        "decoded_base_readers": 1, "high_offset_base_recovery_excluded": True,
        "execution_claim": "Host compiler diagnostics; not a KVM closure proof."}
    (run / "private-unit-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
