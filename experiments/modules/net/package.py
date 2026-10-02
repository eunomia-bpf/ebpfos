#!/usr/bin/env python3
"""Admission record for the netdev provider."""
import argparse
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from runtime.package_descriptor import (btf_function_ids, effect_imports,
                                        effect_names_header, provider_descriptor)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--objects", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    parser.add_argument("--btf", type=pathlib.Path, required=True)
    parser.add_argument("--source", action="store_true")
    parser.add_argument("--veth", action="store_true")
    parser.add_argument("--veth-source", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    ids_by_name = btf_function_ids(args.btf.read_text())
    driver = "veth" if args.veth or args.veth_source else "dummy"
    object_path = args.objects / (driver + "-provider.bpf.o")
    effects = effect_imports(object_path)
    ids = [ids_by_name[name] for name in effects]
    (args.output / "effect-ids.bin").write_bytes(struct.pack(
        "<" + str(len(ids)) + "I", *ids))
    (args.output / "effect-names.h").write_text(effect_names_header(effects))
    (args.output / "provider.descriptor.bin").write_bytes(
        provider_descriptor())
    print(f"M2_PACKAGE effects={len(ids)}")


if __name__ == "__main__":
    main()
