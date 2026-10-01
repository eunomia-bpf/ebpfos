#!/usr/bin/env python3
"""Emit the minimal provider admission descriptor for the call oracles."""
import argparse
import pathlib
import struct


def descriptor():
    data = bytearray(1024)
    struct.pack_into("<8sHHI", data, 0, b"EBPFDES1", 1, 1024, 1024)
    struct.pack_into("<II", data, 20, 3, 12)  # component, call provider
    struct.pack_into("<QII", data, 496, 0x454243414C4C0001, 1, 304)
    struct.pack_into("<I", data, 536, 31)  # BPF_PROG_TYPE_SYSCALL
    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=pathlib.Path, required=True)
    output = parser.parse_args().output
    output.mkdir()
    wire = descriptor()
    for name in ("provider", "provider-v2", "provider-noop"):
        (output / f"{name}.descriptor.bin").write_bytes(wire)
    (output / "provider.manifest.bin").write_bytes(struct.pack("<Q", 7))
    print("COMPONENT_CALL_PACKAGE_PASS descriptors=3 state=7")


if __name__ == "__main__":
    main()
