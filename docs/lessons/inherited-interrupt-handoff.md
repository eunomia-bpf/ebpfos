# Enabling interrupts exposed inherited timer state

A new root can publish successfully while its interrupt handlers and inherited hardware state are not ready. Enabling interrupts can enter that unfinished path immediately.

## What happened

The 2026-09-21 commits [commit 14a59a3f](https://github.com/eunomia-bpf/ebpfos/commit/14a59a3f) and [commit f84eb147](https://github.com/eunomia-bpf/ebpfos/commit/f84eb147) deferred successor interrupts and quiesced inherited LAPIC timers before sti. [commit 3396dd54](https://github.com/eunomia-bpf/ebpfos/commit/3396dd54) on 09-23 launched the successor before enabling interrupts. These subjects establish the sequencing repairs; this review does not infer that every interrupt root or CPU was thereafter closed. [The donor lesson](zero-c-donor-handoff.md) retains the bounded publication scope.

## Root cause

Inference from the repairs: donor timer state survived publication and could deliver an interrupt before compiled launch dependencies were usable.

## Options and trade-offs

Delaying interrupts helps localize bootstrap dependencies but cannot be the operating kernel’s permanent solution. Dropping timer work changes Linux behavior. A compiled handler/scheduler/device closure plus an explicit handoff of pending hardware state costs substantial effort and fits P1/P8. A donor handler preserves diagnostic continuity but remains native execution; no performance gain was measured.

## Decision and rule location

[Design Bootstrap and Execution](../design.md) owns hardware roots and real IRQ context; [AGENTS.md](../../AGENTS.md) limits kernel changes to L1. IRQ closure remains open.

## Notice it early

Inspect timer programming and pending interrupts before sti, then trace the first interrupt’s PC, stack and compiled dependencies on every CPU.
