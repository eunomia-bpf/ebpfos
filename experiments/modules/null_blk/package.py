#!/usr/bin/env python3
"""Admission record for the unchanged null_blk no-storage source path."""
import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from runtime.package_descriptor import provider_descriptor


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--object", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "provider.descriptor.bin").write_bytes(
        provider_descriptor())
    print("M3_NULL_PACKAGE descriptor=typed")


if __name__ == "__main__":
    main()
