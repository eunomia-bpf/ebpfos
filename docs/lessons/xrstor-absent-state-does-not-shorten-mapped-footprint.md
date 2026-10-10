# Standard XRSTOR absent-state initialization kept mapping requirements

The [XRSTOR64 footprint prototype](../../experiments/proto/xrstor-selected-footprint/README.md)
asked whether AVX state marked absent could initialize without a mapped
AVX data area. The original prediction said yes. In one AMD EPYC 7R12 /
KVM guest, all 64 such shortened-buffer attempts instead recovered vector
14 page faults. The corresponding 64 complete-buffer attempts succeeded
and zeroed the high YMM0 words. Register initialization alone did not
establish the smaller memory footprint we had inferred.

The source has 576 mapped bytes, ending exactly where the AVX area starts
at an unmapped guard. Standard-format header state bits are 0 or 3;
selection masks 4 or 7 request AVX. All 32 shortened-buffer attempts with
header 7 also faulted. Shortened buffers succeeded in all 144 calls selecting
only masks 0/1/2. Completely unmapped sources faulted in 240 calls,
including 48 zero-mask attempts. CR2/error codes were not recorded; the
exact processor access sequence and fault address remain untraced.

The [Intel XRSTOR description, section 13.8.1](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf#page=323)
specifies initialization of selected absent components. Its
[memory-access section 13.13](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf#page=329)
permits accesses to any byte of components on which an execution operates.
Our prediction interpreted register-effect pseudocode as a no-fault memory
guarantee. The measured counterexample invalidates that inference here;
it is not an Intel hardware measurement or a universal AMD footprint rule.
Compiler and bootstrap handling must preserve permitted memory accesses
as well as loaded or initialized values. No product rule was introduced.

The [analysis](../../experiments/proto/xrstor-selected-footprint/analysis.md)
cites `results/px3-xrstor-selected-footprint-20261010-01/`; adjacent
[728-row CSV](../../experiments/proto/xrstor-selected-footprint/measurements.csv)
retains all 720 calls, 384 successes, 336 page faults, 64 failed predictions,
exit 1 and runner error. One load command yielded two complete module
initializations, matching the
[existing failed-load retry lesson](busybox-insmod-retries-failed-module-init.md).
We preserved the executed source rather than rewriting its expectation;
the post-run audit checks that negative result. A pre-probe clock-watchdog
notice and the full failure trace remain in compressed raw output.

Every case restored all four observed original YMM0 words and MXCSR in
assembly before C resumed. Source memory, other registers, attempt flags
and task context checks passed. Retained state after these 336 faults is
only a bounded observation, not a transactional restore guarantee. No
other FPU-state proof, BPF admission, JIT, interrupt API or boot handoff ran.

## Compacted format changes this observation

The [compacted-header follow-up](../../experiments/proto/xrstor-compacted-header/README.md)
on 2026-10-10 studies the same absent-state/mapping question with
XCOMP_BV's format bit set. Valid compacted zero-state headers succeed in
all 144 shortened-buffer calls, including 96 AVX/full selections whose
AVX data is partly or wholly unmapped. This includes a compacted header
whose layout bitmap contains AVX. The corresponding standard zero-state
header faults in all 32 shortened-buffer AVX/full selections. Thus the
original negative result applies to the standard format measured there;
it cannot be generalized across header formats.

Present compacted AVX still faults in 64 shortened-buffer AVX/full calls,
with CR2 at source offset 831. The distinction is not merely omitting a
component from the compacted layout: format, state presence and restore
selection are separate inputs to memory reasoning. This is a bounded
AMD/KVM observation, not a universal minimum buffer or access-order rule.

The [analysis](../../experiments/proto/xrstor-compacted-header/analysis.md)
cites `results/px3-xrstor-compacted-header-20261010-01/`; adjacent
[508-row CSV](../../experiments/proto/xrstor-compacted-header/measurements.csv)
retains 504 cases, 336 successes, 96 PF/72 GP recoveries, zero check
failures and exit 0. Original YMM0/MXCSR restore before C in every case;
no warning, BPF admission or boot handoff occurred. Compacted MXCSR and
header-validity effects extend the existing
[header lesson](xrstor-selection-keeps-header-and-mxcsr-obligations.md).
