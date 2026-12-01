# Debug storage extents did not always match linked ELF

L6's module had a real ELF operations table, but the system encoder omitted
its BTF VAR. The older canonical encoder then refused relocatable-module
variables as unmatched storage. V's prepared v1.31 encoder, with the same
non-LTO module preparation as L4, emits the table record. The raw refusals
and corrected BTF are under `results/latebind-l6/fixture-*-build.log` and
`fixture-*-btf.txt`; the [configuration](../../experiments/v-linking/l6/config.json)
names both encoders. No verifier rule or kernel storage check was relaxed.

The STORAGE [original-symbol PoC](../../experiments/p-compiler/storage-symbols/analysis.md)
repeated the identity problem before the final link: unrelated native data
sections can both start at offset zero. Carry the ELF section through the
DWARF address relocation when identifying a local allocation in an object.
`DWARFDie::getLocations` owns a copy of a direct expression, so its byte
pointer no longer locates that relocation in `.debug_info`; the original
attribute block does. The failing controls and corrected runtime/AOT KVM
comparison are retained under `results/storage-symbols/original-object*`
and `results/storage-symbols/kvm-original-object{,-final}/`.

Native debug information can describe objects optimized away or resized by LTO. Emitting all those descriptions as live BTF variables creates an invalid storage inventory.

## What happened

The [October 12 native FPU readback/CSV](../../experiments/p-asm-files/native-fpu-boundaries-20261012.md)
finds a 4,160-byte static `fpstate` type and 576-byte `xregs_state` prefix in
both canonical and L1 BTF. Source `types.h:418–420` explicitly makes `regs`
dynamic; `core.c:247` allocates the configured save size plus its aligned
offset. The BTF size is neither the runtime allocation nor a complete xstate
access bound. Native save/restore candidates retain their actual live object,
feature mask, alignment and ownership requirements. This is host/source
readback, with no new kfunc registration or KVM result.

The 2026-10-04–05 [native globals record](../history/toolchain-before-end-state/whole-kernel/NATIVE-GLOBALS.md) and [I global-BTF archive](../history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md) record stock BTF rejections from discarded objects, stale sizes and duplicate CU definitions. A failed private encoder build skipped the patch and produced six DATASEC overlaps, including duplicate `init_uts_ns`. Flexible-array, narrowed scalar and assembly-only storage cases remained separately scoped; compiler identities explicitly include patched pahole.

The complete [global-VAR handoff](../history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md) records additional 2026-10-05 storage cases. A per-file assembly-declaration prototype emitted conflicting records for a C global declared and defined in different files; the full-LTO definition-aware pass replaced it. Initialized flexible-array objects needed their real DATASEC allocation while keeping the genuine prefix type (`init_mm`: 1,216-byte prefix, 1,224-byte allocation). LLVM-narrowed scalar storage needed its actual one-byte allocation and separate source value reconstruction. A first incomplete-array attempt also admitted zero-size ELF objects into DATASEC and failed stock BTF_LOAD; positive exact allocation fixed it. Raw: `results/i-{whole-link,flexible,narrow,array}-var-btf-20261005.tar.gz`, with exact names and controls in the linked document. Those metadata probes established stock BTF loading, not provider execution; later shared-root controls retained an actual `__x64_sys_rseq` member-boundary regression rather than attributing overall cohort movement to metadata.

The recovered October 5 [flexible-storage allocations](../history/data/i-flexible-var-btf-20261005.tar.gz.added-allocations.csv) retain all three added globals: `init_struct_pid` has a 128-byte prefix and 144-byte allocation, `init_mm` 1,216/1,224, and `bpf_empty_prog_array` 16/40. A valid fixture with an 8-byte prefix and 24-byte allocation first failed `native_global_btf_storage_mismatch: extended` before code generation; later host import controls passed, while the shorter mismatch remained unsupported. [Fixture layouts](../history/data/i-flexible-var-btf-20261005.tar.gz.fixture-layout.csv), [old refusal](../history/data/i-flexible-var-btf-20261005.tar.gz.import-control.csv), [host controls and BTF-only guest scope](../history/data/i-flexible-var-btf-20261005.tar.gz.md). Recording the actual positive ELF allocation in DATASEC while keeping the genuine flexible-array prefix fixes this metadata case; it does not prove an access's dynamic tail bound or pointer lifetime. Raw: `results/i-flexible-var-btf-20261005/`.

