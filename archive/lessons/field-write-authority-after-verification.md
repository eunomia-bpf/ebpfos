# Field-write authority was available only after verification

RT’s [October25 verified differential integration](../archive/experiments/rt-linking/verified-differential-20261025/analysis.md) first accepts compatibility but refuses the format-2 original report as field authority before any verifier load or publication. Its test adapter consumes the shared reader’s complete report from the same original IR before load; the final table grants only function1/file/offset104/size8. All three programs then receive independent stock checks. A differential compatibility result alone supplies no field capability. The [normal linker follow-up/CSV](../archive/experiments/rt-linking/differential-admission-20261025/analysis.md) embeds that complete same-IR original report in the differential baseline before load; missing authority still refuses without loading or publishing any program. The default full-report path remains intact.

The [expanded 97-function storage application](../archive/experiments/u-imports/storage-application-20261017/analysis.md) preserves the preceding 77 verified permission tables before comparing the 20 additional members. Reusing their older WK tables initially rediscovered 15 known admissions. The corrected matched run advances five, admits one and loses none; all prior admissions remain. Keep the actual last verified object/table pair as the baseline when applying a rule to an expanding class. The tested bulk-span extension changed only local stack declarations and was withdrawn, without claiming a field-read or coverage result.

The [current source-span application](../archive/experiments/u-imports/field-writer-spans-20261017/analysis.md)
checks the related frozen-tool problem: already-landed source-write rules
were absent from the loading declarations of51 published failures. Updating
those declarations before load, with executable bytes unchanged, advances19
and admits13; three core admissions retain identical authority. Source spans
do not override value or bounds checks: set_load_weight then rejects the
eight-byte copy across inv_weight and padding, and list-container/lifetime
refusals remain. Preserve the actual field table with the executable verdict;
neither a newer compiler source tree nor an old permission union proves it.
Eight withdrawn trace declarations are kept withdrawn rather than merged back.

The [scheduler array-write comparison](../archive/experiments/u-imports/scheduler-array-writes-20261015/analysis.md)
reconstructs the exact lost `init_rt_rq` object from WK's retained input.
Splitting a fixed-array GEP into its address and element steps had hidden all
200 list-pointer writes from source authority. Matching that source array
against native BTF restores exactly those slots, without proving an index or
pointer fact. The original missing-authority stop moves from instruction20
to36, exposing the separate bitmap-instruction footprint. Recovering array
destinations alone therefore advances this regression without readmission.

The [next source-bit comparison](../archive/experiments/u-imports/scheduler-bit-writes-20261015/analysis.md)
checks all ten scheduler functions with unlocked source bit updates. The
existing MC decoder recovers four scalar word declarations across three
functions, distinguishing register bit-string indices from wrapping
immediates. Adding both `init_rt_rq` bitmap words then restores admission
of the exact original WK object; both earlier control admissions remain.
Pointer/nullability facts, source instructions and verifier budgets do not
change. The complete scope records earlier binding/assembly stops separately.

The [RT emitted-entry group](../../experiments/rt-live/entry-types-analysis.md)
repeats the same bitmap loss when it retains only terminal-unit authority.
Recover the original prepared-source rows as well, with the actual source
BTF, and preserve them through image relocation before loading. Its separate
initializer omission comes from typed formal annotations after unused pointer
formals are erased: complete matching declared layouts can name that writer's
footprints without recovering a callable signature, pointer lifetime or
stored-value fact. Both omissions retain real failed KVM loads before repair.

The [scheduler zero-fill comparison](../archive/experiments/u-imports/scheduler-zero-writes-20261015/analysis.md)
reproduces another source-span omission: LLVM emits an eight-byte store over
the last four-byte `sched_avg` member and its source-zeroed tail padding.
The source table described only the member. Fixed literal-zero fills now
retain their complete representation spans, with whole-pointer-slot checks;
ordinary scalar stores gain no padding permission. In the same-object PoC,
the missing-authority stop disappears but the verifier then rejects the
member-crossing access at the same instruction. Source write-set recovery is
therefore advancement, not recovered admission or proof of valid BTF access.

The [October 14 source atomic footprint repair/CSV](../../experiments/v-verifier/SOURCE-ATOMIC-AUTHORITY-20261014.md) finds a missing earlier stage: the pre-lowering write table recognizes MOVs but omits XADD/CMPXCHG source spans. Read-only queries through the existing MC decoder add six exact spans across five roots and one support function. All 70 source units retain identical pointer/nullability tables. One scoped 70-object KVM run clears two rwsem count-write stops, then exposes CAS loops at headers 28/27; admission gain remains 0. All 44 host controls and 4,096 private-word native/eBPF pairs pass. The BPF reference supplies prototypes only: x86 register constraints such as `+a` belong to the analyzed x86 IR and cannot compile in that reference frontend. Failed setup and complete evidence remain under `results/v-source-atomic-authority-20261014/`.

