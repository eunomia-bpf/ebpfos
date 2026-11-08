# Correct source types disappeared during LLVM transformations

Optimization, extraction and ABI packing can discard or misdescribe source debug types. BTF emitted from those descriptions can then fail load or describe the wrong callable contract.

## What happened

The [2026-10-05–06 V archive](../history/2026-10-10-v-verifier-rounds.md) records missing compile-unit roots, old parameter indices, recursive scopes and lost pointer tags. The [two-pipeline report](../history/m2-busybox-two-pipeline-20261005.md) records eighty objects losing BTF with `DICompileUnit not listed in llvm.dbg.cu`. The [I stopped-lane archive](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) records anonymous parameter BTF and packed ABI repairs. A tag fixture incorrectly placed its attribute after `*`, where Clang ignored it.

The separate [MC probe-context lesson](mc-word-atomic-probe-needs-debug-contract.md) owns the October 4–5 word-XADD inventory abort and compile-unit repair; its host completion supplies no admissions. The interrupted 700-row census had eighty early objects without BTF and ran no guest batches; it was not a full result. On 2026-10-06 [09cdf253](https://github.com/eunomia-bpf/ebpfos/commit/09cdf253) repaired three reproduced nullable-parameter name copies by selecting the original DISubprogram rather than an inlined callee's parameters. These repairs concern metadata ownership and actual ABI, not a permission to create pointer capabilities from names. Raw: `results/m2-probe-debug-20261005/` and the commit's retained host controls.

On 2026-10-06 the [void-alias trial](../history/toolchain-before-end-state/v-native-read-trials/BTF-VOID-POINTER-FACTS.md), [430623ad](https://github.com/eunomia-bpf/ebpfos/commit/430623ad), found an empty debug pointee ID entering the fact map before the real BTF field/return description and blocking it. Ignoring empty descriptions recovered `pid_delete_dentry`'s actual `inode` type without inventing a containing `proc_inode`, pointer trust or writable authority. All 59 targeted objects stayed byte-identical; full paired KVM stayed 790 emitted/22 admitted. Conflicting real descriptions remained ambiguous. Skipping an empty view costs little analysis work; treating void as a concrete trusted record invents source meaning, while discarding genuine concrete conflicts hides ambiguity. A useful early control gives one SSA value both a void alias and a real native field/call origin, then pairs it with a genuinely opaque return and conflicting concrete descriptions. Unknown must neither block known evidence nor become pointer authority. Raw: `results/v-void-pointer-facts-6531-20261006.tar.gz`. This is a metadata-ordering repair; missing capabilities and excluded container accesses remain open separately.

On 2026-10-06 [661439bd](https://github.com/eunomia-bpf/ebpfos/commit/661439bd), the [complete source-return pilot report](../history/toolchain-before-end-state/v-native-read-trials/SOURCE-RETURN-CONTAINER-PILOTS.md), found a callee-scoped return description removed by ordinary ADCE after inlining. Attaching the real source call's struct-pointer result description in the caller's scope retained it through ordinary O2, without executable instructions or new authority. In paired per-translation-unit pilots, control loaded 0/2 and candidate 1/2: `pid_delete_dentry` recovered the original enclosing `proc_inode` view at inode offset −72, admitted in 23 processed instructions and ran 37 compiled calls with native-equal output and zero fallback. `memfd_check_seals_mmap` recovered a view but still rejected its `shmem_mapping` import. The two-function rollout threshold remained unmet; no whole-cohort gain was measured. Missing, indirect, incomplete, musttail and already-erased views remained unavailable. Raw: `results/v-source-return-containers-2d3e88d-20261006.tar.gz`. Source type retention neither proves enclosing allocation/lifetime nor overrides RCU or write rules.

The distinct 2026-10-10 [invalid whole-variable fragment control](debug-fragment-whole-variable.md)
is recorded separately, with its host failure and corrected partial metadata.
It supplies no pointer authority, stock admission or execution evidence.

The same [October 6 callable-linkage audit](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-CALLABLE-LINKAGE.md) identified two residual losses without claiming a landed enclosing-pointer repair. Its source described anon_vma_chain and mount outer records, but strict nested-graph matching rejected incomplete child graphs; complete outer records with retained nested forward declarations matched. A mount view also shared the original vfsmount SSA value while carrying a debug expression offset of minus 32: ignoring that expression lost the actual enclosing view. Raw `results/v-container-6531-20261006.tar.gz`, with four explicitly retained diagnostic IR samples. Relaxing unrelated fields or assigning the outer record by name would invent layout/authority; preserving the actual expression and checking complete available outer fields is more precise at compiler-analysis effort. Neither diagnosis supplied enclosing allocation, lifetime or writes, nor changed measured counts. Include nonzero debug expressions and nested FWDs in source-description controls before interpreting a missing view as absent source evidence.

The October 5 [whole typed-entry report in b8d01b32](https://github.com/eunomia-bpf/ebpfos/blob/b8d01b32/experiments/i-indirect/typed-entry/README.md) records another occurrence during the complete de109 rebuild: remapping a local type cloned an unlisted compile unit, leaving 83 objects without BTF. The emitter preserved the module CU roots; corrected pointer entries (135) were rebuilt through the frozen recipe while other outputs were retained byte-for-byte. The final 1,015-root census had 768 emitted objects, seven stock admissions and no full-cohort bindings installed, versus 779 emitted and the same seven admissions before unsupported non-struct pointer results were refused. Raw: `results/i-pointer-entry-20261005/{cohort,cohort-load,cohort-load-retry,cohort-load-final-retry}/`. Neither repairing metadata nor the diagnostic pointer fixture supplied a BusyBox running gain.

## Root cause

The [opaque-record parameter control/CSV](../../experiments/v-verifier/OPAQUE-RECORD-ARGUMENTS-20261011.md)
records a sized local source view behind an unsized C `void *` formal. The actual
`acpi_get_resource_memory` callback retains `struct resource *res = context`,
but its original global BTF output has no reference size. Whole-value debug
binding plus the existing closed scalar-writer walk recovers a 64-byte physical
view while preserving the logical C prototype. Pointer fields, conflicting
views, fragments, annotations and unresolved callee bodies remain excluded.
Three positives and fifteen negatives pass; the generic representative matches
8,192 separate-native/eBPF KVM pairs. Admission of the original remains pending
WK. Per-function diagnostics retain selected internal roots through ordinary
GlobalDCE using `llvm.compiler.used`; otherwise this unused private callback
is removed. The retained-root source and final paired preparations remain in
the cited compressed raw.
The caller-order host control initially used nonexistent LLVM
`SymbolTableList::reverse`; same-list `splice` places the opaque caller before
its callee. The failed build is retained in `diagnostics/host-order-attempt/`
inside that archive; the corrected control and full ABI comparisons pass.

The distinct 2026-10-10 [physical void-result mismatch](physical-void-result-btf.md) has its own record: retained source return metadata did not describe the optimized function's actual return contract.

The reports identify debug ownership and ABI-origin loss, distinct from runtime pointer provenance. Inference: a plausible source type name was treated as sufficient without checking emitted binary BTF.

The [whole report](https://github.com/eunomia-bpf/ebpfos/blob/b8d01b32/experiments/i-indirect/typed-entry/README.md) identifies a local type remapping that did not preserve the containing compile unit's module membership. Inference: metadata attached to an instruction/function can remain individually plausible while losing the root ownership required by final debug/BTF emission.

## Options and trade-offs

Recreating types from text is quick but duplicates source/compiler knowledge. LLVM metadata APIs and libbpf binary BTF comparisons cost implementation effort while preserving recursive layouts and actual ABI. Recovered metadata does not add pointer authority or prove object lifetime. Keeping all image metadata is expensive; reachable roots and correct scope remapping fit P2/P3/P9 without runtime cost.

Preserving/remapping the real module CU roots adds compiler metadata work while retaining source type/ABI descriptions. Dropping debug information can emit instructions but loses required typed loading facts; inventing a root/type from a name does not recover the real source layout. The [complete rebuilt report](https://github.com/eunomia-bpf/ebpfos/blob/b8d01b32/experiments/i-indirect/typed-entry/README.md) retained actual stock outcomes and no gain. This fits [Design Compilation and Verification](../../docs/design.md) without runtime instruction overhead or new pointer permission.

## Decision and rule location

[Design Compilation/Verification](../../docs/design.md) uses C++ LLVM and BTF; [AGENTS.md](../../AGENTS.md) requires actual compiler identities and honest failures.

## Notice it early

Inspect binary BTF after full optimization/packing and check real TYPE_TAG nodes, parameter indices and global/static linkage. Distinguish missing descriptions from scalar capabilities.

Take a local source type through the full entry-emission, packing, internalization and codegen recipe, then inspect actual BTF and llvm.dbg.cu membership. A pass-local IR verifier control cannot replace the loader-facing check. [Whole typed-entry rebuild](https://github.com/eunomia-bpf/ebpfos/blob/b8d01b32/experiments/i-indirect/typed-entry/README.md).

## Related lessons

The separate [typed-import control lesson](typed-import-needs-logical-source-prototype.md)
retains the October 10 fixed-varargs fixture's missing declaration description,
its host refusal and the corrected matching/different-width comparisons.

[loaded pointer is scalar](loaded-pointer-is-scalar.md), [bpf call abi](bpf-call-abi.md), [btf storage extent](btf-storage-extent.md).

The [optimized local-storage record](../history/data/sc-optimized-local-storage-20261009.tar.gz.md) preserves a related source-description omission: the previous analysis failed its optimized-storage positive control, while the repaired host controls passed. Its [comparison/source CSV](../history/data/sc-optimized-local-storage-20261009.tar.gz.inspection.csv) records whole-address assignment tracking and `dbg.value` with an exact dereference expression. Ordinary pointer values, fragments and adjusted addresses do not declare a complete pointee allocation; native layout, allocation extent and conflicting views remain checked. The saved CORE effect descriptions improve without admission credit, and APIC/clock-source effects remain open. These host diagnostics do not establish stock admission or native/BPF execution.

## October 11: integer reconstruction retained source containers

The [SC source-merge rule/CSV](../archive/experiments/sc-static-calls/SOURCE-MERGE-EFFECTS-20261011.md)
recovers 27 data write spans in two actual CORE scheduler bodies, with the same
canonical/prepared pair and unchanged LLVM instructions. Integer-decoded
parent links lose their nominal pointer type, while native child and exact
container declarations survive. A dominating child declaration can anchor
that container for effects; every incoming edge, callback overlay and extent
still constrains the write. The rule installs no pointer or call-field type.
The first compiler boundary control omitted native BTF pointer records:
`ImageTypes::enclosingRecord` indexes records through actual BTF pointer types,
so its source views correctly remained absent despite complete record fields.
Adding the missing native pointers corrects the control, without relaxing the
matcher. Missing/late anchors, unknown inputs, erased code, callback overlays
and overruns refuse. Raw `results/sc-source-merge-effects-20261011.tar.gz`
retains the failed and corrected controls; no KVM or admission gain is claimed.

## October 11: selected native fields and tree backedges

The [SC finite-field rule/CSV](../archive/experiments/sc-static-calls/FINITE-FIELD-POINTEES-20261011.md)
recovers one unresolved data store in the actual CORE `reclaim_list_global`
body in canonical and WK-prepared IR. A pointer load selects offsets 8 or 16
of a native tree record; both fields point to the same native record, but
a single-field lookup lost the backedge type. Enumerating every literal SSA
alternative recovers the common pointee without choosing a callback field.
Unknown indices, unaligned/scalar fields, different native pointees, overruns
and seedless cycles still refuse; the original instructions remain identical.
Raw `results/sc-core-native-flows-20261011.tar.gz` retains paired source checks
and existing compiler boundary suites. Other unknown writes keep APIC/clock
open. This is host compiler evidence; WK admission and KVM differential are
pending. Check source-field identity separately from a common pointee type.

## October 11: independently checked scalar helpers

U's [scalar shift-count rule/CSV](../archive/experiments/u-imports/scalar-shift-counts-20261011.md)
recurs at two metadata boundaries. A new DIBuilder in the existing source
module left the helper definition without a compile unit; explicitly retaining
the parent's unit repairs the LLVM verifier failure. Applying extraction after
the execution driver's finalization then emitted unnormalized helper BTF:
libbpf reported EINVAL, ignored optional BTF, and static checking hit one
million instructions. Reusing the existing subprogram finalizer after extraction
repairs the adapter; production extracts before that finalizer. The source and
helper independently admit, and 4,446 real KVM executions match a separate
original-Linux guest. Both failed attempts remain compressed under
`results/u-radix-shifts-20261011/`. IR validity alone does not establish valid
program BTF or an independently tested global argument contract.

The [October 12 writer ABI controls/CSV](../../experiments/v-verifier/RECORD-BYTE-FORWARDING-20261012.md)
initially apply the full BTF pass while asserting unchanged instructions.
Both baseline and candidate outline `reader` into `__ebpfos_read_64_a8`, so
that assertion tests the wrong pass boundary. The metadata-only ABI control
uses `ebpfos-btf-call-types`; the two actual Linux checks retain WK's complete
production stages. Both initial logs remain in
`results/v-record-byte-forward-20261012/raw.tar.gz`.

The October 12 [register output ABI/CSV](../../experiments/v-verifier/REGISTER-OUTPUT-ABI-20261012.md) recovers a complete scalar pointer parameter behind an integer-register adapter only from an exact whole-value cast binding in an inlined source parameter. Debug bindings refer through metadata, so scanning `Value::users()` alone missed all twelve candidate views; scanning instruction debug records found four bounded output functions. The existing scalar writer walk supplies a required caller object, not pointer trust or an LLVM nonnull inference. Executable bytes and register signatures stay identical; the original integer source prototype remains in `source.value-abi`. KVM accepts the valid eight-byte output and rejects NULL/scalar callers; 8,192 separate-native records match. Original-function gains await WK. Raw: `results/v-register-output-20261012/raw.tar.gz`.

## Complete definitions in layout diagnostics, 2026-10-13

The [deadline-task prototype/CSVs](../../experiments/proto/archive/loops/deadline-pushable-verified-steps/analysis.md)
first selects the earliest `rq` debug description, a forward declaration
without members; its host layout reader raises `TypeError`. Corrected inspection
selects complete definitions, and C++ checks sizes and exact field offsets.
`results/proto-deadline-pushable-20261013-preflight/layout-reading-first-error.log.gz`
retains the failure beside the corrected layout reading. No compiler or guest
runs in that failed diagnostic. Later scoped admission and 1,464 separate-native
comparisons belong to the prototype, not to this metadata selection repair.
A matching name alone supplies neither a complete layout nor pointer authority;
forward declarations must remain distinct from available complete descriptions.

The [October 15 retained-formal repair/CSV](../archive/experiments/sc-static-calls/FORMAL-STORAGE-20261015.md)
recurs at that same second-DIBuilder boundary: LLVM rejected the new control's
subprogram definition without a compile unit. Giving that builder its own unit
repairs metadata verification; no production body or verifier rule changed for
this test repair. The baseline then fails the intended retained-formal positive,
while the candidate passes44 parent controls and the full object suite. Native
optimization can remove a function's BTF prototype while its reduced physical
argument still has a whole source record declaration. Retain all matching storage
alternatives and all known inputs for effects, without recovering pointer identity
or the missing callable ABI. The464-function check removes18 unknown stores in
two bodies; admission and execution remain pending. Failed metadata and corrected
checks remain in `results/sc-formal-span-domains-20261015/evidence.tar.gz`.

## Recursive declaration backedges, 2026-10-15

The [bulk boundary step/CSVs](../../experiments/p-asm-files/native-checked-extension-20261015.md) finds48 prior prototype graphs losing full recursive records after adding class requests. Retaining the original native IR alone preserves22684 functions/33200 globals but does not repair fresh BTF emission. A shallow nested-pointer cache can retain a forward declaration even while the exact same source record is being constructed. The new self-record control fails before the fix, including without a prior envelope. `DebugTypes` now resolves an active same-ID record before that cache, retaining pointer qualifiers/tags and leaving unrelated pointees shallow. All358 controls pass. Final readback preserves5895 exact prior graphs and completes3 old forwards; an analysis-only comparison finds no lost old description, and all4 affected real callers advance. This is description evidence, not ABI equivalence, pointer authority or admission. Raw: `results/p-checked-class-20261015/recursive-before.log.gz`, `prior-btf{,-02,-03}.log.gz`, `description-refinement.log.gz`; the report links the key CSVs.


## Implicit C array bounds and an invalid debug control, 2026-10-16

The [SC array-bound check/CSVs](../archive/experiments/sc-static-calls/UNIT-ARRAY-BOUNDS-20261016.md) restores18 real iterator-interface comparisons in six saved callers: Clang omits the C lower bound while generated BTF descriptions spell zero. Consult the actual source language, then repeat the complete graph proof with only that zero equivalence; non-C/unknown origins and all other shape differences remain checked. The generic C control emitted DW_LANG_C11, not the initially assumed C99. A separate invalid negative specified both count and upperBound: llvm-as returned0 while warning “ignoring invalid debug info” and discarded its descriptions, so that control could not test a type refusal. Remove the invalid control and require retained debug information in the test; do not treat successful parsing as metadata preservation. The initial diagnostic helper also lacked its own map header. Failed/corrected receipts remain compressed in results/sc-unit-array-bounds-20261016/. Final14 controls,4 unchanged LLVM bodies and4,096 paired host inputs pass; no original KVM admission is inferred.


## Retained parameter contracts in rebuilt function bodies, 2026-10-16

The [PX2 record-word cost prototype/CSVs](../../experiments/proto/archive/performance/sched-record-word-cost/analysis.md)
first fails LLVM verification because a rebuilt definition lacks its compile
unit. Restoring the unit fixes IR verification but not binary BTF: the kernel
rejects `FUNC record_before` with `Invalid arg#1` because its argument names
are empty. Libbpf treats the BTF as optional and attempts a load without it;
the harness's required two-function information check stops before timing.
Creating parameter variables, then adding debug-value instructions alone,
still leaves the new subprogram without retained nodes. Explicitly retaining
those variables after builder finalization preserves argument names and their
trusted-pointer/scalar-maximum declaration tags. The final36 positive loads,
six refused callers and18 result controls pass; no missing-BTF attempt enters
the timing table. `results/proto-sched-record-word-cost-20261016-01/attempts/`
retains all three failed KVM attempts and the host error. Direct BTF validation
captures the actual type error before later program logs replace it. A valid
LLVM module does not establish that binary BTF or independently checked
function contracts survived emission. No pointer fact comes from the debug
layout; the positive caller still uses a real task-pointer producer.


The October16 [budgeted-remainder prototype/CSVs](../experiments/proto/archive/performance/sched-budget-cold-remainder/analysis.md) first leaves the original loop debug scope on an extracted helper and fails LLVM verification. Rebuilding its real primitive ABI fixes scope ownership. A later clone incorrectly marks an external worker local in BTF: the64-iteration timed caller refuses at1,000,001 instructions in caller context, then a diagnostic exclusion exposes specialized function-count changes. Preserving actual IR global/static linkage restores all original callers; the final five-form KVM admits153 programs with unchanged limits. Neither failed transport has valid timing or establishes an inherent cost of sinking a store. Inspect consumed binary linkage as well as return/parameter descriptions after extraction; a correct-looking IR call graph does not establish the verifier's checking context. Raw `results/proto-sched-budget-cold-remainder-20261016-01/` retains failed sources, objects and logs. No new pointer authority or verifier rule.

## October 17: scalar bound contracts through typedefs

The [whole-image producer-contract batch](../archive/experiments/u-imports/inferred-bound-contracts-20261017/analysis.md)
first proves a 64-bit argument maximum but emits no contract: its debug typedef
node has size zero. The common scalar-contract emitter previously compared
that node directly with the physical integer width. It now follows ordinary
C aliases to an integer or enumeration, retaining the original declared type
on every parameter variable and rejecting a different physical width or a
record carried in integer registers. Seventeen host controls cover source
callers, assembly references, aliases, records, enums and invalidation. KVM
accepts the bounded private-storage caller and rejects two callers added after
an earlier source proof. This supplies neither a field invariant nor a native-entry
argument proof. The broader native-import suite retains the same earlier
void-frame bitcode-idempotence failure in both compilers; targeted scalar
import controls pass separately.

## October 17: callback enum descriptions do not embed enum storage

The [real-storage batch/CSVs](../archive/experiments/u-imports/field-storage-layout-20261017/analysis.md)
finds181 failures at one `x86_pmu` callback result: all126 enclosing fields
match, but source debug information retains a forward `intel_cpu_type` enum
where native BTF has its definition. Compare that nominal type only behind
the stored pointer; direct enum values and actual physical calls keep complete
checks. Twenty-four controls preserve enum-width/value, qualifier and layout
refusals. The complete185-root group removes181 layout stops, advances172
past storage and gives44 independent own/full KVM admissions;32 names link
together in the common framework. These results grant no field-read invariant.
The typed-PMU read counterexample still rejects its unproved enclosing-object
cast. A separate private replay compares256 complete8-KiB buffers with the
original native Linux period body. Runtime image identity and real-entry load
refusals remain separate from the causal same-image compiler comparison.


The [October17 boundary class/CSVs](../experiments/p-asm-files/typed-boundary-20261017/analysis.md) distinguishes792 compiled-global entry stops from745 native calls and114 missing bindings. Image BTF identifies458 native UNKNOWN pointees as actual void*,while256 already have complete structs;none of seven matched FWD arguments has a complete image definition. Completing a prototype cannot turn byte/stack storage into a typed kernel object. A real whole-value local/inline source cast,complete matching layout and native consumer can instead impose a checked object requirement at every compiled caller. Conflicting layouts/qualifiers and unknown source casts still refuse;nullable inputs retain their checked uses. This advances193 and admits2 on unchanged KVM,without changing source instructions or proving native-entry compatibility.

The [U wave14 source-write readback/CSVs](../archive/experiments/u-imports/wave14-20261026/analysis.md) finds smaps_page_accumulate stores described by an LLVM pebs_record_nhm record while its direct argument debug type and original 2d3e88d9f source are mem_size_stats. Image BTF keeps the two 176-byte records distinct with different member names. Three exact source_layout ledger rows therefore name the wrong nominal type; equal physical layouts cannot supply type-level write authority. A diagnostic reader finds 603 equal-size source/IR name mismatches in 249 functions, with 428 retained ledger joins in 201 functions. Explicit source casts also match, so these are candidates rather than 428 proven errors, and the reader grants nothing. Both complete frozen lists remain present with no instruction change; four controls retain casts, name suffixes and unavailable debug values. Initial missing includes and a null debug-value scan abort remain raw before the successful complete scan. No new F request or grant is justified, and source-type collection still needs a generic correction that separates casts from lost nominal names. The [following U correction](../archive/experiments/u-imports/wave15-20261027/analysis.md) withholds conflicting equal-sized argument/GEP names for F, including through pointer joins, because this optimized evidence cannot separate layout sharing from source casts. Whole-source comparison removes 447 typed rows/201 type pairs, including all five wrong smaps rows, and adds no typed pair. A host false-widening request changes from one added row to zero. All ordinary tables remain byte-identical and both complete frozen lists retain their ordinary declarations; eighteen/twelve ambiguous F pairs are intentionally lost. Seven existing requests keep their same three grants and full table hash. The first candidate misses two joined writes, and the joined control correctly becomes unresolved rather than inventing a type. All 26 identity/write/diagnostic controls and three source-effects controls pass. Earlier exact-declaration nominal identity still needs repair; no new verifier admission or body execution follows.

The [U wave16 exact-table audit](../archive/experiments/u-imports/wave16-20261027/analysis.md) corrects a cohort assumption: the canonical-source exact table has 301 candidate rows under twelve withheld nominal types, while the actual retained F loader table has 51 under seven. Its 210 smaps rows already use mem_size_stats; only the canonical-source producer uses pebs_record_nhm, and the stage causing that difference is not isolated. The initial host request expectation fails before the two inputs are separated. Original pinned lib/vsprintf.c then confirms eleven retained format_decode rows naming bpf_insn instead of its printf_spec argument. The other forty candidate rows remain unproved, since casts and subobjects can produce these shapes. Requesting an already existing wrong-type row adds no permission; seven real requests keep three grants and the complete permission hash. Nominal identity must be checked against the actual permission-table producer and original source, rather than transferring a diagnostic from a different table. This is metadata evidence, not a false-admission or execution result.

The [U wave17 exact-authority correction](../archive/experiments/u-imports/wave17-20261027/analysis.md) applies the same conservative nominal-conflict filter to exact source-layout coordinates. Full canonical source loses 302 declarations in thirteen functions with no additions; the actual WK prepared image reproduces its saved before table exactly and loses 68 in nine functions. Both complete frozen declaration sets remain unchanged. The fourteen-function affected class includes nine compiled terminal units, whose original hashes and counts reproduce; its prepared/terminal union matches every actual final class permission before withdrawing 68, including the eleven format_decode rows. All 210 correctly typed smaps rows survive. Final field rows append terminal additions after the prepared table, so a function can occur in multiple separated groups; accumulate all its rows before comparing. Twenty exact-authority controls retain independent bindings and withhold ambiguous layout sharing and real casts. Scalar/site facts and the F inventory stay byte-identical. Seven real requests retain three grants, while an existing wrong-type diagnostic loses eligibility. The class candidate is not loaded and other terminal units are not regenerated; positive recovery of erased nominal identity and whole-image acceptance remain open.

The [U wave18 nominal-member recovery/CSVs](../archive/experiments/u-imports/wave18-20261027/analysis.md) distinguishes an actual source child record from equal-sized unrelated records after LLVM nominal erasure. A complete source struct with exactly one full-sized non-bitfield record member at offset zero supplies that child nominal type; ordinary matching image BTF still supplies its field layout. Unions, arrays, extra members, incomplete records and conflicting joined views do not qualify. Whole canonical/prepared scans restore eighteen/twenty type pairs and two exact declarations each, with zero losses; both full frozen exact sets and all scalar/site facts remain unchanged. Thirty-two source controls and two independent effects controls show both positive recovery and refusal of a changed write despite a newly eligible field. Seven real F requests still grant only three. Separately, the earlier strict common-table correction preserves both observed admissions in fourteen real KVM loads on seven unchanged saved objects, with original per-object additions retained. That KVM replay does not test the later positive metadata recovery or establish whole-image F gain.

The [U wave19 terminal-member comparison/CSVs](../archive/experiments/u-imports/wave19-20261027/analysis.md) replays both collectors on all sixteen compiled units in the twenty-function positive-recovery class. Original unit hashes match; the strict prepared/terminal union reproduces the actual corrected common loader table for every class member before recovering the same two plist declarations. Scalar/site facts and both full frozen declaration sets remain unchanged. Thirteen actual saved load objects exist: only two projected permission sets gain a row, while four other streams merely reorder equal row sets. Compare sets as well as bytes without declaring reordered bytes identical. Twenty-six real KVM loads preserve all three existing admissions; both plist bodies still fail pointer provenance, and seven existing F requests retain three grants. A host import-path failure precedes the successful run and starts no guest. This closes the observed class terminal comparison, not all terminal units or whole-image F gain.

The [October28 native component packaging controls and CSVs](../archive/experiments/rt-linking/component-source-20261028/analysis.md)
repeat the missing-parameter-name failure in newly emitted descriptor functions:
libbpf loads the native programs but drops their optional object BTF after
`Invalid arg#1`. Preserve the descriptor's `ctx` parameter in its own
DISubprogram using DIBuilder. Paired real KVM BTF loads refuse both original
frozen descriptor objects and accept both corrected objects, while host
libbpf opening retains all 3,707/1,997 members. This validates descriptor
metadata, not native body verification, source contracts or Linux-function
admission. The native body's actual prototype still comes from its resident
module's BTF.
