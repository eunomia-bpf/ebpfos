# Synthetic probes were counted as source admission

An entry wrapper can be admitted after optimization removed the source work. Its load is not evidence that the original Linux function was compiled and verified for its intended contract.

## What happened

The [2026-10-05 two-pipeline archive](../history/m2-busybox-two-pipeline-20261005.md) separates 115 source-bearing and 107 probe-only admissions and excludes empty `alloc_vfsmnt`. The [M2 closure history](../history/m2-closure-measurement-rounds.md) separates inline-only diagnostics from standalone original bodies. [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) uses unknown scalar slots and disabled builtin folding at the root call; compact-DCE controls reject out-of-bounds and missing real callees.

On 2026-09-20 [d32bca94](https://github.com/eunomia-bpf/ebpfos/commit/d32bca94) placed a synthetic 1,345-function forest with 5,377 fault fixups (`results/jit-publish-canonical-fixups-kvm-20260920`). [464ef723](https://github.com/eunomia-bpf/ebpfos/commit/464ef723) corrected its scope: it matched canonical size, not canonical content, and added a bounded-memset KOperation. [b3648e07](https://github.com/eunomia-bpf/ebpfos/commit/b3648e07) then distinguished KOP_CALL_PIC from KOP_CALL and explicitly stated that terminal-pair behavior was read from source rather than exercised as such. These placement results establish the tested forests, not compilation or execution of the Linux closure.

The earlier October 4 correction is explicit in [163b0288](https://github.com/eunomia-bpf/ebpfos/commit/163b02885ebbffc74915e64993d65593d9d2a733). Its [whole status](https://github.com/eunomia-bpf/ebpfos/blob/163b02885ebbffc74915e64993d65593d9d2a733/experiments/m2-busybox-set/STATUS.md) reports 891 emitted objects and 222 legacy loader successes from the pinned 1,031-root image. The loaded-object audit split them into 115 source-bearing programs, 71 map-only probes, 35 constant-return probes and one empty `alloc_vfsmnt` object with no syscall program: 221 objects actually contained admitted programs. Nine four-vCPU KVM batches retained all 222 legacy loader verdicts after U's map normalization; normalization affected 123 objects and added no admission. Raw tables, guest output and audit: `results/m2-u-map-export-selected891-20261004/`. The [audit implementation](https://github.com/eunomia-bpf/ebpfos/blob/163b02885ebbffc74915e64993d65593d9d2a733/experiments/m2-busybox-set/audit-source-bodies.py) intersected reachable entry instructions with source-attributed inline DWARF ranges after diagnostic-argument specialization. Its stated scope was static instruction presence, not workload execution or the full body for every native argument. The separately composed 25 providers were therefore 90 below the source-bearing count.

## Root cause

Inference: function names, debug ranges or successful wrappers were treated as sufficient evidence despite specialization or removed executable work.

The October 4 correction demonstrates two counting errors with separate causes: an empty ELF object's successful load was treated as a program admission, and admitted diagnostic entries were treated as retained Linux work. The audit's reachable source range repairs presence attribution, but diagnostic input specialization still limits its contract. It cannot certify all native inputs merely because some source instructions survived; that limit is explicit in the cited status and script.

## Options and trade-offs

Synthetic inputs make small stock controls easy but establish only that specialized context. Keeping original unknown arguments and actual bodies gives a stronger own-body check with larger loads. Inline-only diagnostics remain useful for compiler semantics, but cannot enlarge a standalone source count. Fidelity and performance need actual source behavior; preserving source calls fits P2/P4/P9.

Retain probe totals as diagnostics and exclude empty objects from program totals: this is cheap and keeps the unchanged stock verifier's actual verdict useful. The static source-range audit adds modest reporting work and more faithful presence evidence, but does not measure execution or performance and can retain only part of a specialized body. Preserving unknown source arguments, real callees and their closure is harder and may lose admissions, but is the evidence needed for today's unmodified-Linux compiler. A source-bearing count should therefore remain distinct from full-contract admission and executed components; these stronger requirements follow from [Design Measurement](../design.md), not from the October 4 audit alone.

## Decision and rule location

[Design Measurement](../design.md) uses original image functions and separate own-body/closure counts; [AGENTS.md](../../AGENTS.md) forbids unexecuted or exaggerated claims.

The October 4 status replaced the source headline with 115 source-bearing and 106 probe-only admissions, kept the old 222 loader verdicts for comparison, and explicitly excluded the empty object. The October 5 archive retains the same distinction with a later probe total. [Design Measurement](../design.md) is the current rule for original-function, own-body, closure and execution counts; the historical DWARF audit supplies a bounded diagnostic within that rule.

## Notice it early

Inspect emitted BTF and actual call/body instructions after O2. Distinguish wrapper, inline copy, static helper, original global and empty program.

Before interpreting a loader success, count actual programs and inspect the reachable entry instructions. An empty object, a map-only wrapper and a constant return must have separate outcomes. Then check whether the remaining source work uses specialized arguments; a reachable debug range establishes presence, not the original function's whole contract. The October 4 audit checks these distinctions without requiring a new verifier.

## Related lessons

[global verification attribution](global-verification-attribution.md), [two pipelines](two-pipelines.md), [shared state extraction](shared-state-extraction.md).
