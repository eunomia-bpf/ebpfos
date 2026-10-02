#!/usr/bin/env python3
"""Build a non-sleepable PM wake and work intent from unchanged Linux C."""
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
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    callback = identifier(spec["callback"])
    native = (args.build.resolve() / spec["source"].removesuffix(".c")).with_suffix(".o")
    queue = pahole(spec["queue_type"], native)
    device = pahole(spec["device_type"], native)
    owner = pahole(spec["owner_type"], native)
    values = {
        "CALLBACK": callback,
        "WORKQUEUE": identifier(spec["workqueue_symbol"]),
        "QSIZE": structure_size(queue),
        "DSIZE": structure_size(device),
        "OSIZE": structure_size(owner),
        "VDEV": field_offset(queue, spec["queue_device_field"]),
        "DPRIV": field_offset(device, spec["device_private_field"]),
        "DEV": field_offset(device, spec["device_dev_field"]),
        "OVDEV": field_offset(owner, spec["owner_device_field"]),
        "OVQ": field_offset(owner, spec["owner_queue_field"]),
        "WORK": field_offset(owner, spec["owner_work_field"]),
        "STOPLOCK": field_offset(owner, spec["owner_stop_lock_field"]),
        "STOP": field_offset(owner, spec["owner_stop_field"]),
        "WAKELOCK": field_offset(owner, spec["owner_wake_lock_field"]),
        "MASK": field_offset(owner, spec["owner_mask_field"]),
        "PROCESSING": field_offset(owner, spec["owner_processing_field"]),
        "MASKBIT": int(spec["mask_bit"]),
    }
    (out / "layout.tsv").write_text("field\toffset\n" + "".join(
        f"{key}\t{value}\n" for key, value in values.items()))
    (out / "owner-bind.tsv").write_text(
        f"{callback}\t{values['VDEV']}\t{values['DPRIV']}\n")
    (out / "route.tsv").write_text("\t".join(map(str, (
        callback, identifier(spec["registration_function"]),
        ",".join(identifier(name) for name in spec["remove_functions"]),
        values["VDEV"], values["DPRIV"], values["OVQ"],
        values["WORK"], values["WORKQUEUE"], "pm_work", values["OVDEV"],
        values["DEV"], values["STOPLOCK"], values["STOP"],
        values["WAKELOCK"], values["MASK"], values["PROCESSING"],
        values["MASKBIT"]))) + "\n")
    llvm = subprocess.check_output(["llvm-config", "--cxxflags", "--ldflags",
                                    "--libs", "core", "passes"], text=True).split()
    for name, source in (("owner-bind", "vq_owner_bind_pass.cpp"),
                         ("route", "vq_work_route_pass.cpp")):
        target = out / ("vq-owner-bind.so" if name == "owner-bind" else
                        "vq-work-route.so")
        run(["clang++", "-fPIC", "-shared", str(Path(__file__).with_name(source)),
             "-o", str(target), *llvm, "-Wl,-z,defs"], out / (name + "-plugin.log"))
    run(["python3", str(ROOT / "tools/componentizer/package/x86_frontend.py"),
         "--source", spec["source"], "--build", str(args.build.resolve()),
         "--out", str(out / "x86")], out / "frontend.log")
    source_ir = out / "x86/sources" / spec["source"].removesuffix(".c") / "source.ll"
    run(["llvm-extract", "-func=" + callback, str(source_ir),
         "-o", str(out / "callback-raw.bc")])
    with (out / "owner-bind.log").open("w") as log:
        subprocess.run(["opt", "-load-pass-plugin=" + str(out / "vq-owner-bind.so"),
                        "-passes=m3-vq-owner-bind,dce,verify",
                        str(out / "callback-raw.bc"), "-o", str(out / "callback.bc")],
                       env={**os.environ, "EBPFOS_VQ_OWNER_BIND_CONFIG":
                            str(out / "owner-bind.tsv")},
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    wrapper = '''/* Generic private-image PM work intent; Linux C is unchanged. */
typedef unsigned long long u64;
typedef unsigned int u32;
struct bpf_raw_tracepoint_args { u64 args[0]; };
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
struct stage { unsigned char queue[QSIZE], device[DSIZE], owner[OSIZE]; };
struct {
    __uint(type, 6); /* BPF_MAP_TYPE_PERCPU_ARRAY */
    __uint(max_entries, 1);
    __uint(key_size, sizeof(u32));
    __uint(value_size, sizeof(struct stage));
} image SEC(".maps");
static void *(*bpf_map_lookup_elem)(void *, const void *) = (void *)1;
extern void CALLBACK(void *);
void *WORKQUEUE;
void _raw_spin_lock(void *lock) {}
void _raw_spin_unlock(void *lock) {}
unsigned long _raw_spin_lock_irqsave(void *lock) { return 0; }
void _raw_spin_unlock_irqrestore(void *lock, unsigned long flags) {}
void pm_stay_awake(void *dev) { *(volatile unsigned char *)dev = 1; }
_Bool queue_work_on(int cpu, void *wq, void *work)
{ *(volatile unsigned char *)work = 1; return 1; }
void *ebpfos_private_owner(void *vq)
{ return *(void **)((char *)*(void **)((char *)vq + VDEV) + DPRIV); }
SEC("raw_tracepoint/ebpfos_vq_pm_work")
u32 ebpfos_vq_pm_work_provider(struct bpf_raw_tracepoint_args *ctx)
{
    u32 key = 0;
    struct stage *s = bpf_map_lookup_elem(&image, &key);
    if (!s) return 0xffffffffU;
    *(void **)(s->queue + VDEV) = s->device;
    *(void **)(s->device + DPRIV) = s->owner;
    *(void **)(s->owner + OVDEV) = s->device;
    *(unsigned char *)(s->owner + STOP) = ctx->args[0];
    *(unsigned char *)(s->owner + PROCESSING) = ctx->args[1];
    *(u32 *)(s->owner + MASK) = ctx->args[2];
    *(unsigned char *)(s->owner + WORK) = 0;
    *(unsigned char *)(s->device + DEV) = 0;
    CALLBACK(s->queue);
    if (ctx->args[0])
        return *(volatile unsigned char *)(s->owner + WORK) == 0 &&
               *(volatile u32 *)(s->owner + MASK) == (u32)ctx->args[2] &&
               *(volatile unsigned char *)(s->owner + PROCESSING) ==
                   (unsigned char)ctx->args[1] ? 0 : 0xffffffffU;
    return *(volatile unsigned char *)(s->owner + WORK) == 1 &&
           *(volatile u32 *)(s->owner + MASK) ==
               ((u32)ctx->args[2] | MASKBIT) &&
           *(volatile unsigned char *)(s->owner + PROCESSING) == 1 &&
           *(volatile unsigned char *)(s->device + DEV) == !ctx->args[1]
           ? 1 : 0xffffffffU;
}
char LICENSE[] SEC("license") = "GPL";
'''
    for token, value in values.items():
        wrapper = re.sub(r"\b" + token + r"\b", str(value), wrapper)
    (out / "wrapper.c").write_text(wrapper)
    run(["clang", "-target", "x86_64-unknown-linux-gnu", "-O2", "-g",
         "-fshort-wchar", "-emit-llvm", "-c", str(out / "wrapper.c"),
         "-o", str(out / "wrapper.bc")], out / "wrapper.log")
    run(["llvm-link", str(out / "callback.bc"), str(out / "wrapper.bc"),
         "-o", str(out / "linked.bc")])
    run(["opt", "-force-attribute=" + callback + ":alwaysinline",
         "-passes=forceattrs,always-inline,default<O2>,verify",
         str(out / "linked.bc"), "-o", str(out / "optimized.bc")], out / "opt.log")
    run(["llvm-extract", "-recursive", "-func=ebpfos_vq_pm_work_provider",
         "-glob=LICENSE", "-glob=image", str(out / "optimized.bc"),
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
