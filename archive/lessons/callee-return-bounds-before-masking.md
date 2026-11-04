# A declared array did not prove the callee's returned offset

A source array extent does not establish the range of an integer returned by a call. Masking that integer can make an address acceptable to the verifier while changing Linux behavior unless the compiler first proves the mask is an identity on every reachable source value. [Historical review](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-verifier-semantics-review.md).

## What happened

The [narrow-result compiler replay/CSV](../../experiments/p-asm-files/narrow-call-results-20261022/analysis.md) materializes the logical bits of C `i1`/`i8`/`i16` results at global BPF calls. The projection follows the existing source type and keeps its ABI and independent callee check. Fifty-five compiler controls and 267 separate native/eBPF KVM comparisons pass. The two original roots with matching calls fail earlier at state binding, so complete closures stay at 3,235. A wider all-return known-bit trial remains isolated without closure gain. Ten stale body receipts fail in both fresh arms; source type guarantees and bounded execution evidence are distinct.

The [October 22 late-link replay/CSV](../../experiments/p-asm-files/late-scalar-addresses-20261022/analysis.md) recovers both table-bound admissions from retained compiled units by inlining finite, compiler-generated scalar calculations at address consumers during normal linking. The original unit bank and source export contracts remain unchanged; no mask or new range fact is introduced. Complete closures rise from 3,233 to 3,235. Two stale LZ4 body admissions fail in both fresh arms, so the retained admitted-body count stays 3,386. The 28 separate native/eBPF return comparisons use identical inputs; capability data is sampled read-only and is zero on this execution machine.

The [October 20 pointer-result replay/CSV](../../experiments/p-asm-files/pointer-results-20261020/analysis.md) extends private-call context to physical pointer results. BPF globals reject pointer returns; private helpers retain the actual caller object and offset, with entry and component-export interfaces protected. A static-only candidate still rejects caller-stack results. Ordinary LLVM inlining handles private pointer-result helpers receiving an actual alloca, while map-pointer calls retain static context. The map and stack fixtures match 514 native cases; the original clock-function IR matches another 257 in separate Linux guests. Accepted closed loads rise by ten, while the conservative all-member closure headline stays unchanged. No pointer is converted to a scalar address and no return mask is added.

The [October 20 compiler replay/CSV](../../experiments/p-asm-files/scalar-context-20261020/analysis.md)
isolates this loss for generated pure scalar helpers: independent global calls
return an unconstrained scalar before the table accesses in `p4_pmu_event_map`
and `intel_pt_validate_hw_cap`. Static helper calls preserve their return bounds
and admit both original functions on the canonical image, without a mask or
replacement body. Ordinary scalar results remain independently checked. This
can cost more verifier work: `hrtimer_bases_first` rises from 4,542 to 198,437
processed instructions while retaining admission and its 180-instruction body.

