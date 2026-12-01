# BZHI uses an eight-bit index and reports out-of-width indices through CF

Replacing BZHI with a variable-shift mask can change its value and defined flags.
The source instruction uses an eight-bit index with a separate out-of-width
case; a hardware shift instead wraps its count at the operand width.

## What happened

On 2026-10-10, [5f3be84c](https://github.com/eunomia-bpf/ebpfos/commit/5f3be84c92006b603e328c90b17ec6c65d0266e5)
published the native [BZHI index prototype](../../experiments/proto/archive/native-abi/bzhi-index-domain/analysis.md), which
measured 576 pairs of BZHI and actual `MOV -1; SHLX; NOT; AND` sequences
at 32/64 bits in a real four-vCPU KVM guest, including 288 hard timers.
Its README analyzes `results/px3-bzhi-index-domain-20261010-01/`; the
adjacent [CSV](../../experiments/proto/archive/native-abi/bzhi-index-domain/measurements.csv)
retains every full result, source/index, flag, context and timing observation.

All 288 pairs whose low-byte index was below the width agreed in value and
common defined flags. Of the 288 at/above-width pairs, 184 values differed
and all 288 common flag sets differed. The other 104 pairs retained equal
values but still had different CF. At width 32 with source 1, index 32
returned 1 through BZHI and zero through the expanded mask. Index 33
returned 1 in both but BZHI set CF while AND cleared it.

## Root cause

BZHI truncates the index to eight bits, then leaves the complete low-width
source unchanged when that index reaches/exceeds the operand width. SHLX
instead masks its count to five/six bits. All 240 matched index pairs with
equal low bytes returned the same BZHI value and defined flags: 256 acted
like zero, 257 like one, 256+width like width, 511 like 255 and 512 like zero.

CF follows whether the low-byte index reaches the width, including when
the source is zero and no bit could be removed. SF/ZF follow the result;
OF clears. All 576 narrow destination writes zero-extended. Source/index
and context checks passed, as did independent bit-position recomputation
of all 1,152 results/defined flag sets and all 578 raw-record/CSV comparisons.
The guest reported AMD EPYC 7R12 with BMI2. No BPF admission or compiled
replacement was exercised.

## Options and trade-offs

The [BZHI instruction contract](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=223)
specifies these index and flag rules. A faithful compiler lowering needs
the eight-bit index, an explicit at/above-width result rule, the full 32-bit
write footprint and the independently computed carry flag. The measured
expanded mask is insufficient by itself, even where its destination agrees.
BZHI AF/PF and AND AF remain undefined; the audit checks only each
instruction's defined flags and compares their common defined subset.

A short unconditional mask sequence is easy to emit but fails these measured
domains. Scalar lowering with a byte-truncated index and explicit width case
costs compiler work and instructions while preserving the defined state. A
source-proven in-range index could justify a simpler value path, but live CF
still needs its exact semantics. A KOperation requires the approved per-opcode
proof contract; it is not permission for an arbitrary native replacement.
P1–P4/P6 in [design](../../docs/design.md) requires faithful generic MC lowering,
stock-checked proof sequences and measured performance; native medians do not
predict BPF admission or the cheapest implementation.

## Decision and rule location

The prototype establishes requirements for future lowering under
[Design Compilation](../../docs/design.md). No BZHI compiler rule was measured here;
the stock verifier and its budgets remain unchanged under
[CONTRIBUTING.md](../../CONTRIBUTING.md).

These are requirements for future lowering, not evidence of an existing
compiler defect. Memory operands, overlapping registers, other processors
and compiled replacements remain unmeasured. Timing medians include clocks,
dispatch, flag preparation/capture and stores; the retained 19,090 ns maximum
has no established cause and is not an instruction-cycle measurement.

## Notice it early

Test zero, width-minus-one, width, width-plus-one and byte-wrap indices with
zero and nonzero sources. Compare all defined flags even when results agree,
and check complete narrow-register writes. Retain unexplained timing outliers
without turning instrumented observations into instruction-cycle rankings.

## Related lessons

[BEXTR start and clipping](bextr-start-clipping-and-cleared-carry.md)
owns the separate start/length experiment previously summarized here;
[shift count and flag state](shift-zero-flags-versus-full-register.md),
[preserved carry consumers](inc-dec-preserved-carry-reaches-next-instruction.md).
