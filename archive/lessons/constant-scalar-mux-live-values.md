# Constant scalar muxes can exhaust an otherwise compiling frame

Replacing immutable source reads with a large scalar selection can increase register pressure enough to stop BPF code generation. A shorter expression or branch-free IR does not guarantee a smaller frame; the responsible compiler stage must be isolated before changing an unrelated ABI or lifting rule.

## What happened

On 2026-10-10 [72ceeb15](https://github.com/eunomia-bpf/ebpfos/commit/72ceeb15) published the scoped repair below.
WK `035509` loses `sha256_blocks_generic` although its prepared-source hash
matches `001808`. A one-function replay restores emission by replacing only
`tables.so`; replacing scalar packets, ABI, subprograms or assembly does not.
The newer table pass folds eight reads into large scalar muxes. Its linear
select form and the pending bit-mask tree both fail LLVM 18's BPF stack limit.
Post-table instcombine and O2 do not restore emission.

An ordinary CFG for the same choices emits both forms with maximum observed
stack offset 456 bytes. The pure scalar control is admitted by canonical stock
KVM and matches 128 separate native/BPF four-vCPU outputs. Original SHA admission
and execution remain unmeasured. Evidence: [report/CSV](../archive/experiments/u-imports/sha-stack-regression-20261010.md),
`results/u-sha-stack-regression-20261010.tar.gz`, retained `summary.json`.

LLVM 18.1.3 compiled the control. Canonical stock Linux loaded it; execution used the existing L1 #32 image because the canonical syscall test-run returned `-524`, and native source ran separately in canonical Linux. The [report](../archive/experiments/u-imports/sha-stack-regression-20261010.md) retains these image differences and the initial filename, license-symbol and unsupported `ctx_out` harness failures. Its three pipeline-recovery tests are host diagnostics. No original SHA admission or execution follows from scalar-control success.

## Root cause

The isolation establishes the responsible pass; attributing every excess spill
to a particular backend scheduling choice remains an inference.

## Options and trade-offs

The repair trades register pressure for branches and more code: section totals rise from
1,118 to 2,405/2,812 slots. This is not a speedup or an admitted-count gain.
Reverting all table coverage would lose other source reads; moving source data
or raising stack limits would change the design. The compiler now exposes the
same integer choices as ordinary stock-verifiable control flow in
`tools/componentizer/idioms/constant_scalar_switches.cpp`.

Ordinary CFGs preserve the same defined integer choices but add lowering/code-size effort and potential branch cost. Leaving the linear or bit-mask form retains the observed stack failure; reverting all table coverage sacrifices other source reads. The generic C++ pass changes no storage layout, pointer authority or stock limit, fitting [Design P2/P3/P4/P9](../../docs/design.md). More code has an unmeasured performance cost; the section totals are not WK's per-source-body count. [Selector freezing](scalar-select-branch-poison.md) records the separate poison-semantics obligation. Duplicate keys preserve the outermost choice, defaults and all full-width defined indices retain their values, and pointer muxes are excluded.

## Decision and rule location

[The scalar-switch pass](../../tools/componentizer/idioms/constant_scalar_switches.cpp) exposes ordinary integer control flow after table lowering. [Design Measurement](../../docs/design.md) and [Implementation workstream rules](../history/2026-10-25-implementation-before-organization.md) require actual whole-image admission movement and representative differential evidence. This control repairs emission; it supplies no completed image gain or SHA speed result.

## Notice it early

Compare pass artifacts and prepared source hashes before assigning a later
stack failure to the preceding workstream's repair. Inspect the emitted frame and
code size; shorter expressions or branch-free IR need not use fewer registers.

## Related lessons

[Select-to-branch poison](scalar-select-branch-poison.md), [regressions before new rules](regressions-before-new-rules.md), [scalar packet lifetimes](scalar-argument-packet-lifetimes.md), [immutable scalar fields](immutable-record-field-selection.md), [current baseline before a candidate](current-baseline-before-candidate.md).

The October19 [bounded scalar-table extension](../archive/experiments/u-imports/write-once-final-20261019/analysis.md) replaces large scalar expansions with compact compiler literals when the source index is proved in range. Its initial eligibility also admits odd widths,although the fallback packer uses logarithms of the cell width/count. An i3 host control produces222 wrong values in256 inputs. The correction restricts the added path to8/16/32/64-bit integers and retains the original odd-width load;all256 values then match. Twelve shape controls/2372 host pairs pass. The complete104-root KVM repeat retains87 byte-identical terminal/ELF/authority triples and50 complete admissions. Existing live receipts apply to those exact final ordinary-width programs;the odd-width counterexample is never run in a kernel. No new admission or field invariant is inferred from this repair.
