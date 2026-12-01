# Thousands of sequential cases left one argument untested

A large case count can still cover only one slice of a multi-argument function. Sampling all rows is also insufficient if every sampled input selects the same outcome.

## What happened

On 2026-10-10 [8a3bd107](https://github.com/eunomia-bpf/ebpfos/commit/8a3bd107) found sequential scalar seeds leaving the second argument zero when the first range exceeded the sample count. A wider small-value sample reached every HUF decoder row but still returned only zero. An optional seed stride scattered both axes: 4,096 separate native/eBPF KVM pairs covered all sixteen rows, 256 scale values and both returns, including 281 ones. Earlier restricted samples and a 128-case default-input comparison remain in `results/v-type-next-20261010.tar.gz`; [the driver](../../experiments/v-verifier/run-scalar-differential.py) leaves its default corpus unchanged.

The [SRet follow-up/CSV](../../experiments/v-verifier/INTEGER-SRET-ABI-20261010.md)
retains a 4,096-pair initial `build_open_how` sample with just five returned
records and no nonzero modes: most flags selected O_PATH, discarding other
bits. Scattering the full 32-bit flags range covered both paths, 1,247 nonzero
modes and 2,056 records, again with zero native/eBPF differences. The result
word records the output extent; record diversity comes from the three observed
words, not that constant extent. Both corpora remain in
`results/v-sret-results-20261010.tar.gz` (`differential/`, `differential-wide/`).

## Root cause

The mixed-radix enumeration did not carry into later argument axes within the chosen prefix; a second attempted range still missed the branch outcome. In the [SRet comparison](../../experiments/v-verifier/INTEGER-SRET-ABI-20261010.md), sampled flags frequently selected O_PATH, so the source discarded other bits and returned no nonzero modes. This is observed output concentration, rather than a value mismatch or a compiler defect.

## Options and trade-offs

Scattered/stratified samples add small harness effort and more meaningful coverage, but remain bounded tests. Exhaustive Cartesian enumeration is expensive; checking only sample count is cheap and misleading. Preserving explicit coverage and the same inputs on both sides supports P4 without changing Linux or stock verification. Coverage is not proof or image-admission gain, and none of these samples measures performance.

For returned records, observing every actual output word costs more extraction than comparing only a constant extent return, but reveals whether branch-selected fields vary. Changing the corpus preserves a comparison only when both native and eBPF receive the same inputs; retain the original narrow corpus too. The two [SRet corpora and CSV](../../experiments/v-verifier/INTEGER-SRET-ABI-20261010.md) demonstrate that distinction without claiming exhaustive flags coverage.

## Decision and rule location

The 2026-10-10 [pruned-result comparison](../../experiments/v-verifier/PRUNED-INTEGER-RESULT-20261010.md)
uses identical caller masks on two frame arguments to keep native shifts
defined. Its 4,096 matching pairs and 45 results describe that valid sampled
domain, while the Linux global's independent scalar admission is unrestricted.
Explicit diagnostic masks cost driver/extraction effort but make the oracle
domain meaningful; hiding them overstates coverage, and inserting such masks
into product code to obtain admission would change the source problem.
The [request-word lesson](differential-request-words-versus-call-arguments.md)
records the actual input-label repair. This supplies no exhaustive equivalence,
isolated timing or containing WK credit.

The diagnostic offers a seed stride. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest bounded evidence and [design P4](../../docs/design.md) owns differential comparisons.

The 2026-10-10 [single-word control](../../experiments/v-verifier/SINGLE-WORD-BOUNDS-CONTROL-20261010.md)
varies both 64 bit positions and 64 initialized taint words, with 4,096
matching guest pairs and both results. Unlike the pruned-return comparison's
defined-shift domain, this restriction omits defined neighboring-word accesses
of the original memory BTQ. The independently admitted candidate is withdrawn,
not validated by its diverse restricted sample. The [address-span lesson](bit-index-address-versus-base-operand.md)
owns that counterexample; coverage counts must name which defined source
behaviors the caller excluded as well as which values it exercised.

## Notice it early

Report per-axis values, table rows and observed branch outputs alongside count. Include at least one nontrivial result and retain the exact sampled corpus.

## Related lessons

[workload oracle boundaries](workload-oracle-boundaries.md), [source less admissions](source-less-admissions.md), [target triple before specific pass](target-triple-before-specific-pass.md).

## Stride shares the range modulus, 2026-10-13

[Forwarded buffers/CSV](../../experiments/v-verifier/FORWARDED-BUFFERS-20261013.md) retains 2,048 matching pairs with stride 65 and a 65-value first-input range: every first input was zero, so that corpus exercised only empty copies and had one result. Stride 67 covers all 65 lengths. The final address-plus-buffer corpus has 2,039 results with zero differences; the earlier empty and buffer-only streams remain in `results/v-buffer-forward-20261013/`. Case count alone did not establish copy coverage.
