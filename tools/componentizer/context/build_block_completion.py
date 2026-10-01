#!/usr/bin/env python3
"""Build non-sleepable block completion entries from unchanged driver C."""
import argparse
import json
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[3]


def run(command, log=None):
    if log:
        with log.open("w") as stream:
            subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
                           check=True)
    else:
        subprocess.run(command, cwd=ROOT, check=True)


def identifier(value):
    if not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", value):
        raise ValueError(f"invalid C identifier: {value}")
    return value


def layout(spec, object_file):
    command = identifier(spec["command_type"])
    output = subprocess.check_output(["pahole", "-C", command, str(object_file)], text=True)
    size = re.search(r"^\s*/\* size: (\d+),", output, re.MULTILINE)
    if not size:
        raise ValueError(f"no size in DWARF for {command}")
    offsets = {}
    for member in ("status_member", "timer_member"):
        if member not in spec:
            continue
        name = identifier(spec[member])
        match = re.search(rf"\b{name};\s*/\*\s*(\d+)\s+\d+\s*\*/", output)
        if not match:
            raise ValueError(f"no DWARF offset for {command}.{name}")
        offsets[member] = int(match.group(1))
    return int(size.group(1)), offsets


def wrapper(spec, size, offsets):
    softirq = identifier(spec["softirq_callback"])
    timer = identifier(spec["timer_callback"]) if "timer_callback" in spec else None
    timer_declaration = (f"extern enum hrtimer_restart {timer}(struct hrtimer *);"
                         if timer else "")
    timer_entry = f'''
SEC("raw_tracepoint/ebpfos_timer")
int ebpfos_timer_provider(struct bpf_raw_tracepoint_args *ctx)
{{
    struct {{ struct request rq; unsigned char pdu[{size}]; }} image = {{}};
    enum hrtimer_restart restart;
    image.pdu[{offsets["status_member"]}] = ctx->args[0];
    restart = {timer}((struct hrtimer *)&image.pdu[{offsets["timer_member"]}]);
    return (*(volatile u8 *)&image.rq) | (restart << 8);
}}
''' if timer else ""
    return f'''/* Generated block-completion effect adapter; driver source is unchanged. */
#include <linux/blk-mq.h>
#include <linux/hrtimer.h>
#include <linux/bpf.h>
#define SEC(name) __attribute__((section(name), used))
extern void {softirq}(struct request *);
{timer_declaration}

/* Stage the terminal effect in the private request image. */
void blk_mq_end_request(struct request *rq, blk_status_t error)
{{
    *(volatile u8 *)rq = error + 1;
}}

SEC("raw_tracepoint/ebpfos_softirq")
int ebpfos_softirq_provider(struct bpf_raw_tracepoint_args *ctx)
{{
    struct {{ struct request rq; unsigned char pdu[{size}]; }} image = {{}};
    image.pdu[{offsets["status_member"]}] = ctx->args[0];
    {softirq}(&image.rq);
    return *(volatile u8 *)&image.rq;
}}
{timer_entry}
char LICENSE[] SEC("license") = "GPL";
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("contract", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    spec = json.loads(args.contract.read_text())
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    run(["python3", str(ROOT / "tools/componentizer/arch/ebpf/compile-source.py"),
         spec["source"], "--opt", "2", "--module-name", spec["module"],
         "--out", str(out / "source")], out / "frontend.log")
    callbacks = [identifier(spec["softirq_callback"])]
    if "timer_callback" in spec:
        callbacks.append(identifier(spec["timer_callback"]))
    run(["llvm-extract", "-recursive", *[f"-func={name}" for name in callbacks],
         str(out / "source/source.ll"), "-o", str(out / "callbacks.bc")])
    run(["llc", "-march=bpf", "-filetype=obj", str(out / "callbacks.bc"),
         "-o", str(out / "callbacks.bpf.o")])
    size, offsets = layout(spec, out / "callbacks.bpf.o")
    (out / "layout.tsv").write_text(
        "command\tsize\tstatus_offset\ttimer_offset\n"
        f"{spec['command_type']}\t{size}\t{offsets['status_member']}\t"
        f"{offsets.get('timer_member', '')}\n")
    (out / "wrapper.c").write_text(wrapper(spec, size, offsets))
    include = ["-I" + str(ROOT / "tools/componentizer/arch/ebpf/include"),
               "-I" + str(out / "source/arch/overlay"),
               "-I" + str(ROOT / "kernel/include"),
               "-I" + str(ROOT / "kernel/include/uapi"),
               "-I" + str((ROOT / "kernel" / spec["source"]).parent)]
    run(["clang", "--target=bpf", "-mcpu=v3", "-O2", "-g0", "-nostdinc",
         "-D__KERNEL__", "-std=gnu11", "-fms-extensions", "-fno-strict-aliasing",
         "-DMODULE", f'-DKBUILD_MODNAME="{identifier(spec["module"])}"',
         *include, "-include", str(ROOT / "kernel/include/linux/compiler-version.h"),
         "-include", str(ROOT / "kernel/include/linux/kconfig.h"),
         "-emit-llvm", "-c", str(out / "wrapper.c"), "-o", str(out / "wrapper.bc")],
        out / "wrapper.log")
    run(["llvm-link", str(out / "callbacks.bc"), str(out / "wrapper.bc"),
         "-o", str(out / "linked.bc")])
    run(["opt", "-passes=default<O2>,verify", str(out / "linked.bc"),
         "-o", str(out / "optimized.bc")])
    entries = ["ebpfos_softirq_provider"]
    if "timer_callback" in spec:
        entries.append("ebpfos_timer_provider")
    run(["llvm-extract", "-recursive", *[f"-func={name}" for name in entries],
         "-glob=LICENSE", str(out / "optimized.bc"),
         "-o", str(out / "entries.bc")])
    capabilities = out / "capabilities.tsv"
    capabilities.write_text("import\tcontexts\tmay_sleep\n")
    for context in (["softirq", "timer"] if "timer_callback" in spec else ["softirq"]):
        run(["python3", str(Path(__file__).with_name("filter.py")),
             str(out / "entries.bc"), "--context", context,
             "--capabilities", str(capabilities), "--report",
             str(out / f"imports-{context}.tsv")])
    run(["llc", "-march=bpf", "-filetype=obj", str(out / "entries.bc"),
         "-o", str(out / "restricted.bpf.o")])
    print(out / "restricted.bpf.o")


if __name__ == "__main__":
    main()
