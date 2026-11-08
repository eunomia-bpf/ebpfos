# A wrapped record stride selected another field in the same row

Selecting a table row independently is unsafe when multiplication by its record stride can wrap onto another field. A defined scalar load is determined by the complete modular byte address, including the field offset. A row-range shortcut can silently change Linux's value even when the resulting address remains inside the allocation. [Soundness argument](../history/idioms/constant-tables.md).

## What happened

SCH's [one-word bounds rule/CSVs](../archive/experiments/sch-file-link/global-bounds-20261016/analysis.md)
repeats the modular-address trap on a power-of-two stride: non-inbounds i64
index2^61 multiplied by8 addresses byte zero in64-bit GEP arithmetic. A raw
`index != 0` guard returns -ERANGE for the retained native read0. The product
normalizes to the low N−3 pointer-index bits before testing and preserves
the valid wrapped address. Eleven controls,60 valid host read/store pairs and
6 invalid-index checks pass; its final KVM switch retains224 bindings and
adds exactly1 original, without crediting the earlier withdrawn generic
variant. The separate evidence is not a full source-error-path proof.

On 2026-10-10 commit `dbee6e038814edbfa3919b75ba40fe59de9e394f` retained a counterexample while extending mutable scalar loads to record fields. A three-i64 record has stride 24. The non-inbounds row index `(2^64 + 8) / 24` wraps its byte address to offset eight: the second field of row zero, not the first. The pass therefore leaves the unknown-wide-index case intact. [Controls](../../tools/componentizer/idioms/test_finite_record_loads.py) check 100 such accesses during 100 mutable updates, among 5,200 matching host pairs. `results/v-core-offsets-20261010.tar.gz` retains `host/source.ll`, `host/summary.json` and the separate varied-update KVM control with 4,096 matching native/BPF pairs. [Type report](../history/2026-10-10-v-verifier-rounds.md).

## Root cause

Multiplication modulo the pointer index width does not preserve the intended record-field position for an arbitrary non-power-of-two stride. The row-selection proof needs the complete unsigned byte offset, rather than a bound on the nominal row alone. This follows the retained arithmetic counterexample and compiler exclusions in `dbee6e03`, not a guessed verifier failure. [Pass](../../tools/componentizer/idioms/finite_global_loads.h).

## Options and trade-offs

