# Native extension promises did not bound independent global inputs

A narrow source parameter may arrive at independent global verification as an unconstrained BPF scalar even when LLVM’s native calling convention promises a pre-extended value. Relying on that promise can erase the operation that implements the source integer width.

## What happened

On 2026-10-10 [2e0fe919](https://github.com/eunomia-bpf/ebpfos/commit/2e0fe919) traces WK `212020` failures in `inat_get_opcode_attribute` and `inat_get_last_prefix_id` to real `i8 zeroext` formals. LLVM 18 emitted a 32-bit copy instead of a byte mask. Removing extension attributes at independently checked global definitions after optimization caused `r1 &= 255`; the two real functions retained their source prototypes, tables and instruction counts (7/11). Static callers and extern interfaces retained their ABI. See [the idiom](../history/idioms/scalar-entry-extension.md) and `results/v-table-fields-20261010.tar.gz`.

The initial signed-address failure and revised value-only control are retained separately in [the signed-index lesson](signed-index-bounds-folding.md). Whole-image gains remain WK’s measurement; this workstream reran none.

WK `035509` exposed a separate range-flow trap after byte normalization: the checked copy and actual table index diverged in `inat_get_avx_attribute`. [The checked-index lesson](truncated-index-check-copy.md) owns its failed trials, source-width buffer repair, independent original admission and separate generic KVM differential. This recurrence does not mean removing extension attributes alone repairs every emitted register relationship.

## Root cause

LLVM’s parameter extension promise assumed a conforming native caller, while stock independent global verification had no corresponding input bound.

## Options and trade-offs

Trusting the attribute is cheap but omits a necessary width operation at this boundary. Normalizing source-width inputs at independent definitions requires generic ABI care and leaves real source values unchanged; it must not invent an index bound or change static/extern caller conventions. Unnecessary masks can cost instructions, so the boundary rule matters. P2/P3/P4 require source integer fidelity and unchanged verifier reasoning; full-image admission and performance remain separate measurements.

## Decision and rule location

[The scalar-entry idiom](../history/idioms/scalar-entry-extension.md) owns the boundary normalization; [design Compilation/Verification](../../docs/design.md) owns generic source-faithful lowering and stock admission.

## Notice it early

Compare real formal width/attributes with emitted BPF at the independently verified entry, using upper-bit-set inputs and separate signed-value/address controls.

## Related lessons

[immutable table bounds](immutable-table-bounds.md), [bpf call abi](bpf-call-abi.md), [loop scalar range](loop-scalar-range.md).
[Checked versus indexed register copies](truncated-index-check-copy.md).

The separate [Boolean host-result ABI lesson](boolean-ffi-result-width.md) records the 2026-10-10 ACPI control's mismatched `i1`/C Boolean interface. It does not change the independently checked global input-width rule.


## Compiled-unit imports, October15

The [narrow-import repair/CSVs](../archive/experiments/sc-static-calls/NARROW-IMPORTS-20261015.md) finds the definition-side rule working as intended, but12 scheduler callers still importing its old native extension promises. The ordinary compiled-unit linker rejected those declaration/definition pairs. Reconcile only the unnecessary input promise against the actual compiled BPF definition, retaining full source/register/result checks and unchanged call attributes. Reintroducing the promise at the definition would suppress its required source-width normalization. All34 current ABI-stop pairs are checked:12 advance and emit BPF,17 previous joins stay byte-identical and five other mismatches refuse. Actual provider bodies compare unchanged;35 controls/10,250 native host pairs retain BPF normalization across five integer widths. No new KVM/admission follows. Rule location remains the existing [scalar-entry idiom](../history/idioms/scalar-entry-extension.md); compressed commands, terminal-unit recipe chains and failed harness attempts are in `results/sc-argument-extensions-20261015/`.

## Ordinary C imports, October16

The [SCH C-import follow-up/CSVs](../archive/experiments/sch-file-link/c-input-extensions-20261016/analysis.md)
finds the same missed reconciliation in seven ordinary Fast-to-C imports,
after the packet path already uses the rule. Reuse its one-way narrow-input
proof after complete source and direct-call checks; keep actual caller
attributes/values and the provider body unchanged. Do not put a native
extension assumption back on an independently checked definition. All seven
emit, but five next refuse fixed-memory erasure of typed write authority,
one a scheduler-class pointer store and one execution context. Two KVM arms
preserve/restore279 entries, scheduler237/827, with zero new links. All89 host
controls/19,729 bounded pairs pass; exact LLVM inspection preserves all seven
actual call operands. The rule remains in the scalar-entry idiom; advancing
this import does not establish the next memory or context contract.

## Explicit native-to-compiled imports, October17

The [WK ordinary-import replay/CSVs](../../experiments/wk-whole-kernel/ordinary-imports/analysis.md) reproduces three scheduler preparation failures importing the real compiled`__sched_setscheduler`:physical/source types agree,but the two Boolean caller promises differ from the normalized global definition. Reusing the ordinary unit proof alone still refuses because these actual declarations retain`.ksyms`. Only explicit`--replace-native`resolution to a real compiled definition may apply that one-way input reconciliation;ordinary native interfaces,results,layouts and other physical contracts retain their checks. All3 now emit;32 host controls pass. Existing unit-local helper renaming makes a strict provider-name diff fail;an exact diagnostic alpha-rename compares both the provider and renamed helper bodies unchanged. Neither emitted preparation nor a host body comparison supplies an actual entry link;the real KVM result is reported separately. Raw:`results/wk-ordinary-imports-20261017T160739Z/`.

The same WK replay then performs two real KVM boots. Six load logs independently accept each root but reject the real compiled`__sched_setscheduler`at native`cap_capable`with`R1 must be referenced or trusted`:PC121/137 processed for`sched_set_normal`,PC111/128 for the other two,all under1,000,000. Three emitted/own-admitted roots supply0 complete objects/closure-complete/links. The removed input ABI mismatch exposed a distinct credential lifetime/native-argument contract;it did not solve it. Per-subprogram extracts and the canonical runtime-cause join preserve that distinction.
