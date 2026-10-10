# A zero XSAVE mask still needs aligned header memory

The [native XSAVE64 prototype](../../experiments/proto/xsave-fault-memory/README.md)
ran 640 calls in one four-vCPU KVM guest, including 320 hard timers. Its
README analyzes `results/px3-xsave-fault-memory-20261010-02/`; adjacent
[measurements.csv](../../experiments/proto/xsave-fault-memory/measurements.csv)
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