Selecting rows without the complete offset is simple but changes a defined source access. Proving a known nonnegative index cannot overflow permits constant-address loads while preserving the exact field and mutable storage, at static-analysis cost. Retaining the unsupported load preserves Linux and leaves its verifier barrier unresolved. Full modular-address selection could support more cases, but needs a separate proof and can expand code. These options fit P2/P3/P4 only while preserving actual addresses; stock limits remain unchanged and the controls measure no runtime speed. [Design](../../docs/design.md#required-properties), [idiom](../history/idioms/constant-tables.md).

## Decision and rule location

[finite_global_loads.h](../../tools/componentizer/idioms/finite_global_loads.h) normalizes supported power-of-two strides and requires a no-wrap bound for other strides. The [idiom](../history/idioms/constant-tables.md) records the complete-offset obligation; [negative controls](../../tools/componentizer/idioms/test_finite_record_loads.py) keep this case unlowered. Focused record success does not establish a whole-image admission gain.

The same trap applies to source callback discovery and write effects. SC's
existing analysis projected an unknown 24-byte record index onto its nominal
member. Index `(2^64 + 8) / 24` plus member offset eight instead addresses
another callback at byte 16; index `(2^65 + 16) / 24` names the data prefix but
addresses a callback overlay. The old compiler fails the retained negative
control. [The repair](../archive/experiments/sc-static-calls/record-effect-wrap.md)
shares the stride/no-wrap proof between field identity and write exclusions;
exact constants still identify the actual member. Narrow and bounded indices
and power-of-two strides retain their supported effects, with the existing
native-view and span checks. This is field-position preservation, not a proof
of allocation extent. [Key data](../archive/experiments/sc-static-calls/record-effect-wrap-20261010.csv)
records host compiler diagnostics; KVM and WK acceptance remain pending.

SC's 2026-10-11 [core record-domain check](../archive/experiments/sc-static-calls/RECORD-DOMAIN-EFFECTS-20261011.md)
keeps that field-position refusal. A whole data-only record can exclude a
callback effect without selecting its nominal member: the complete access
must fit a gcd(stride, 2^64) alignment cell, the physical/native layouts must
agree, and every retained enclosing domain must contain no code. Checking
only the initial child span misses a callback in another parent member;
controls retain that refusal, overlapping unions, encoded callable parameters,
assembly displacements and actual function values. No address, instruction,
allocation bound or generated pointer permission changes. Scoped discovery
counts are compiler diagnostics; closed bindings and WK admission stay pending.

The [October 13 record-view continuation/CSV](../archive/experiments/sc-static-calls/RECORD-VIEW-EFFECTS-20261013.md)
finds coincident record/container declarations on the indexed writer's seed.
The pointer remains nominally unresolved, but all complete source domains are
data. Using those domains for the existing stride proof, including non-wrapping
indices, gains 288 data-write classifications across three selected bodies.
All 718 stores retain instructions and type identities; callback parents,
overlays, erased code, late declarations and crossing spans still refuse.
The old compiler fails the new control. This is partial source-effect evidence;
whole-image sets, admission and execution await WK.
The precision-only candidate also fails an indexed function-address-store
control: the old erasure path requires the very nominal type that is missing.
Retaining every record/container from the indexed seed repairs that omission;
both bounded and modular accesses then refuse data classification.

## Notice it early

Test a padded or mixed record with a non-power-of-two stride, then choose a large non-inbounds index that wraps to a different valid field. Compare byte addresses and loaded values through updates. A dimension-by-dimension range check misses the counterexample retained in `dbee6e03`.

## Related lessons

The callback/effect recurrence is dated 2026-10-10, [216097f8](https://github.com/eunomia-bpf/ebpfos/commit/216097f8). The shared field-position proof protects both indirect target projection and write exclusions; no source instructions change. Retaining unresolved wide indices costs static coverage while preserving Linux's actual modular field address. The paired host controls establish a correctness repair, not allocation extent, closed APIC/clock targets, KVM execution or a WK gain. Exact constants and bounded/signed no-wrap cases retain their existing native-view/span obligations.

[Nested modular addresses](nested-table-modular-addresses.md), [live mutable loads](mutable-table-loads-stay-live.md), [complete constant-address chains](constant-storage-address-chains.md).


SC's [constant-instance check/CSV](../archive/experiments/sc-static-calls/CONSTANT-RECORD-EFFECTS-20261013.md) extends effect coordinates to positive constant record indices with proved non-wrapping stride arithmetic. The first candidate fails a retained-parent control: a nominal record can hide a shorter incompatible declaration. Every source view now constrains the complete indexing schema; unsupported schemas retain the existing whole-data fallback without supplying fields. Native field identities and all 300 selected stores stay unchanged; 85 data and 43 scoped classifications gain, with other writes and WK admission still open.

## Source index representations, 2026-10-14

The [942-body SC check/CSV](../archive/experiments/sc-static-calls/INDEX-RANGES-20261014.md)
finds a 40-byte record indexed by a zero-extended 32-bit value. LLVM 18's
plain constant-range query leaves that value unbounded. Intersecting known
bits and the integer extension's full source-width range preserves the
existing complete-offset proof. Eight call-field identities return in seven
bodies, five executed by BusyBox; all operands remain unchanged. Thirteen
arithmetic controls retain wide-index overflow, frozen undef/poison and
unproved correlated-select refusals; 86 existing groups pass. The first
control expectations exposed the separate signed-extension correlation and
the still-unproved mixed select, both retained in raw. This grants no pointer
or allocation authority; unknown producer writes and WK admission remain.
Compressed evidence: `results/sc-index-ranges-20261014/evidence.tar.gz`.
