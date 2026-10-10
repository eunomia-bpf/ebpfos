# Immutable table bounds lost through quotient arithmetic

An immutable lookup table can still fail stock bounds reasoning when its source index comes from quotient/remainder arithmetic. A compiler selection limit is another independent barrier.

## What happened

On 2026-10-10 [d4b63db0](https://github.com/eunomia-bpf/ebpfos/commit/d4b63db0) committed the idiom owner’s finding:

WK `212020` rejected both decimal helpers at `decpair` loads: verifier scalar
bounds did not retain the quotient/remainder relation. A 100-cell `u16` table
also exceeded the compiler's former 32-entry folding limit.
Packing logical cells into 64-bit constants keeps 32 selectable words, without
new memory contracts; source values and modular addresses remain unchanged.
Evidence: `results/v-packed-tables-20261010.tar.gz`; rule and limits:
[immutable integer tables](../idioms/constant-tables.md). Full WK gain is pending.

The next focused check found that `inat_get_escape_attribute` and
`inat_get_group_attribute` used nested array GEPs, including row-base loads
with implicit trailing zeroes. The former one-dimensional matcher skipped
both pointer selections. Flattening the complete modular offset removes four
table reads; clamping each index separately would change valid LLVM row-crossing
and wrapped addresses. Bodies grow 38→103 and 43→432 instruction slots.
Evidence: `results/v-nested-tables-20261010.tar.gz`; 181 host pairs include
dependent lookup indices, and 4,096 separate native/eBPF KVM pairs match.
Three globals independently admitted; WK image gain remains pending.

## Root cause

Inference: the verifier did not retain the scalar quotient/remainder relation needed for decpair bounds; the compiler separately limited table folding to thirty-two selections.

## Options and trade-offs

Adding an assumed range or trusted memory would not establish source semantics. Packing narrow logical cells into full-width constants preserves values/addresses for the supported immutable table with more selection logic and compiler effort. It avoids new memory contracts and keeps stock verification unchanged, fitting P2/P3/P4. A larger table may still need another faithful representation; per-function stock/differential success is separate from pending full WK gain or performance.

## Decision and rule location

[Immutable table idiom](../idioms/constant-tables.md) owns the supported bounds and packing rule; [design Measurement](../design.md) keeps whole-image gain separate.

## Notice it early

Inspect index ranges at the lookup and the compiler’s logical versus physical entry counts. Test packing, signedness and modular address exclusions.

## Related lessons

[loop scalar range](loop-scalar-range.md), [source less admissions](source-less-admissions.md), [zero gain probes](zero-gain-probes.md).
