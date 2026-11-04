# Atomic flags and old values needed the source result layout

An atomic lowering must preserve the actual aggregate carrying its flags and old value, including packed or nonstandard alignment. Correct final memory alone can hide a wrong returned result.

## What happened

The [October 12 dumpable-flags prototype/CSVs](../../experiments/proto/archive/loops/dumpable-flags-verified-steps/analysis.md)
records an unsupported carried result rather than a layout repair. Landed
atomic lowering leaves the retry PHI as `{i8,i64}`; ordinary `instcombine`
changes it to `{i64,i1}`. The unchanged scalar/pointer cut refuses both with
`Unsupported carried value` before emitting a module. The uncut KVM control
rejects an infinite loop at 49 processed instructions; 60 original-native
stable flags checks pass, with zero compiled executions or contention checks.
Raw `results/proto-dumpable-flags-20261012-preflight/` and `-01/` through `-03/`
retain both compiler boundaries and failed preparations. No carried encoding,
source result or verifier budget is changed to hide the refusal.

The September 8 [source atomic review](https://github.com/eunomia-bpf/ebpfos/blob/213ca7ee/results/llvm-source-atomic-execution-20260908-v72/review.md) records independent review finding packed/nonstandard-layout result alignment bugs. Repairs and rejection tests preceded the recorded execution. Exact authenticated add64, subzero64, xadd32 and sret cmpxchg64 then used LLVM system-scope seq_cst atomics; compare/exchange retained both zero flag and old value in the source layout. The real four-vCPU fixture checked successful and failed comparisons, old values and final words 9/7, with 197 JIT bytes. Raw results/llvm-source-atomic-execution-20260908-v72/. The review does not provide a separately named failed guest artifact for the earlier layout defects.

The initial committed implementation at [53612f78, September 8 09:18 UTC](https://github.com/eunomia-bpf/ebpfos/commit/53612f7806ebf3a384ed5bd8acf76e45e8765132) is narrower than general packed-result support. Compare/exchange requires a direct alloca result in address space zero, an **unpacked** two-element `{ i8, i64 }` aggregate, second-field offset 8, total ABI size 16 and proved output alignment of at least 8. It stores the success flag with alignment 1 and the old value with alignment 8. The whole host fixture refuses packed results, a changed second-element type and a DataLayout placing i64 at a different offset; those cases retain the two source compare/exchange calls while the other three operations lower. Thus the recorded repair includes conservative refusal, not execution support for every source layout. [Whole C++ implementation](https://github.com/eunomia-bpf/ebpfos/blob/53612f7806ebf3a384ed5bd8acf76e45e8765132/tools/component-gen/atomic_pointer_lowering.inc), [whole host fixture](https://github.com/eunomia-bpf/ebpfos/blob/53612f7806ebf3a384ed5bd8acf76e45e8765132/tests/atomic-source-lowering/test_atomic_source.py).

The whole [operation IR](https://github.com/eunomia-bpf/ebpfos/blob/53612f7806ebf3a384ed5bd8acf76e45e8765132/tests/atomic-source-lowering/operation.ll) consumes both success flags and old values, checking successful old value 6, failed old value 9 and fetched 32-bit value 4. The host ctypes test executes the transformed LLVM with expected-value checks; it is not a separately built native-assembly differential oracle. The [actual guest consumer](https://github.com/eunomia-bpf/ebpfos/blob/53612f7806ebf3a384ed5bd8acf76e45e8765132/tests/atomic-source-lowering/guest.c) uses an ARRAY map and an ordinary sleepable syscall-program load, checks the returned aggregate observations indirectly through result 1, then checks final words and unchanged remaining storage. The complete [serial stream](https://github.com/eunomia-bpf/ebpfos/blob/53612f7806ebf3a384ed5bd8acf76e45e8765132/results/llvm-source-atomic-execution-20260908-v72/stdout.txt) identifies modified Linux 7.1.8+ with its historical native runtime, KVM and four online CPUs. This finite sequential fixture establishes neither simultaneous contention nor arbitrary pointer/lifetime admission; its [identity file](https://github.com/eunomia-bpf/ebpfos/blob/53612f7806ebf3a384ed5bd8acf76e45e8765132/results/llvm-source-atomic-execution-20260908-v72/identity.txt) retains image/configuration hashes, without a kernel revision in that file.

## Root cause

The lowering’s aggregate accesses did not initially account for all source result layouts/alignment. This is a reviewed compiler defect; the exact erroneous generated instruction is not specified in the retained review.

## Options and trade-offs

Using the actual LLVM result type and layout preserves both return effects at compiler effort. Refusing unproved layouts retains honest unsupported cases. Assuming one natural struct layout or checking only the final atomic word is cheaper but can miscompile callers consuming flags/old values. Stock verification may accept a memory-safe but semantically wrong result, so differential execution remains necessary. No atomic throughput or whole-Linux equivalence follows from these finite cases.

The historical choice accepted one proved ordinary layout and retained unsupported source calls. That costs coverage while keeping the result's actual byte placement and alignment honest. Supporting more layouts would require DataLayout-derived offsets and legal access alignment for each retained field, at compiler/test effort; merely relaxing the packed/type checks while retaining fixed offset 8 and aligned i64 stores would not do so. No layout-specific speed or full-kernel admission gain was measured. Today's generic C++ lowering must preserve the complete source result under [Design P2/P4](../../docs/design.md), then obtain stock admission; the retired operation-provider and Python packaging route is not a compatibility tier. [Actual accepted shape and refusal controls](https://github.com/eunomia-bpf/ebpfos/blob/53612f7806ebf3a384ed5bd8acf76e45e8765132/tools/component-gen/atomic_pointer_lowering.inc), [fixture](https://github.com/eunomia-bpf/ebpfos/blob/53612f7806ebf3a384ed5bd8acf76e45e8765132/tests/atomic-source-lowering/test_atomic_source.py).

## Decision and rule location

The supported ordinary result layout was repaired; packed and other unproved layouts retained their source calls. [Design P2/P4](../../docs/design.md) owns all source results and effects; [AGENTS.md Safety invariant](../../AGENTS.md) forbids substitutions to move admission frontiers.

The [October 1 successor removal](https://github.com/eunomia-bpf/ebpfos/commit/6c54c86127220040998dd9c4a6e83c1cac71313b) deleted this atomic implementation and its fixtures. The reviewed result-layout defect and its ordinary-layout repair are inherited at removal, not new October 1 execution. The [September 8 review](https://github.com/eunomia-bpf/ebpfos/blob/1f31fab795c68556e8243f521c17b0550d73368f/results/llvm-source-atomic-execution-20260908-v72/review.md) leaves whole-request integration, object authority and BusyBox execution open; the preserved [operation fixture](https://github.com/eunomia-bpf/ebpfos/blob/53612f7806ebf3a384ed5bd8acf76e45e8765132/tests/atomic-source-lowering/operation.ll) checks returned results in one ordinary layout. General source-layout preservation remains an **open** compiler obligation under [Design P4](../../docs/design.md), with real admission still needed for the complete compiled closure. A packed-layout refusal must remain a visible source call and dependency, as the [provider-accounting lesson](stale-provider-obligations-after-llvm-lowering.md) explains.

## Notice it early

Check returned flags and old values independently of final memory, with successful/failed comparison and packed/sret result cases. Derive offsets and access alignment from the actual source type.

The [October 14 period-counter prototype/CSV](../../experiments/proto/archive/loops/perf-period-verified-steps/analysis.md)
repeats the unsupported-carried-aggregate boundary in
`results/proto-perf-period-20261014-02/`, before KVM. Here the aggregate is
constructed from known scalar insertions, so LLVM's existing inserted-value
and instruction simplification can expose the success flag and returned old
counter separately before saving cross-block values. Both source predicates
remain; this is not general packed or aggregate-PHI support. The existing
unlocked operation is retained exactly. The final separate KVM pair (`-04/`)
matches1332 originals/2664 compiled calls, including270 failed exchanges that
return a negative counter and must return zero rather than the failed
quotient. Every saved record is reconstructed; no source cap or budget changes.

The [October 14 scalar dumpable retry/CSVs](../../experiments/proto/archive/loops/dumpable-scalar-retry-steps/README.md)
closes the earlier prototype's flat aggregate-PHI construction boundary.
Project each incoming field on its exact predecessor; the only live prior
field is the returned i64 old word, so ordinary simplification removes the
unused prior-success PHI. The current exchange's success test remains local.
The unchanged cut then emits one retry phase and a104-byte record. Separate
KVM matches1512 originals/3024 compiled comparisons and every one of5940
pending records, zero errors. Failed observations change upper flags4176
times and already contain requested low bits1590 times; resumption must still
retry and recompute the mask from that returned word. Raw
`results/proto-dumpable-scalar-20261014-01/` retains the source tuple, projected
scalar, both actual native LOCK sites and stock BPF atomic execution. This
is flat projection by use, not general packed-result/layout support; no
product rule, native entry, source cap or verifier budget changes.
