#!/usr/bin/env python3
"""Compile an unchanged virtqueue NAPI callback into an IRQ effect intent."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

from build_block_completion import ROOT, identifier, run
from build_route import field_offset, pahole
from build_vq_event import structure_size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", type=Path)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    spec = json.loads(args.contract.read_text())
    mode = spec.get("effect_mode", "rx")
    if mode not in ("rx", "tx"):
        raise ValueError(f"unknown NAPI effect mode: {mode}")
    callback = identifier(spec["callback"])
    source = spec["source"]
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    native = (args.build.resolve() / source.removesuffix(".c")).with_suffix(".o")
    queue = pahole(spec["queue_type"], native)
    device = pahole(spec["device_type"], native)
    owner = pahole(spec["owner_type"], native)
    element = pahole(spec["element_type"], native)
    offsets = {
        "VDEV": field_offset(queue, spec["queue_device_field"]),
        "INDEX": field_offset(queue, spec["queue_index_field"]),
        "DPRIV": field_offset(device, spec["device_private_field"]),
        "ARRAY": field_offset(owner, spec["owner_array_field"]),
        "EQUEUE": field_offset(element, spec["element_queue_field"]),
        "NAPI": field_offset(element, spec["element_napi_field"]),
    }
    if mode == "rx":
        offsets["CALLS"] = field_offset(element, spec["element_calls_field"])
    else:
        netdev = pahole(spec["net_device_type"], native)
        txqueue = pahole(spec["netdev_queue_type"], native)
        napi = pahole(spec["napi_type"], native)
        stats = pahole(spec["stats_type"], native)
        offsets.update({
            "DEV": field_offset(owner, spec["owner_device_field"]),
            "TXQ": field_offset(netdev, spec["net_device_tx_field"]),
            "TXSTATE": field_offset(txqueue, spec["netdev_queue_state_field"]),
            "WEIGHT": field_offset(napi, spec["napi_weight_field"]),
            "WAKE": field_offset(element, spec["element_stats_field"]) +
                    field_offset(stats, spec["stats_wake_field"]),
        })
    divisor = int(spec["queue_index_divisor"])
    if divisor < 1:
        raise ValueError("queue index divisor must be positive")
    (out / "layout.tsv").write_text(
        "field\toffset\n" + "".join(f"{key}\t{value}\n"
                                  for key, value in offsets.items()))
    (out / "owner-bind.tsv").write_text(
        f"{callback}\t{offsets['VDEV']}\t{offsets['DPRIV']}\n")
    (out / "route.tsv").write_text("\t".join(map(str, (
        callback, identifier(spec["registration_function"]),
        ",".join(identifier(name) for name in spec["remove_functions"]),
        identifier(spec["element_type"]), offsets["VDEV"],
        offsets["DPRIV"], offsets["INDEX"], offsets["ARRAY"],
        structure_size(element), offsets["EQUEUE"], offsets["NAPI"],
        offsets.get("CALLS", 4294967295), divisor,
        int(spec.get("queue_index_bias", 0)),
        3 if mode == "tx" else 0))) + "\n")
    llvm = subprocess.check_output(["llvm-config", "--cxxflags", "--ldflags",
                                    "--libs", "core", "passes"], text=True).split()
    run(["clang++", "-fPIC", "-shared",
         str(Path(__file__).with_name("vq_owner_bind_pass.cpp")),
         "-o", str(out / "vq-owner-bind.so"), *llvm, "-Wl,-z,defs"],
        out / "plugin.log")
    run(["clang++", "-fPIC", "-shared",
         str(Path(__file__).with_name("vq_napi_route_pass.cpp")),
         "-o", str(out / "vq-napi-route.so"), *llvm, "-Wl,-z,defs"],
        out / "route-plugin.log")
    run(["python3", str(ROOT / "tools/componentizer/package/x86_frontend.py"),
         "--source", source, "--build", str(args.build.resolve()),
         "--out", str(out / "x86")], out / "frontend.log")
    source_ir = out / "x86/sources" / source.removesuffix(".c") / "source.ll"
    run(["llvm-extract", "-func=" + callback, str(source_ir),
         "-o", str(out / "callback-raw.bc")])
    with (out / "owner-bind.log").open("w") as log:
        subprocess.run(["opt", "-load-pass-plugin=" + str(out / "vq-owner-bind.so"),
                        "-passes=m3-vq-owner-bind,dce,verify",
                        str(out / "callback-raw.bc"), "-o", str(out / "callback.bc")],
                       env={**os.environ, "EBPFOS_VQ_OWNER_BIND_CONFIG":
                            str(out / "owner-bind.tsv")},
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    wrapper = '''/* Private effect image; the source callback is unchanged. */
typedef unsigned long long u64;
typedef unsigned int u32;
typedef unsigned short u16;
struct bpf_raw_tracepoint_args { u64 args[0]; };
#define SEC(name) __attribute__((section(name), used))
extern void CALLBACK(void *);
void *ebpfos_private_owner(void *vq)
{ return *(void **)((char *)vq + VQ_OWNER); }
_Bool napi_schedule_prep(void *napi)
{ return *(volatile u64 *)napi != 0; }
void virtqueue_disable_cb(void *vq)
{ ++*(volatile u32 *)((char *)vq + MARKER); }
void __napi_schedule(void *napi)
{ *(volatile u32 *)((char *)napi + 8) = 1; }
SEC("raw_tracepoint/ebpfos_vq_napi")
u32 ebpfos_vq_napi_provider(struct bpf_raw_tracepoint_args *ctx)
{
    unsigned char vq[QSIZE] = {};
    unsigned char owner[OSIZE] = {};
    unsigned char element[ESIZE] = {};
    u32 eligible = !!ctx->args[0];
    *(void **)(vq + VQ_OWNER) = owner;
    *(u32 *)(vq + INDEX) = 0;
    *(void **)(owner + ARRAY) = element;
    *(u64 *)(element + NAPI) = eligible;
    CALLBACK(vq);
    u16 calls = *(volatile u16 *)(element + CALLS);
    u32 disabled = *(volatile u32 *)(vq + MARKER);
    u32 scheduled = *(volatile u32 *)(element + NAPI + 8);
    return calls == 1 && disabled == eligible && scheduled == eligible
           ? 1 : 0xffffffffU;
}
char LICENSE[] SEC("license") = "GPL";
'''
    if mode == "tx":
        wrapper = '''/* Private NAPI and queue-wake image; source C is unchanged. */
typedef unsigned long long u64;
typedef unsigned int u32;
struct bpf_raw_tracepoint_args { u64 args[0]; };
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
struct stage {
    unsigned char vq[QSIZE], owner[OSIZE], element[ESIZE];
    unsigned char netdev[DSIZE], txq[TSIZE];
};
struct {
    __uint(type, 6); /* BPF_MAP_TYPE_PERCPU_ARRAY */
    __uint(max_entries, 1);
    __uint(key_size, sizeof(u32));
    __uint(value_size, sizeof(struct stage));
} stage SEC(".maps");
static void *(*bpf_map_lookup_elem)(void *, const void *) = (void *)1;
extern void CALLBACK(void *);
void *ebpfos_private_owner(void *vq)
{ return *(void **)((char *)vq + VQ_OWNER); }
_Bool napi_schedule_prep(void *napi)
{ return *(volatile u64 *)napi != 0; }
void virtqueue_disable_cb(void *vq)
{ ++*(volatile u32 *)((char *)vq + MARKER); }
void __napi_schedule(void *napi)
{ *(volatile u32 *)((char *)napi + 8) = 1; }
void netif_tx_wake_queue(void *txq)
{ *(volatile u32 *)((char *)txq + 8) = 1; }
SEC("raw_tracepoint/ebpfos_vq_napi")
u32 ebpfos_vq_napi_provider(struct bpf_raw_tracepoint_args *ctx)
{
    u32 key = 0;
    struct stage *image = bpf_map_lookup_elem(&stage, &key);
    if (!image)
        return 0xffffffffU;
    unsigned char *vq = image->vq, *owner = image->owner;
    unsigned char *element = image->element;
    unsigned char *netdev = image->netdev, *txq = image->txq;
    u32 eligible = !!ctx->args[0];
    u32 weight = !!ctx->args[1];
    u32 stopped = !!ctx->args[2];
    *(u32 *)(vq + MARKER) = 0;
    *(u32 *)(element + NAPI + 8) = 0;
    *(u64 *)(element + WAKE) = 0;
    *(u32 *)(txq + 8) = 0;
    *(void **)(vq + VQ_OWNER) = owner;
    *(u32 *)(vq + INDEX) = BIAS;
    *(void **)(owner + ARRAY) = element;
    *(void **)(owner + DEV) = netdev;
    *(void **)(element + EQUEUE) = vq;
    *(u64 *)(element + NAPI) = eligible;
    *(u32 *)(element + NAPI + WEIGHT) = weight;
    *(void **)(netdev + TXQ) = txq;
    *(u64 *)(txq + TXSTATE) = stopped;
    CALLBACK(vq);
    u32 disabled = *(volatile u32 *)(vq + MARKER);
    u32 scheduled = *(volatile u32 *)(element + NAPI + 8);
    u64 wakes = *(volatile u64 *)(element + WAKE);
    u32 woke = *(volatile u32 *)(txq + 8);
    if (!weight)
        return disabled == 1 && !scheduled && wakes == stopped &&
               woke == stopped ? 0xffffffffU : 0xfffffffeU;
    return disabled == 1 + eligible && scheduled == eligible &&
           !wakes && !woke ? 1 : 0xffffffffU;
}
char LICENSE[] SEC("license") = "GPL";
'''
    # The selected closure reads only the owner array pointer. Preserve its
    # native offset without allocating unrelated owner fields on BPF stack.
    marker = offsets["INDEX"] + 8
    if marker + 4 > structure_size(queue):
        raise ValueError("no private virtqueue marker space")
    values = {"CALLBACK": callback, "QSIZE": structure_size(queue),
              "OSIZE": max(offsets["ARRAY"] + 8,
                           offsets.get("DEV", 0) + (8 if mode == "tx" else 0)),
              "ESIZE": structure_size(element), "MARKER": marker,
              "VQ_OWNER": 0, **offsets}
    if mode == "tx":
        values.update(DSIZE=offsets["TXQ"] + 8,
                      TSIZE=offsets["TXSTATE"] + 8,
                      BIAS=int(spec["queue_index_bias"]))
    for token, value in values.items():
        wrapper = re.sub(r"\b" + token + r"\b", str(value), wrapper)
    (out / "wrapper.c").write_text(wrapper)
    run(["clang", "-target", "x86_64-unknown-linux-gnu", "-O2",
         "-g" if mode == "tx" else "-g0",
         "-fshort-wchar", "-emit-llvm", "-c", str(out / "wrapper.c"),
         "-o", str(out / "wrapper.bc")], out / "wrapper.log")
    run(["llvm-link", str(out / "callback.bc"), str(out / "wrapper.bc"),
         "-o", str(out / "linked.bc")])
    run(["opt", "-force-attribute=" + callback + ":alwaysinline",
         "-passes=forceattrs,always-inline,default<O2>,verify",
         str(out / "linked.bc"), "-o", str(out / "optimized.bc")],
        out / "opt.log")
    run(["llvm-extract", "-recursive", "-func=ebpfos_vq_napi_provider",
         "-glob=LICENSE", *(["-glob=stage"] if mode == "tx" else []),
         str(out / "optimized.bc"),
         "-o", str(out / "entry.bc")])
    env = dict(os.environ, P_X86_TABLE=str(
        ROOT / "experiments/p-planner/x86-asm-table-round7.tsv"))
    with (out / "lower.log").open("w") as log:
        subprocess.run(["opt", "-load-pass-plugin=" + str(out / "x86/x86-ir-pass.so"),
                        "-passes=p-x86-lower,verify", str(out / "entry.bc"),
                        "-o", str(out / "bpf.bc")], env=env, stdout=log,
                       stderr=subprocess.STDOUT, check=True)
    caps = out / "capabilities.tsv"
    caps.write_text("import\tcontexts\tmay_sleep\n")
    run(["python3", str(Path(__file__).with_name("filter.py")), str(out / "bpf.bc"),
         "--context", "irq", "--capabilities", str(caps),
         "--report", str(out / "imports.tsv")], out / "filter.log")
    run(["llc", "-march=bpf", "-filetype=obj", str(out / "bpf.bc"),
         "-o", str(out / "restricted.bpf.o")], out / "codegen.log")
    print(out / "restricted.bpf.o")


if __name__ == "__main__":
    main()
