#!/usr/bin/env python3
"""Emit minimal typed provider descriptors for component call oracles."""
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
    parser.add_argument("--names", nargs="+",
                        default=["provider", "provider-v2", "provider-noop"])
    args = parser.parse_args()
    output = args.output
    output.mkdir()
    wire = descriptor()
    for name in args.names:
        (output / f"{name}.descriptor.bin").write_bytes(wire)
    if "provider" in args.names:
        (output / "provider.state.bin").write_bytes(struct.pack("<Q", 7))
    print(f"COMPONENT_CALL_PACKAGE_PASS descriptors={len(args.names)} state=7")


if __name__ == "__main__":
    main()
