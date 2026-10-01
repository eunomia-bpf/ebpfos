#!/usr/bin/env python3
"""Build a non-sleepable IRQ provider and native route from a field contract."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

from build_block_completion import ROOT, run
from build_route import field_offset, pahole


def size(layout):
    matches = re.findall(r"^\t/\* size: (\d+),", layout, re.M)
    if len(matches) != 1:
        raise ValueError("native BTF structure size missing")
    return int(matches[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", type=Path)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    spec = json.loads(args.contract.read_text())
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    build = args.build.resolve()
    native = build / "vmlinux"
    owner = pahole(spec["owner_type"], native)
    device = pahole(spec["device_type"], native)
    offsets = {name: field_offset(device, spec[name]) for name in
               ("owner_field", "mmio_field", "counter_field", "wait_field",
                "async_field", "flags_field")}
    array_offset = field_offset(owner, spec["array_field"])
    mmio = pahole(spec["mmio_type"], native)
    status_offset = field_offset(mmio, spec["status_field"])
    (out / "route.tsv").write_text("\t".join(map(str, (
        spec["callback"], spec["lock"], offsets["owner_field"],
        array_offset, size(device), offsets["mmio_field"], status_offset,
        offsets["counter_field"],
        offsets["wait_field"], offsets["async_field"],
        offsets["flags_field"], spec["shared_mask"],
        spec["mode_mask"], spec["mode_value"]))) + "\n")
    llvm = subprocess.check_output(["llvm-config", "--cxxflags", "--ldflags",
                                    "--libs", "core", "passes"], text=True).split()
    run(["clang++", "-fPIC", "-shared", str(Path(__file__).with_name("irq_route_pass.cpp")),
         "-o", str(out / "irq-route-pass.so"), *llvm, "-Wl,-z,defs"])
    run(["clang++", "-fPIC", "-shared", str(Path(__file__).with_name("private_mmio_pass.cpp")),
         "-o", str(out / "private-mmio-pass.so"), *llvm, "-Wl,-z,defs"])
    run(["python3", str(ROOT / "tools/componentizer/package/x86_frontend.py"),
         "--source", spec["source"], "--build", str(build), "--out", str(out / "x86")],
        out / "frontend.log")
    source_ir = out / "x86/sources" / spec["source"].removesuffix(".c") / "source.ll"
    run(["llvm-extract", "-recursive", "-func=" + spec["callback"], str(source_ir),
         "-o", str(out / "callback.bc")])
    image = array_offset + size(device)
    wrapper = '''/* Generated private image; the driver callback is unchanged. */
typedef unsigned long long u64;
typedef unsigned int u32;
struct bpf_raw_tracepoint_args { u64 args[0]; };
#define SEC(name) __attribute__((section(name), used))
extern int CALLBACK(int, void *);
struct { int value; } LOCK;
void _raw_spin_lock(void *lock) {}
void _raw_spin_unlock(void *lock) {}
int __wake_up(void *queue, int mode, int nr, void *key)
{ *(volatile unsigned char *)queue = 1; return 0; }
void kill_fasync(void *queue, int signal, int band)
{ *(volatile unsigned char *)queue = 1; }
SEC("raw_tracepoint/ebpfos_irq")
u32 ebpfos_irq_provider(struct bpf_raw_tracepoint_args *ctx)
{
    unsigned char image[IMAGE] = {};
    unsigned char mmio[MMIO_IMAGE] = {};
    unsigned char *dev = image + ARRAY;
    u64 before = ctx->args[0];
    *(void **)(dev + OWNER) = image;
    *(void **)(dev + MMIO) = mmio;
    *(u32 *)(mmio + STATUS) = ctx->args[1];
    *(u64 *)(dev + COUNTER) = before;
    *(u32 *)(dev + FLAGS) = MODE;
    int result = CALLBACK(0, dev);
    if (result == 0 && *(u64 *)(dev + COUNTER) == before &&
        dev[WAIT] == 0 && dev[ASYNC] == 0)
        return 0;
    if (result == 1 && *(u64 *)(dev + COUNTER) == before + 1 &&
        dev[WAIT] == 1 && dev[ASYNC] == 1 &&
        *(u32 *)(mmio + STATUS) == 1)
        return 1;
    return 0xffffffffU;
}
char LICENSE[] SEC("license") = "GPL";
'''
    for token, value in dict(CALLBACK=spec["callback"], LOCK=spec["lock"],
                             IMAGE=image, ARRAY=array_offset, MMIO_IMAGE=size(mmio),
                             OWNER=offsets["owner_field"], COUNTER=offsets["counter_field"],
                             MMIO=offsets["mmio_field"], STATUS=status_offset,
                             FLAGS=offsets["flags_field"], MODE=spec["mode_value"],
                             WAIT=offsets["wait_field"], ASYNC=offsets["async_field"]).items():
        wrapper = re.sub(r"\b" + token + r"\b", str(value), wrapper)
    (out / "wrapper.c").write_text(wrapper)
    run(["clang", "-target", "x86_64-unknown-linux-gnu", "-O2", "-g0",
         "-fshort-wchar", "-emit-llvm", "-c",
         str(out / "wrapper.c"), "-o", str(out / "wrapper.bc")], out / "wrapper.log")
    run(["llvm-link", str(out / "callback.bc"), str(out / "wrapper.bc"),
         "-o", str(out / "linked.bc")])
    run(["opt", "-load-pass-plugin=" + str(out / "private-mmio-pass.so"),
         "-force-attribute=" + spec["callback"] + ":alwaysinline",
         "-passes=m3-private-mmio,forceattrs,always-inline,default<O2>,verify", str(out / "linked.bc"),
         "-o", str(out / "optimized.bc")], out / "opt.log")
    run(["llvm-extract", "-recursive", "-func=ebpfos_irq_provider", "-glob=LICENSE",
         str(out / "optimized.bc"), "-o", str(out / "entry.bc")])
    env = dict(os.environ, P_X86_TABLE=str(ROOT / "experiments/p-planner/x86-asm-table-round7.tsv"))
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
