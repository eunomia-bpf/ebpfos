# A zero XSAVE mask still needs aligned header memory

An empty requested-state mask does not make a machine instruction effect-free. Removing a save because its successful destination bytes do not change can lose alignment checks, header accesses and faults. The [native XSAVE analysis](../../experiments/proto/archive/native-abi/xsave-fault-memory/analysis.md) separates those effects from selected payload writes.

## What happened

On 2026-10-10, GCC 13.3 first failed to build because `vmalloc_to_page` lacked its declaring header; that attempt ran no guest. The repaired probe used QEMU 8.2.2 and native Linux 7.1.8-b809cfaaf37b-dirty #63 in four-vCPU AMD/KVM. Both attempts and their actual commands remain in the [analysis and CSV](../../experiments/proto/archive/native-abi/xsave-fault-memory/analysis.md).

The [native XSAVE64 prototype](../../experiments/proto/archive/native-abi/xsave-fault-memory/README.md)
ran 640 calls in one four-vCPU KVM guest, including 320 hard timers. Its
README analyzes `results/px3-xsave-fault-memory-20261010-02/`; adjacent
[measurements.csv](../../experiments/proto/archive/native-abi/xsave-fault-memory/measurements.csv)
retains the cases, full register results, destination counts and one
clock-watchdog notice. Raw changed-byte maps independently match all counts.

All 32 zero-mask unmapped calls produced page fault vector 14; all 32
zero-mask misaligned calls produced general protection vector 13. The same
mask succeeded without changing bytes in 64 aligned mapped calls, including
buffers with only the legacy area and header mapped. Thus, neither an empty
requested-state mask nor unchanged successful destination bytes permits
removing alignment and fault effects.

The [Intel XSAVE reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2c-manual.pdf#page=612)
describes reading and updating XSTATE_BV, independently of state-component
selection. That selection intersects EDX:EAX with XCR0. Adding bit 63 to
mask 7 produced the same measured destination changes and status as 7 here; this is different from
[XSETBV's invalid-mask faults](xsetbv-masks-have-dependencies-and-read-write-asymmetry.md).
Upper RAX/RDX halves likewise did not change any paired result.

All 384 faulting attempts retained the observed mapped bytes, including 64
with mapped legacy/header state but unmapped AVX state. This finite result
establishes no general atomicity or rollback contract; neither the source
operation nor its Linux recovery should be replaced by a guessed transactional
save. Existing `EX_TYPE_FAULT` recovery changed RAX to the vector while
preserving RDX/RSI and flags in these controls.

The task owned the FPU scope, and the interrupt was a controlled read-only
sampler over it. `irq_fpu_usable()` was false throughout; this setup supplies
no generic interrupt-side ownership permission. All known XMM0 words and
control/context snapshots survived; other FPU contents were not measured.
The A5-filled diagnostic images were never restored. Preserve instruction
memory effects and the source FPU protocol under [design.md](../design.md).
No compiler pass, verifier rule, BPF admission or boot handoff was tested.

## Root cause

The mistaken abstraction equates no selected payload with no memory or exception effect. The [zero-mask controls](../../experiments/proto/archive/native-abi/xsave-fault-memory/analysis.md) show unchanged bytes on success alongside faults for unmapped or misaligned destinations. Faulting canary preservation remains a bounded observation, not an all-or-nothing save contract.

## Options and trade-offs

Dropping zero-mask operations is cheap but loses measured Linux machine effects. Replacing faults with success or assuming all faults roll back would invent behavior. Preserving the actual instruction, header/alignment inputs, recovery outputs and FPU ownership fits [Design P2/P4](../design.md#required-properties), with machine-lifting and negative-control effort. A native helper would depart from the compiled architecture. No stock admission, JIT cost or whole-kernel performance follows from this native fixture, whose windows include snapshots and clocks.

## Decision and rule location

No lowering was introduced. [Design Architecture](../design.md#architecture) owns instruction fidelity; the [producer](../../experiments/proto/archive/native-abi/xsave-fault-memory/analysis.md) retains the controlled timer's limited FPU scope rather than defining a generic interrupt API.

## Notice it early

Test zero masks with mapped, misaligned and unmapped headers, compare full destination canaries, and retain exception registers separately from write counts. A saved image must satisfy restore obligations before it is ever used for XRSTOR. The [647-row CSV](../../experiments/proto/archive/native-abi/xsave-fault-memory/measurements.csv) also retains the initial host failure.

## Related lessons

[Restore header and MXCSR](xrstor-selection-keeps-header-and-mxcsr-obligations.md), [restore mapping](xrstor-absent-state-does-not-shorten-mapped-footprint.md), [direct page-lookup header](vmalloc-page-lookup-needs-mm-header.md), [machine effects](machine-flags-and-atomicity.md).
