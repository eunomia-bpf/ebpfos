#!/usr/bin/env python3
"""Build an IRQ event-work drain intent from unchanged Linux callback C."""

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
    kinds = ("queue", "device", "owner", "embedded", "event")
    layout = {kind: pahole(spec[kind + "_type"], native) for kind in kinds}
    values = {
        "CALLBACK": callback,
        "QSIZE": structure_size(layout["queue"]),
        "DSIZE": structure_size(layout["device"]),
        "HSIZE": structure_size(layout["owner"]),
        "VSIZE": structure_size(layout["embedded"]),
        "ESIZE": structure_size(layout["event"]),
        "VDEV": field_offset(layout["queue"], spec["queue_device_field"]),
        "DPRIV": field_offset(layout["device"], spec["device_private_field"]),
        "EVQ": field_offset(layout["embedded"], spec["embedded_queue_field"]),
        "VQP": field_offset(layout["embedded"], spec["embedded_queue_field"])
        + field_offset(pahole(spec["embedded_queue_type"], native),
                       spec["embedded_queue_pointer_field"]),
        "STOP": field_offset(layout["embedded"], spec["embedded_stop_field"]),
        "WORK": field_offset(layout["event"], spec["event_work_field"]),
    }
    (out / "layout.tsv").write_text(
        "field\toffset\n" + "".join(f"{key}\t{value}\n"
                                  for key, value in values.items()))
    (out / "route.tsv").write_text("\t".join(map(str, (
        callback, identifier(spec["registration_function"]),
        ",".join(identifier(name) for name in spec["remove_functions"]),
        values["VQP"], values["EVQ"], 0, "work", values["STOP"],
        values["WORK"], identifier(spec["workqueue_symbol"])))) + "\n")
    llvm = subprocess.check_output(["llvm-config", "--cxxflags", "--ldflags",
                                    "--libs", "core", "passes"], text=True).split()
    run(["clang++", "-fPIC", "-shared",
         str(Path(__file__).with_name("vq_drain_route_pass.cpp")),
         "-o", str(out / "vq-drain-route.so"), *llvm, "-Wl,-z,defs"],
        out / "route-plugin.log")
    run(["python3", str(ROOT / "tools/componentizer/package/x86_frontend.py"),
         "--source", spec["source"], "--build", str(args.build.resolve()),
         "--out", str(out / "x86")], out / "frontend.log")
    source_ir = out / "x86/sources" / spec["source"].removesuffix(".c") / "source.ll"
    run(["llvm-extract", "-func=" + callback, str(source_ir),
         "-o", str(out / "callback.bc")])
    wrapper = '''/* Generic event-work drain image; Linux callback C is unchanged. */
typedef unsigned long long u64;
typedef unsigned int u32;
struct bpf_raw_tracepoint_args { u64 args[0]; };
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
struct stage {
    unsigned char queue[QSIZE], device[DSIZE];
    unsigned char owner[HSIZE + VSIZE], event[ESIZE];
    u32 requested, consumed, disables, enables, queued;
};
struct {
    __uint(type, 6); /* BPF_MAP_TYPE_PERCPU_ARRAY */
    __uint(max_entries, 1);
    __uint(key_size, sizeof(u32));
    __uint(value_size, sizeof(struct stage));
} image SEC(".maps");
static void *(*bpf_map_lookup_elem)(void *, const void *) = (void *)1;
void *system_freezable_wq = (void *)(u64)1;
extern void CALLBACK(void *);
unsigned long _raw_spin_lock_irqsave(void *lock) { return 0; }
void _raw_spin_unlock_irqrestore(void *lock, unsigned long flags) { }
void virtqueue_disable_cb(void *vq)
{ ++((struct stage *)vq)->disables; }
void *virtqueue_get_buf(void *vq, u32 *len)
{
    struct stage *s = vq;
    u32 index = *len;
    if (index >= 3 || index >= s->requested) return (void *)0;
    *len = index + 1;
    s->consumed = index + 1;
    return s->event;
}
_Bool virtqueue_enable_cb(void *vq)
{
    ++((struct stage *)vq)->enables;
    return 1;
}
_Bool queue_work_on(int cpu, void *wq, void *work)
{
    struct stage *s = (void *)((char *)work - WORK -
        __builtin_offsetof(struct stage, event));
    ++s->queued;
    return 1;
}
SEC("raw_tracepoint/ebpfos_vq_event_drain")
u32 ebpfos_vq_event_drain_provider(struct bpf_raw_tracepoint_args *ctx)
{
    u32 key = 0;
    struct stage *s = bpf_map_lookup_elem(&image, &key);
    if (!s) return 0xffffffffU;
    s->requested = ctx->args[0] & 3;
    s->consumed = s->disables = s->enables = s->queued = 0;
    *(void **)(s->queue + VDEV) = s->device;
    *(void **)(s->device + DPRIV) = s->owner;
    *(void **)(s->owner + HSIZE + VQP) = s->queue;
    *(unsigned char *)(s->owner + HSIZE + STOP) = !!ctx->args[1];
    CALLBACK(s->queue);
    return !ctx->args[2] && s->consumed == s->requested &&
           s->queued == (ctx->args[1] ? 0 : s->requested) &&
           s->disables == 1 && s->enables == 1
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
    run(["llvm-extract", "-recursive", "-func=ebpfos_vq_event_drain_provider",
         "-glob=LICENSE", "-glob=image", "-glob=system_freezable_wq",
         str(out / "optimized.bc"), "-o", str(out / "entry.bc")])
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
