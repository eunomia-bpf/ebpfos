#!/usr/bin/env python3
"""Admission records for the source-derived character device provider."""
import argparse
import hashlib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests/component-call-execution"))
from package import (CALL_ABI, PROVIDER_TYPE, descriptor, h, load_image,
                     policy)

SCHEMA = 0x4348415244455601
CONTRACT = h("char-device-file-ops")
INTERFACE = h("file-ops-canonical-frame")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--objects", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    pol = policy()
    digest = hashlib.sha256(b"eBPFOS-policy-v1\0" + pol).digest()
    (args.output / "policy.bin").write_bytes(pol)
    object_path = args.objects / "char-provider.bpf.o"
    image, insns = load_image(object_path, "syscall/ebpfos_component_call", {})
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
