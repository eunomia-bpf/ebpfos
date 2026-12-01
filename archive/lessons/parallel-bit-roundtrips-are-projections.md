# Parallel bit round trips retain different subsets and preserve flags

PEXT and PDEP compositions discard different source bits for sparse masks.
Cancelling them without source-domain restrictions can change values, and
replacing their unchanged flags with result-derived flags changes machine state.

## What happened

On 2026-10-10, [e5511de6](https://github.com/eunomia-bpf/ebpfos/commit/e5511de6d35547b5889747198b18d875dd0a01a8)
published the native [parallel-bit prototype](../../experiments/proto/archive/native-abi/parallel-bit-roundtrips/analysis.md), which
measures PEXT, PDEP and both round-trip orders on 384 inputs at 32/64 bits,
each with four controls, including 192 hard timers in real four-vCPU KVM.
Its README analyzes `results/px3-parallel-bit-roundtrips-20261010-01/`;
the [adjacent CSV](../../experiments/proto/archive/native-abi/parallel-bit-roundtrips/measurements.csv)
retains all values, flags, full input registers, context and timings.

## Root cause

PEXT collects mask-selected source positions into consecutive low bits.
PDEP consumes consecutive low source bits and places them at mask-selected
positions. With low-width source `x`, mask `m` and `p=popcount(m)`, every
measured extract→deposit result equals `x & m`; every deposit→extract
result equals `x & ((1<<p)-1)`. The two orders lose original source bits
in 224 and 232 inputs respectively. A sign-only 64-bit mask with source 1
returns zero in the first order and one in the second. The sign-bit source
instead retains its sign bit in the first and returns zero in the second.

All 48 full-mask inputs retain the entire low-width source in both orders;
all 48 zero-mask inputs return zero in every control. These restrictions
matter when cancelling a round trip. Equal population counts do not specify
which source positions survive extract→deposit; the other order's retained
low-bit domain depends on the population count.

All six arithmetic flags retain their seeds across all 1,536 sequences,
including 332 zero results with ZF clear and 436 nonzero results with ZF set.
The value equations do not license deriving new flags from the result.
All 768 narrow destination writes clear their upper halves; original
source/mask registers retain their complete values. Native checks and
independent ordered-position recomputation pass, as do all 1,154 raw-record
comparisons. The guest reports AMD EPYC 7R12 with BMI2; no BPF admission
or compiled replacement was exercised.

## Options and trade-offs

The documented [PEXT](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=274)
and [PDEP](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=272)
contracts specify these packing/scattering directions and unchanged flags.
A faithful compiler needs ordered mask positions, each operation's source
domain, width-specific destination writes and retained flag state. The
bounded observations agree with the contracts; they identify requirements
for future lowering rather than an existing compiler defect.

Memory operands, overlapping original source/mask/output registers, other
processors and compiled replacements remain unmeasured. Elapsed timings
include clocks, dispatch, flag preparation/capture and stores; they are not
instruction-cycle or native/BPF cost measurements.

An unconditional inverse fold saves code but loses observed source bits.
An exact projection can preserve the measured value with simpler scalar code,
provided full writes and original flags survive. Generic per-position lowering
retains instruction semantics at compiler/code effort and potential verifier
work. A cancellation justified by the exact source domain needs analysis of
which bits are retained, not just a mask population. KOperations require their
per-instruction proof contract. P1–P4/P6 in [design](../../docs/design.md) requires lawful
stock-checked lowering and measured costs; this native fixture selects no
implementation or runtime performance winner.

## Decision and rule location

[Design Compilation](../../docs/design.md) owns faithful MC semantics and source
transformations. These are requirements for future lowering, not an observed
product defect or implemented PEXT/PDEP rule. No verifier budget or memory
authority changes under [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Notice it early

Use zero/full/sparse masks and sources outside the retained bit domains. Test
both composition orders, both flag seeds and complete narrow writes. Treat a
preserved ZF as prior state rather than inferring it from the new value.

## Related lessons

[Population count and range](population-count-range-reformation.md),
[BZHI count domain](bzhi-index-does-not-wrap-at-register-width.md),
[preserved flags in MULX](mulx-input-snapshot-and-high-destination.md).
