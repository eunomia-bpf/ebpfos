#!/usr/bin/env python3
"""Build an IRQ-context work-scheduling provider from Linux C."""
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
    direct = spec.get("owner_path") == "device"
    queue = None if direct else pahole(spec["queue_type"], native)
    device = pahole(spec["device_type"], native)
    owner = pahole(spec["owner_type"], native)
    offsets = {
        "DPRIV": field_offset(device, spec["device_private_field"]),
        "WORK": field_offset(owner, spec["owner_work_field"]),
    }
    if direct:
        if "device_features_field" in spec:
            offsets["FEATURES"] = field_offset(
                device, spec["device_features_field"])
        offsets["OVDEV"] = field_offset(owner, spec["owner_device_field"])
    else:
        offsets["VDEV"] = field_offset(queue, spec["queue_device_field"])
        offsets["OVQ"] = field_offset(owner, spec["owner_queue_field"])
    (out / "layout.tsv").write_text("field\toffset\n" + "".join(
        f"{key}\t{value}\n" for key, value in offsets.items()))
    (out / "owner-bind.tsv").write_text(
        f"{callback}\t{offsets.get('VDEV', 'direct')}\t{offsets['DPRIV']}\n")
    if not direct:
        (out / "route.tsv").write_text("\t".join(map(str, (
            callback, identifier(spec["registration_function"]),
            ",".join(identifier(name) for name in spec["remove_functions"]),
            offsets["VDEV"], offsets["DPRIV"], offsets["OVQ"],
            offsets["WORK"], identifier(spec["workqueue_symbol"])))) + "\n")
    else:
        (out / "route.tsv").write_text("\t".join(map(str, (
            callback, identifier(spec["driver_table"]),
            identifier(spec["registration_function"]),
            identifier(spec["remove_function"]),
            offsets.get("FEATURES", "none"), offsets["DPRIV"],
            offsets["WORK"], identifier(spec["workqueue_symbol"])))) + "\n")
    llvm = subprocess.check_output(["llvm-config", "--cxxflags", "--ldflags",
                                    "--libs", "core", "passes"], text=True).split()
    run(["clang++", "-fPIC", "-shared",
         str(Path(__file__).with_name("vq_owner_bind_pass.cpp")),
         "-o", str(out / "vq-owner-bind.so"), *llvm, "-Wl,-z,defs"],
        out / "plugin.log")
    if not direct:
        run(["clang++", "-fPIC", "-shared",
             str(Path(__file__).with_name("vq_work_route_pass.cpp")),
             "-o", str(out / "vq-work-route.so"), *llvm, "-Wl,-z,defs"],
            out / "route-plugin.log")
    else:
        run(["clang++", "-fPIC", "-shared",
             str(Path(__file__).with_name("device_work_route_pass.cpp")),
             "-o", str(out / "device-work-route.so"), *llvm, "-Wl,-z,defs"],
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
    prefix = '''/* Generated private-image work intent; driver C is unchanged. */
typedef unsigned long long u64;
typedef unsigned int u32;
struct bpf_raw_tracepoint_args { u64 args[0]; };
#define SEC(name) __attribute__((section(name), used))
extern void CALLBACK(void *);
void *WORKQUEUE;
_Bool queue_work_on(int cpu, void *wq, void *work)
{
    *(volatile u32 *)work = 1;
    return 1;
}
'''
    if direct:
        wrapper = prefix + '''void *ebpfos_private_owner(void *device)
{ return *(void **)((char *)device + DPRIV); }
SEC("raw_tracepoint/ebpfos_device_work")
u32 ebpfos_device_work_provider(struct bpf_raw_tracepoint_args *ctx)
{
    unsigned char device[DSIZE] = {};
    unsigned char owner[OSIZE] = {};
    *(void **)(device + DPRIV) = owner;
    *(void **)(owner + OVDEV) = device;
    FEATURES_INIT
    CALLBACK(device);
    return *(volatile u32 *)(owner + WORK) == 1 ? 1 : 0;
}
char LICENSE[] SEC("license") = "GPL";
'''
        wrapper = wrapper.replace("FEATURES_INIT",
            "*(u64 *)(device + FEATURES) = ctx->args[0];"
            if "FEATURES" in offsets else "")
    else:
        wrapper = prefix + '''void *ebpfos_private_owner(void *vq)
{ return *(void **)vq; }
SEC("raw_tracepoint/ebpfos_vq_work")
u32 ebpfos_vq_work_provider(struct bpf_raw_tracepoint_args *ctx)
{
    unsigned char vq[QSIZE] = {};
    unsigned char owner[OSIZE] = {};
    *(void **)vq = owner;
    CALLBACK(vq);
    return *(volatile u32 *)(owner + WORK) == 1 ? 1 : 0xffffffffU;
}
char LICENSE[] SEC("license") = "GPL";
'''
    sizes = {"DSIZE": structure_size(device)} if direct else {
        "QSIZE": structure_size(queue)}
    for token, value in {"CALLBACK": callback,
                         "WORKQUEUE": identifier(spec["workqueue_symbol"]),
                         "OSIZE": structure_size(owner),
                         **sizes, **offsets}.items():
        wrapper = re.sub(r"\b" + token + r"\b", str(value), wrapper)
    (out / "wrapper.c").write_text(wrapper)
    run(["clang", "-target", "x86_64-unknown-linux-gnu", "-O2", "-g0",
         "-fshort-wchar", "-emit-llvm", "-c", str(out / "wrapper.c"),
         "-o", str(out / "wrapper.bc")], out / "wrapper.log")
    run(["llvm-link", str(out / "callback.bc"), str(out / "wrapper.bc"),
         "-o", str(out / "linked.bc")])
    run(["opt", "-force-attribute=" + callback + ":alwaysinline",
         "-passes=forceattrs,always-inline,default<O2>,verify",
         str(out / "linked.bc"), "-o", str(out / "optimized.bc")], out / "opt.log")
    entry = "ebpfos_device_work_provider" if direct else "ebpfos_vq_work_provider"
    run(["llvm-extract", "-recursive", "-func=" + entry,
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
