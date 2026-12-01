# Standard XRSTOR absent-state initialization kept mapping requirements

Initializing absent register state does not by itself prove which source bytes an instruction may access. Inferring a smaller mapping from final register values produced a false no-fault prediction, and the header format changes the observed result. [Standard footprint](../../experiments/proto/archive/native-abi/xrstor-selected-footprint/analysis.md) and [compacted follow-up](../../experiments/proto/archive/native-abi/xrstor-compacted-header/analysis.md).

## What happened

On 2026-10-10, the reports below used GCC 13.3, QEMU 8.2.2 and native Linux 7.1.8-b809cfaaf37b-dirty #63 in four-vCPU AMD/KVM guests. The first run's failed prediction, guest exit 1 and two module initializations remain failures; the compacted follow-up is a separate successful guest, not a repaired verdict for that attempt.

The [XRSTOR64 footprint prototype](../../experiments/proto/archive/native-abi/xrstor-selected-footprint/README.md)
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

The [analysis](../../experiments/proto/archive/native-abi/xrstor-selected-footprint/analysis.md)
cites `results/px3-xrstor-selected-footprint-20261010-01/`; adjacent
[728-row CSV](../../experiments/proto/archive/native-abi/xrstor-selected-footprint/measurements.csv)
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

The [compacted-header follow-up](../../experiments/proto/archive/native-abi/xrstor-compacted-header/README.md)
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

The [analysis](../../experiments/proto/archive/native-abi/xrstor-compacted-header/analysis.md)
cites `results/px3-xrstor-compacted-header-20261010-01/`; adjacent
[508-row CSV](../../experiments/proto/archive/native-abi/xrstor-compacted-header/measurements.csv)
retains 504 cases, 336 successes, 96 PF/72 GP recoveries, zero check
failures and exit 0. Original YMM0/MXCSR restore before C in every case;
no warning, BPF admission or boot handoff occurred. Compacted MXCSR and
header-validity effects extend the existing
[header lesson](xrstor-selection-keeps-header-and-mxcsr-obligations.md).

## Root cause

The prediction inferred memory behavior from register-effect pseudocode. The [original analysis](../../experiments/proto/archive/native-abi/xrstor-selected-footprint/analysis.md) records that failed inference; the compacted result shows why format, presence and selection cannot be combined into one memory fact. Exact access ordering and a universal minimum mapping remain unmeasured.

## Options and trade-offs

Mapping the full enabled area supports these controls but would invent availability if used to repair arbitrary Linux source inputs. Pruning payload access from a selected absent component can lose faults; applying the standard observation to compacted headers can reject a case that succeeded here. Preserving the source instruction and its actual mapping/format contract fits [Design P2/P4](../../docs/design.md#required-properties), with compiler proof and negative-control effort. No stock acceptance, compiled allocation cost or performance comparison follows from a native buffer experiment. Preserve the failed expectation rather than changing the executed source to match it. [Attempt and audit](../../experiments/proto/archive/native-abi/xrstor-selected-footprint/analysis.md).

## Decision and rule location

No product memory rule was introduced. [Design Architecture](../../docs/design.md#architecture) owns machine-effect fidelity; the standard and compacted records remain bounded evidence under [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Notice it early

Pair complete and shortened mappings at the same header and mask, retain actual exception status and original predictions, and label module initialization separately from guest invocation. The [728-row failed-run CSV](../../experiments/proto/archive/native-abi/xrstor-selected-footprint/measurements.csv) retains both sequences.

## Related lessons

[Header and MXCSR selection](xrstor-selection-keeps-header-and-mxcsr-obligations.md), [reported fault addresses](xrstor-fault-address-is-not-first-unmapped-byte.md), [failed module-init retries](busybox-insmod-retries-failed-module-init.md), [machine effects](machine-flags-and-atomicity.md).