The separate [unchanged-object comparison](../history/data/i-embedded-var-btf-20261005.tar.gz.control-delta.csv) moves `calc_global_load`, `calc_global_load_tick` and `vdso_fault` past missing jiffies/phys_base lookup to read-only, operation-permission or later-store failures, with zero paired admission gain. The [embedded-metadata analysis](../history/data/i-embedded-var-btf-20261005.tar.gz.md) explicitly separates copied earlier R execution from the new metadata, native trace and unchanged-object loads. It identifies patched pahole v1.31 and matching Linux 6dffecb30; old image-local operation IDs limit attribution of the next rejection. Raw: `results/i-embedded-var-btf-20261005/`. Better storage metadata did not newly compose or execute those providers.

## Root cause

Inference: a source description was treated as evidence of actual linked storage. Cached encoder binaries could also fail to match the patched producer source.

## Options and trade-offs

Emitting every debug node is easy and creates invalid overlap/extent claims. Omitting all variables avoids that failure but loses useful types. Matching actual ELF OBJECT name, section, address and positive exact extent costs encoder work and preserves real source storage. Ambiguous or stale types must stay unavailable. This fits P2/P3/P4, without changing verifier validation or runtime cost.

Preserving the prefix type and exact initialized tail allocation costs encoder/import work while retaining Linux's real storage layout. Pretending the allocation is only the prefix loses legitimate storage; declaring any larger size valid would hide stale or ambiguous allocations. This repair measured no provider runtime speed or isolated admission increase. Today the C++ compiler still needs the actual access extent and source field/lifetime discipline under [Design Memory and Verification](../../docs/design.md); the native-global import route is retired. [Recovered allocation and scope](../history/data/i-flexible-var-btf-20261005.tar.gz.md).

## Decision and rule location

[Design Compilation](../../docs/design.md) uses matching LTO layouts/BTF; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires the real patched compiler identity.