A component's field declarations cannot constrain verification if its descriptor is created only after the program loads. The old access callback also lacked the loading program, so a table of exact field offsets could not safely select that program's permitted writes. This timing and interface problem is distinct from whether the field inventory actually proves ownership. [Initial whole report](https://github.com/eunomia-bpf/ebpfos/blob/fc01fef4fc1e/archive/experiments/u-imports/FIELD-DECLARATIONS.md), [ownership lesson](source-census-authority.md).

## What happened

At 23:49 UTC on October 4, [fc01fef4](https://github.com/eunomia-bpf/ebpfos/commit/fc01fef4fc1e) recorded 2,490 scalar field candidates joined to the matching image's BTF. The frozen cut contained 1,031 roots, 891 compiled synthetic entries and 224 admissions. Of 26 read-only first failures, sixteen were BTF-pointer writes; only `hrtimer_reprogram` clearly matched a candidate scalar field, `hrtimer_cpu_base.expires_next` at BTF ID 36527, offset 24, size eight. The report withheld any permission or admission gain: `btf_struct_access` received pointer state, offset and size but no program/component, and the component descriptor was sealed after load. Raw metadata: `results/u-owned-fields-20261004/`; prior KVM baseline: `results/u-global-data-probe-20261004/full891/`. [Whole initial report](https://github.com/eunomia-bpf/ebpfos/blob/fc01fef4fc1e/archive/experiments/u-imports/FIELD-DECLARATIONS.md).

By 00:26 UTC on October 5, [485ed5bf](https://github.com/eunomia-bpf/ebpfos/commit/485ed5bfa369) documented kernel `953b1ab38` passing the loading `bpf_prog` to the program-type callback. Only `verifier.o` had been compiled in that diagnostic configuration; sched-ext was disabled. No syscall field-write callback or grant was installed. The same report records nine four-vCPU KVM batches with unchanged cut objects: 891 compiled/224 admitted, exactly the prior admitted IDs, and zero permission gain. Raw: `results/u-field-hook-20261005/verifier-build.log` and `results/u-program-fields-20261005/`. The unrelated incomplete callback propagation is covered in [its own lesson](kernel-callback-signature.md). This historical review did not run these experiments. [Whole updated report](https://github.com/eunomia-bpf/ebpfos/blob/485ed5bfa369/archive/experiments/u-imports/FIELD-DECLARATIONS.md).

On 2026-10-10 [ffb7a7a9](https://github.com/eunomia-bpf/ebpfos/commit/ffb7a7a95956c2b2d099098e4bd4a0d3d73ab6e5)
lands a pre-load binder from named compiler write rows to libbpf's final
`func_info` order. The loading interface carries the writer index; kernel
`094d11884` checks the active subprogram's own field span before granting a
write, alongside generic value/lifetime checks. Eight host controls cover
reordered functions, absent/ambiguous writers, exact spans, malformed BTF,
capacity and extended record stride. The KVM negative where only another
global owns the field rejects at five processed instructions. These results
repair the tested stage/association gap; they do not prove the compiler's
whole-image write census or establish a WK gain.
[Assessment/CSVs](../archive/experiments/u-imports/typed-store-landing-20261010.md),
[binder](../../tools/componentizer/idioms/field_authority.c),
[host controls](../../tools/componentizer/idioms/test_field_authority.c).

## Root cause

The required authority existed at the wrong stage: a post-load descriptor was unavailable while the verifier checked the program. The callback could not distinguish the requesting program either. The report explicitly rejected installing the union of every candidate field, which would let each component write other components' fields. Inference: exact BTF offsets answer where a write lands, but cannot replace the missing association between the checked function and its allowed source writes. [Initial report](https://github.com/eunomia-bpf/ebpfos/blob/fc01fef4fc1e/archive/experiments/u-imports/FIELD-DECLARATIONS.md).

## Options and trade-offs

- Keeping candidates as diagnostic metadata preserved the real read-only failures and cost little, but admitted no additional Linux source. This was the measured result, with no runtime performance claim. [Updated report](https://github.com/eunomia-bpf/ebpfos/blob/485ed5bfa369/archive/experiments/u-imports/FIELD-DECLARATIONS.md).
- Installing the union would be easy but erase write separation. Accepting a post-load descriptor cannot repair an earlier verification decision. Neither option preserves the required safety property. [Initial report](https://github.com/eunomia-bpf/ebpfos/blob/fc01fef4fc1e/archive/experiments/u-imports/FIELD-DECLARATIONS.md).
- Supplying source-derived, function-specific authority before verification requires compiler and load-interface work. Inference: this preserves Linux's actual write set without per-call copying, but it still needs typed pointer, extent and lifetime checks; merely passing `bpf_prog` proves none of them. Today's [function/type safety units and memory model](../../docs/design.md) require those checks, with only the approved generic typed-pointer-store extension and unchanged budgets. The old callback experiment supplies no authorization to restore a project-specific verifier or native takeover route. [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Decision and rule location

The historical workstream withheld field grants and published a zero admission delta. [Updated report](https://github.com/eunomia-bpf/ebpfos/blob/485ed5bfa369/archive/experiments/u-imports/FIELD-DECLARATIONS.md). Today's [Design, Components, data and versions](../../docs/design.md) assigns each function exactly its source write set, and [the memory-model decision](../history/idioms/memory-model.md) owns typed-store enforcement. Native coexistence and its descriptor scheme were retired in [the October 6 removal](../history/2026-10-06-transitional-removal.md). The historical timing defect does not establish completed enforcement of today's function-specific rule; that remains an implementation obligation rather than a measured result of these reports.

The implemented binder resolves final function records rather than assuming
source enumeration equals linked subprogram order. That costs load preparation
and refuses ambiguous records; absent functions grant nothing. A union table
would be simpler but would let one function spend another's field authority.
The exact owner association supplies no pointee, nullability or lifetime fact,
so those generic checks remain independent. Verification cost and runtime
performance are not measured by the eight host controls. This implements the
function safety unit in [design.md](../../docs/design.md#architecture), with no new
component-level authority or post-load permission gate.
[Binder contract and controls](../../tools/componentizer/idioms/field_authority.h).

## Loading-table recurrence, 2026-10-11

The product adapter's first replay stops the real LRU writer at instruction
23: field authority omits `bpf_lru_list.nr_items[index]`. Enumerating the fixed
source array restores offsets 48/52; no instruction or source check changes.
The canonical GEP lacks LLVM `inbounds`, despite the source's explicit index
test. That flag is unnecessary for destination enumeration: actual bounds
and the stored value remain verifier obligations. The final body rejects at
instruction 29 on its unchecked nullable destination. The combined table is
bound before load, and cache keys include changed writer/field permissions.
[Replay, messages and before/final rows](../archive/experiments/u-imports/load-authority-20261011.md).

## Notice it early

The [October 14 loop comparison](../archive/experiments/u-imports/loop-private-scalars-20261014/analysis.md)
reproduces the stale-loader case: the binder prints the correct owner/type/span,
but linking the stock archive drops the extra load options. The matching
image's L1 libbpf archive delivers them and restores the original jump-limit
stop. A constructed table is not evidence that the kernel received it.

The [October 11 GS store control](../archive/experiments/u-imports/percpu-stores-20261011.md)
found two preparation recurrences. Exposing a per-CPU symbol as `.ksyms`
removes its initializer, so ordinary global-root accounting silently lost
all four instruction footprints. The table now shares the complete native
VAR/DATASEC/layout matcher with explicit selection; twelve host controls
require exact width/offset rows. A stale binder/libbpf pair then printed
`field authority missing for func#1`; rebuilding both against current source
delivered seven rows owned by the independent source global. Raw host failure,
`retry-debug/`, `retry-authority/`, `retry-libbpf/` and `final-fields/` preserve
these distinct attempts. Metadata discovery is not permission: the actual
KOperation proof still passes stock bounds and the active writer's table.

Trace when each authority input becomes available: source analysis, object generation, BPF load/verification and publication. If a field grant first appears after verification, it cannot justify that load. Compare the same source field written by a permitted function and by an unrelated function, and distinguish candidate generation, installed authority and actual admission changes. These are suggested controls inferred from the missing-program and post-load-descriptor evidence; the recorded candidate exclusion tests and zero-delta loads did not execute them. [Initial report](https://github.com/eunomia-bpf/ebpfos/blob/fc01fef4fc1e/archive/experiments/u-imports/FIELD-DECLARATIONS.md), [updated report](https://github.com/eunomia-bpf/ebpfos/blob/485ed5bfa369/archive/experiments/u-imports/FIELD-DECLARATIONS.md).

## Related lessons

[Function/type safety units](function-type-safety-units.md),
[typed-memory obligations](typed-memory-model.md),
[source census and authority](source-census-authority.md),
[union and RCU lifetime](union-pointers-and-expired-rcu-share-trust.md).

## Encoded final names, 2026-10-11

[The CPU writer control](../archive/experiments/u-imports/percpu-symbols-20261011.md),
raw `results/u-percpu-symbols-20261011/authority-fix.serial.log`, exposed
source table names missing WK's final encoded BTF function names. The exact
reversible-name binder now installs only the matching final owner's fields;
twelve host cases reject ambiguity and partial encodings. Canonical
rq.idle_state reaches the independent stored-value rejection; authority
assigned only to its caller still rejects as missing. Neither write runs.
Physical-layout matching also must account for genuine compiler padding.

## Exact GS/vector/joined destinations, 2026-10-11

The [GS arithmetic KVM control/CSVs](../archive/experiments/u-imports/percpu-arithmetic-20261011.md)
exposed three destination-extraction omissions. The RMW record has no known
new stored value, so requiring a value skipped its exact field footprint.
LLVM also combined private source `full`/`after` initialization into a fixed
u64 vector; the emitted `after` store rejected for missing authority. Finally,
canonical `account_guest_time` selected cpustat[8]/[9] through a constant PHI
and an optimized scalar GEP; its first store rejected at offset 72.

The write-table pass now retains those exact source destinations: RMW width,
fixed u64 workstreams and explicit constant PHI/select alternatives. It creates no
stored-value or non-null fact, changes no executable index and grants nothing
for unknown scalar stepping. L1 still checks actual bounds, owner and value.
The source global independently admits with 1,024 separate-native matches;
both canonical accounting globals independently admit. Raw failed source
load and all six canonical load attempts remain in
`results/u-percpu-arithmetic-20261011/`; WK gain remains pending. This is
pre-load write-set extraction, not a new write or provenance contract.

## Removed native VAR, 2026-10-11

The [SRCU write-table control/CSVs](../archive/experiments/u-imports/srcu-authority-20261011.md)
finds no native `tracepoint_srcu` VAR even though the canonical IR retains its
complete definition and initializer. Requiring that VAR alone loses both
`srcu_ctr` counter destinations. The existing complete source/native graph and
physical storage matcher recovers their exact source fields; ambiguous VARs,
incompatible names/pointees, fragments and external roots still grant nothing.
Initializer accounting follows the same storage identity and promotes no reads.
All 50 host controls pass. The real four-vCPU KVM attempts stop before the
verifier on the missing static-call extern, so neither proves admission or
execution. Raw: `results/u-srcu-authority-20261011/`. Declaration recovery is
separate from runtime pointer validity, writer authority binding and closure.

## Stale static libbpf drops field metadata, 2026-10-11

The canonical prebuilt libbpf archive accepted the callback structure but omitted the new field-access fields from BPF_PROG_LOAD. The callback printed all seven fields; the verifier still rejected the source global at instruction 48 with `field authority missing for func#1`. Rebuilding libbpf from the pinned kernel source delivers the metadata: the global independently admits in 128 instructions and 1,024 records match separate native execution. Direct-syscall matrix controls alone cannot exercise this transport. WK image refresh must carry the matching library as well as fresh BTF and field tables. [Analysis and CSVs](../archive/experiments/u-imports/percpu-xadd-20261011.md) retain the compressed failed and repaired logs under `results/u-percpu-xadd-20261011/`.

The [WK loader repair/CSV](../archive/experiments/u-imports/percpu-xadd-loader-20261011.md) builds/selects the committed image-source archive for L1 refresh. Four focused host tests retain canonical stock and explicit overrides while forbidding silent stock-library fallback when the L1 library is missing. The fixture-free 3fde97bea archive carries the same field-access transport already exercised in KVM. This changes loader metadata delivery, not verifier authority.

The [WK frozen-loader readback/CSV](../history/wk-runs/wk-20261011T145603Z-loader-library-readback.md) confirms the active `145603Z` loader still links that exact canonical archive: actual loader/library hashes match its saved identity/context, both lack the field-access export, and the queued matching archive has it. Host symbol inspection is not a runtime transport test; the exact archive joins the earlier U KVM control. The batch now carries an image-bound reporting limitation before verdicts finish, so its forthcoming counts cannot be described as matching-library field-authority measurement. No hot reload, new load or cache-key change occurs; the queued normal boundary remains the repair adoption point.

## Integer register spelling loses a typed instruction result, 2026-10-12

WK's [copy-hub check/CSV](../history/wk-runs/wk-hubs-20261012T084209029686Z.md)
reached the actual current-task counter increment, then rejected its missing
four-byte field authority. The emitted single-instruction operation already
returned a typed task pointer; LLVM spelled r0 as i64 followed by inttoptr, so
the write-table pass lost the destination layout. The [generic recovery and
CSV](../archive/experiments/u-imports/instruction-pointer-writers-20261012.md)
follow that lossless result using its native FUNC pointer return and matching
arguments. Other output registers, scalar results, narrowed/arithmetic values,
partial pointer fields and other address spaces remain unresolved.

This adds source destination identity only, before loading. In a same-object
KVM pair the original nofault store stop disappears (23 to 34 processed),
then its nullable fault-read argument rejects. A balanced actual-task counter
fixture independently admits at 86; missing authority or authority assigned
only to its caller still rejects at 46. All 1,024 records match separate native
Linux/private-GS execution, with the counter restored. Forty-six host controls
pass. Effective field nullability and both priority core tables are unchanged;
no annotation or original admission gain, containing WK check pending. Raw:
`results/u-instruction-writers-20261012/`. A producer's layout does not establish
pointer lifetime, destination non-nullness or any other function's write set.

The [next WK check/CSV](../history/wk-runs/wk-hubs-20261012T095558618097Z.md) contains that change with six-hub delta 0/0/0, but original assembly still lacks the emitted return description when WK extracts writes. The [source-analysis follow-up/CSV](../archive/experiments/u-imports/source-instruction-writers-20261012.md) shares the existing GS decoder and checked slot/initializer binding between analysis and lowering. Source-extracted tables now clear the actual nofault store stop; 59 host controls, unchanged paired compiler output and 1,024 fresh separate-native records pass. Missing/other-owner authority still rejects, fields remain nullable, and original admissions remain zero. Fix both the source-table and emitted-instruction stages when a typed result changes LLVM spelling; an after-lowering control alone cannot validate the earlier table.

## Optimized pointer cells, 2026-10-12

The [APIC authority repair/CSV](../archive/experiments/sc-static-calls/APIC-WRITER-AUTHORITY-20261012.md)
finds fifteen real field stores omitted when the verifier BTF removes VAR
`apic`: the existing debug fallback recognizes records but rejects pointer
cells. Complete debug pointees and native pointer wrappers recover the rows;
the old tool fails the new positive control and the final 36 host controls
pass. Forward, renamed, overlaid, external and missing-debug cases refuse.
The existing erased-address control first stopped at an obsolete diagnostic
label; its corrected expectation preserves rejection and zero authority.
An absent row is not proof that an opaque/map/helper path is forbidden:
the actual typed enforcement path must cover that access. Shared field
authority also does not prove the pointed-to object's finite identity set.
No KVM or APIC closure gain is claimed. Failed attempts, scoped bodies and
exact retired-table cache recovery: `results/sc-apic-authority-20261012T113508Z.tar.gz`.

## Fixed-memory erasure, 2026-10-12

The [fixed-memory control/CSV](../archive/experiments/sc-static-calls/FIXED-MEMORY-AUTHORITY-20261012.md)
reproduces three unsafe admissions, never executed: fixed primitive globals
write typed scalar/pointer fields without the callee's authority. Fixed size
does not preserve BTF field identity in independent byte-memory verification.
The repaired call boundary refuses that erasure even with caller authority;
the shared memory checker preserves its requested access direction. This
repairs that route only. Map/raw coverage and finite static-call key domains
remain separate APIC obligations; absence from the field table cannot yet
exclude every opaque writer.

## Scoped native extern imports, 2026-10-14

The [BusyBox binding availability/CSV](../../experiments/p-asm-files/binding-availability-20261014.md)
initially supplied an empty authority table and reached the original
`x86_pmu_disable` per-CPU stores. That negative correctly rejects and cannot
stand in for WK's compiler-derived destination contract. The existing field
tool derives the actual named function/field spans from the seven scoped
lowered modules; both arms produce the same 382 rows. With that unchanged
source authority, only the candidate clears extern placement and admits the
named body. No permissions are handwritten or imported from another global,
and the initial negative is retained. Raw commands, source writes, identical
tables and both KVM pairs: `results/p-binding-availability-20261014/`.

## Stock archive dropped authority options, 2026-10-14

The [embedded-input comparison/CSV](../../experiments/v-verifier/EMBEDDED-INPUTS-20261014.md)
initially links a diagnostic runner with stock `libbpf-current-cc0b.a`. The
prepare callback binds the correct two rows, but the compiled body rejects
its authorized store: that archive drops L1's extra load options. Reusing
WK's matching L1 archive delivers the existing table before verification.
The first loads execute no body; bound-row prints, both archive hashes and
corrected execution remain in `results/v-embedded-inputs-20261014/`. Check
the executing archive as well as the callback/header before blaming rights.

## Optimized signatures and widened stores, 2026-10-14

The [complete source-write check/CSVs](../archive/experiments/u-imports/source-write-completion-20261014/analysis.md)
finds that `__sched_fork` lacks a matching native FUNC signature while its
physical source formal still has a complete matching record. Recovering its
write destinations clears the first stop, then LLVM's two adjacent halfword
stores become one word access. Joining writer rows clears authority but the
stock BTF checker rejects the access across the `on_rq` boundary. That attempt
is withdrawn. Retaining the original scalar widths admits the body with
37 processed instructions; padding in `mm_init` remains refused. The
[memory model](../history/idioms/memory-model.md) holds the rule. Raw before,
source-layout, widened-span and final receipts remain compressed under
`results/u-source-write-completion-20261014/`; no budget or verifier semantics
change.

The [WK readback of RT’s complete scheduler table/CSVs](../history/wk-runs/wk-runtime-progress-20261015/rt-publication-progress.md) exposes a separate pre-verifier transport bound. Recovering all768 source array writes raises the exact component table to842 records; the existing one-page L1 load interface accepts256 sixteen-byte records and returns E2BIG before instruction verification. The prior132 selected/14 support completed checks are a refused prefix, not object admission. Preserve the full per-function authority table while repairing representation/transport; dropping records, unioning authority or raising an instruction budget does not establish safe delivery. Committed472a0707a primary KVM evidence is under results/rt-scheduler-publication-20261015-02/; WK’s compressed fixed-source readback is under results/wk-sched-compiler-refresh-20261015T113914Z/sched/runtime-publication-readback/.

The [RT transport repair/CSVs](../../experiments/rt-live/transport-analysis.md)
removes that allocation cap in L1 with overflow-checked sizing. Twelve KVM
controls reach the actual syscall:257/842 unused records load; an invalid final
record, unreadable memory and missing permission still refuse. Their two-insn
program never runs or writes fields. The initial attempt linked older libbpf
against newer load-option headers; userspace rejected its nonzero option tail,
so those negative rows have no kernel-check credit. The corrected raw-syscall
controls and same-binary old-image comparison isolate metadata delivery. The
complete scheduler table still requires source re-emission against the rebuilt
native per-CPU layout; no subset or source execution is credited. Instruction
and state budgets, field ownership and stored-value checks remain unchanged.

The [October15 selected-destination repair/CSV](../archive/experiments/u-imports/scheduler-write-regressions-20261015/analysis.md) finds a source store hidden behind pointer selections between two runqueue arguments. Collecting every resolved alternative adds its function-owned field declaration and admits double_rq_lock; unresolved/NULL/cyclic alternatives refuse. The all-writer path stays unchanged, with48 exact scalar/pointer/nullability comparisons across eight real inputs. Applying the existing nominal global rule also recovers calc_global_load_tick. The complete768-row wait_bit_init table instead gets E2BIG before verification and receives no class-removal/admission credit. All16 loads consume unchanged objects; field-table construction alone is not evidence that the kernel accepted it.

The [RT transport continuation and WK readback/CSVs](../history/wk-runs/wk-runtime-progress-20261015/rt-transport-progress.md) supersedes the one-page stop on kernel05b8a1dbb:12 corrected KVM controls accept842 unused declarations while bad final records/copies still reject. This is metadata delivery, not source-write permission or scheduler admission. Rebuilding changes the real per-CPU root159104→159040bytes; complete storage relocation correctly refuses without a partial prefix. Re-emit typed globals/per-CPU coordinates and every exact source write against the new image; symbolic instruction-ID relocation alone cannot transfer storage authority. Raw primary results/rt-scheduler-transport-20261015-03/ and WK fixed-source extraction under results/wk-sched-compiler-refresh-20261015T123955Z/sched/runtime-transport-readback/ retain this distinction.

The [whole scheduler re-emission/CSVs](../../experiments/rt-live/reemit-analysis.md)
keeps all 842 declarations after the transport repair. Native per-CPU allocation
coordinates and their source-authority offsets resolve together against the
rebuilt image. A scalar wrapper shared by many globals initially refused because
one unrelated sibling disappeared; all surviving allocations select one equal
wrapper, while actual used globals still require individual symbol bindings.
The removed-sibling control passes alongside ambiguity/contract/layout refusals.
Complete KVM loading checks all 135 selected originals, including wait_bit_init,
with 15,517 processed instructions under the unchanged million-instruction
budget. No declaration or earlier checked prefix substitutes for whole-set
admission; this load-only success still supplies no native-entry input,
execution-context, quiescence or differential proof.


The October15 [shared scheduler cost fixture](../experiments/proto/archive/performance/sched-linked-body-cost/analysis.md) initially adds only native diagnostic callers but reapplies global-storage normalization to RT's retained BTF. calc_load_tasks changes from nominal atomic_long_t31945 to underlying record228, so the unchanged842-row authority table correctly refuses its write at2,002 processed. This derivative needs no new exported BTF interface: preserving the original2,599,655 BTF bytes allows the exact complete ELF/table to load normally. Do not repair image/type drift by removing or widening a writer declaration. The failed image/guest and full positive named logs remain under results/proto-sched-linked-body-cost-20261015-01/.

The [scalar-array source-write group/CSVs](../archive/experiments/u-imports/scalar-array-writers-20261015/analysis.md) recovers one original eight-byte buffer store across scalar array elements without widening struct fields or changing instruction widths. Exact pre-load destination authority advances preempt_model_str from instruction6 to a native seq_buf argument rejection at34; all nine BusyBox writer stops and three paired admissions remain unchanged in17 KVM loads. Such an authority declaration proves only the named destination span. Scalar/pointer/nullability facts remain identical, and the later native argument contract remains a separate obligation.

The [common-union destination check/CSVs](../archive/experiments/u-imports/union-scalar-writers-20261015/analysis.md) identifies an exact scalar window in every complete alternative without requiring unrelated fields to be pointer-free. A pointer overlap, padding or short alternative still refuses. The nine-function group advances lru_add from missing authority at12 to pointer-bit-operation rejection at33; eight stops and three paired admissions remain unchanged in17 KVM loads. Extra rows for folio_add_new_anon_rmap do not authorize its generated func#3. Source destination metadata supplies no active-member, stored-value or pointer-lifetime fact.

The [current scheduler write-table replay/CSVs](../archive/experiments/u-imports/current-storage-writers-20261015/analysis.md) catches an older retained field-tool that omitted the already-landed scalar-array span. WK's current tool adds precisely the original eight-byte buffer write, advancing one of three observed authority cases without a new admission or lost control. Regenerate declarations from both original and actual final operations: the initial original-only supplementation missed calc_global_load_tick's lowered atomic add. The corrected twelve KVM loads admit it in both arms, so no new gain is assigned to that preparation repair. Keep the real inside free_asym_cap_entry body and its declarations; source unknown pointers at offsets40/32 still authorize nothing.

The October15 [WK terminal-authority preparation/CSVs](../history/wk-runs/wk-terminal-authority-preparation-20261015/analysis.md) repairs a different omission: the prepared whole-source table misses an atomic-long destination exposed in actual terminal IR. Existing compiler analysis adds one matching-image row; the unchanged old calc object admits while the unknown asym pointer write still rejects. Retain original source declarations and supplement real terminal roots before loading, excluding unrelocated private helper names. Preserve original row bytes/order so unrelated per-object verdict keys stay valid; the actual cold/warm/one-changed-unit control records three executions/three reuses. The newer module calc stops earlier in per-CPU input transport, so the later declaration repair gets no immediate current-frontier admission credit.

The [linked initializer timing prototype](../experiments/proto/archive/performance/sched-initializer-loop-cost/analysis.md) exposes the ownership change made by ordinary inlining: `init_dl_rq` now contains its bandwidth callee’s three scalar stores. Its old356-row table correctly refuses type60095/off96/size8 at12,155 processed. Derive the final parent’s actual writes before loading, retain every earlier prepared source row, and add exactly offsets80/88/96, each8 B;359 rows admit normally. The independently exported callee keeps its own declarations. Do not transfer every field of a type or treat a source destination declaration as a stored-value/lifetime proof. The verifier and all budgets remain unchanged; inlining provides no reliable timing gain here.

The [linked-write regression check/CSVs](../archive/experiments/u-imports/linked-write-authority-20261016/analysis.md) reproduces all12 current U BusyBox regressions: provider linking inlines unlock byte stores after terminal-unit analysis, changing the writing function. Analyze the actual llc input before load and preserve prepared effects; retain final tables with their own objects, including cached preparations, instead of merging same-spelled private helpers across units. A physically unchanged source formal can still describe its complete storage after another argument is packed, without promoting trust, non-nullness, lifetime or stored-value facts. The same12 objects reject with the old table and load with the combined tables in24 real KVM loads: advanced12, admitted12, lost0; no entry execution or cost claim. The broad field fixture initially failed in both tool arms because it omitted an already-landed scalar-array span; update that exact expectation, retain the raw failure and rerun both arms.

The [cross-branch bitfield comparison/CSVs](../archive/experiments/u-imports/bitfield-flow-authority-20261016/analysis.md) finds two exact source writes omitted because their preserved storage loads precede a branch. Require the same SSA storage value along every incoming path, refusing possible writes, conflicting loads and unresolved cycles; the existing complete-bitfield mask checks remain. All four scheduler authority failures are checked together with identical objects: advanced2, own bodies admitted1, complete objects loaded0, lost0. The admitted deadline body still has a rejected real trace helper, and detach_task reaches an untrusted argument. Exact destination metadata grants no trust or stored-value/lifetime proof;115 host checks pass.

The [source pointer induction comparison/CSVs](../archive/experiments/u-imports/loaded-induction-fields-20261016/analysis.md)
finds a second loss after explicit RCU scopes expose field checks: recursively
rejecting cyclic pointer PHIs drops finite list-head/native-node coordinates.
Resolve all alternatives through actual source seeds and native pointer fields;
reject address-only cycles and unknown cells. This restores37 declarations
across11 functions and advances four to a different-pointer-at-same-store
refusal, with no admissions or losses. Scalar/pointer/nullability facts stay
exact. Destination enumeration is never a lifetime or all-writer proof.


The [independent WK induction readback/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/induction-readback.md) matches all46 named KVM checks and184 exact field/fact tables. Four source stores pass the earlier missing-authority check yet reject a later path at the same PCs53/53/63/118:the destination can be a list_head or an embedded enclosing-object pointer. An unchanged first-stop instruction does not establish unchanged proof progress;retain the actual cause and both paths. The37 added rows belong to11 original-unit graphs and include repeated helper declarations,so they are not37 globally unique fields or37 function gains. These four overlap the preceding RCU rule's six advanced originals,with0 admissions/links.

The [October17 copied-representation check/CSVs](../archive/experiments/u-imports/bulk-write-authority-20261017/analysis.md)
recovers exact source copy bytes and an integer store containing a full scalar
tail plus padding. Every added row has an original operation/span witness.
Passing source authority still exposes the separate BTF member-width refusal
at the same instruction; this is phase progress, not admission. Do not delete
observable copied padding or treat a destination declaration as a value or
lifetime proof. Same-object pairs isolate this metadata change even when a
reference replay has a different diagnostic entry.


The [RT lowered-bit recovery](../../experiments/rt-live/bit-writer-analysis.md) finds the same omission after assembly has already been lowered:the fixed locked BTS/BTR descriptor still names its selected word,but the three-operand atomic footprint reader ignores it. Recovering that exact destination before load admits the unchanged tty_unthrottle object and grows the joint cohort2,517→2,518. Destination-only pointer-slot rows remain distinct from ordinary scalar writer facts and the verifier's actual stored-value/type/lifetime checks. Separate TCIFLUSH syscall callers observe the entry;stty and TCSETSF zero-hit routes remain zero rather than being inferred from shared terminal code.

The [October18 local-atomic authority replay](../experiments/wk-whole-kernel/local-atomic-authority/analysis.md) starts from two real perf_event.count regressions at type66497/off176/size8. Source lowering preserves local-add/cmpxchg as existing KOperations,but the field analyzer recognized only other atomic descriptors. Derive exact write destinations from the actual native prototype,payload and writable operand;append only the current function's rows before loading. Six rows in three roots are candidates,not admission evidence. Original bytecode,typed-object requirements,stored-value/lifetime checks and budgets remain unchanged;all26 saved authority failures and three controls are paired for KVM. Forty descriptor and44 source-write host controls pass.

The [later WK atomic application](../experiments/wk-whole-kernel/local-atomic-followup/analysis.md) tests all21 subsequent field-authority refusals plus3controls with the retained analyzer and byte-identical load objects. Six source destinations give3own/full admissions,including both later clock-event losses;rb_commit only advances from missing authority atPC13 to a non-writable destination atPC162. Forty-four P9 verdicts reuse and4changed loads execute in one KVM boot. Exact writer permission remains separate from a writable destination;do not widen it to turn the advanced rejection into an admission. The shared entry path subsequently links perf_swevent_event in3actual checked arms,with0observed calls;the two clock-event functions already belong to RT's scoped union.


October19 [coalesced source-store repair/CSVs](../experiments/p-asm-files/entry-record-callers-20261019/analysis.md): the native frontend has already merged callback_ret_range scalar fields before width retention runs. Preserve future widths and split existing non-atomic/non-volatile integer stores only when every written byte has a matched scalar field. Keep writer metadata andendian order;pointer,padding,bitfield andunknown spans refuse. Matched12-name KVM advances init_func_state past offset1248/8 to a later writer check,admissions3→3;196,608 full-record family pairs match. Extra destination permission alone would not prove a legal crossed-field access.

The [verified file-policy trial/CSV](../archive/experiments/rt-linking/verified-fields-20261024/analysis.md) exposes another incomplete load path: a live typed file alone leaves stores read-only, and iterator loads originally reject component metadata. Consume U’s original effects, resolve exact direct scalar fields through native BTF, and bind declarations to final func_info indices after libbpf preparation and before load. The iterator transport now carries the existing non-sleepable L1 interface. Missing or wrong function/type/offset/width permissions still refuse; a source store17 still exceeds range0 before load. Both changed methods execute as verified BPF with measured application benefit and whole-view fault revocation. This supplies no general proof for partial stateful guard exits or protected admission.
