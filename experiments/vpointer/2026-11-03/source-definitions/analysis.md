# Scalar definitions whose native DWARF lost its location

The full replay of all **3,471** original passing-cohort pointer_provenance
functions verifies **128 -> 132**, with **four newly verified functions, zero
verified losses and zero native outcomes**. First pointer rejections move
**2,106 -> 2,064**; the other 38 cleared pointer failures still reject on their
next constraint. This is a class replay, not a new whole-image M2 measurement.

Matching native LLVM IR retains concrete scalar C definitions even when optimized
DWARF loses their locations. The existing source-storage completer previously
accepted only external declarations and skipped these definitions, including
native `i1` cells with an actual eight-bit C Boolean witness. Their source reads
therefore reached the verifier as scalar addresses.

The generic repair accepts primitive scalar definitions with a matching debug
definition, explicit linkage spelling for local C objects, and one exact,
nonoverlapping allocated ELF object. Internal LLVM definitions must name local
ELF allocations; external definitions resolve to local or strong external
allocations. Weak definitions, pointers, aggregate definitions, runtime captures,
address spaces and unknown annotations supply no such proof. An `i1` cell needs
an actual eight-bit C Boolean witness. Empty or proven identity storage
expressions and canonical unsigned Boolean widening are accepted; other decoding
expressions are not guessed. Existing C/native contract matching, lifetime
exclusions and read-only binding remain in force. Lazy IR reading avoids loading
unrelated native function bodies.

There is no verifier, typed-store, native-call-contract or executable-path change.
The rule recognizes no function or variable name. It uses the existing
`--source-storage` input, with matching native IR, rather than a new option.
Configured-header witnesses remain supported for assembly storage.

## Whole-class real-load comparison

| Same 3,471 original definitions | Verified | Trusted | Native |
| --- | ---: | ---: | ---: |
| Retained completed daily control | 128 | 3343 | 0 |
| Scalar-definition repair | 132 | 3339 | 0 |

The before arm is today's completed scalar-fragment after-arm from
`../scalar-fragments/`. Its exact root objects are the before entries recorded
in this run. The after arm receives **55 fresh KVM batches**, at most 64 roots
and 2048 MiB per guest. Both use the same original Native49 kernel machine object,
byte-identical configuration, frozen BPF backend, globals SDK, constants and
original-verdict exporter. Native storage metadata and the corresponding source
bindings are the repair variables. The kernel is relinked from the retained
native machine object; no C kernel or whole BPF image is rebuilt.

The final recipe incrementally completes the prior compatible BTF. It adds
**166** definitions while preserving all **73,532** prior BTF type IDs. The
actual linked image retains every prior non-DATASEC schema and every prior
section entry at the same coordinates. The retained-type checker reports zero
changed non-section types and zero rebased sections. This preserves the existing
assembly-storage descriptions as well as native DWARF recovery.

All 3,471 roots are retained. Symbol inventories show that 3,411 modules reference
none of the same 166 new names. With the unchanged globals SDK and retained native
type graphs, the new rule is unreachable for those modules: their exact prior
objects are reused. The other 60 are rebound and compiled. This skips duplicate
compilation, not verifier decisions: every after-arm root has an actual KVM load.
All **3,471 before/after executable section sets are byte-identical**.
`whole-class-config.json` records the recipes, reuse proof, SDKs and raw receipts;
the results and rejection CSVs retain every verdict and cause.

Newly verified: `is_hpet_enabled`, `slab_args_unmergeable`, `slab_unmergeable`,
`tracing_init_dentry`. These names identify observations, not exceptions.

Of the 42 functions clearing their pointer rejection, four verify. The remaining
38 next fail native_call_contract (20), field_authority (12), return_abi (5),
and one incomplete diagnostic. `__reserve_bp_slot` stays trusted with error -13
and no terminating diagnostic after instruction 29; it is not counted as verified.
VERIFY's native-call contracts and the other workstreams' rules are unchanged.

| Remaining first rejection | Before | After |
| --- | ---: | ---: |
| pointer_provenance | 2106 | 2064 |
| native_call_contract | 379 | 399 |
| btf_metadata | 335 | 335 |
| field_authority | 277 | 289 |
| memory_write_authority | 89 | 89 |
| offset_bounds | 57 | 57 |
| memory_bounds | 51 | 51 |
| Other retained classes | 49 | 55 |

`bpf_for_each_map_elem` still rejects its scalar incoming R1. Incoming and loaded
pointer provenance remain the next mechanisms to investigate. The 51 memory_bounds
and 57 offset_bounds successors remain explicit; neither is silently promoted.

## Focused tests

The diagnostic set is all 60 original-class roots whose retained modules reference
one of the 166 new definitions, selected by LLVM symbol inventories without
examining admission outcomes. An additional matched comparison loads both old
and new bindings on the same new metadata kernel. The result is **0 -> 4 verified,
60 -> 56 trusted, 0 -> 0 native**, with zero verified losses. Pointer failures move
49 -> 7. All 60 executable section sets are byte-identical. Its common metadata
image is distinct from the final incremental whole-class image; the focused
config records that exact input and both real-load receipts.

The focused host unit/load-contract suite passed **2 tests in 12.34 seconds**.
Its existing scalar-fragment test now also checks lost-location definitions,
local linkage spelling, byte-wide Boolean recovery, unchanged source functions,
and refusal of missing local identity, wrong logical type, nonidentity decoding,
pointer storage and replaceable definitions. The host unit test count is unchanged.
Actual admission claims above come from KVM loads.

## Setup limits, follow-up and cleanup

The two preceding argument pilots in `../argument-pilots/` yielded no newly
verified function, so this step returned to retained globals, the workstream's strongest
verified-gain mechanism. An external-linkage-only prototype was a no-op on native
LTO's internal globals. Later source-only/composed-input trials lost existing
assembly witnesses or their physical types; those partial runs are excluded.
The final incremental recipe preserves the prior output directly. No setup
failure is counted as a native outcome.

A separate host-only pointer-definition probe, under the same identity/type
requirements, adds zero descriptions and produces byte-identical metadata.
It has no KVM result and no code from it is landed. The four-function gain belongs
only to scalar definitions. No new whole-image verified total is inferred here.

Cleanup removed five superseded, rebuildable diagnostic/extraction files and
replaced 6,882 identical duplicate object files with hard links, preserving their
paths and contents. Files named by current configurations/scripts or held by a
process were preserved. Net reclaimed storage, including the recorded usage and
audit-file cost, is **2,614,132,736 bytes**. The two cleanup receipts are embedded
or referenced in the whole-class config.
