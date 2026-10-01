#!/usr/bin/env python3
"""Admission record for the unchanged null_blk no-storage source path."""
import argparse
import hashlib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests/component-call-execution"))
from package import CALL_ABI, PROVIDER_TYPE, descriptor, h, load_image, policy

SCHEMA = 0x4e554c4c424c4b01
CONTRACT = h("blk-mq-queue-request")
INTERFACE = h("blk-mq-canonical-frame")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--object", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    pol = policy()
    digest = hashlib.sha256(b"eBPFOS-policy-v1\0" + pol).digest()
    (args.output / "policy.bin").write_bytes(pol)
    image, insns = load_image(args.object, "syscall/ebpfos_component_call", {})
    provider = descriptor("m3-null-blk", digest, image, insns,
        domain=3, use=12, provider_type=PROVIDER_TYPE,
        abi=CALL_ABI, context=304, schema=SCHEMA,
        initial=hashlib.sha256(b"").digest(), contract=CONTRACT,
        interface=INTERFACE, component_id=h("m3-null-blk")[:16],
        elf_digest=hashlib.sha256(args.object.read_bytes()).digest())
    (args.output / "provider.descriptor.bin").write_bytes(provider)
    print(f"M3_NULL_PACKAGE provider_insns={insns}")


if __name__ == "__main__":
    main()
