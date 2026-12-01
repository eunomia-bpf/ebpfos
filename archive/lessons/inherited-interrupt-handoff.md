# Enabling interrupts exposed inherited timer state

A new root can publish successfully while its interrupt handlers and inherited hardware state are not ready. Enabling interrupts can enter that unfinished path immediately.

## What happened

The 2026-09-21 commits [commit 14a59a3f](https://github.com/eunomia-bpf/ebpfos/commit/14a59a3f) and [commit f84eb147](https://github.com/eunomia-bpf/ebpfos/commit/f84eb147) deferred successor interrupts and quiesced inherited LAPIC timers before sti. [commit 3396dd54](https://github.com/eunomia-bpf/ebpfos/commit/3396dd54) on 09-23 launched the successor before enabling interrupts. These subjects establish the sequencing repairs; this review does not infer that every interrupt root or CPU was thereafter closed. [The donor lesson](../history/lessons/zero-c-donor-handoff.md) retains the bounded publication scope.

The complete September 23 [3396dd54 patch](https://github.com/eunomia-bpf/ebpfos/commit/3396dd547c85084e450fb0cd414da3a04fb44a0d) is narrower than a complete hardware handoff. On CPU0, after waiting for all publication flags, it moves `successor_launch_if_ready` before `successor_enable_interrupts`, leaving application resume after the enable. Its comment names the immediate hazard: a timer portal could run before CPU0 reached workload entry. This is a six-line generated-executor ordering change with no accompanying guest result or test in that commit.

The next [24ebda2c patch](https://github.com/eunomia-bpf/ebpfos/commit/24ebda2c14376f35d596dd4f4697a4f71c5f9790) updates the existing source-order assertion to require quiesce, published flag, first launch, then interrupt enable. That test searches generated source positions; it does not deliver an interrupt at the boundary or execute every CPU's path. The subsequent [signed32 status](https://github.com/eunomia-bpf/ebpfos/blob/24a2fd4fbc68ab205164d643be2c1eadb198a904/results/selfhost-successor-signed32-24ebda2/status.txt) still reports an active stalled launch and no workload execution result. Inference: moving the first launch earlier can expose its own dependencies while interrupts remain quiet; it does not close the pending IRQ path or make that launch complete.

## Root cause

Inference from the repairs: donor timer state survived publication and could deliver an interrupt before compiled launch dependencies were usable.

## Options and trade-offs

Delaying interrupts helps localize bootstrap dependencies but cannot be the operating kernel’s permanent solution. Dropping timer work changes Linux behavior. A compiled handler/scheduler/device closure plus an explicit handoff of pending hardware state costs substantial effort and fits P1/P8. A donor handler preserves diagnostic continuity but remains native execution; no performance gain was measured.

A source-order assertion cheaply detects a reintroduced ordering reversal, while an actual pending-timer control must establish what runs at interrupt enable and with which stack/state. The latter costs guest setup and remains necessary evidence for the real compiled IRQ closure; this is an available control inferred from [3396dd54's stated hazard](https://github.com/eunomia-bpf/ebpfos/commit/3396dd547c85084e450fb0cd414da3a04fb44a0d), not an executed experiment here. Delaying enable until a first launch attempt does not establish correct long-running Linux interrupt behavior or a performance result under [today's Execution/Bootstrap design](../../docs/design.md).

## Decision and rule location

[Design Bootstrap and Execution](../../docs/design.md) owns hardware roots and real IRQ context; [CONTRIBUTING.md](../../CONTRIBUTING.md) limits kernel changes to L1. IRQ closure remains open.

## Notice it early

Inspect timer programming and pending interrupts before sti, then trace the first interrupt’s PC, stack and compiled dependencies on every CPU.