The earlier September 5 [8204bd7b report](https://github.com/eunomia-bpf/ebpfos/blob/8204bd7b8c572534b3c3913fba1c5bde55332f47/docs/implementation.md) already recorded that rejection. The retained [serial output](https://github.com/eunomia-bpf/ebpfos/blob/8204bd7b8c572534b3c3913fba1c5bde55332f47/results/upstream-jit-busybox-compiler-20260905-field-traversal-v49/stdout.log) shows the callee return as unknown scalar, the caller's zero-extension and nonzero guard, a separate arithmetic right shift giving signed minimum −2^31, and `r0 += r9` rejecting at 140577 after 45,771 processed instructions. The [identity](https://github.com/eunomia-bpf/ebpfos/blob/8204bd7b8c572534b3c3913fba1c5bde55332f47/results/upstream-jit-busybox-compiler-20260905-field-traversal-v49/identity.txt) names KVM/four CPUs, dirty parent `9e72395d`, clean modified kernel `b9f21ad1` and donor-assisted compilation. [Status](https://github.com/eunomia-bpf/ebpfos/blob/8204bd7b8c572534b3c3913fba1c5bde55332f47/results/upstream-jit-busybox-compiler-20260905-field-traversal-v49/status.txt) is failed despite exit zero. This is an actual retained historical rejection, not an unchanged-stock current closure result or evidence that a specific global-function range rule caused it. The later reviews below supply the source operand/range correction, not a passing repair.

The September 6 review, retained until [October 1 removal 6c54c861](https://github.com/eunomia-bpf/ebpfos/commit/6c54c861), traced the v49 KVM rejection at instruction 140577 to `vpanic.buf + sext32(vscnprintf_ret)`, rather than an arena-root operation. Raw: `results/upstream-jit-busybox-compiler-20260905-field-traversal-v49/stdout.log`. For size 1,024 the actual callee clamp established return 0..1,023, and the caller's nonzero guard made the `buf[n-1]` access 0..1,022. The declared `[1024 x i8]` GEP, which was not inbounds, supplied no independent runtime index bound. The handoff proposed an AND with 1,023 only after proving that return span; it did not record a new admitted or executed repair. Its 281 matching GEP shapes were candidates, not 281 confirmed verifier failures. [Whole blocker review](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-v49-blocker-review.md) and [whole continuation handoff](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-continuation-state.md) retain the correction and proposed lowering. [Whole September 6 semantic review, preserved before October 1 deletion](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-verifier-semantics-review.md).

## Root cause

The emitted sign-extended scalar lacked the bound on the value used by the address add. Source extent and callee return semantics were different facts. The review identifies independently verified global-function returns as a possible loss point, but explicitly does not establish it as v49's particular cause. Inferring that precise loss point from a generic verifier rule would overstate the evidence. [Whole September 6 semantic review, preserved before October 1 deletion](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-verifier-semantics-review.md).

## Options and trade-offs

A mask or clamp without a range proof is inexpensive and can replace valid source accesses with different ones. Proving the callee's clamp and every reachable exit, then exposing an equivalent bounded scalar in ordinary BPF, costs compiler analysis and preserves source behavior. Inlining or linking a real callee may preserve more context at greater code size and verification effort; neither choice alone guarantees the required fact survives. Trusting an array declaration, sidecar or function name cannot establish the bound. A new verifier return-summary analysis would change the project constraint and is excluded today. Generic C++ range reasoning fits Design P2/P3/P4; no speed or whole-image admission gain was measured by this review. [Whole September 6 semantic review, preserved before October 1 deletion](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-verifier-semantics-review.md).

## Decision and rule location

The review narrowed the acceptable proposal to a source-proven, verifier-visible bound on the actual address operand. It was a design handoff, not a successful implementation. The successor pass and packer were retired on October 1. [Design Compilation and Verification](../../docs/design.md) and [AGENTS.md Safety invariant](../../AGENTS.md) now own faithful C++ lowering under stock rules. General interprocedural range preservation remains open. [Array member versus allocation bounds](array-member-bounds-versus-allocation.md) describes the separate subobject-extent obligation. [Whole September 6 semantic review, preserved before October 1 deletion](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-verifier-semantics-review.md).

## Notice it early

The [SC returned-buffer comparison/CSV](../../experiments/sc-static-calls/RETURNED-BUFFER-SPANS-20261011.md)
finds the pointer form of this boundary: one private decimal formatter returns
its actual buffer advanced by eight bytes, which is passed to another formatter.
Following that exact return through every exit recovers six scoped source store
classifications while checking both callers' actual local arrays, callee/caller
native overlays, erased-code markers and bounds. Nominal return pointees alone
do not supply that proof. Other callee writes and two conditional stores remain;
there is no masking, instruction change, whole-image admission or guest result.
Raw: `results/sc-printk-source-20261011.tar.gz`.

Trace the actual pointer base, scalar return, signed extension and controlling branch to the access. Include zero, negative and maximum returns and all callee exits. Prove a proposed mask changes no reachable value before treating its new verifier bound as source semantics; count matching patterns separately from observed rejections. [Whole September 6 semantic review, preserved before October 1 deletion](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-verifier-semantics-review.md).