The historical initialized-flexible-allocation mismatch is **fixed in its recorded encoding/import scope**, while real flexible-tail access bounds remain **open**. [The producer/recovered scope](../history/data/i-flexible-var-btf-20261005.tar.gz.md) and [today's typed-memory design](../../docs/design.md) keep storage description separate from admitted access.

## Notice it early

Compare source/debug extents with actual ELF allocation and validate BTF before publishing a pin. Verify the built encoder includes its current patch.

## Relocatable DATASEC recurrence, 2026-10-11

[U's template-address host controls/CSV](../archive/experiments/u-imports/cpu-template-addresses-20261011.md)
initially bind zero symbols from Clang's raw relocatable BTF: its DATASEC
size is zero until ELF relocation/fixup. Opening that ELF with libbpf and
using its resolved BTF supplies the actual section size and member offsets;
all 17 final controls pass. The original ELF and resolved BTF are retained
under `results/u-cpu-template-addresses-20261011/host/`. This is fixture
preparation, not a native-image layout change or admission gain.

## Related lessons

[raw BTF pointer width inference](raw-btf-pointer-width-inference.md), [debug type recovery](debug-type-recovery.md), [changed vmlinux](changed-vmlinux.md), [source census authority](source-census-authority.md).

The retained [October 4 native-globals record](../history/data/i-native-globals-20261004.tar.gz.md) distinguishes its contemporary patched pahole v1.28 identity from later v1.31 documentation. Its compact raw preserves native verdicts and matching-image input tables, but the former full guest/control archive is unavailable at this review. The reported repair removes first relocation barriers without adding admissions; later stock failures remain explicit. Encoder metadata validity does not establish source closure, permitted native calls or execution of global reads.

## Allocated VAR recurrence, 2026-10-13

The [scalar extern readback/CSV](../../experiments/p-asm-files/native-global-reads-20261013.md)
repeats six optional `global_var` DATASEC overlaps: duplicate `init_uts_ns` /
`linux_banner` and source scalars narrowed by LTO. KVM rejects image BTF before
any caller checks; ordinary `var` also omits the four queried ordinary globals.
The existing stock producer remains in use, followed by the generic ELF-allocation
preparer in `tools/componentizer/native_set/prepare_global_vars.cpp`, before
Linux resolves IDs. It removes 578 ambiguous/stale descriptions, preserves all
234 prior VAR names, and permits registration in KVM. Its exact comparison uses
the ELF **passed to pahole**, not the later kallsyms-linked ELF (a discarded
host diagnostic removes 3,214 descriptions). Source layouts do not establish
allocated extents or field/pointee authority. The caller import accepts only
complete scalar-read graphs, with no writer, pointer escape, init/exit or per-CPU
binding. Twenty host controls pass; three actual callers reach U/V failures,
with zero new admissions. Raw: `results/p-native-global-reads-20261013/`.

The [October18 kernel-storage class](../archive/experiments/u-imports/kernel-storage-20261018/analysis.md) distinguishes duplicate declarations from duplicate allocations:runtime358 describes init_uts_ns twice through the same value type,but only the libbpf-selected VAR owns its704-byte persistent object. The shared compiler lookup checks every duplicate graph/linkage/annotation and exactly one persistent allocation;22 host cases retain conflicting/overlapping/retired/loader-disagreement refusals. This removes36 binding failures across the complete528-root class,advancing21 functions but admitting/linking0;2,048 real-global reads match separate native uname. No field-read invariant,writer authority or lifetime is inferred.

## Whole original object at a native call, 2026-10-13

The [BusyBox FPU caller binding/CSV](../../experiments/p-asm-files/native-fpu-callers-20261013.md)
records `init_fpstate` with actual allocated VAR 46280 / `fpstate` type 44198,
4,160-byte extent and matching complete source layout. LLVM's merged union
storage representation fails the physical field matcher (`storage=0`, source
`describesParameter=1`). A whole-address-only native argument supplies no BPF
field offsets: the generic object binding checks the actual allocation/extent,
complete source type and exact original native pointee, while rejecting reads,
writes, offsets and escapes. Direct scalar reads retain their physical check.
All 25 object and 20 scalar controls pass; the actual caller's paired KVM load
clears libbpf `-95` but reaches `-22`, “R1 must be referenced or trusted”. A
resolved persistent VAR address establishes neither trusted-pointer provenance
nor dynamic FPU-state allocation/ownership. No verifier checks are relaxed and
no caller executes. Compressed evidence: `results/p-native-fpu-callers-20261013/`.

## Read record values with their complete graph and tags, October 14

The [119-root SC pair/CSV](../archive/experiments/sc-static-calls/TAGGED-RECORD-READS-20261014.md)
finds four read-only probe-data interfaces with matching complete record graphs
and RCU tags. The old NULL-only interface refused them. Full graph/tag
comparison recovers three compilations without supplying lifetime or write
authority; five final KVM loads add no admission. Clang emits FWD `node` for
an uninstantiated schema, but STRUCT/16 bytes/two fields for its declared
instance. The explicit Clang-BTF control producer follows a retired borrowed
pahole path; failed setup and both schema objects remain in
`results/sc-described-pointer-reads-20261014/`. Presence-only, opaque/code
pointer, write, atomic and escaping-address refusals remain checked.

## Initialized execution context, October 15

PX2's [three typed global callers/CSVs](../../experiments/proto/archive/typed-memory/typed-global-call-contexts/analysis.md) preserve actual BTF allocation identity and admit three original Linux bodies. The first same-shaped permanent SRCU completion member had not been initialized: both native and BPF callers refused execution. The final initialized RCU expedited queue yields 256 matching empty-queue calls, alongside 512 matching permission/accounting calls in separate KVM guests. A complete VAR extent and successful typed call do not establish that a constructor ran or that an object is currently in the source-required phase. Preserve the real caller's construction/locking/ownership conditions; never select an unrelated same-shaped global as its replacement. Raw: results/proto-typed-global-contexts-20261014-{01,02}/.

The [October 16 header-backed scalar storage comparison/CSVs](../archive/experiments/u-imports/source-native-storage-20261016/analysis.md) completes an assembly-defined object only from a genuine C scalar declaration or configured-header typeof capture plus the exact strong ELF allocation. A physical LLVM scalar placeholder supplies no C type; an unrelated native automatic local supplies no global identity. Exact local aliases can name the same bytes, while partial/exported aliases, weak symbols, pointer/aggregate roots, contracts and nonpersistent/per-CPU storage still refuse. Eight representative bindings gain; all347 control rows pass. The real phys_base VAR removes all11 instances in the current92-root storage group, advances11 roots, adds ten storage-stage completions and loses no binding. The scheduler source cut, all prior variable/FUNC graphs and every writer declaration retain meaning. Runtime captures still require their original boot-time value/storage binding; scalar metadata supplies no pointer trust, non-NULL fact, store authority or verifier admission.

The [generated-storage binding check/CSVs](../archive/experiments/u-imports/generated-storage-bindings-20261016/analysis.md) records a second storage walk requirement: binding a whole-unit definition can expose a finite native linker span, whose lowering creates further globals. Apply the same binding checks to those declarations before finalizing metadata; do not grant them a type or allocation solely because a compiler transform created them. LLVM ValueMap tracks replacement/deletion and unchanged refusals are not retried or counted twice. Three sched_class declarations bind in __schedule with identical bodies and957 unchanged writer rows across23 roots. The newer image remains refused:3442 DATASEC coordinates differ from the actual ELF and15 symbols are absent; its retained rebase fails at .data. Nominal types do not repair linked coordinates, and an unresolved retained allocation must not silently publish stale metadata.

The [retained-coordinate repair/CSVs](../archive/experiments/u-imports/retained-storage-coordinates-20261016/analysis.md) distinguishes missing symbol identity from changed storage. The callback image has3442 stale offsets and15 absent names; removing only those15 DATASEC cells allows all9557 surviving entries to rebase exactly while preserving74688 non-DATASEC IDs/records. An orphan VAR must grant no persistent allocation authority. Keep stripped-inventory, duplicate-name, size, section, extent and overlap refusals; do not infer physical deletion from a missing symbol. The complete13-root scheduler group advances3 in host checks,16→10 storage errors,0→3 stage completions, with no valid binding or writer losses. Three bodies change through the existing exact linker-span lowering; no KVM/entry/cost claim. A relink must consume the updated encoder before runtime measurement.


## Linked-image coordinate recurrence, October16

The [WK scheduler storage readback/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-151203/storage-boundary-readback.md) finds complete232-byte sched_class VARs in both native images but stale current DATASEC coordinates:all5 current objects differ from their ELF section offsets by1,084,928 bytes; all5 previous records agree. The existing linker-array proof requires coordinate/extent agreement and refuses both boundary labels in3 formerly compiled logic bodies. Independent raw decoding and the compiler's libbpf parser reproduce the same records. Having the VAR and nominal layout is insufficient when linked storage coordinates differ; preserve the guard and repair the coherent image metadata before remeasurement. This host readback adds no compiler/KVM/link result and does not prove that correcting coordinates alone restores admission.

The [U final-link class check/CSVs](../archive/experiments/u-imports/final-linked-storage-20261016/analysis.md) follows this recurrence through all13 real compiler inputs. Final ELF relocation restores compilation of __schedule, set_rq_offline and set_rq_online, with no lost valid binding; remaining unbound occurrences17→11. The shared finalizer preserves77998 type IDs and26843 FUNC records, updates three DATASECs, and keeps the allocated BTF span through unused string padding. All58 non-BTF section contents and loaded geometry remain unchanged. Eight real ELF/BTF controls retain changed-extent/section, ambiguity and stripped-inventory refusals. A general completion pass after final linking is the wrong phase: adding types can grow an allocated BTF section and objcopy refuses it. Use coordinate-only finalization after kallsyms; keep nominal/callable graph meaning and numeric IDs fixed. These are host compilation facts, not KVM admissions or real-entry execution.


The [P fixed-object image/CSVs](../experiments/p-asm-files/native-object-formals-20261016/analysis.md) repeats the final-link phase trap: running general complete-global-vars after kallsyms still leaves924 stale coordinates, first observed on __setup_str_set_reset_devices (80-byte drift). Use the shared coordinate-only finalizer against the final unstripped symbol inventory, then repack without another native link. The corrected image preserves all numeric IDs/non-DATASEC meanings,41 allocated machine sections and the BTF span; all10,770 surviving coordinates and15 stripped aliases agree. The 241 per-CPU inventory includes seven zero-size linker aliases; the virtual whole-area VAR is checked against section bounds, not a zero ELF symbol size. These checks do not relax storage admission.


The [SC coherent final-link image/CSVs](../archive/experiments/sc-static-calls/FINAL-LINK-STORAGE-20261016.md) lands the producer repair consumed by U’s13-root recovery. Kallsyms moves3,440 old rodata descriptions after the first BTF link; allocation preparation against the pahole input cannot finalize their output coordinates. Rebind exact names/sections/extents after final linking, preserve all nominal IDs and validate the233 actual per-CPU record members. Empty string padding preserves the allocated BTF span and the linked parser’s end constant. Nine whole-image metadata controls and KVM8,459 registrations pass;all prior registration contracts/catalog addresses/CPU symbols survive. The three formerly lost roots pass their actual cached storage stage,with no original eBPF admission credit. BTF string packing differs between the canonical static libbpf and the saved system-library producer:the alternate reconstruction refuses growth,while the exact production link reproduces the booted bytes. Keep that refusal and compare semantic records;do not infer identical native instructions across a full relink from one aggregate object. Raw results/sc-datasec-final-20261016/ retains both paths.


The [October18 P callback-table comparison/CSVs](../experiments/p-asm-files/callback-packet-20261018/analysis.md) finds42 prototype stops where allocation equality retained six-argument callback declarations but import lookup selected their five-argument packet adapters. Resolve checked equality-only allocation identity before call imports;the contents supply no callable permission. Preserve initializer metadata,and skip only declarations with no live uses—do not destroy metadata-retained constants. Actual calls/fields/escapes retain every check. The full cut advances40/admits7/loses0 (35 actual verdicts replay),while3 joint links already occur in WK’s union.70 host controls include a corrected ambiguous-VAR fixture:two same-name VAR records are not two allocations unless both have DATASEC cells. The wider void-inline byte-idempotence assertion fails identically before/after and remains recorded.

The [V operations-map execution and CSVs](../../experiments/v-linking/operations-entry-20261027/analysis.md) repeat the invalid-rich-BTF image: duplicate init_uts_ns, a stale linux_banner extent, and LTO-shrunk scalar allocations produce six DATASEC overlaps. The generic resolve_btfids producer matches actual ELF OBJECT names, sections, offsets and extents, removes 582 invalid cells and their declarations, and remaps type references before native-set publication. It must run against the encoder input .tmp_vmlinux1, not final vmlinux whose offsets have moved; the over-pruning final-image diagnostic is retained separately. The final producer retains 10,068 cells, boots, loads module BTF, and preserves all present frozen interfaces relative to the pre-normalizer operations build. The larger framework layout changes are separately named and are not described as interface preservation.

TIER’s normal-load work exposed a related array-wrapper regression in the write-declaration reader. A physical wrapper could match its inner array layout, while its debug declaration still described the wrapper. Selecting a type from physical matching alone then lost a previously supported native array write. The reader now requires both the physical layout and source debug declaration to match the same existing value or storage candidate. Native allocation identity, source annotations and the nominal write root stay checked. The fresh and retained storage regressions pass; raw failed and repaired runs are in `results/tier-w2/storage-regression-retry.log` and `results/tier-w2/storage-regression-fix.log`. This restores declarations and makes no new admission claim.

The [module storage publication check](../../experiments/v-linking/l9/module-storage/analysis.md) traced a missing local operations-table VAR to an older prepared canonical encoder. Its upstream version matched the retained repository-patched encoder, but its allocation matching did not. The real ELF object and DWARF location survived. Using the existing repository static-storage encoder for module Kbuild retained the VAR and enabled ordinary table-plus-function publication. The existing host check now includes indexed DWARF addresses, and the existing KVM function check requires the table page itself to be privately mapped while preserving its address and restoring it afterward. The earlier function-only run remains separately scoped.
