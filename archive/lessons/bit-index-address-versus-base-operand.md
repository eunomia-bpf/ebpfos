# A memory bit index selects the checked address

A valid base word does not bound a memory bit-string instruction's access.
Its register index can select a preceding word or an unmapped following
word, while the register-operand form wraps within the register.

## What happened

On 2026-10-10 [3aaab03e](https://github.com/eunomia-bpf/ebpfos/commit/3aaab03e50f6d4b6540544d1ee94c39da532f3cd), the [native bit-index control](../../experiments/proto/archive/native-abi/bit-index-page-boundary/analysis.md)
ran 576 cases in a four-vCPU KVM guest: register BTQ, memory BTQ and unlocked
memory BTSQ, with six register indices in task and actual hard-timer
contexts. The base word occupied the last eight bytes of a mapped page,
followed by an inspected unmapped guard; the preceding word had opposite
bits 0/63. All cases, guards and context checks passed; guest exit was zero.

Negative indices -64/-1 selected the preceding memory word, while register
BT used base-input bits 0/63. All 64 negative BTS cases left the named base
word unchanged; 32 visibly changed the preceding word and 32 started with
the selected bit already set. All 128 memory cases at indices 64/127 faulted
on the next word. The observer recorded base+8: 64 supervisor non-present
read faults (code 0), 64 write faults (code 2). Register BT never faulted.

Raw `results/px3-bit-index-page-boundary-20261010-01/` retains the module,
disassembly, logs and exact archive recovery. The neighboring
[583-row CSV](../../experiments/proto/archive/native-abi/bit-index-page-boundary/measurements.csv)
retains every case and the original decoder error. The README analyzes it.
This is native instruction evidence; no compiled component or BPF admission
ran. Page lifetime, fault recovery and CPU-local context remained intact.

## Root cause

The later [single-word compiler control and CSV](../../experiments/v-verifier/SINGLE-WORD-BOUNDS-CONTROL-20261010.md)
reproduces this distinction in actual `test_taint`. A candidate extended the
fixed-array rule to scalar globals and refined the lifted word index to zero.
Canonical stock KVM changed from rc −13 (8-byte map, offset 536870904) to rc 0,
with the named global independently checked in 17 processed instructions.
Its 4,096 separate native/eBPF pairs all match **only for input bits 0–63**,
with 64 different taint words. The original canonical instruction is a
register-index memory BTQ, whose defined mapped neighboring-word behavior is
not bounded by the named eight-byte operand. Thus neither the admitted
candidate nor this restricted comparison establishes faithful compilation.
The index-rule edits were withdrawn; WK credit is zero. The reusable scalar
state-input diagnostic remains. Raw:
`results/v-singleword-bounds-20261010.tar.gz`, including the candidate diff,
both stock verdicts, source instructions and the restricted case corpus.

The [Intel BT/BTS reference](https://cdrdv2-public.intel.com/812383/253666-sdm-vol-2a.pdf#page=240)
distinguishes a register's modulo indexing from a memory bit string.
Image-revision [bitops.h](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/include/asm/bitops.h)
uses indexed memory forms. The signed memory indices tested here extend the
actual address beyond the C assembly operand's named eight bytes. A memory
clobber protects compiler ordering around the fixture but grants no pointer,
allocation bounds or field-write authority.

The native exception table redirects a fault to a continuation which sets
status=1 and result=2. That sentinel is a software convention, not a measured
architectural CF after failure. Successful execution separately returns the
selected old bit. IRQ-disabled hard-timer context did not disable synchronous
page faults; page-fault-disable state stayed zero.

## Options and trade-offs

Masking every index to six bits is cheap but changes memory accesses, faults
and which field BTS writes. Selecting the real indexed word before applying
a checked load/update preserves the address obligation; exception recovery
must also retain the operation's status and continuation. Stronger locked
updates would change the source operation and were not tested. Existing
compiler bit-string handling is not audited or repaired by this prototype.
The measured native costs include clocks and a fault observer; they establish
no compiled performance or concurrency result.

Preserving the full indexed span adds address/range and exception analysis to the C++ lifter; using the named base-word extent is cheaper but cannot authorize these neighboring accesses. That effort belongs to [Design P2/P3/P4](../../docs/design.md), without weakening stock checks. The separate [serial transport lesson](interleaved-serial-records.md) retains the recovered archive insertion; transport repair is not an instruction-semantic fix.

The 2026-10-10 [scalar-global diagnostic](https://github.com/eunomia-bpf/ebpfos/commit/efdf9b9fffd2f070ce8d2a22a958e207bc07dc03)
initializes cloned mutable integer state identically in both callers, preserving
the exact empty memory-clobber barrier. Its [source comparison](../../experiments/v-verifier/SINGLE-WORD-BOUNDS-CONTROL-20261010.md)
has 3,528 zero and 568 one results, all agreeing with the independent bit
formula. This costs driver work and exercises varied state, but the 0–63 mask
still excludes the neighboring-word counterexample. Extending a scalar object
to a one-cell array to gain admission is therefore withheld; formula agreement
inside the restricted domain cannot justify the changed address outside it.

## Decision and rule location

[Design P4, Verification and field write authority](../../docs/design.md) own faithful
address selection and bounds/authority at that address. This lesson records a
native boundary control and adds no kernel extension, verifier rule, runtime
admission check or product implementation.

The retained [C++ scalar driver](../../tools/componentizer/whole_kernel/scalar_test_driver.cpp)
owns diagnostic state initialization and [its host controls](../../tools/componentizer/whole_kernel/test_scalar_result_driver.py)
refuse unknown globals, duplicate assignments and invalid request indices.
Those checks protect the stated comparison input, not unrestricted source
memory semantics; the withdrawn index change has no product rule location.

## Notice it early

Place a valid base operand next to both distinguishable mapped storage and a
real unmapped guard. Compare memory and register forms with the same register
index. Record CF only on success, fault status separately, actual fault address
and both mapped words after recovery. Negative instruction indices here do
not establish legal inputs to a Linux bitmap API. No immediate-index encoding,
MMIO, concurrent writer, LOCK atomicity, NMI or page reclamation was tested.

## Related lessons

[Unlocked old-bit result](unlocked-bit-carry-contract.md),
[operand versus full call effects](operand-footprint-not-call-effects.md),
[hard-interrupt load recovery](hard-interrupt-load-fixup.md).
