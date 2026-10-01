#!/usr/bin/env python3
"""Admission records for the netdev provider and per-handle publisher."""
import argparse
import hashlib
import pathlib
import re
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests/component-call-execution"))
from package import (CALL_ABI, PROVIDER_TYPE, PUBLISHER_TYPE, ROOT_ABI,
                     ROOT_SCHEMA, descriptor, h, load_image, p32, p64, policy)

HANDLE = 0xe3000001
ROLE = 0xe3000002
SCHEMA = 0x4e45544445560001
CONTRACT = h("net-device-ops-start-xmit")
INTERFACE = h("net-device-ops-canonical-frame")
ROOT_ID = bytes.fromhex("01000000544f4f520000000000000000")
EFFECTS_CLEAN = ("bpf_ebpfos_effect_net_skb_len",
                 "bpf_ebpfos_effect_net_tx_complete")
EFFECTS_SOURCE = ("bpf_ebpfos_effect_net_skb_len",
                  "bpf_ebpfos_effect_net_lstats_add",
                  "bpf_ebpfos_effect_net_tx_timestamp",
                  "bpf_ebpfos_effect_net_consume_skb")


def btf_id(raw, symbol):
    match = re.search(r"^\[(\d+)\] FUNC '" + re.escape(symbol) + r"'\s", raw, re.M)
    if not match:
        raise ValueError("missing kernel BTF function: " + symbol)
    return int(match.group(1))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--objects", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    parser.add_argument("--btf", type=pathlib.Path, required=True)
    parser.add_argument("--source", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    raw = args.btf.read_text()
    effects = EFFECTS_SOURCE if args.source else EFFECTS_CLEAN
    ids = {name: btf_id(raw, name) for name in effects}
    publish_id = btf_id(raw, "bpf_ebpfos_executor_root_publish")
    (args.output / "effect-ids.bin").write_bytes(struct.pack(
        "<" + str(len(ids)) + "I", *ids.values()))
    (args.output / "publisher-id.bin").write_bytes(struct.pack("<I", publish_id))
    pol = policy()
    digest = hashlib.sha256(b"eBPFOS-policy-v1\0" + pol).digest()
    (args.output / "policy.bin").write_bytes(pol)
    object_path = args.objects / "dummy-provider.bpf.o"
    image, insns = load_image(object_path,
        "syscall/ebpfos_component_call", {name: ("kfunc", ident)
                                        for name, ident in ids.items()})
    provider = descriptor("m2-dummy", digest, image, insns,
        domain=3, use=12, provider_type=PROVIDER_TYPE,
        abi=CALL_ABI, context=304, schema=SCHEMA,
        initial=hashlib.sha256(b"").digest(), contract=CONTRACT,
        interface=INTERFACE, component_id=h("m2-dummy")[:16],
        elf_digest=hashlib.sha256(object_path.read_bytes()).digest())
    content = hashlib.sha256(b"eBPFOS-content-v1\0" + provider).digest()
    manifest = bytearray(6200)
    p32(manifest, 0, 1)
    p32(manifest, 4, 1)
    p64(manifest, 8, HANDLE)
    p64(manifest, 24, ROLE)
    p64(manifest, 32, PROVIDER_TYPE)
    p64(manifest, 40, SCHEMA)
    manifest[56:88] = content
    manifest[88:120] = CONTRACT
    manifest[6168:6200] = h("component-call-platform")
    publisher_obj = args.objects / "publisher.bpf.o"
    pub_image, pub_insns = load_image(publisher_obj,
        "syscall/ebpfos_executor_root_publish",
        {"ebpfos_executor_root_manifest": ("map", 0),
         "bpf_ebpfos_executor_root_publish": ("kfunc", publish_id)})
    publisher = descriptor("m2-publisher", digest, pub_image, pub_insns,
        domain=2, use=10, provider_type=PUBLISHER_TYPE,
        abi=ROOT_ABI, context=56, schema=ROOT_SCHEMA,
        initial=hashlib.sha256(manifest).digest(), value_size=len(manifest),
        component_id=ROOT_ID, capability=1 << 63, effect=1 << 63,
        elf_digest=hashlib.sha256(publisher_obj.read_bytes()).digest())
    (args.output / "provider.descriptor.bin").write_bytes(provider)
    (args.output / "publisher.descriptor.bin").write_bytes(publisher)
    (args.output / "publisher.manifest.bin").write_bytes(manifest)
    print(f"M2_PACKAGE provider_insns={insns} publisher_insns={pub_insns}")


if __name__ == "__main__":
    main()
