# Selected constant-table pointers escaped the read lowering

A compiler control can acquire immutable table reads during optimization even when its source expresses only scalar input selection. Folding address chains does not establish bounds for every pointer selected between tables; a later stock rejection can concern this new fixture operation rather than the arithmetic under test.

## What happened

The October 11 [literal-argument rule/CSV](../../experiments/v-verifier/CONSTANT-INDEX-ARGUMENTS-20261011.md)
finds WK's UUID/GUID helpers describing a byte-table index as the full 256-byte
output range, although both actual immutable tables contain only indices 0–15.
Binding literal tables before address transport preserves their contents for
existing table folding and output analysis. A selected-table formal is not a
literal call operand: the retained joined-table control produces zero clones.
The four source/helper emissions and 8,192-pair KVM representative pass; actual
UUID/GUID admission still awaits WK's containing full run.

On 2026-10-10 [779078b2](https://github.com/eunomia-bpf/ebpfos/commit/779078b2) recorded an overflow differential control whose optimized switch formed constant-table reads through pointer selects. The existing table pass did not fold those reads, and the stock verifier rejected the address bounds. The failed attempt remains in `results/v-overflow-results-20261010.tar.gz`, `differential-corner/`, alongside the final control. The [frozen rule report](https://github.com/eunomia-bpf/ebpfos/blob/779078b2/experiments/v-verifier/WHOLE-IMAGE.md) explicitly leaves selected-pointer bounds open.

The final input builder constructs its signed-minimum corner with one scalar branch. Its unchanged multiplication exports remain global: 4,096 separate native/BPF KVM pairs match six output words, including 64 minimum × −1 cases. That isolates multiplication; it does not repair or validate the failed table-address lowering. The expanded [V history](../history/2026-10-10-v-verifier-rounds.md) preserves the rule table and failed controls.

## Root cause

The recorded failure is a missed selected-pointer form in the constant-table pass followed by lost verifier offset bounds. Inferring that every pointer merge can be treated like a single complete GEP chain would exceed this evidence. The exact pass omission is established by the retained report; the general treatment of differing storage origins remains a compiler design question.

## Options and trade-offs

Carry each source storage origin and modular offset through the selection, then lower the closed immutable reads to bounded scalar selections: this could preserve Linux values and fit stock checks, at additional analysis and instruction cost. It requires the same writer, escape and layout exclusions as other frozen reads. Keeping the original pointers preserves source operations but presently fails admission. Trusting an integer address, deleting an arm or adding a runtime fallback loses the static source contract and conflicts with [Design P3/P4 Compilation](../../docs/design.md). The scalar-branch input builder costs little diagnostic effort and isolates the arithmetic question; it is not a generic product repair or a performance result.

## Decision and rule location

The original overflow-control failure remains retained. The 2026-10-10 rule handles a single select, or a two-input PHI of constant addresses, whose two arms independently satisfy the existing immutable scalar-table matcher; general pointer merges remain outside it. The complete-address argument lives in [the constant-table idiom](../history/idioms/constant-tables.md); the product pass is [constant_table_loads.cpp](../../tools/componentizer/idioms/constant_table_loads.cpp). Apply the faithful static-lowering requirement in [Design Verification](../../docs/design.md#verification), and distinguish focused admission from WK's pending full-image measurement.

## Notice it early

Inspect optimized control IR before attributing a load failure to the intended operation. Include selects and PHIs between different constant tables, retain rejected attempts, and record which input builder and exported bodies actually ran.

## Related lessons

[Backend overflow libcalls](backend-overflow-libcalls.md), [complete address chains](constant-storage-address-chains.md), [value flow versus control dependence](value-flow-versus-control-dependence.md), [target triple before a pass](target-triple-before-specific-pass.md).

## Two frozen allocations, measured 2026-10-10

Evidence owner: [59f9448a](https://github.com/eunomia-bpf/ebpfos/commit/59f9448a). This repairs the eligible single-select form; it does not reclassify the failed earlier overflow control as admitted.

WK `001808` records `amd_pmu_event_map` rejecting unbounded pointer arithmetic.
Its source selects two complete ten-word immutable arrays before indexing;
neither matcher saw a global at the selected base. Distributing the scalar
lookup over both actual allocations removes that address operation without
clamping the index. Both arms must match before any source instruction is
replaced, and every temporary load is folded within the same pass.

The [short report and CSV](../../experiments/v-verifier/SELECTED-TABLES-20261010.md)
retain same-object baseline/final admission on canonical stock KVM: rejection
after 14 processed instructions versus named independent success after 206.
Separate native/eBPF KVM runs match 4,096 pairs across six output words and 80
returns. Host controls include an index valid only in the selected longer
array, modular wraparound, chained offsets, argument-producing effects and
eight exclusions. Raw: `results/v-selected-address-20261010.tar.gz`.
The expected WK gain is one function; its full-run delta remains pending.

Both candidate reads fold to scalars within the pass, so selection introduces no speculative memory read from the unselected allocation. Actual extents may differ; mutable, unknown, interposable, volatile/atomic or undefined arms exclude the entire transformation. The 20→48-slot body costs text/proof work to expose stock bounds, with no runtime timing measured. All 146 defined/wrapped host comparisons and eight exclusions remain diagnostic evidence; the separate 4,096-pair KVM control establishes only its tested values/effects.

The later [packed-result repair/CSVs](../../experiments/v-verifier/PACKED-CELL-BOUNDS-20261010.md)
extends this same closed choice to two constant PHI inputs. The real ACPI
opcode-name reader joins 256-byte and 137-byte immutable allocations before
the load. A Boolean edge PHI preserves the choice; indices computed after
the join stay at the original load, and both temporary reads fold completely.
Host controls retain 191 defined/wrapped/effect comparisons and 18 exclusions,
including predecessor-local pointer computations and three-input PHIs.
The separate 8,192-pair KVM control preserves volatile choice effects and
reads mutable payload initialized through its own compiled export. The
additional result-maximum invariant is needed for the focused admission;
PHI folding alone supplies no gain. Whole-image measurement remains WK's.

The October 11 [finite-symbol result control/CSV](../../experiments/v-verifier/FINITE-SYMBOL-RESULTS-20261011.md)
found that default Clang 18 optimization changes a constant-pointer switch
into `llvm.load.relative`; a finite return-graph rule leaves that load alone.
The canonical `-fno-jump-tables` option exposes the constant branches used by
the positive control. Keep those recipes separate rather than interpreting
the unchanged relative-table form as a failure of branch decoding.

The October 11 [index-table handoff/CSV](../../experiments/v-verifier/CONSTANT-INDEX-ARGUMENTS-20261011.md) shows why affected callers come from WK's graph: the same two UUID helper specializations reach both public parsers and `acpi_run_osc` / `acpi_osc_handshake`. WK `210138` emits all four originals and both helpers, while the preceding ACPI failures were unresolved-helper bindings, unlike the parsers' buffer bounds. A successful specialization emission does not imply either caller admission or a shared first failure; keep the named WK verdicts distinct.
