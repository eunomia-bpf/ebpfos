#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Validate and bind the first donor-derived KOperation family manifest."""

import argparse
import hashlib
import json
from pathlib import Path


EXPECTED_KEYS = {
    "architecture", "capabilities", "component_identity", "donor",
    "effects", "family", "format_version", "native_lowering",
    "preconditions", "proof_lowering", "status",
}
DONOR_SHA = "5b130b6ec8c44006fd7768acb7b2c8b506ea038b"
FRAMEWORK_SHA = "a03114efd0720dff230388f7e160e427e54ea31b"


def fail(message: str) -> None:
    raise SystemExit(message)


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    value = json.loads(args.manifest.read_text())
    if not isinstance(value, dict) or set(value) != EXPECTED_KEYS:
        fail("manifest schema mismatch")
    if args.manifest.read_bytes() != canonical(value):
        fail("manifest is not canonical JSON")
    if (value["format_version"] != 1 or value["architecture"] != "x86_64"
            or not isinstance(value["family"], str) or not value["family"]):
        fail("manifest identity mismatch")
    donor = value["donor"]
    if (not isinstance(donor, dict) or donor.get("repository") !=
            "https://github.com/eunomia-bpf/bpf-benchmark.git"
            or donor.get("commit") != DONOR_SHA
            or donor.get("framework_gitlink") != FRAMEWORK_SHA):
        fail("donor provenance mismatch")
    files = donor.get("files")
    if not isinstance(files, list) or not files:
        fail("donor file mapping mismatch")
    sources: set[str] = set()
    for item in files:
        if (not isinstance(item, dict) or set(item) !=
                {"adapted_to", "license", "role", "sha256", "source"}
                or item["license"] != "GPL-2.0"
                or len(item["sha256"]) != 64
                or not isinstance(item["adapted_to"], list)
                or not item["adapted_to"]
                or not set(item["adapted_to"]).issubset({
                    "tools/koperation/kop_core.c",
                    "tools/koperation/kop_core.h",
                })):
            fail("invalid donor file provenance")
        if item["source"] in sources:
            fail("duplicate donor source provenance")
        sources.add(item["source"])
    excluded = donor.get("excluded")
    required_exclusions = [
        "module/x86/bpf_x86_native_lab.c",
        "native-sim/libnativeloader",
        "native-sim/loader",
    ]
    if excluded != required_exclusions or any(
            source == required_exclusions[0]
            or source.startswith(required_exclusions[1] + "/")
            or source.startswith(required_exclusions[2] + "/")
            for source in sources):
        fail("unsafe or bulk donor exclusions changed")
    for key in ("capabilities", "effects", "preconditions"):
        if (not isinstance(value[key], list) or not value[key]
                or not all(isinstance(item, str) and item for item in value[key])):
            fail(f"invalid {key}")
    if (value["component_identity"] != "canonical-ebpf-required-not-yet-bound"
            or value["status"] != "host-differential-only"
            or value["proof_lowering"] != "vanilla-ebpf-insn-sequence"
            or value["native_lowering"] != "descriptor-derived-x86-bytes"):
        fail("completion boundary mismatch")
    digest = hashlib.sha256(canonical(value)).digest()
    args.output.write_text(
        "/* SPDX-License-Identifier: GPL-2.0 */\n"
        "#ifndef EBPFOS_KOP_MANIFEST_GENERATED_H\n"
        "#define EBPFOS_KOP_MANIFEST_GENERATED_H\n"
        "#define EBPFOS_KOP_MANIFEST_SHA256_BYTES "
        + ",".join(f"0x{byte:02x}" for byte in digest) + "\n"
        f"#define EBPFOS_KOP_MANIFEST_SHA256_HEX \"{digest.hex()}\"\n"
        "#endif\n"
    )


if __name__ == "__main__":
    main()
