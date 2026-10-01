#!/usr/bin/env python3
"""Admission record for the netdev provider."""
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

SCHEMA = 0x4e45544445560001
CONTRACT = h("net-device-ops-contract")
INTERFACE = h("net-device-ops-canonical-frame")
EFFECTS_CLEAN = ("bpf_ebpfos_effect_net_skb_len",
                 "bpf_ebpfos_effect_net_tx_complete",
                 "bpf_ebpfos_effect_net_validate_addr",
                 "bpf_ebpfos_effect_net_set_mac_addr",
                 "bpf_ebpfos_effect_net_lstats_read",
                 "bpf_ebpfos_effect_net_carrier_set")
EFFECTS_SOURCE = ("bpf_ebpfos_effect_net_skb_len",
                  "bpf_ebpfos_effect_net_lstats_add",
                  "bpf_ebpfos_effect_net_tx_timestamp",
                  "bpf_ebpfos_effect_net_consume_skb",
                  "bpf_ebpfos_effect_net_lstats_read",
                  "bpf_ebpfos_effect_net_carrier_set",
                  "bpf_ebpfos_effect_net_validate_addr",
                  "bpf_ebpfos_effect_net_set_mac_addr")
EFFECTS_VETH = ("bpf_ebpfos_effect_net_peer_forward",
                "bpf_ebpfos_effect_net_peer_rx_mode",
                "bpf_ebpfos_effect_net_native_xmit")
EFFECTS_VETH_SOURCE = (
    "bpf_ebpfos_effect_net_consume_skb",
    "bpf_ebpfos_effect_net_native_xmit",
    "bpf_ebpfos_effect_net_peer_forward_plain",
    "bpf_ebpfos_effect_net_peer_ifindex",
    "bpf_ebpfos_effect_net_peer_rx_mode",
    "bpf_ebpfos_effect_net_private_atomic64_add",
    "bpf_ebpfos_effect_net_skb_headlen",
    "bpf_ebpfos_effect_net_skb_len",
    "bpf_ebpfos_effect_net_skb_might_realloc",
    "bpf_ebpfos_effect_net_skb_pull_tail",
    "bpf_ebpfos_effect_net_skb_queue_mapping",
    "bpf_ebpfos_effect_net_swstats_tx_add",
    "bpf_ebpfos_effect_net_tx_timestamp",
)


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
    parser.add_argument("--veth", action="store_true")
    parser.add_argument("--veth-source", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    raw = args.btf.read_text()
    effects = (EFFECTS_VETH_SOURCE if args.veth_source else EFFECTS_VETH
               if args.veth else EFFECTS_SOURCE if args.source else EFFECTS_CLEAN)
    ids = {name: btf_id(raw, name) for name in effects}
    (args.output / "effect-ids.bin").write_bytes(struct.pack(
        "<" + str(len(ids)) + "I", *ids.values()))
    pol = policy()
    digest = hashlib.sha256(b"eBPFOS-policy-v1\0" + pol).digest()
    (args.output / "policy.bin").write_bytes(pol)
    driver = "veth" if args.veth or args.veth_source else "dummy"
    object_path = args.objects / (driver + "-provider.bpf.o")
    image, insns = load_image(object_path,
        "syscall/ebpfos_component_call", {name: ("kfunc", ident)
                                        for name, ident in ids.items()})
    provider = descriptor("m2-" + driver, digest, image, insns,
        domain=3, use=12, provider_type=PROVIDER_TYPE,
        abi=CALL_ABI, context=304, schema=SCHEMA,
        initial=hashlib.sha256(b"").digest(), contract=CONTRACT,
        interface=INTERFACE, component_id=h("m2-" + driver)[:16],
        elf_digest=hashlib.sha256(object_path.read_bytes()).digest())
    (args.output / "provider.descriptor.bin").write_bytes(provider)
    print(f"M2_PACKAGE provider_insns={insns}")


if __name__ == "__main__":
    main()
