#!/usr/bin/env python3
"""Make a loadable component package and admission record from a BPF object."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests/component-call-execution"))
from elf_image import parse_elf
from package import CALL_ABI, PROVIDER_TYPE, descriptor, h, load_image, policy


def btf_function_ids(raw):
    return {name: int(number) for number, name in re.findall(
        r"^\[(\d+)\] FUNC '([^']+)'\s", raw, re.M)}


def schema_for(ops_type):
    # Existing runtime frame schemas are common to each ops family.
    return {"file_operations": 0x4348415244455601,
            "net_device_ops": 0x4e45544445560001,
            "block_device_operations": 0x424c4b4445560001}.get(
                ops_type, int.from_bytes(h("ops-schema:" + ops_type)[:8], "little"))


def seal(object_path, btf_path, plan_path, out):
    out.mkdir(parents=True, exist_ok=True)
    plan = json.loads(plan_path.read_text())
    parsed = parse_elf(object_path)
    section = parsed["section_by_name"]["syscall/ebpfos_component_call"]
    effects = sorted({rel["symbol"] for rel in parsed["relocations"]
                      if rel["target_index"] == section["index"] and
                      rel["symbol"].startswith("bpf_ebpfos_effect_")})
    ids = btf_function_ids(btf_path.read_text())
    missing = [name for name in effects if name not in ids]
    if missing:
        raise ValueError(f"kernel BTF has no kfuncs: {missing}")
    relocations = {name: ("kfunc", ids[name]) for name in effects}
    unknown = {rel["symbol"] for rel in parsed["relocations"]
               if rel["target_index"] == section["index"]} - set(effects)
    if unknown:
        raise ValueError(f"unresolved BPF relocations: {sorted(unknown)}")
    image, insns = load_image(object_path, "syscall/ebpfos_component_call",
                              relocations)
    pol = policy()
    pol_digest = hashlib.sha256(b"eBPFOS-policy-v1\0" + pol).digest()
    component = "ops:" + plan["table"]
    record = descriptor(component, pol_digest, image, insns,
        domain=3, use=12, provider_type=PROVIDER_TYPE, abi=CALL_ABI,
        context=304, schema=schema_for(plan["ops_type"]),
        initial=hashlib.sha256(b"").digest(),
        contract=h("ops-contract:" + plan["ops_type"]),
        interface=h("ops-frame:" + plan["ops_type"]),
        component_id=h(component)[:16],
        elf_digest=hashlib.sha256(object_path.read_bytes()).digest())
    shutil.copyfile(object_path, out / "provider.bpf.o")
    (out / "policy.bin").write_bytes(pol)
    (out / "effect-ids.bin").write_bytes(struct.pack(
        "<" + str(len(effects)) + "I", *(ids[name] for name in effects)))
    (out / "provider.descriptor.bin").write_bytes(record)
    (out / "effect-names.h").write_text(
        "/* Generated from BPF relocations and kernel BTF. */\n"
        "static const char *const effect_names[] = {\n" +
        "".join(f'    "{name}",\n' for name in effects) + "};\n")
    (out / "method-mask.h").write_text(
        f"#define EBPFOS_PACKAGE_METHOD_MASK 0x{plan['method_mask']:x}ULL\n")
    shutil.copyfile(plan_path, out / "package-plan.json")
    print(f"PACKAGE_SEAL table={plan['table']} insns={insns} effects={len(effects)} "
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
