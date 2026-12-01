# A real record sentinel and a read-only predicate needed separate proof structure

A pointer walk through an immutable record array can terminate at an actual zero sentinel while a nested predicate makes the whole body expensive to verify. An arbitrary iteration cap changes lookup behavior; exposing the real row bound and separating the read-only predicate can preserve the source without supplying new pointer or write permissions.

## What happened

On 2026-10-10 [3061e803](https://github.com/eunomia-bpf/ebpfos/commit/3061e803) restored focused independent admission of `acpi_pnp_match`. The [analysis](../../experiments/v-verifier/ACPI-REGRESSION-20261010.md) and [CSV](../../experiments/v-verifier/ACPI-REGRESSION-20261010.csv) retain failed candidates and final evidence under `results/v-acpi-regression-20261010.tar.gz`. A generic constructor/matcher control matched 4,096 separate native/eBPF KVM pairs across six output words and 24 returns; constructor, matcher and outlined predicate independently admitted with 60,242 processed instructions. The complete load still rejected later in `strlen` at 1,000,001. LLVM was 18.1.3; BPF used unchanged stock-verifier image #108, native used the separate canonical image. Host checks covered 969 record/effect and 1,802 storage/predicate comparisons. The rule fired on prepared WK unit 16325; full-image credit remained pending.

## Root cause

The source had a complete allocation, an exact unit-stride cursor and a mandatory next-row byte test, but those pointer facts did not expose the scalar termination bound. Its nested read-only predicate compounded proof work. The [C++ repair](../../tools/componentizer/idioms/constant_record_tables.h) finds the first concrete zero initializer, retains the same row/cursor relationship, and uses LLVM CodeExtractor for the original predicate exits. The measured recovery establishes this combined route's result; it does not assign independent verifier gains to each transformation.

## Options and trade-offs

Leaving the source intact retains fidelity and the measured rejection. Capping iterations or patching bytecode is easier but can truncate real matches and conflicts with [CONTRIBUTING.md](../../CONTRIBUTING.md). A scalar bound derived from the actual immutable terminator preserves defined source walks; absent terminators, middle starts, skipped rows and mutable tests supply no bound. Ordinary global outlining adds calls and compiler/debug-metadata work while isolating proof structure. Excluding stores, output slots, convergent/nonduplicable calls and unsupported arguments avoids inventing new interfaces. Boolean/masked scalar-field selection also exposes only actual initializer predicates, never pointer authority. Runtime cost is unmeasured; independent recovery is insufficient for closure. These generic source transformations fit [Design P2/P3/P4/P6](../../docs/design.md).

## Decision and rule location

[The table idiom](../history/idioms/constant-tables.md) owns the soundness conditions; [the record pass](../../tools/componentizer/idioms/constant_record_tables.h) implements them. Stock limits and the original effects remain unchanged. WK owns whole-image accounting.

## Notice it early

Keep first/final hits, interior terminators, missing sentinels, source updates and multiple exits in controls. Independently inspect every generated global and then the complete load: a safe matcher followed by a rejected `strlen` is still a failed closure. Retain debug scopes and real physical prototypes through extraction.

## Related lessons

The [2026-10-11 header-guard check and CSV](../../experiments/v-verifier/RECORD-SENTINEL-GUARDS-20261011.md)
exposes another independent obligation. `regs_query_register_name` has a
mandatory header sentinel and an early-match entering branch, rather than a
latch test and canonical preheader. A faithful scalar recurrence removes its
352-byte table rejection, but stock KVM then rejects the live `map_value`
return from the independent global function. Four focused loads all reject;
no differential executes. The candidate is withdrawn and the product header
restored. Raw `results/v-record-sentinel-guards-20261011.tar.gz` retains both
attempts. A proven terminator does not supply a verified pointer-result ABI;
inspect that result before treating a bounds repair as expected admission.

The [wide/NULL sentinel extension and CSV](../../experiments/v-verifier/RECORD-ZERO-SENTINELS-20261010.md)
repeat this bound-versus-predicate distinction. A 22-row immutable register
table terminates at its actual NULL name. Retaining the next-name load for
its payload use while replacing only the zero test independently admits
`regs_query_register_offset`; the complete stock load then rejects its real
`strcmp` callee for an infinite loop. The generic control matches 4,096
separate native/eBPF KVM pairs, including rows after interior terminators;
neither result establishes a completed whole-image gain. Its first C control
was fully unrolled before the table pass (zero transformations). Disabling
that control's unrolling retains the idiom and yields two recorded sentinel
transformations. Both attempts remain in
`results/v-record-sentinel-20261010.tar.gz`; inspect the pass output before
attributing a control to the rule.

[Sentinel result clobber](sentinel-loop-result-clobber.md), [mixed record fields](immutable-record-field-selection.md), [complete allocation addressing](constant-storage-address-chains.md), [debug scope ownership](cloned-retained-debug-scopes.md), [global attribution](global-verification-attribution.md).
