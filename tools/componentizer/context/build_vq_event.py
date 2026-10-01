#!/usr/bin/env python3
"""Generate an IRQ-context virtqueue wake provider and native callback route."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

from build_block_completion import ROOT, identifier, run
from build_route import field_offset, pahole


def structure_size(text):
    match = re.search(r"^\t/\* size: (\d+),", text, re.M)
    if not match:
        raise ValueError("native BTF structure size missing")
    return int(match.group(1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", type=Path)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    spec = json.loads(args.contract.read_text())
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    native = args.build.resolve() / "vmlinux"
    queue = pahole(spec["queue_type"], native)
    device = pahole(spec["device_type"], native)
    owner = pahole(spec["owner_type"], native)
    offsets = {
        "vdev": field_offset(queue, spec["queue_device_field"]),
        "queue_private": field_offset(queue, spec["queue_private_field"]),
        "device_private": field_offset(device, spec["device_private_field"]),
        "wait": field_offset(owner, spec["wait_field"]),
    }
    callback = identifier(spec["callback"])
    lookup = identifier(spec["lookup"])
    (out / "route.tsv").write_text("\t".join(map(str, (
        callback, lookup, offsets["vdev"], offsets["device_private"],
        offsets["wait"]))) + "\n")
    llvm = subprocess.check_output(["llvm-config", "--cxxflags", "--ldflags",
                                    "--libs", "core", "passes"], text=True).split()
    run(["clang++", "-fPIC", "-shared", str(Path(__file__).with_name("vq_route_pass.cpp")),
         "-o", str(out / "vq-route-pass.so"), *llvm, "-Wl,-z,defs"])
    run(["python3", str(ROOT / "tools/componentizer/package/x86_frontend.py"),
         "--source", spec["source"], "--build", str(args.build.resolve()),
         "--out", str(out / "x86"), "--extra-cflag=-fno-inline-functions"],
        out / "frontend.log")
    source_ir = out / "x86/sources" / spec["source"].removesuffix(".c") / "source.ll"
    run(["llvm-extract", "-func=" + callback, str(source_ir),
         "-o", str(out / "callback.bc")])
    run(["llvm-dis", str(out / "callback.bc"), "-o", str(out / "callback.ll")])
    # The extra frontend flag preserves the lookup call. Remove only its
    # noinline optimization hint before specializing the private image.
    (out / "callback.ll").write_text(
        (out / "callback.ll").read_text().replace(" noinline ", " "))
    run(["llvm-as", str(out / "callback.ll"), "-o", str(out / "callback.bc")])
    wrapper = '''/* Generated private-image adapter; driver source is unchanged. */
typedef unsigned long long u64;
typedef unsigned int u32;
struct bpf_raw_tracepoint_args { u64 args[0]; };
#define SEC(name) __attribute__((section(name), used))
extern void CALLBACK(void *);
void *LOOKUP(void *owner, void *vq)
{ return *(void **)((char *)vq + QUEUE_PRIVATE); }
int __wake_up(void *queue, int mode, int nr, void *key)
{ *(volatile unsigned char *)queue = 1; return 0; }
SEC("raw_tracepoint/ebpfos_vq")
u32 ebpfos_vq_provider(struct bpf_raw_tracepoint_args *ctx)
{
    unsigned char vq[QUEUE_SIZE] = {};
    unsigned char device[DEVICE_SIZE] = {};
    unsigned char owner[OWNER_SIZE] = {};
    *(void **)(vq + VDEV) = device;
    *(void **)(vq + QUEUE_PRIVATE) = owner;
    *(void **)(device + DEVICE_PRIVATE) = device;
    CALLBACK(vq);
    return owner[WAIT] == 1 ? 1 : 0xffffffffU;
}
char LICENSE[] SEC("license") = "GPL";
'''
    for token, value in dict(CALLBACK=callback, LOOKUP=lookup,
                             QUEUE_PRIVATE=offsets["queue_private"],
                             QUEUE_SIZE=structure_size(queue),
                             DEVICE_SIZE=structure_size(device),
                             OWNER_SIZE=structure_size(owner),
                             VDEV=offsets["vdev"],
                             DEVICE_PRIVATE=offsets["device_private"],
                             WAIT=offsets["wait"]).items():
        wrapper = re.sub(r"\b" + token + r"\b", str(value), wrapper)
    (out / "wrapper.c").write_text(wrapper)
    run(["clang", "-target", "x86_64-unknown-linux-gnu", "-O2", "-g0",
         "-fshort-wchar", "-emit-llvm", "-c", str(out / "wrapper.c"),
         "-o", str(out / "wrapper.bc")], out / "wrapper.log")
    run(["llvm-dis", str(out / "wrapper.bc"), "-o", str(out / "wrapper.ll")])
    (out / "wrapper.ll").write_text((out / "wrapper.ll").read_text().replace(
        "define dso_local ptr @" + lookup + "(",
        "define dso_local fastcc ptr @" + lookup + "("))
    run(["llvm-as", str(out / "wrapper.ll"), "-o", str(out / "wrapper.bc")])
    run(["llvm-link", str(out / "callback.bc"), str(out / "wrapper.bc"),
         "-o", str(out / "linked.bc")])
    run(["opt", "-force-attribute=" + callback + ":alwaysinline",
         "-passes=forceattrs,always-inline,default<O2>,verify",
         str(out / "linked.bc"), "-o", str(out / "optimized.bc")], out / "opt.log")
    run(["llvm-extract", "-recursive", "-func=ebpfos_vq_provider", "-glob=LICENSE",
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
