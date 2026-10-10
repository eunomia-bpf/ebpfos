# BZHI uses an eight-bit index and reports out-of-width indices through CF

The native [BZHI index prototype](../../experiments/proto/bzhi-index-domain/README.md)
measured 576 pairs of BZHI and actual `MOV -1; SHLX; NOT; AND` sequences
at 32/64 bits in a real four-vCPU KVM guest, including 288 hard timers.
Its README analyzes `results/px3-bzhi-index-domain-20261010-01/`; the
adjacent [CSV](../../experiments/proto/bzhi-index-domain/measurements.csv)
retains every full result, source/index, flag, context and timing observation.

All 288 pairs whose low-byte index was below the width agreed in value and
common defined flags. Of the 288 at/above-width pairs, 184 values differed
and all 288 common flag sets differed. The other 104 pairs retained equal
values but still had different CF. At width 32 with source 1, index 32
returned 1 through BZHI and zero through the expanded mask. Index 33
returned 1 in both but BZHI set CF while AND cleared it.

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

The [BZHI instruction contract](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=223)
specifies these index and flag rules. A faithful compiler lowering needs
the eight-bit index, an explicit at/above-width result rule, the full 32-bit
write footprint and the independently computed carry flag. The measured
expanded mask is insufficient by itself, even where its destination agrees.
BZHI AF/PF and AND AF remain undefined; the audit checks only each
instruction's defined flags and compares their common defined subset.

These are requirements for future lowering, not evidence of an existing
compiler defect. Memory operands, overlapping registers, other processors
and compiled replacements remain unmeasured. Timing medians include clocks,
dispatch, flag preparation/capture and stores; the retained 19,090 ns maximum
has no established cause and is not an instruction-cycle measurement.

## BEXTR start and length control

The [native BEXTR record](../history/data/px3-bextr-start-length-domain-20261010-01.md) executes BEXTR beside SHRX/BZHI. BEXTR reads start and length from separate control bytes, returns zero for an out-of-width start, and clips valid extraction to the remaining operand. SHRX masks its start count to operand width, so the unconditional fold wraps starts that BEXTR rejects. The final BZHI sets carry for an out-of-width length, while BEXTR clears carry; equal results can therefore conceal a defined-flag mismatch.

The linked case CSV keeps native task and hard-IRQ controls, full input/output registers, exact flag masks and both sequences' separate expected states. Undefined BEXTR SF/PF/AF are excluded. This extends the count-domain trap; it establishes no BPF lowering or admission. A replacement needs faithful byte-selected control semantics and defined flags, or actual source preconditions for a narrower operation.
