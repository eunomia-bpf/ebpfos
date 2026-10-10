# Recorded arena aliases were absent from the page tables

Describing an address translation in a generated report does not make that virtual address accessible. A boot handoff must install the actual mappings before compiled code touches them.

## What happened

On 2026-09-23 [commit 59b19ef4](https://github.com/eunomia-bpf/ebpfos/commit/59b19ef4) added successor arena aliases to hardware page-table composition. The complete contemporary chain is in [the historical halt analysis](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/20260923-busybox-launch-halt-analysis.md): 120- and 600-second gates stopped at the same cli/hlt PC; the old mapping report contained zero arena owners. After the fix it contained 6,034. The initial unmapped access led to print_worker_info, whose nofault probe rejected the low arena address with ERANGE; the launch later completed with a different -5 failure. Raw: `results/selfhost-successor-signed32-24ebda2/` and its `-longtimeout` companion.

## Root cause

The alias generator existed but its output was omitted from the page-table input. The error path then applied Linux’s native address classification to the substituted address representation; the analysis explicitly records this chain.

## Options and trade-offs

Waiting longer cannot repair a halted CPU. Installing required mappings repairs accessibility but does not preserve native address comparisons or object authority. Replacing those comparisons to suit an arena risks changing Linux behavior. Today’s typed in-place memory model requires faithful addresses and explicit boot prerequisites; it costs compiler and boot integration effort. No workload or performance success followed from this fix alone.

## Decision and rule location

[Design boot handoff and typed component memory](../design.md), [AGENTS.md execution evidence](../../AGENTS.md), and [address representation substitution](address-representation-substitution.md) own the current constraints. The retired donor/arena generator is historical.

## Notice it early

Walk the generated CR3 for the first accessed virtual address and inspect the stopped PC. Compare repeated snapshots before describing a timeout as slow progress.
