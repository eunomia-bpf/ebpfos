#!/usr/bin/env python3
"""Admission records for the source-derived character device provider."""
import argparse
import hashlib
import pathlib
import re
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests/component-call-execution"))
from package import (CALL_ABI, PROVIDER_TYPE, descriptor, h, load_image,
                     policy)

SCHEMA = 0x4348415244455601
CONTRACT = h("char-device-file-ops")
INTERFACE = h("file-ops-canonical-frame")
EFFECTS = (
    "bpf_ebpfos_effect_current_handle",
    "bpf_ebpfos_effect_iter_advance",
    "bpf_ebpfos_effect_iter_zero",
    "bpf_ebpfos_effect_clear_user",
    "bpf_ebpfos_effect_signal_pending",
    "bpf_ebpfos_effect_task_flags",
    "bpf_ebpfos_effect_cond_resched",
)


def btf_id(raw, symbol):
    match = re.search(r"^\[(\d+)\] FUNC '" + re.escape(symbol) + r"'\s",
                      raw, re.M)
    if not match:
        raise ValueError("missing kernel BTF function: " + symbol)
    return int(match.group(1))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--objects", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    parser.add_argument("--btf", type=pathlib.Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    pol = policy()
    digest = hashlib.sha256(b"eBPFOS-policy-v1\0" + pol).digest()
    (args.output / "policy.bin").write_bytes(pol)
    raw = args.btf.read_text()
    ids = {name: btf_id(raw, name) for name in EFFECTS}
    (args.output / "effect-ids.bin").write_bytes(struct.pack(
        "<" + str(len(ids)) + "I", *ids.values()))
    object_path = args.objects / "char-provider.bpf.o"
    image, insns = load_image(object_path, "syscall/ebpfos_component_call",
                              {name: ("kfunc", ident)
                               for name, ident in ids.items()})
    provider = descriptor("m3-char", digest, image, insns,
        domain=3, use=12, provider_type=PROVIDER_TYPE,
        abi=CALL_ABI, context=304, schema=SCHEMA,
        initial=hashlib.sha256(b"").digest(), contract=CONTRACT,
        interface=INTERFACE, component_id=h("m3-char")[:16],
        elf_digest=hashlib.sha256(object_path.read_bytes()).digest())
    (args.output / "provider.descriptor.bin").write_bytes(provider)
    print(f"M3_PACKAGE provider_insns={insns}")


if __name__ == "__main__":
    main()
