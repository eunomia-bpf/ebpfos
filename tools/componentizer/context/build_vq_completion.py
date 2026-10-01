#!/usr/bin/env python3
"""Build a non-sleepable virtqueue consume-and-complete provider from Linux C."""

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
    native = args.build.resolve() / spec["source"].removesuffix(".c")
    native = native.with_suffix(".o")
    layouts = {kind: pahole(spec[kind + "_type"], native)
               for kind in ("queue", "device", "owner")}
    offsets = {
        "VDEV": field_offset(layouts["queue"], spec["queue_device_field"]),
        "QPRIV": field_offset(layouts["queue"], spec["queue_private_field"]),
        "DPRIV": field_offset(layouts["device"], spec["device_private_field"]),
        "OVQ": field_offset(layouts["owner"], spec["owner_queue_field"]),
        "ODATA": field_offset(layouts["owner"], spec["owner_data_field"]),
        "OCOMP": field_offset(layouts["owner"], spec["owner_completion_field"]),
    }
    (out / "layout.tsv").write_text(
        "field\toffset\n" + "".join(f"{key}\t{value}\n"
                                  for key, value in offsets.items()))
    (out / "owner-bind.tsv").write_text(
        f"{callback}\t{offsets['VDEV']}\t{offsets['DPRIV']}\n")
    (out / "route.tsv").write_text("\t".join(map(str, (
        callback, identifier(spec["registration_function"]),
        ",".join(identifier(name) for name in spec["remove_functions"]),
        offsets["VDEV"], offsets["DPRIV"], offsets["OVQ"],
        offsets["ODATA"], offsets["OCOMP"]))) + "\n")
    llvm = subprocess.check_output(["llvm-config", "--cxxflags", "--ldflags",
                                    "--libs", "core", "passes"], text=True).split()
    run(["clang++", "-fPIC", "-shared",
         str(Path(__file__).with_name("vq_owner_bind_pass.cpp")),
         "-o", str(out / "vq-owner-bind.so"), *llvm, "-Wl,-z,defs"],
        out / "plugin.log")
    run(["clang++", "-fPIC", "-shared",
         str(Path(__file__).with_name("vq_completion_route_pass.cpp")),
         "-o", str(out / "vq-completion-route.so"), *llvm, "-Wl,-z,defs"],
        out / "route-plugin.log")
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
    wrapper = '''/* Generated consume-and-complete private image. Driver C is unchanged. */
typedef unsigned long long u64;
typedef unsigned int u32;
struct bpf_raw_tracepoint_args { u64 args[0]; };
struct stage { void *owner; u32 present, len; };
#define SEC(name) __attribute__((section(name), used))
extern void CALLBACK(void *);
void *virtqueue_get_buf(void *vq, u32 *len)
{
    struct stage *s = *(struct stage **)((char *)vq + QPRIV);
    *len = s->len;
    return s->present ? s : (void *)0;
}
void *ebpfos_private_owner(void *vq)
{
    struct stage *s = *(struct stage **)((char *)vq + QPRIV);
    return s->owner;
}
void complete(void *completion)
{ *(volatile u32 *)completion = 1; }
SEC("raw_tracepoint/ebpfos_vq_completion")
u32 ebpfos_vq_completion_provider(struct bpf_raw_tracepoint_args *ctx)
{
    unsigned char vq[QSIZE];
    unsigned char owner[OSIZE];
    struct stage s = { .owner = owner, .present = ctx->args[0],
                       .len = ctx->args[1] };
    *(void **)(vq + QPRIV) = &s;
    *(void **)(owner + OVQ) = vq;
    *(u32 *)(owner + ODATA) = 0;
    *(u32 *)(owner + OCOMP) = 0;
    CALLBACK(vq);
    u32 completed = *(volatile u32 *)(owner + OCOMP);
    u32 data = *(volatile u32 *)(owner + ODATA);
    if (!s.present)
        return !completed && !data ? 0 : 0xffffffffU;
    return completed == 1 && data == s.len ? 1 : 0xffffffffU;
}
char LICENSE[] SEC("license") = "GPL";
'''
    for token, value in {"CALLBACK": callback,
                         "QSIZE": structure_size(layouts["queue"]),
                         "OSIZE": structure_size(layouts["owner"]),
                         **offsets}.items():
        wrapper = re.sub(r"\b" + token + r"\b", str(value), wrapper)
    (out / "wrapper.c").write_text(wrapper)
    run(["clang", "-target", "x86_64-unknown-linux-gnu", "-O2", "-g0",
         "-fshort-wchar",
         "-emit-llvm", "-c", str(out / "wrapper.c"),
         "-o", str(out / "wrapper.bc")], out / "wrapper.log")
    run(["llvm-link", str(out / "callback.bc"), str(out / "wrapper.bc"),
         "-o", str(out / "linked.bc")])
    run(["opt", "-force-attribute=" + callback + ":alwaysinline",
         "-passes=forceattrs,always-inline,default<O2>,verify",
         str(out / "linked.bc"), "-o", str(out / "optimized.bc")], out / "opt.log")
    run(["llvm-extract", "-recursive", "-func=ebpfos_vq_completion_provider",
         "-glob=LICENSE", str(out / "optimized.bc"), "-o", str(out / "entry.bc")])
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
