# Selected constant-table pointers escaped the read lowering

A compiler control can acquire immutable table reads during optimization even when its source expresses only scalar input selection. Folding address chains does not establish bounds for every pointer selected between tables; a later stock rejection can concern this new fixture operation rather than the arithmetic under test.

## What happened

On 2026-10-10 [779078b2](https://github.com/eunomia-bpf/ebpfos/commit/779078b2) recorded an overflow differential control whose optimized switch formed constant-table reads through pointer selects. The existing table pass did not fold those reads, and the stock verifier rejected the address bounds. The failed attempt remains in `results/v-overflow-results-20261010.tar.gz`, `differential-corner/`, alongside the final control. The [frozen rule report](https://github.com/eunomia-bpf/ebpfos/blob/779078b2/experiments/v-verifier/WHOLE-IMAGE.md) explicitly leaves selected-pointer bounds open.

The final input builder constructs its signed-minimum corner with one scalar branch. Its unchanged multiplication exports remain global: 4,096 separate native/BPF KVM pairs match six output words, including 64 minimum × −1 cases. That isolates multiplication; it does not repair or validate the failed table-address lowering. The expanded [V history](../history/2026-10-10-v-verifier-rounds.md) preserves the rule table and failed controls.

## Root cause

The recorded failure is a missed selected-pointer form in the constant-table pass followed by lost verifier offset bounds. Inferring that every pointer merge can be treated like a single complete GEP chain would exceed this evidence. The exact pass omission is established by the retained report; the general treatment of differing storage origins remains a compiler design question.

## Options and trade-offs

Carry each source storage origin and modular offset through the selection, then lower the closed immutable reads to bounded scalar selections: this could preserve Linux values and fit stock checks, at additional analysis and instruction cost. It requires the same writer, escape and layout exclusions as other frozen reads. Keeping the original pointers preserves source operations but presently fails admission. Trusting an integer address, deleting an arm or adding a runtime fallback loses the static source contract and conflicts with [Design P3/P4 Compilation](../design.md). The scalar-branch input builder costs little diagnostic effort and isolates the arithmetic question; it is not a generic product repair or a performance result.

## Decision and rule location

Leave the selected-address failure open in the [type-rule report](../../experiments/v-verifier/WHOLE-IMAGE.md). The complete-address argument lives in [the constant-table idiom](../idioms/constant-tables.md); the product pass is [constant_table_loads.cpp](../../tools/componentizer/idioms/constant_table_loads.cpp). Apply the faithful static-lowering requirement in [Design Verification](../design.md#verification), and label the repaired fixture's scope separately from this unresolved form.

## Notice it early

Inspect optimized control IR before attributing a load failure to the intended operation. Include selects and PHIs between different constant tables, retain rejected attempts, and record which input builder and exported bodies actually ran.

## Related lessons

[Backend overflow libcalls](backend-overflow-libcalls.md), [complete address chains](constant-storage-address-chains.md), [value flow versus control dependence](value-flow-versus-control-dependence.md), [target triple before a pass](target-triple-before-specific-pass.md).
