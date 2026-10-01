#!/usr/bin/env python3
"""Compile an unchanged queue-wake hrtimer callback with staged effects."""
import argparse
import json
from pathlib import Path
import re

from build_block_completion import ROOT, identifier, run


def wrapper(spec):
    header = spec["header"]
    if not re.fullmatch(r"[A-Za-z_0-9/.-]+", header):
        raise ValueError("invalid header path")
    fields = {key: identifier(spec[key]) for key in (
        "callback", "owner_type", "device_type", "device_field",
        "queue_field", "counter_field", "timer_field", "rate_field")}
    return '''/* Generated private-image adapter; driver source is unchanged. */
#include "{header}"
#include <linux/bpf.h>
#define SEC(name) __attribute__((section(name), used))
extern enum hrtimer_restart {callback}(struct hrtimer *);

/* Stage queue wake and timer forward until a successful component return. */
void blk_mq_start_stopped_hw_queues(struct request_queue *q, bool async)
{{ *(volatile u8 *)q = 1; }}
ktime_t hrtimer_cb_get_time(const struct hrtimer *timer) {{ return 0; }}
u64 hrtimer_forward(struct hrtimer *timer, ktime_t now, ktime_t interval)
{{ *(volatile u8 *)timer = 1; return 0; }}

SEC("raw_tracepoint/ebpfos_timer")
u32 ebpfos_queue_timer_provider(struct bpf_raw_tracepoint_args *ctx)
{{
    struct {device_type} device = {{}};
    struct {owner_type} owner = {{}};
    u8 wake = 0;
    enum hrtimer_restart restart;
    unsigned long next;

    device.{rate_field} = ctx->args[0];
    atomic_long_set(&owner.{counter_field}, ctx->args[1]);
    owner.{device_field} = &device;
    owner.{queue_field} = (struct request_queue *)&wake;
    restart = {callback}(&owner.{timer_field});
    if (restart == HRTIMER_NORESTART)
        return wake ? ~0U : 0;
    next = atomic_long_read(&owner.{counter_field});
    if (restart != HRTIMER_RESTART || wake != 1 ||
        *(volatile u8 *)&owner.{timer_field} != 1 || next > 0x3fffffffUL)
        return ~0U;
    return (next << 2) | 1;
}}
char LICENSE[] SEC("license") = "GPL";
'''.format(header=header, **fields)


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
    run(["llvm-extract", "-recursive", f"-func={identifier(spec['callback'])}",
         str(out / "source/source.ll"), "-o", str(out / "callback.bc")])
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
    run(["llvm-link", str(out / "callback.bc"), str(out / "wrapper.bc"),
         "-o", str(out / "linked.bc")])
    run(["opt", "-passes=default<O2>,verify", str(out / "linked.bc"),
         "-o", str(out / "optimized.bc")])
    run(["llvm-extract", "-recursive", "-func=ebpfos_queue_timer_provider",
         "-glob=LICENSE", str(out / "optimized.bc"), "-o", str(out / "entry.bc")])
    capabilities = out / "capabilities.tsv"
    capabilities.write_text("import\tcontexts\tmay_sleep\n")
    run(["python3", str(Path(__file__).with_name("filter.py")),
         str(out / "entry.bc"), "--context", "timer", "--capabilities",
         str(capabilities), "--report", str(out / "imports-timer.tsv")])
    run(["llc", "-march=bpf", "-filetype=obj", str(out / "entry.bc"),
         "-o", str(out / "restricted.bpf.o")])
    print(out / "restricted.bpf.o")


if __name__ == "__main__":
    main()
