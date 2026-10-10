# The resource comparison charged observation work to only one client

A resource delta includes everything performed between its snapshots. If one arm includes counter reads and output while the other excludes them, the comparison measures different work even when both application transactions match.

## What happened

The August 1 [portal implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-rq2-official-xdg-portal-implementation-review.md), round 2, found the namei_ext client interval included BPF map reads and JSON counter output while the portal interval excluded instrumentation. It moved client snapshots immediately around the measured loop, with BPF snapshots outside them. That introduced a separate raw-dispatch attribution issue, subsequently repaired with scope-matched visible_readdir. These were pre-KVM review repairs; preflight 20260801T113049Z-3ee783a later failed changing-thread resource subtraction, so this repair supplied no valid comparative resource result.

## Root cause

The two resource windows used different boundaries relative to the observer operations; the review directly identifies the asymmetry.

## Options and trade-offs

Charging instrumentation to both arms permits a deployed instrumented-system claim but changes the quantity. Excluding it consistently permits a workload-client claim, at snapshot-ordering effort. Subtracting guessed observer cost obscures uncertainty. Scope-specific counters avoid admitting unrelated observer events as engagement. These choices retain the actual Linux workload, do not change stock verification, and cannot independently establish total system efficiency.

## Decision and rule location

The historical interval ordering was repaired; the full portal quantitative attempt remained invalid. [Design Measurement](../design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own matched quantities and bounded evidence.

## Notice it early

Write the exact order of counter reads, process snapshots, application work and output for each arm. Compare those operation sets before interpreting resource ratios.
