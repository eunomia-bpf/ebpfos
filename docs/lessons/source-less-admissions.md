# Synthetic probes were counted as source admission

An entry wrapper can be admitted after optimization removed the source work. Its load is not evidence that the original Linux function was compiled and verified for its intended contract.

## What happened

The [2026-10-05 two-pipeline archive](../history/m2-busybox-two-pipeline-20261005.md) separates 115 source-bearing and 107 probe-only admissions and excludes empty `alloc_vfsmnt`. The [M2 closure history](../history/m2-closure-measurement-rounds.md) separates inline-only diagnostics from standalone original bodies. [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) uses unknown scalar slots and disabled builtin folding at the root call; compact-DCE controls reject out-of-bounds and missing real callees.

On 2026-09-20 [d32bca94](https://github.com/eunomia-bpf/ebpfos/commit/d32bca94) placed a synthetic 1,345-function forest with 5,377 fault fixups (`results/jit-publish-canonical-fixups-kvm-20260920`). [464ef723](https://github.com/eunomia-bpf/ebpfos/commit/464ef723) corrected its scope: it matched canonical size, not canonical content, and added a bounded-memset KOperation. [b3648e07](https://github.com/eunomia-bpf/ebpfos/commit/b3648e07) then distinguished KOP_CALL_PIC from KOP_CALL and explicitly stated that terminal-pair behavior was read from source rather than exercised as such. These placement results establish the tested forests, not compilation or execution of the Linux closure.

## Root cause

Inference: function names, debug ranges or successful wrappers were treated as sufficient evidence despite specialization or removed executable work.

## Options and trade-offs

Synthetic inputs make small stock controls easy but establish only that specialized context. Keeping original unknown arguments and actual bodies gives a stronger own-body check with larger loads. Inline-only diagnostics remain useful for compiler semantics, but cannot enlarge a standalone source count. Fidelity and performance need actual source behavior; preserving source calls fits P2/P4/P9.

## Decision and rule location

[Design Measurement](../design.md) uses original image functions and separate own-body/closure counts; [AGENTS.md](../../AGENTS.md) forbids unexecuted or exaggerated claims.

## Notice it early

Inspect emitted BTF and actual call/body instructions after O2. Distinguish wrapper, inline copy, static helper, original global and empty program.

## Related lessons

[global verification attribution](global-verification-attribution.md), [two pipelines](two-pipelines.md), [shared state extraction](shared-state-extraction.md).
