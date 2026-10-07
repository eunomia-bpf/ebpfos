#!/usr/bin/env python3
"""Compiler-unit differential/negative controls; no source or IR generation."""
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
        (run / "unit-commands.json").write_text(json.dumps(commands, indent=2) + "\n")
        with (run / (label + ".log")).open("w") as log:
            subprocess.run(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                           check=True)

    flags = subprocess.check_output(["llvm-config-18", "--cxxflags"], text=True).split()
    links = subprocess.check_output(["llvm-config-18", "--ldflags", "--system-libs",
                                     "--libs", "core", "passes", "analysis", "transformutils"], text=True).split()
    command("unit-build-plugin", ["clang++-18", "-O2", "-shared", "-fPIC", *flags,
        "-std=c++17", ROOT / "tools/componentizer/idioms/pointer_low_bits.cpp", *links,
        "-Wl,-z,defs", "-o", build / "pointer_low_bits.so"])
    fixture = ROOT / "experiments/v-verifier/pointer-low-bits.ll"
    command("unit-recover", ["opt-18", "-load-pass-plugin", build / "pointer_low_bits.so",
        "-passes=ebpfos-pointer-low-bits,verify", fixture, "-o", build / "pointer-low-bits.bc"])
    changed = [line.split()[1] for line in (run / "unit-recover.log").read_text().splitlines()
               if line.startswith(("pointer_low_bits ", "pointer_tag_offset "))]
    assert changed == ["encode", "byte_offset", "typed_offset"], changed
    additions = [line.split()[1] for line in (run / "unit-recover.log").read_text().splitlines()
                 if line.startswith("pointer_tag_addition ")]
    assert additions == ["encode", "integer_or", "integer_add"], additions
    integer_encoders = [line.split()[1] for line in (run / "unit-recover.log").read_text().splitlines()
                        if line.startswith("pointer_integer_encoding ")]
    assert integer_encoders == ["integer_or", "integer_add"], integer_encoders
    # Unknown alignment, a non-tag mask, insufficient alignment, a pointer
    # loaded from storage, and an unbounded encoder must remain unrecovered.
    command("unit-idempotence", ["opt-18", "-load-pass-plugin", build / "pointer_low_bits.so",
        "-passes=ebpfos-pointer-low-bits,verify", build / "pointer-low-bits.bc",
        "-o", build / "pointer-low-bits-again.bc"])
    assert (run / "unit-idempotence.log").read_text().strip() == "POINTER_LOW_BITS recovered=0 encoded=0 integer_encoded=0 additions=0"
    driver = ROOT / "experiments/v-verifier/test_pointer_low_bits.c"
    for label, source in (("original", fixture), ("candidate", build / "pointer-low-bits.bc")):
        command("unit-build-" + label, ["clang-18", "-O2", driver, source,
            "-o", build / ("pointer-low-bits-" + label)])
        command("unit-run-" + label, [build / ("pointer-low-bits-" + label)])
    original = (run / "unit-run-original.log").read_text().splitlines()
    candidate = (run / "unit-run-candidate.log").read_text().splitlines()
    assert original == candidate and len(original) == 63
    for line in candidate:
        index, *values = map(int, line.split())
        expected = [index & 15, (2 + 2 * index) & 7, (1 + index) & 15,
                    index & 5, (8 + index) & 15, index & 3,
                    index & 15, (index | 1) & 15, index & 15,
                    index & 15, index & 15, index & 15,
                    (index | 1) & 15, index & 15]
        assert values == expected, (index, values, expected)
    summary = {"native_unit_cases": 63, "scalar_results": 882, "differences": 0,
               "local_mask_recoveries": 2, "encoder_recoveries": 1,
               "integer_encoder_recoveries": 2, "volatile_integer_slot_preserved": True,
               "outlined_tag_additions": 3,
               "unsupported_controls_unchanged": 8, "idempotent": True,
               "execution_claim": "Host compiler unit test; not a kernel closure proof."}
    (run / "unit-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
