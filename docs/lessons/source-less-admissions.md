# Synthetic probes were counted as source admission

An entry wrapper can be admitted after optimization removed the source work. Its load is not evidence that the original Linux function was compiled and verified for its intended contract.

## What happened

The [2026-10-05 two-pipeline archive](../history/m2-busybox-two-pipeline-20261005.md) separates 115 source-bearing and 107 probe-only admissions and excludes empty `alloc_vfsmnt`. The [M2 closure history](../history/m2-closure-measurement-rounds.md) separates inline-only diagnostics from standalone original bodies. [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) uses unknown scalar slots and disabled builtin folding at the root call; compact-DCE controls reject out-of-bounds and missing real callees.

On 2026-09-20 [d32bca94](https://github.com/eunomia-bpf/ebpfos/commit/d32bca94) placed a synthetic 1,345-function forest with 5,377 fault fixups (`results/jit-publish-canonical-fixups-kvm-20260920`). [464ef723](https://github.com/eunomia-bpf/ebpfos/commit/464ef723) corrected its scope: it matched canonical size, not canonical content, and added a bounded-memset KOperation. [b3648e07](https://github.com/eunomia-bpf/ebpfos/commit/b3648e07) then distinguished KOP_CALL_PIC from KOP_CALL and explicitly stated that terminal-pair behavior was read from source rather than exercised as such. These placement results establish the tested forests, not compilation or execution of the Linux closure.

The earlier October 4 correction is explicit in [163b0288](https://github.com/eunomia-bpf/ebpfos/commit/163b02885ebbffc74915e64993d65593d9d2a733). Its [whole status](https://github.com/eunomia-bpf/ebpfos/blob/163b02885ebbffc74915e64993d65593d9d2a733/experiments/m2-busybox-set/STATUS.md) reports 891 emitted objects and 222 legacy loader successes from the pinned 1,031-root image. The loaded-object audit split them into 115 source-bearing programs, 71 map-only probes, 35 constant-return probes and one empty `alloc_vfsmnt` object with no syscall program: 221 objects actually contained admitted programs. Nine four-vCPU KVM batches retained all 222 legacy loader verdicts after U's map normalization; normalization affected 123 objects and added no admission. Raw tables, guest output and audit: `results/m2-u-map-export-selected891-20261004/`. The [audit implementation](https://github.com/eunomia-bpf/ebpfos/blob/163b02885ebbffc74915e64993d65593d9d2a733/experiments/m2-busybox-set/audit-source-bodies.py) intersected reachable entry instructions with source-attributed inline DWARF ranges after diagnostic-argument specialization. Its stated scope was static instruction presence, not workload execution or the full body for every native argument. The separately composed 25 providers were therefore 90 below the source-bearing count.

The early [September 20 forest report](https://github.com/eunomia-bpf/ebpfos/commit/7f6b290abd5df57e446d3f2060aebdff319ca1d3) described 1,461 synthetic functions, 80,374 JIT bytes and 52,027,514 ns of placement. The later [four-megabyte log repair](https://github.com/eunomia-bpf/ebpfos/commit/120d3fd1e805e663eee369c6c96a4ea56461477a) exercised 142,473 instructions and 1,345 synthetic functions, with 614,282 JIT bytes and 41,499,515 ns. More functions, more bytes and more source behavior are distinct axes; matching one canonical count did not turn these bodies into Linux. The [whole fixture](https://github.com/eunomia-bpf/ebpfos/blob/7f6b290abd5df57e446d3f2060aebdff319ca1d3/tests/upstream-jit-relocations/make_request.py) emits increment-and-return subprograms, not source functions. Its result also cannot alone distinguish a same-behavior original callee from its moved copy; the [target-selection lesson](return-value-versus-relocated-call-target.md) records that inferred oracle limit separately.

The inspected [pinned kernel placement source](https://github.com/eunomia-bpf/ebpfos-linux/blob/e90780b4613b2dbacbf9f1a940db79cc2c4d9c41/kernel/ebpfos/jit_place.c) starts `place_ns` after obtaining its mutex and after copying/authenticating input, then times allocation, copying, relocation/fixup work, temporary symbol/entry rebinding, execution and two RCU waits. It stops before freeing the copies and copying the result to userspace. Thus this interval is neither just instruction relocation nor complete load/verification/export/retirement latency. The original report attributes much of the cost to grace periods; this review does not independently apportion that cost or compare Linux throughput. These are source-inspected timer boundaries, not newly measured timings.

## Root cause

Inference: function names, debug ranges or successful wrappers were treated as sufficient evidence despite specialization or removed executable work.

The October 4 correction demonstrates two counting errors with separate causes: an empty ELF object's successful load was treated as a program admission, and admitted diagnostic entries were treated as retained Linux work. The audit's reachable source range repairs presence attribution, but diagnostic input specialization still limits its contract. It cannot certify all native inputs merely because some source instructions survived; that limit is explicit in the cited status and script.

## Options and trade-offs

Synthetic inputs make small stock controls easy but establish only that specialized context. Keeping original unknown arguments and actual bodies gives a stronger own-body check with larger loads. Inline-only diagnostics remain useful for compiler semantics, but cannot enlarge a standalone source count. Fidelity and performance need actual source behavior; preserving source calls fits P2/P4/P9.

Retain probe totals as diagnostics and exclude empty objects from program totals: this is cheap and keeps the unchanged stock verifier's actual verdict useful. The static source-range audit adds modest reporting work and more faithful presence evidence, but does not measure execution or performance and can retain only part of a specialized body. Preserving unknown source arguments, real callees and their closure is harder and may lose admissions, but is the evidence needed for today's unmodified-Linux compiler. A source-bearing count should therefore remain distinct from full-contract admission and executed components; these stronger requirements follow from [Design Measurement](../design.md), not from the October 4 audit alone.

Retaining the synthetic count and its exact timed interval is cheap and useful for mechanism scale. Measuring real compiled source and complete installation/retirement costs requires larger closure tests and separate timing boundaries; combining unlike counts or intervals produces a misleading comparison. Today's [P4/P6/P9 and Measurement](../design.md) require source behavior and actual compiler/runtime costs independently of these retired placement controls. Increasing a forest's width or filler does not close the Linux effects or call graph. [Original fixture and interval](https://github.com/eunomia-bpf/ebpfos/commit/7f6b290abd5df57e446d3f2060aebdff319ca1d3), [canonical-sized synthetic result](https://github.com/eunomia-bpf/ebpfos/commit/120d3fd1e805e663eee369c6c96a4ea56461477a).

## Decision and rule location

[Design Measurement](../design.md) uses original image functions and separate own-body/closure counts; [AGENTS.md](../../AGENTS.md) forbids unexecuted or exaggerated claims.

The October 4 status replaced the source headline with 115 source-bearing and 106 probe-only admissions, kept the old 222 loader verdicts for comparison, and explicitly excluded the empty object. The October 5 archive retains the same distinction with a later probe total. [Design Measurement](../design.md) is the current rule for original-function, own-body, closure and execution counts; the historical DWARF audit supplies a bounded diagnostic within that rule.

## Notice it early

Inspect emitted BTF and actual call/body instructions after O2. Distinguish wrapper, inline copy, static helper, original global and empty program.

Before interpreting a loader success, count actual programs and inspect the reachable entry instructions. An empty object, a map-only wrapper and a constant return must have separate outcomes. Then check whether the remaining source work uses specialized arguments; a reachable debug range establishes presence, not the original function's whole contract. The October 4 audit checks these distinctions without requiring a new verifier.

## Related lessons

[global verification attribution](global-verification-attribution.md), [two pipelines](two-pipelines.md), [shared state extraction](shared-state-extraction.md).
