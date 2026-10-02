#!/usr/bin/env python3
"""Bind a provider's named effect imports to the target kernel's BTF IDs."""

import argparse
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from runtime.package_descriptor import (btf_function_ids, effect_imports,
                                        effect_names_header)


def rebind(object_path, btf_path, out):
    effects = effect_imports(object_path)
    ids = btf_function_ids(btf_path.read_text())
    missing = [name for name in effects if name not in ids]
    if missing:
        raise ValueError(f"kernel BTF has no kfuncs: {missing}")
    out.mkdir(parents=True, exist_ok=True)
    (out / "effect-ids.bin").write_bytes(struct.pack(
        "<" + str(len(effects)) + "I", *(ids[name] for name in effects)))
    (out / "effect-names.h").write_text(effect_names_header(effects))
    print(f"PACKAGE_REBIND effects={len(effects)} object={object_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--object", type=Path, required=True)
    parser.add_argument("--btf", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rebind(args.object, args.btf, args.out)


if __name__ == "__main__":
    main()
