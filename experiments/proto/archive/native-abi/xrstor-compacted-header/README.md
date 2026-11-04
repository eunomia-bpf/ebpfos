# XRSTOR64 standard and compacted header semantics

Question: does the compacted header change which memory must be mapped
and whether MXCSR is loaded, initialized or retained?

Setup: one four-vCPU KVM guest, native Linux task worker on CPU 1.
Three mapped prefixes (832/576/640 bytes) × seven headers × masks 2/4/7
× eight trials = 504 calls. Short prefixes end at an unmapped guard.
All cases start with known YMM0 words and MXCSR `0x5f80`; prepared MXCSR
is `0x3f80`. IRQ-disabled assembly records state and fault addresses,
then restores the original full-mask image before C resumes.

Result: 336 successes, 96 page faults and 72 general-protection faults,
zero check failures; one initialization, guest exit 0. All 144 shortened-
buffer calls with valid compacted zero-state headers succeed, including
selected absent AVX state. The standard zero-state header instead faults
in all 32 shortened-buffer AVX selections. Present compacted AVX state
faults when its payload is unmapped. An inconsistent compacted header
causes 72 general-protection faults, including with an unmapped AVX area.

Compacted absent-SSE selection initializes MXCSR to `0x1f80`; compacted
AVX-only selection retains `0x5f80`. Standard selection loads `0x3f80`.
All 504 original YMM0/MXCSR restorations and context checks pass; all
faulting snapshots retain observed original state. No warning occurred.

What it teaches: compacted format changes restore semantics as well as
layout. The header format must remain part of compiler memory and state
reasoning. These AMD/KVM observations establish no general fault atomicity,
access-order guarantee, BPF admission, JIT or bootstrap handoff.

Raw: `results/px3-xrstor-compacted-header-20261010-01/`, 15 gzip files retained.
[Analysis](analysis.md) cites that run; adjacent [measurements.csv](measurements.csv)
contains 508 key rows, 389,749 bytes. Audit matches every exported field
against 3,530 raw records and checks compressed files. Existing
[header](../../../../../archive/lessons/xrstor-selection-keeps-header-and-mxcsr-obligations.md)
and [memory-span](../../../../../archive/lessons/xrstor-absent-state-does-not-shorten-mapped-footprint.md)
lessons are extended. Existing image read in place; no whole-image batch ran.
