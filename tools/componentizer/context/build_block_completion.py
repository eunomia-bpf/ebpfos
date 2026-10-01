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


def wrapper(spec):
    header = spec["header"]
    if not re.fullmatch(r"[A-Za-z_0-9/.-]+", header):
        raise ValueError("invalid header path")
    command = identifier(spec["command_type"])
    status = identifier(spec["status_member"])
    timer_member = identifier(spec["timer_member"])
    timer = identifier(spec["timer_callback"])
    softirq = identifier(spec["softirq_callback"])
    return f'''/* Generated block-completion effect adapter; driver source is unchanged. */
#include "{header}"
#include <linux/bpf.h>
#define SEC(name) __attribute__((section(name), used))
extern void {softirq}(struct request *);
extern enum hrtimer_restart {timer}(struct hrtimer *);

/* Stage the terminal effect in the private request image. */
void blk_mq_end_request(struct request *rq, blk_status_t error)
{{
    *(volatile u8 *)rq = error + 1;
}}

SEC("raw_tracepoint/ebpfos_softirq")
int ebpfos_softirq_provider(struct bpf_raw_tracepoint_args *ctx)
{{
    struct {{ struct request rq; struct {command} cmd; }} image = {{}};
    image.cmd.{status} = ctx->args[0];
    {softirq}(&image.rq);
    return *(volatile u8 *)&image.rq;
}}

SEC("raw_tracepoint/ebpfos_timer")
int ebpfos_timer_provider(struct bpf_raw_tracepoint_args *ctx)
{{
    struct {{ struct request rq; struct {command} cmd; }} image = {{}};
    enum hrtimer_restart restart;
    image.cmd.{status} = ctx->args[0];
    restart = {timer}(&image.cmd.{timer_member});
    return (*(volatile u8 *)&image.rq) | (restart << 8);
}}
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
    run(["llvm-extract", "-recursive", f"-func={identifier(spec['timer_callback'])}",
         f"-func={identifier(spec['softirq_callback'])}",
         str(out / "source/source.ll"), "-o", str(out / "callbacks.bc")])
    (out / "wrapper.c").write_text(wrapper(spec))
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
    run(["llvm-extract", "-recursive", "-func=ebpfos_timer_provider",
         "-func=ebpfos_softirq_provider", "-glob=LICENSE", str(out / "optimized.bc"),
         "-o", str(out / "entries.bc")])
    capabilities = out / "capabilities.tsv"
    capabilities.write_text("import\tcontexts\tmay_sleep\n")
    for context in ("timer", "softirq"):
        run(["python3", str(Path(__file__).with_name("filter.py")),
             str(out / "entries.bc"), "--context", context,
             "--capabilities", str(capabilities), "--report",
             str(out / f"imports-{context}.tsv")])
    run(["llc", "-march=bpf", "-filetype=obj", str(out / "entries.bc"),
         "-o", str(out / "restricted.bpf.o")])
    print(out / "restricted.bpf.o")


if __name__ == "__main__":
    main()
