# BEXTR clips extraction instead of wrapping its start, and clears carry

A shifted extraction can wrap an invalid start that BEXTR would reject, and
produce different defined carry even when its value agrees. A faithful lift
must retain both control-byte semantics and the instruction's flag effects.

## What happened

On 2026-10-10, [079d884b](https://github.com/eunomia-bpf/ebpfos/commit/079d884ba3e3e269ef10253201bba158713b5ebe)
published the native [start/length prototype](../../experiments/proto/archive/native-abi/bextr-start-length-domain/analysis.md), which
compares BEXTR with actual SHRX→BZHI at 32/64 bits. Each of two real
four-vCPU KVM guests completes 896 pairs, including 448 hard timers.
The README analyzes `results/px3-bextr-start-length-domain-20261010-01/`
and `results/px3-bextr-start-length-domain-20261010-02/`; its adjacent
[CSV](../../experiments/proto/archive/native-abi/bextr-start-length-domain/measurements.csv)
retains both runs. Initial case records lose suffixes; the corrected final
records retain all register, flag, context, error and timing fields.

## Root cause

BEXTR takes the start from control bits 7:0 and length from bits 15:8.
All 384 at/above-width starts return zero through BEXTR; the expanded
sequence returns a nonzero value in 144 because SHRX wraps the start.
All 256 valid-start cases whose length exceeds the remaining source bits
extract only the available bits and agree in value with the expansion.
All 192 zero-length controls return zero, including invalid starts.
The 448 matched pairs with different upper control bits retain identical
results and each control's defined flags.

Across each run, 144 values and 432 common defined flag sets differ;
288 pairs have equal values but different flags. With an all-ones 32-bit
source, `(start,length)=(32,1)` gives BEXTR zero versus expanded one.
`(0,32)` returns all ones in both but BEXTR clears CF while BZHI sets it.
BEXTR clears CF/OF and derives ZF from its result. Its AF/SF/PF are
undefined and supply no compiler fact. BZHI also defines SF, which the
audit checks separately and excludes from their common comparison.

The final run passes all native and independent register/defined-flag
checks, context and timeout checks, and all 1,794 split-record/CSV matches.
All 896 narrow destination writes zero-extend. The guest reports AMD EPYC
7R12 with BMI1/BMI2; no compiled replacement or BPF admission was exercised.

## Options and trade-offs

The [BEXTR instruction contract](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=182)
specifies byte-sized controls and extraction from a zero-extended source.
A faithful compiler must retain that control interpretation, the invalid-start
zero result, clipping, the full 32-bit write footprint and cleared CF/OF.
The two-instruction expansion needs additional semantics even where values
agree. These are requirements for future lowering, not an observed compiler
defect. Memory and aliased operands, other processors and compiled replacements
remain unmeasured; elapsed timings are not instruction-cycle measurements.

The unconditional two-instruction expansion is short but fails the observed
start/flag domain. Explicit byte-sized control, invalid-start and clipping
logic preserves these semantics at additional scalar code and compiler effort.
Source-proven bounds could simplify value handling but do not remove live flag
obligations. A KOperation would require the approved per-instruction proof,
not a trusted native sequence. P1–P4/P6 in [design](../../docs/design.md) requires generic
faithful lifting and stock-checked lowering; neither future route has measured
BPF code cost or admission here.

## Decision and rule location

[Design Compilation](../../docs/design.md) owns exact instruction semantics; the
prototype records requirements rather than implementing a BEXTR compiler rule.
[CONTRIBUTING.md](../../CONTRIBUTING.md) retains stock semantics and honest execution scope.
The first truncated capture remains distinct from the later complete run.

## Notice it early

Probe invalid starts, zero/excess lengths, ignored upper control bits and equal
values with differing defined carry. Check full narrow-register writes and
complete case records before making timing or per-case error claims.

## Related lessons

[BZHI count domain](bzhi-index-does-not-wrap-at-register-width.md),
[record truncation](printk-record-limit-truncates-case-fields.md),
[zero-count flags](shift-zero-flags-versus-full-register.md).
