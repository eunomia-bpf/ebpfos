# Recorded arena aliases were absent from the page tables

Describing an address translation in a generated report does not make that virtual address accessible. A boot handoff must install the actual mappings before compiled code touches them.

## What happened

On 2026-09-23 [commit 59b19ef4](https://github.com/eunomia-bpf/ebpfos/commit/59b19ef4) added successor arena aliases to hardware page-table composition. The complete contemporary chain is in [the historical halt analysis](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/20260923-busybox-launch-halt-analysis.md): 120- and 600-second gates stopped at the same cli/hlt PC; the old mapping report contained zero arena owners. After the fix it contained 6,034. The initial unmapped access led to print_worker_info, whose nofault probe rejected the low arena address with ERANGE; the launch later completed with a different -5 failure. Raw: `results/selfhost-successor-signed32-24ebda2/` and its `-longtimeout` companion.

The whole [September 23 halt record at 7043746d](https://github.com/eunomia-bpf/ebpfos/blob/7043746d9748836333c90a010a3a2d7cc1cbb79b/docs/tmp/20260923-busybox-launch-halt-analysis.md) identifies two different failures in sequence. The initial access had no PTE; its diagnostic path then passed `0x100003763100` to the unchanged x86 nofault predicate, which rejects addresses below `TASK_SIZE_MAX + PAGE_SIZE = 2^47` with -ERANGE. Mapping the low alias avoided that diagnostic path; it did not repair the address-classification difference. The full [59b19ef4 patch](https://github.com/eunomia-bpf/ebpfos/commit/59b19ef4698b12ec3404341f9a5c3e441f469108) adds the arena aliases to both page-table sizing and final construction, with a host mapping assertion. The later [4aa66196 gate report](https://github.com/eunomia-bpf/ebpfos/commit/4aa661965b398851e54fbed764c8ed50f8a89d1e) attributes 6,035 mapped arena pages, a completed launch invocation returning BAD_CALL (-5), and no application oracle to `results/selfhost-successor-head-6b955be-kvm/`. Those counts describe different generated images, not a verifier gain. No raw guest stream was independently recovered here.

## Root cause

The alias generator existed but its output was omitted from the page-table input. The error path then applied Linux’s native address classification to the substituted address representation; the analysis explicitly records this chain.

## Options and trade-offs

Waiting longer cannot repair a halted CPU. Installing required mappings repairs accessibility but does not preserve native address comparisons or object authority. Replacing those comparisons to suit an arena risks changing Linux behavior. Today’s typed in-place memory model requires faithful addresses and explicit boot prerequisites; it costs compiler and boot integration effort. No workload or performance success followed from this fix alone.

## Decision and rule location

[Design boot handoff and typed component memory](../../../docs/design.md), [AGENTS.md execution evidence](../../../AGENTS.md), and [address representation substitution](../../lessons/address-representation-substitution.md) own the current constraints. The retired donor/arena generator is historical.

## Notice it early

Walk the generated CR3 for the first accessed virtual address and inspect the stopped PC. Compare repeated snapshots before describing a timeout as slow progress.
