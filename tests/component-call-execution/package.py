#!/usr/bin/env python3
"""Emit minimal typed provider descriptors for component call oracles."""
import argparse
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from runtime.package_descriptor import provider_descriptor


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=pathlib.Path, required=True)
    parser.add_argument("--names", nargs="+",
                        default=["provider", "provider-v2", "provider-noop"])
    args = parser.parse_args()
    output = args.output
    output.mkdir()
    wire = provider_descriptor()
    for name in args.names:
        (output / f"{name}.descriptor.bin").write_bytes(wire)
    if "provider" in args.names:
        (output / "provider.state.bin").write_bytes(struct.pack("<Q", 7))
    print(f"COMPONENT_CALL_PACKAGE_PASS descriptors={len(args.names)} state=7")


if __name__ == "__main__":
    main()
