#!/usr/bin/env python3
"""Package a BPF provider with its typed L1 descriptor and effect IDs."""

import argparse
import json
from pathlib import Path
import shutil
import struct
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from runtime.package_descriptor import (btf_function_ids, effect_imports,
                                        effect_names_header, provider_descriptor)


def seal(object_path, btf_path, plan_path, out):
    out.mkdir(parents=True, exist_ok=True)
    plan = json.loads(plan_path.read_text())
    effects = effect_imports(object_path)
    ids = btf_function_ids(btf_path.read_text())
    missing = [name for name in effects if name not in ids]
    if missing:
        raise ValueError(f"kernel BTF has no kfuncs: {missing}")

    shutil.copyfile(object_path, out / "provider.bpf.o")
    (out / "provider.descriptor.bin").write_bytes(provider_descriptor())
    (out / "effect-ids.bin").write_bytes(struct.pack(
        "<" + str(len(effects)) + "I", *(ids[name] for name in effects)))
    (out / "effect-names.h").write_text(effect_names_header(effects))
    (out / "method-mask.h").write_text(
        f"#define EBPFOS_PACKAGE_METHOD_MASK 0x{plan['method_mask']:x}ULL\n")
    shutil.copyfile(plan_path, out / "package-plan.json")
    print(f"PACKAGE_SEAL table={plan['table']} effects={len(effects)} "
          f"mask=0x{plan['method_mask']:x}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--object", type=Path, required=True)
    parser.add_argument("--btf", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    seal(args.object, args.btf, args.plan, args.out)


if __name__ == "__main__":
    main()
