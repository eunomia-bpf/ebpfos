# A clean workload oracle coexisted with unresolved sanitizer races

A race detector’s sampling window and retained report completeness determine what can be attributed. A passing application and the absence of a project name in report headlines do not make detected races disappear.

## What happened

The [07-31 KCSAN-window repair](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-target-lifetime-preflight04-kcsan-window-repair.md) found 223 detections before the workload and 255 afterward, with early sampling and 9p activity. It bounded sampling to cells, made the runner static and captured each cell’s watchpoints. [Preflight09](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-target-lifetime-preflight09-kcsan-negative.md) still had 248 races with only 179 complete reports. Disabling simulated weak memory did not settle it: [preflight10](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-target-lifetime-preflight10-kcsan-negative.md) retained 99 actual reports, mostly init_file/init_file. Normal/KASAN checks passed, but the nine-boot matrix was never started. Raw preflight04/09/10 roots under `results/experiments/namei-ext-target-lifetime-preflight/`.

## Root cause

Instrumentation included unrelated setup work; after that repair, retained races still occurred in the actual kernel workload. The attempted weak-memory attribution was refuted by the next run, as its report states.

## Options and trade-offs

Bounded sampling and per-cell engagement reduce attribution noise but do not prove race freedom. Filtering by project-function names can hide cross-boundary ownership races. Changing detector configuration prospectively changes the tested question and cannot reinterpret a failed run. Retaining negative scope costs additional diagnosis; it preserves honest Linux/ordering evidence independently of stock admission and speed.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) require the claimed operation to be observed. The historical namei route was retired; its diagnostic is not stock compilation or general replacement evidence. The strict-KCSAN result remains negative and its cause was not fully resolved; no clean matrix is claimed.

## Notice it early

Compare detector counts with complete raw report blocks, confirm sampling in each cell, and include all stacks. Stop interpreting a configuration change as a fix when the rerun refutes it.
