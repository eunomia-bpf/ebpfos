# Scalar definitions whose native DWARF lost its location

The two incoming-argument pilots in `../argument-pilots/` produced no newly
verified function. This repair returns to retained native storage, the mechanism
with the largest demonstrated gain in this lane. Matching native LLVM IR retains
concrete scalar C definitions even when optimized DWARF has lost their locations.
Previously the storage completer consumed only external declarations and skipped
these definitions, including native `i1` cells with an actual eight-bit C Boolean
witness. Their source reads therefore reached the verifier as scalar addresses.

The existing source-storage completer now accepts primitive scalar definitions
with a matching debug definition, explicit linkage spelling for local C objects,
and one exact, nonoverlapping allocated ELF object. Internal LLVM definitions
must name local ELF allocations; external definitions must resolve to local or
strong external allocations. Weak/replaceable definitions, pointers, aggregate
definitions, runtime captures, address spaces and unknown annotations do not
supply this proof. A one-bit LLVM cell requires an actual eight-bit C Boolean
witness. Empty or proven identity storage expressions and the canonical unsigned
Boolean widening are accepted; other decoding expressions are not guessed.
Existing C/native contract matching, lifetime exclusions and read-only binding
remain in force. Lazy IR reading avoids loading unrelated native function bodies.

There is no verifier, typed-store, native-call-contract or executable-path change.
The rule recognizes no function or variable name. It uses the existing
`--source-storage` input rather than a new configuration option. A matching native
IR input is required to recover native definitions; the default configured-header
witness path continues to work for assembly-defined storage.

## Focused real-load comparison

The selection is all 60 original pointer-class roots whose retained source modules
reference one of the 166 additionally described scalar definitions. Selection uses
LLVM symbol inventories, without looking at admission results. VERIFY's retained
root packaging and original-verdict KVM exporter load every selected root in both
arms. The two arms share the new compatible Native49 metadata image, native
machine object, frozen codegen, globals SDK, config, constants and root inputs.
The before arm retains the previous source binding; the after arm reruns the
same generic binder against the completed native descriptions. The final producer
function body matches the production header; its surrounding SDK is frozen to
avoid other lanes' concurrent changes.

| Same 60 roots | Verified | Trusted | Native | pointer_provenance |
| --- | ---: | ---: | ---: | ---: |
| Previous binding | 0 | 60 | 0 | 49 |
| Scalar-definition binding | 4 | 56 | 0 | 7 |

Newly verified: `is_hpet_enabled`, `slab_args_unmergeable`, `slab_unmergeable`,
`tracing_init_dentry`. There are zero verified losses. These names identify
observations, not exceptions in the rule. All 60 before/after executable section
sets are byte-identical. The new bindings change metadata, not Linux instructions.

Of the 42 functions clearing their pointer rejection, four verify and the others
next reject on native_call_contract (20), field_authority (12), return_abi (5),
and one incomplete diagnostic. `__reserve_bp_slot` remains trusted with error -13
and no terminating diagnostic after instruction 29; it is not counted as verified.
Across all 56 remaining trusted roots the classes are native_call_contract (24),
field_authority (16), pointer_provenance (7), return_abi (5),
memory_write_authority (3), and no_diagnostic (1). The other lanes' rules are not
changed to hide those successors. `focused-results.csv` retains each before/after
error, instruction and cause; the config retains the actual KVM receipts.

The focused host unit/load-contract suite passed **2 tests in 12.34 seconds**.
Its existing scalar-fragment test now also checks lost-location definitions,
local linkage spelling, byte-wide Boolean recovery, unchanged source functions,
and refusal of missing local identity, wrong logical type, nonidentity decoding,
pointer storage and replaceable definitions. The host test count is unchanged.
All actual admission claims above come from the KVM loads, not host mocks.

## Whole-class comparison and setup limits

The preceding completed daily whole-class replay in `../scalar-fragments/` reached
128 verified, 3343 trusted and zero native among all 3471 original class roots.
The focused result above is not a new whole-class or whole-image M2 total.

A first full-class preparation used the native IR alone as the source-storage
input. That replaced the configured-header witness input and dropped 17 existing
assembly-storage descriptions. The run was stopped; its partial batches receive
no whole-class credit. The corrected whole-class recipe combines native IR with
the existing configured-header witnesses, preserving both sources. Its completed
results will be recorded here separately. Early external-linkage-only producer
prototypes were no-ops because native LTO globals retain internal LLVM linkage;
these setup trials receive no admission gain. No source or kernel input was
reclassified as native to reduce a rejection count.
