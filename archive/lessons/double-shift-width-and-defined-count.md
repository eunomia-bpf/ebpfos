# A masked double-shift count can exceed the defined operand domain

SHLD/SHRD do not share one operand-width modulo rule with ordinary funnel
shifts. At 16 bits, count 16 is a defined transfer of the other source;
masked counts 17–31 have undefined destination and arithmetic flags.

## What happened

[Commit e4bbb316](https://github.com/eunomia-bpf/ebpfos/commit/e4bbb316225595122cc17c54c275a853dc55199b)
published the native boundary experiment on 2026-10-10.

The [prototype analysis](../../experiments/proto/archive/native-abi/double-shift-count-domain/analysis.md)
and [adjacent CSV](../../experiments/proto/archive/native-abi/double-shift-count-domain/measurements.csv)
cover a failed host build and one real four-vCPU KVM boot on 2026-10-10:
QEMU 8.2.2, AMD EPYC 7R12, Linux `b809cfaaf37b-dirty #63`, GCC 13.3.0.
The corrected module executes CL-count SHLD/SHRD at 16/32/64 bits, distinct
source/destination values and both flag seeds in task/hard-timer contexts.

All 720 calls / 360 timers finish. All 624 defined-count cases match their
result/defined flags, and every full source register and context check passes.
All 24 count-16 word shifts transfer the source low word without changing
its full register or the destination's higher bits. CF identifies the last
old destination bit shifted out. Raw counts 32/64 mask to zero in wide
forms. All 240 zero counts preserve arithmetic flags, while 96 zero-count
32-bit destinations also clear their upper half. All 120 masked-one cases
match defined OF.

The 96 word-count observations at masked 17/31 have `value_defined=0`
and `flag_mask=0`; unused `expected_*` fields are zero placeholders.
Their raw outputs are retained without any value or flag assertion. They
cannot establish a destination range or a required result from repetition.
Median elapsed times are 40–50 ns including clock/flag instructions, not
cycles. All calls remain on CPU 1 and restore their observed context.

Raw `results/px3-double-shift-count-domain-20261010-01/` retains the
[indentation build failure](kbuild-misleading-switch-break.md) and original
source, with no guest execution. Raw
`results/px3-double-shift-count-domain-20261010-02/` retains compressed
logs, module/disassembly, inputs, commands and audit summary. Its original
archive passes its checksum; all 722 semantic records match the combined
728-row CSV. Independent concatenated-word shifts reproduce the defined
results/flags, and source/context checks cover the undefined calls too.

## Root cause

The [Intel instruction reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=613)
provides the count domain and whole-word transfer. The
[LLVM funnel-shift reference](https://llvm.org/docs/LangRef.html#llvm-fshl-intrinsic)
reduces a shift count modulo its element width. Inference: direct i16
funnel-shift replacement would return the old destination for count 16,
disagreeing with these native source-word transfers. No LLVM replacement
was compiled or executed here. Defined boundary cases need explicit
preservation; undefined samples do not become proof facts. Flags, source
preservation and full-register writeback also need their source contract.

## Options and trade-offs

A single modulo-width funnel shift is compact and cheap to emit, but loses the
defined word-width transfer; the comparison above is an inference from the two
contracts, not an executed LLVM lowering. Preserving width, masked count,
defined boundary cases and flag effects requires more compiler cases and may
emit more instructions. It fits [design compilation](../../docs/design.md), which
requires Linux's defined machine behavior. Sampling an undefined count is
cheap but supplies no permissible verifier range or semantic contract. Neither
option has a measured BPF instruction cost or stock-admission result here.

## Decision and rule location

[Design compilation](../../docs/design.md) owns faithful machine semantics. This
lesson records native evidence and a documented-semantics comparison, not
a compiler fix or BPF admission. Immediate, memory, aliased-register forms,
other processors and compiled replacements remain unmeasured.

## Notice it early

Before selecting a common shift intrinsic, test counts zero, one, operand
width and both sides of that width, recording the full registers and only
defined flags. Keep undefined observations separately labeled, as in the
linked CSV, so a repeated value never becomes a compiler or verifier fact.

## Related lessons

[Masked-zero shifts](shift-zero-flags-versus-full-register.md) record the
full-register effect; [carry folding](carry-folding-loses-arithmetic-flags.md)
shows equal destinations hiding changed flags; [the build failure](kbuild-misleading-switch-break.md)
separates an unexecuted attempt from this guest result.
