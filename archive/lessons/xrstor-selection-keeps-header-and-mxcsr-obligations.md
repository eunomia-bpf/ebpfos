# XRSTOR selection keeps header checks and MXCSR obligations

State selection, saved-state presence and header format are separate inputs to a restore instruction. Collapsing them can lose initialization, MXCSR effects and faults even when the final vector words agree. The [standard](../../experiments/proto/archive/native-abi/xrstor-header-selection/analysis.md) and [compacted](../../experiments/proto/archive/native-abi/xrstor-compacted-header/analysis.md) controls measure this problem.

## What happened

Both controls ran on 2026-10-10 using GCC 13.3, QEMU 8.2.2, AMD EPYC 7R12 and native Linux 7.1.8-b809cfaaf37b-dirty #63; their linked analyses retain actual tools and four-vCPU KVM scope. The observations below belong to those native guests.

The [native XRSTOR64 prototype](../../experiments/proto/archive/native-abi/xrstor-header-selection/README.md)
ran 896 task-side calls in one four-vCPU KVM guest. Its
[analysis](../../experiments/proto/archive/native-abi/xrstor-header-selection/analysis.md) cites
`results/px3-xrstor-header-selection-20261010-01/`; adjacent
[900-row CSV](../../experiments/proto/archive/native-abi/xrstor-header-selection/measurements.csv)
retains full instruction inputs, selected-state results, actual recoveries,
restoration snapshots and timings. No build or guest warning occurred.

With valid header state bits 7, all 64 selected XMM0 restores loaded the
image's known words. With state bits zero, all 64 selected XMM0 restores
instead initialized both words to zero, despite nonzero image contents.
Unselected XMM0 stayed unchanged. Absence in the saved-state header does
not permit dropping a selected initialization.

Four malformed headers caused 448 general-protection recoveries,
including 64 with restore mask zero. Header validity therefore remains
separate from selected-component data. Standard-format MXCSR handling
also differs from simply testing the saved SSE bit: all 32 valid AVX-only
calls loaded MXCSR while retaining low XMM0; all 32 invalid-MXCSR AVX-only
attempts faulted. Zero header state bits did not suppress 80 invalid-MXCSR
faults across SSE/AVX selections.

The [Intel XRSTOR reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2c-manual.pdf#page=604)
distinguishes selecting, loading and initializing components and specifies
standard-format MXCSR access. These facts are part of instruction semantics
under [design.md](../../docs/design.md), alongside valid source FPU ownership.
A typed bounded buffer alone does not establish a valid restore image.
No product compiler or verifier rule was introduced.

All 608 faulting attempts retained observed XMM0/MXCSR here, but this
finite result supplies no general transactional restore guarantee. Every
call restored the original image inside assembly before C resumed; known
XMM0 words, MXCSR, registers, flags and context checks passed. Other FPU
registers and internal tracking were not measured. No hard interrupt,
NMI, BPF admission, full FPU-preservation proof or boot handoff ran.

## Compacted-format follow-up

The [compacted-header control](../../experiments/proto/archive/native-abi/xrstor-compacted-header/README.md)
on 2026-10-10 extends this same header/MXCSR problem. Its
[analysis](../../experiments/proto/archive/native-abi/xrstor-compacted-header/analysis.md) cites
`results/px3-xrstor-compacted-header-20261010-01/`; adjacent
[508-row CSV](../../experiments/proto/archive/native-abi/xrstor-compacted-header/measurements.csv)
retains 504 native calls, 336 successes, 96 page faults, 72 GP faults,
zero check failures and exit 0. One four-vCPU AMD/KVM guest, no warning.

Incoming MXCSR is deliberately `0x5f80`, prepared value `0x3f80`.
Compacted zero-state headers initialize MXCSR to `0x1f80` in 144 successful
SSE/full selections and retain `0x5f80` in 72 AVX-only selections. A
present-SSE compacted header loads prepared MXCSR in 32 successful SSE/full
selections, but retains it on AVX-only selection. All 24 fully mapped
standard/compacted zero-state pairs have matching measured YMM0 effects
and different MXCSR. Compacted format is not just a storage-layout choice.

An inconsistent compacted header sets present AVX without its layout bit;
all 72 calls fault with vector 13, including 32 AVX/full selections whose
source also lacks mapped AVX data. This is the observed fault class,
not a universal exception-priority proof. The
[Intel compacted XRSTOR description, section 13.8.2](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf#page=324)
separates header consistency, selected initialization and MXCSR handling.
Its semantics cannot be replaced with the standard-format rule. This
measurement is AMD/KVM, not physical Intel execution.

The [memory-span lesson](xrstor-absent-state-does-not-shorten-mapped-footprint.md)
now keeps the standard/compacted distinction: compacted absent state
succeeded without mapped AVX payload here. All four original YMM0 words
and MXCSR restore before C in every case; fault snapshots retain observed
state in all 168 recoveries, without a general atomicity guarantee.
No other FPU-state proof, BPF admission, JIT or boot handoff follows.

## Root cause

The mistaken abstraction treats XRSTOR as loading only requested, present payloads. The two [producer analyses](../../experiments/proto/archive/native-abi/xrstor-compacted-header/analysis.md) distinguish selection, initialization, format and control-register effects. This explains the measured mismatches without proving every CPU's fault ordering.

## Options and trade-offs

Using one standard-format rule for both formats is simpler but loses the observed MXCSR distinction. Checking only vector results is cheaper to test but misses those control effects. Preserving the actual instruction's inputs, header format, exception recovery and Linux FPU ownership fits [Design P2/P4](../../docs/design.md#required-properties); a compiler lowering would need corresponding controls and substantial machine-state work. Rejecting unsupported source cases retains the limitation honestly. A native helper or guessed transactional restore would change the design or semantics. Stock acceptance and compiled performance remain unmeasured here.

## Decision and rule location

No lowering was selected. [Design Architecture](../../docs/design.md#architecture) requires faithful machine effects; these reports bound the future implementation's obligations. Compacted controls extend this lesson instead of creating another file for the same header problem.

## Notice it early

Use distinct incoming, prepared and initial MXCSR values; vary header format, present-state bits and instruction masks independently. Snapshot before restoration, then verify restoration before ordinary C resumes. The [508-row compacted CSV](../../experiments/proto/archive/native-abi/xrstor-compacted-header/measurements.csv) records those separate fields.

## Related lessons

[Required source mapping](xrstor-absent-state-does-not-shorten-mapped-footprint.md), [actual fault address](xrstor-fault-address-is-not-first-unmapped-byte.md), [zero-mask saves](xsave-memory-effects.md#xsave-zero-mask-still-needs-header-memory), [machine flags and atomicity](machine-flags-and-atomicity.md).
