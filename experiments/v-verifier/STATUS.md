# Verifier rejection lane, 2026-10-06

## Whole-image type rules, 2026-10-07

[Full-barrier rollout](WHOLE-IMAGE.md): all 20,965 IR bodies processed;
374 barriers in 223 functions lowered, with one private scratch word per
function. The representative Linux differential passes 2,048 paired KVM
cases, zero differences. Admission gain awaits WK's full-run comparison;
no whole-image admission increase is claimed yet. Earlier closure reports
below record historical results.

## Current type-lane work, 2026-10-07

The [full-window adjusted-view bound fix](TYPE-CLOSURE-DYNPTR-ACCESS.md)
is complete: 2,048 paired KVM cases, zero differences, unchanged stock
rules and limits. The [full-barrier compiler lowering](TYPE-CLOSURE-RCU-FENCES.md)
admits the original named segmented-list constructor and ordered count update:
2,048 paired KVM cases, zero differences, exact-object canonical admission
and an unchanged source/body/execution join. Confirmed V totals are now
**25 accepted/running functions, eight traced, 44,096 paired cases**.

The [RCU callback-list prerequisite](TYPE-CLOSURE-RCU-CALLBACK-LISTS.md)
admits the complete four-source-body group after ordinary inlining and
runs 2,048 additional diagnostic KVM pairs with zero differences. Its
exports construct their own pointer fields. The unchanged coverage join
excludes its inlined roots, so confirmed totals stay unchanged. This is
private callback-list data, with no read-side protection or grace period.

The requested [RCU read-side](TYPE-CLOSURE-RCU-READ-SIDE.md) and
[user-memory transfer](TYPE-CLOSURE-USER-MEMORY.md) pilots remain incomplete.
Seven read-side assembly sites require current-CPU state, real scheduler
callees and trap handling; eleven user-transfer sites still require runtime
address limits, access state, fault accesses/fixups and copy alternatives.
The smaller SRCU enter/exit selection has no scheduler dependency. Its full
barriers now lower, leaving two GS-relative increments and genuine per-CPU
owner/runtime context as blockers. Its source input-construction audit also
retains the static domain's timer callback; the conservative dynamic-constructor
expansion reaches 5,065 definitions and unresolved indirect calls. This inventory
is not a completed owner closure. Ordered callback counts do not establish
read-side protection.
Neither requested pilot has stock admission or paired KVM execution.
The [assembly dependency repair](TYPE-CLOSURE-ASSEMBLY-DEPS.md) now discovers
machine callees before LLVM extraction and retains literal callees through
native optimization. The ordered-counter regression passes 2,048 repeated
KVM pairs and exact-object canonical admission; totals remain unchanged.
The [nested assembly-call lowering](TYPE-CLOSURE-RCU-CALLS.md) retains calls
to source-supplied nullary void C bodies and invalidates caller-saved state.
Its compiler fixture passes 100,000 host and 2,048 separate-guest KVM pairs,
zero differences, under unchanged stock rules. The first original RCU thunk
retry reached an unbound direction-flag failure; no Linux pilot coverage was added.
The [source direction-flag analysis](TYPE-CLOSURE-RCU-DF.md) now compiles
the thunk for the two selected C callers, preserving its scheduler call.
Twenty-eight compiler controls and 2,048 compiler-fixture KVM pairs pass with
zero differences. Whole-source selection gets past the thunk and stops at
unresolved `__top_init_kernel_stack` storage. Current-CPU and scheduler
context remain open; neither requested Linux pilot is complete. Totals stay
unchanged.
The [linker-storage prerequisite](TYPE-CLOSURE-RCU-STORAGE.md) retains the
original zero-filled reservation and its stack-frame view. Whole-source
selection gets past `__top_init_kernel_stack` and stops at `init_top_pgt`.
Stronger stack alignment and current-CPU/scheduler context remain unresolved.
Nine compiler controls, 10,000 host comparisons and 2,048 compiler-fixture
KVM pairs pass, zero differences. No Linux function or pilot coverage is added.
The [continued RCU dependency scan](TYPE-CLOSURE-RCU-DEPENDENCIES.md) reports
the known failures after the first missing storage definition: 5,067 defined
functions, fifty missing storage definitions and 1,052 unresolved indirect
sites. The two-body SRCU pair still lacks an owner; retaining its real owner
expands the conservative inventory to thousands of dependencies. Failed scans
emit no closure or selection; successful extraction remains byte-identical.
This adds compiler diagnostics, zero Linux admissions and zero KVM cases.
Earlier sections record totals at their respective completed steps.


## End state: source-created pointer-union descriptors (2026-10-07)

The original `bpf_dynptr_init`, `bpf_dynptr_set_rdonly`, `bpf_dynptr_adjust`
and `bpf_dynptr_data` closures admit/run in four-vCPU KVM: **2,048 paired
returns and forty-word states, zero differences** against separate native
source execution. Source exports construct the active LOCAL pointer
alternative, flags and bounds. The unchanged checker joins exact-object
canonical admission with all six loaded bodies and actual execution.
[Proof, identities, raw failure and evidence](TYPE-CLOSURE-DYNPTR.md).

The full-width backing pointer remains usable through its source union
field and integer-shaped wrapper ABI. The admitted fixture observes
returned views by identity and reads the unchanged backing pointer, with
131,072 paired backing-byte observations. The returned-view dereference
control still rejects: an upper-half 32-bit stack reload loses its offset
bound. This limitation is retained, not claimed fixed. Other alternatives,
resource lifetime and independent public exports remain open.

**V totals: 23 confirmed accepted/running configured-image functions, eight
traced, 40,000 paired cases.** Four exports are new to V's type ledger;
the constructor and read-only setter were already proved by U, so only two
are new across lanes before M2 deduplication. Successful program classes
(a)/(b)/(c): **0/0/0**; one composed returned-access control: **0/1/0**.
No rollout, cohort recount or all-eBPF boot is claimed.

| Type idiom | Design written | Confirmed pilot functions | Admitted/running |
| --- | --- | --- | ---: |
| Lists/container/record | Yes | Two VMA/list predicates, two container rotations, record iterator | 5/5 |
| Per-CPU, explicit-index subset | Yes | `arch_set_cpu_capacity`, `arch_scale_cpu_capacity` | 2/2 |
| RCU | Yes | No completed closure | 0/0 |
| User copies | Yes | No completed closure | 0/0 |
| Tagged pointers | Yes | `folio_mapping`, `folio_anon_vma`, `page_address_in_vma` | 3/3 |
| Unions/bitfields | Yes | Prior nine functions plus four descriptor exports | 13/13 |

The two postorder algorithms and inlined kset constructor retain their
five diagnostic selections, 3,584 paired cases and zero confirmed coverage.
Earlier sections record counts at their respective completed steps.

## End state: byte updates and source-created lists (2026-10-07)

The original `alps_decode_buttons_v3` and `kset_init` closures admit/run in
four-vCPU KVM: **5,376 paired returns and forty-word states, zero differences**.
ALPS includes 256 overlapping packet/output inputs and retains all six
source rereads and stores. Kset's export constructs its own two lists in
the allocating frame after ordinary LLVM inlining; the named-callee control
retains its stock cross-frame pointer-store rejection. Final IR retains live
byte/pointer observations. Both exact objects pass canonical stock admission.
[Proof, controls, census and evidence](TYPE-CLOSURE-BITFIELD-UPDATES.md).

ALPS passes the unchanged source/body/execution join and adds one confirmed
configured-image function. The inlined constructor stays diagnostic. Neither
is in the BusyBox trace. **V totals: 19 confirmed accepted/running functions,
eight traced, 37,952 paired cases.** The earlier 4,096-case ALPS selection is
retained as a disjoint baseline and counted through the expanded selection
once. Selected final program classes (a)/(b)/(c): **0/0/0**; one composed
control program: **0/1/0**. The optional read-only C++ storage scan finds
596 bitfield-containing store sites in 297 configured functions; it adds no
admission claim or broad rollout.

| Type idiom | Design written | Confirmed pilot functions | Admitted/running |
| --- | --- | --- | ---: |
| Lists/container/record | Yes | Two VMA/list predicates, two container rotations, record iterator | 5/5 |
| Per-CPU, explicit-index subset | Yes | `arch_set_cpu_capacity`, `arch_scale_cpu_capacity` | 2/2 |
| RCU | Yes | No completed closure | 0/0 |
| User copies | Yes | No completed closure | 0/0 |
| Tagged pointers | Yes | `folio_mapping`, `folio_anon_vma`, `page_address_in_vma` | 3/3 |
| Unions/bitfields | Yes | Prior eight source functions plus `alps_decode_buttons_v3` | 9/9 |

Additional diagnostic algorithms: two postorder tree algorithms and the kset
constructor. Their five successful selections total 3,584 paired cases and
add zero confirmed coverage. Current-CPU/RCU/user-fault contracts, shared
updates, general pointer unions and public constructors remain unproven.
No cohort recount or all-eBPF boot is claimed. Earlier sections record the
counts at their respective completed steps.

## End state: sibling descent and live word observations (2026-10-07)

The complete original `rb_first_postorder` and `rb_next_postorder` algorithms
now admit/run on four banks of private tree inputs: **2,048 paired returns
and forty-word states, zero differences**, in separate four-vCPU KVM guests.
The successor reaches the deepest sibling node through both left and right
paths. Both exact objects also pass canonical stock admission. Four volatile
full-word equality observations survive in each final IR; all **8,192
executed flags** equal one. Earlier readonly flags were optimized constants;
their archived comparisons remain logical states rather than independent
byte observations. [Proof, controls and results](TYPE-CLOSURE-TREE-TOPOLOGIES.md).

C++ recognizes a pure Boolean LLVM condition marker and actual private-RAM
volatile observations without changing their instructions. Unknown calls,
address-carrying markers, public/atomic observations and volatile decoders
remain excluded. Three supported host forms, eighteen exclusions, source
store/read preservation and idempotence pass. A read-only LLVM regression
rejects the earlier constant-flag fixture and finds four actual observations
in each final IR.

The checker is unchanged by V; the default coverage joins reject these
inlined roots without a replay. **Confirmed V coverage stays at 18 accepted/
running configured-image functions, eight traced and 33,600 paired cases.**
The four successful recorded tree selections across two algorithms total
2,560 diagnostic pairs. Selected final classes (a)/(b)/(c): **0/0/0**;
two recorded failed controls: **0/2/0**. All six designs are written;
confirmed per-idiom counts remain the table below. No rollout, cohort
recount, shared lifetime proof or all-eBPF boot is claimed.

## End state: private encoded-parent relation (2026-10-07)

The complete original `rb_next_postorder` algorithm now admits/runs inside its
owning compiled fixture: **256 paired returns and forty-word states, zero
differences** in separate four-vCPU KVM guests. The exact object also passes
canonical stock admission. A generic C++ rule proves all private encoded-word
producers and carries their actual bases as compiler temporaries; each original
word store, field and layout remains. Unknown calls, escapes, partial/atomic/
volatile writes and missing initialization are excluded. Host diagnostics
compare 3,072 observations, with fourteen excluded controls and idempotence.
[Proof, pilots and limits](TYPE-CLOSURE-PRIVATE-PARENTS.md).

The unchanged checker excludes this inlined root. Together with the earlier
first-node pilot, **two complete tree algorithms now admit/run on 512
diagnostic inputs**. Confirmed V coverage remains **18 accepted/running
configured-image functions, eight traced and 33,600 paired cases**. Selected
final closure classes (a)/(b)/(c): **0/0/0**; prior successor control: **0/1/0**.
All six designs are written, with confirmed per-idiom counts in the table
below. No rollout, full-cohort recount or all-eBPF boot is claimed.

## End state: postorder inlining diagnostic (2026-10-07)

Ordinary LLVM inlining admits the complete original `rb_first_postorder`
algorithm inside its owning eBPF fixture. Separate four-vCPU KVM runs match
all **256 returns and forty-word states**, and the byte-identical object
passes stock admission on the canonical image. C++ conservatively carries
source builtin restrictions into fixture optimizer context; source loads,
branches and backedges remain. The inlined successor still rejects its
parent/color mask. [Report](TYPE-CLOSURE-TREE-INLINING.md).

The unchanged M2 checker rejects the positive pilot's coverage join because
its measured source root is inlined. **Confirmed V totals stay at 18
accepted/running configured-image functions, eight traced and 33,600 paired
cases.** This diagnostic contributes no headline count or broad rollout.
For the two inlining pilots, one closure algorithm is admitted/running and
one is rejected; classes (a)/(b)/(c): **0/1/0**. RCU and user-copy complete
closures remain unproved. All six type designs are written; the confirmed
per-idiom counts remain the table below.

## End state: CPU-instance update/query (2026-10-07)

The complete original `arch_set_cpu_capacity` and `arch_scale_cpu_capacity`
closures are now admitted together: **one new configured-image source
function, 2,048 paired inputs and forty-word states, zero differences**.
Each input calls both exports; the source setter produces both selected
fields and the source getter reads the result. Eight whole source-BTF objects
retain their untouched fields and instances. Two separate four-vCPU KVM guests
complete; exact-object canonical admission retains all three bodies and M2's
source/body/execution join succeeds. [Report](TYPE-CLOSURE-PERCPU-UPDATE.md).

The generic C++ slot rule now admits bounded stores into distinct actual
owned objects and can preserve slot facts across that defined leaf call.
Unknown effects, unbounded offsets, atomic writes and slot escapes remain
excluded. The original five-/one-argument source ABIs, divisions, branches,
volatile stores/loads and order remain. Host diagnostics compare 4,608
observations with fourteen excluded controls, zero differences and idempotence.
The final bounded compiler re-emits the byte-identical executed object and
the prior read-only query object. Current-CPU state, migration, allocation,
concurrent publication and public writer contracts remain unfinished.

| Type idiom | Design written | Pilot source functions | Admitted/running |
| --- | --- | --- | ---: |
| Lists/container/record | Yes | VMA/list predicates, two container rotations, record iterator | 5/5 |
| Per-CPU, scoped explicit indices | Yes | `arch_set_cpu_capacity`, `arch_scale_cpu_capacity` | 2/2 |
| RCU | Yes | No completed closure | 0/0 |
| User copies | Yes | No completed closure | 0/0 |
| Tagged pointers | Yes | `folio_mapping`, `folio_anon_vma`, `page_address_in_vma` | 3/3 |
| Unions/bitfields; flag/callable predicates | Yes | VMA flags/writeback predicates, event fields, dentry bitfields | 8/8 |

**End counts: 18 distinct V accepted/running configured-image functions,
eight BusyBox-traced functions, 33,600 paired cases. Final selected closure
classes (a)/(b)/(c): 0/0/0; baseline composed-object classes: 1/0/0.**
The getter is counted once. This adds zero traced coverage and no full-cohort
recount or all-eBPF boot. Earlier failed and superseded pilots remain excluded.

## End state: explicit CPU-instance capacity (2026-10-07)

The complete original `arch_scale_cpu_capacity` leaf passes in a closed
explicit-index context: **one new admitted/running configured-image source
function, 2,048 paired returns and forty-word states, zero differences**.
Both execution guests have four vCPUs; the exact object passes canonical
stock admission with both bodies retained, and M2's evidence join succeeds.
[Report and source-layout correction](TYPE-CLOSURE-PERCPU-CAPACITY.md).

An opt-in generic C++ rule carries an actual initialized pointer-slot
capability and a fully initialized affine offset table. Every closed caller
must establish all cell values and a valid index; unknown writers, aliases,
escapes and missing initialization remain excluded. The original volatile
key/payload loads, branch, source ABI and full return remain. Host diagnostics
compare 3,328 observations and ten excluded controls, zero differences.
Self-stored address escapes and narrow signed indices are excluded;
the final compiler re-emits the
byte-identical object admitted and exercised in KVM.

The final driver owns eight whole 16-byte source-BTF objects, both fields
and the proper stride. Earlier scalar-field-only runs are superseded
and excluded from the totals. The related source setter is not admitted;
its two-field writes require a separate closure. Current-CPU/GS contexts,
migration, `MEM_PERCPU` production, live Linux storage, shared publication
and independent public contracts remain unproved. This adds zero traced
coverage; RCU and user-copy still have no completed closure pilot.

| Type idiom | Design written | Admitted source functions | Running |
| --- | --- | ---: | ---: |
| Lists/container/record | Yes | 5 | 5 |
| Per-CPU, scoped explicit-index reads | Yes | 1 | 1 |
| RCU | Yes | 0 | 0 |
| User copies | Yes | 0 | 0 |
| Tagged pointers | Yes | 3 | 3 |
| Unions/bitfields; flag/callable predicates | Yes | 8 | 8 |

**End counts: 17 distinct V accepted/running configured-image functions,
eight BusyBox-traced functions, 31,552 paired cases. Final selected closure
classes (a)/(b)/(c): 0/0/0; corrected whole-object baseline: 1/0/0.**
Superseded scalar-view diagnostics are excluded. Earlier failed pilots
remain; no full cohort recount or all-eBPF boot is claimed.


## End state: head-page decoded mapping (2026-10-07)

The complete original `page_address_in_vma` body now passes in a private
head-page caller context: **one new admitted/running configured-image source
function, 2,048 paired returns and forty-word states, zero differences**,
including 36 successful address results. Both execution guests use four
vCPUs; exact-object canonical stock admission retains all four bodies and
M2's source/BTF/body/execution join succeeds.
[Report and raw failures](TYPE-CLOSURE-PAGE-ADDRESS.md).

C++ rules recover nested scalar masks from one private reaching store,
preserve identical pointer arguments with a real reduced debug/BTF ABI,
and retain the actual aligned base under the source's exact tag selection.
The encoded field, source condition, NULL alternative and complete address
result remain. A higher-offset control cannot receive the base capability.
Final host regressions compare 1,524 tag/base and 3,072 ABI observations;
they are compiler diagnostics, not additional KVM pilots.

The source is outside the BusyBox trace. Its fixture covers ordinary owned
anonymous root identities and the head page; file-backed success, tail-page
arguments, independent public decoding, reference/RCU protocols and concurrent
MM lifetime remain open. The source audit also finds assembly-free explicit
CPU-index leaves, but their instance producer contract is still unproved.

| Type idiom | Design written | Admitted source functions | Running |
| --- | --- | ---: | ---: |
| Lists/container/record | Yes | 5 | 5 |
| Per-CPU | Yes | 0 | 0 |
| RCU | Yes | 0 | 0 |
| User copies | Yes | 0 | 0 |
| Tagged pointers | Yes | 3 | 3 |
| Unions/bitfields; flag/callable predicates | Yes | 8 | 8 |

**End counts: 16 distinct V configured-image accepted/running functions,
eight BusyBox-traced functions, 29,504 paired cases. Final selected closure
classes (a)/(b)/(c): 0/0/0; two executed rejection contexts: 0/2/0.**
Pre-KVM compiler failures have no load class. Previous tree failures remain;
no full cohort recount or all-eBPF boot is claimed.

## End state: VMA flag unions and callable identities (2026-10-07)

The complete `vma_wants_writenotify` / `vma_needs_dirty_tracking` closure,
including original `vma_fs_can_writeback`, now passes: **three new source
functions admitted/running, 4,096 paired returns and forty-word post-states,
zero differences**. Both execution guests use four vCPUs; the exact object
also passes canonical stock admission with all six BTF bodies retained.
The source/body/execution join succeeds. [Report](TYPE-CLOSURE-VMA-NOTIFY.md).

A generic C++ MC repair retains the private-address fact across its own
emitted volatile load/stores. Consecutive source private bit updates now
lower without manufacturing a pointer kind or weakening capture checks for
real escapes. The host suite passes 24,192 word-array comparisons; seven
shared/escape/alignment/LOCK/original-volatile controls remain rejected.
Source storage definitions are retained by LLVM extraction instead of being
misreported as external declarations. No generator, native import or rollout
is introduced.

The fixture constructs whole VMA/ops objects, the actual flag union and a
real compiled callback identity. It separately invokes that export; Linux
source only tests its presence. The file is readonly with NULL mapping:
this does not prove inode writeback, indirect faults, concurrent MM lifetime
or independent public exports.

| Type idiom | Design written | Admitted source functions | Running |
| --- | --- | ---: | ---: |
| Lists/container/record | Yes | 5 | 5 |
| Per-CPU | Yes | 0 | 0 |
| RCU | Yes | 0 | 0 |
| User copies | Yes | 0 | 0 |
| Tagged pointers | Yes | 2 | 2 |
| Unions/bitfields; flag/callable predicates | Yes | 8 | 8 |

**End counts: 15 distinct V configured-image accepted/running functions,
eight BusyBox-traced functions, 27,456 paired cases. New selected closure
classes (a)/(b)/(c): 0/0/0.** Previous tree classes remain 0/2/0; no full
cohort recount or all-eBPF boot is claimed. Compressed source/execution,
canonical admission, host regressions and failed build controls are cited
in the report.


## End state: postorder tree contracts (2026-10-07)

Two complete original-source tree closures compile but remain **0 admitted /
0 running**; [report](TYPE-CLOSURE-TREES.md). A generic opt-in C++ rule
preserves integer-stored aligned pointer/tag encodings, reaching the source
first-node traversal without pointer OR. The source returns a caller-owned
stack pointer, which stock verification rejects. A return-slot ABI also
rejects a pointer spill into the caller frame and has been removed from the
product path. Host equality is not its admission proof.

Separate native four-vCPU KVM oracles complete 256 cases per selected root.
The successor's original parent/color decoder remains intact; a failed
reporting-mask control is distinguished from the source failure. Raw final
outcomes and all controls are compressed in
`results/v-tree-contracts-2d3e88d-20261007.tar.gz`. The source algorithms,
whole closures, verifier and budgets are unchanged; no rollout occurred.

**End counts: zero new accepted/running; 12 distinct V configured-image
accepted/running, seven BusyBox-traced functions and 23,360 paired cases
remain last verified. Selected-tree classes (a)/(b)/(c): 0/2/0.** The
pointer-operation and call restrictions are not evidence that a BTF
annotation could repair either closure. All six designs remain written;
lists/container/record 5/5, tags 2/2 and unions/bitfields 5/5 admitted/running;
per-CPU, RCU and user copies 0/0. No full-cohort recount or eBPF boot is claimed.


## End state: open type producer contracts (2026-10-07)

Refined the per-CPU, RCU and user-copy designs against pinned source/BTF and
stock contracts; [audit report](TYPE-CONTRACT-AUDIT.md). Eight candidates
were examined without rollout. A read-only C++ LLVM/libbpf audit corrects
an observed function-extraction error: the original per-CPU/global storage
definitions exist, although the function-only projection discarded them.
The regression includes that control and passes.

`irq_fpu_usable` and `rcu_is_cpu_rrupt_from_idle` retain their two defined
storage objects and pass IR dependency selection; both stop at GS-relative
MC lowering. `get_task_cred` and `_copy_from_user` contain assembly calls
absent from the IR direct-call graph. User-access alternatives, faulting loads
and fixups remain unlowered. The designs now distinguish selected per-CPU
slots from pointee capabilities, special verifier RCU scopes from ordinary
compiled calls, and Linux partial-copy results from helper whole-buffer zeroing.

**End counts: zero new accepted/running; 12 distinct V configured-image
accepted/running functions, seven BusyBox-traced functions and 23,360 paired
cases remain the last KVM result.** Per-CPU, RCU and user-copy still have
**0 admitted / 0 running**. This host audit makes no stock-load attempt or
KVM execution claim; classes (a)/(b)/(c) are **not remeasured**, with the
previous two record roots last measured **0/1/0**. All six type designs remain
written in end-state form. Compressed raw source measurements and failures:
`results/v-type-contract-audit-2d3e88d-20261007.tar.gz`.

## End state: bounded record lookup/copy (2026-10-07)

`rb_iter_head_event` now passes with its original `rb_event_length` callee:
**one new configured-image function admitted/running, 1,024 paired returns
and forty-word post-states, zero differences**. Exact-object four-vCPU
canonical stock admission retains all four compiled bodies; the pinned-raw-BTF
source/body/execution join succeeds. Two separate four-vCPU execution guests
supply the native source oracle and eBPF driver. [Report](TYPE-CLOSURE-RECORDS.md).

The caller owns a real initialized 96-byte source tail and persistent 64-byte
output. Original source checks and three compiler memory barriers remain.
The C++ LLVM prototype expands dynamic nonvolatile memcpy into a visible byte
loop; it adds no cap or admission check. Stock verification processes 1,334
instructions and 40 total/peak states, with unchanged limits. Smaller 64-byte
backing remains a rejected control. Live publication, reclamation, independent
public exports and general linked-list traversal are outside coverage.

`rb_validate_buffer` compiles with its whole decoder closure but rejects at
cursor alignment: **0 admitted / 0 running**, 1,024 native cases, no paired
execution. This is class (b), a source range/alignment obligation. Host original
versus lowered iterator diagnostics match 1,024 cases; the assembly regression
matches 12,096 bit-update pairs with four unsupported controls rejected.

| Type idiom | Design written | Completed configured-image pilots | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Lists/container-of; bounded record lookup/copy | Yes | Two predicates, two augmentation callbacks, one record iterator | 5 | 5 |
| Per-CPU | Yes | None completed | 0 | 0 |
| RCU | Yes | None completed | 0 | 0 |
| User copies | Yes | None completed | 0 | 0 |
| Tagged pointers | Yes | Two private mapping readers | 2 | 2 |
| Unions/bitfields | Yes | Two integer-union roots; three unsigned readers | 5 | 5 |

The new root is outside the BusyBox trace. **End counts: one new accepted;
12 distinct V configured-image accepted/running functions, seven BusyBox-traced
functions unchanged; 23,360 paired cases. For the two newly selected roots,
final classes (a)/(b)/(c): 0/1/0.** No whole-cohort recount or all-eBPF boot is
claimed. Following sections are run history.


## End state: typed tagged-mapping closures (2026-10-07)

`folio_anon_vma` and `folio_mapping` now pass as a complete typed closure:
**2 admitted / 2 running, 64 paired cases, zero differences**, with all six
compiled bodies retained in BTF. Both native and eBPF executions use separate
four-vCPU KVM guests. Exact-object canonical stock admission succeeds. M2's selected-source join
also succeeds: its archived C++ extractor replay against pinned IR/raw BTF
reproduces the source bodies, graph and complete fixture declarations byte
for byte. The changed shared ELF is not re-pinned. This lane repeated the
audit and archived the commands/projections; see the
[report](TYPE-CLOSURE-TAGS.md). Both roots now join the other nine V roots.
This evidence audit adds no new KVM execution or BusyBox-traced coverage.

An opt-in generic C++ LLVM pass carries proven scalar tags across private
read-only calls and actual source fields. It requires a nonescaping private
object, the same reaching pointer store on every CFG path, no uncertain
alias/write, and known tag expressions for every caller. The pointer word,
field layout, source pointer operations and lifetime remain unchanged.
Public/unknown callers and shared/atomic publication are unsupported. Host
diagnostics cover 254 cases / 762 scalar results and twelve excluded readers;
the existing local-offset suite still passes 63 cases / 567 results.

The first cross-call candidate ran without retained BTF because libbpf
silently discarded an invalid helper prototype. It is **not counted** as a
typed proof. Raw BTF diagnostics identify the unnamed scalar-index parameter;
its C++ IR generation and the new tag parameter now retain real debug
names/types. The final executable sections match that control byte for byte.
The runner rejects missing BTF records and preserves separate BTF/program
logs. Stock checker and limits are unchanged; broad rollout stays stopped.

| Type idiom | Design written | Completed configured-image closure pilots | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Lists/container-of | Yes | Two predicates; two augmentation callbacks | 4 | 4 |
| Per-CPU | Yes | None completed | 0 | 0 |
| RCU | Yes | None completed | 0 | 0 |
| User copies | Yes | None completed | 0 | 0 |
| Tagged pointers | Yes | `folio_anon_vma`, `folio_mapping` | 2 | 2 |
| Unions/bitfields | Yes | Two integer-union roots; three unsigned bitfield readers | 5 | 5 |

These two readers are outside the BusyBox trace. **End counts: 2 new accepted;
11 distinct identity-joined configured-image accepted/running roots,
seven BusyBox-traced roots unchanged; 22,336
paired cases. Selected-pilot classes (a)/(b)/(c):
0/0/0.** No whole-cohort recount or all-eBPF boot is claimed. Following
sections are run history.


## End state: tagged mapping reader boundary (2026-10-07)

`folio_anon_vma` and `folio_mapping` are complete two-leaf source selections
from the configured image, outside the BusyBox trace. Both compile and the
separate native four-vCPU KVM oracle completes 64 cases; the combined eBPF
object rejects at the source's pointer mask. **0 new admitted / 0 running;
no paired reader execution or differential success is claimed.**
[Report](TYPE-CLOSURE-TAGS.md).

An optional C++ LLVM prototype recovers local low-bit facts from existing
alignment and offsets and preserves bounded tag additions through a fully
verified scalar-index subprogram. Host units have 63 cases / 567 scalar
results / zero differences, with six unsupported controls unchanged. In
the real closure, stock verification retains the typed fixture's map-pointer
capability through the folio field and direct call, but the compiler lacks
the tag relation after that load. No BTF cast or runtime validation is added.
A discarded pointer-returning helper exposed the separate stock prohibition
on returning stack pointers; the current helper passes scalars only.

This prototype remains opt-in for closure experiments. Tagged storage,
private-call producer facts and lifetime are unresolved; broad rollout
stays stopped. All six type designs remain written. Completed source pilots
remain lists/container-of **4 admitted / 4 running**, unions/bitfields
**5/5**, and per-CPU, RCU, user copies and tagged pointers **0/0**.

**End counts: 0 new accepted; nine configured-image accepted/running roots,
seven BusyBox-traced roots unchanged; 22,272 successful paired cases
unchanged. Latest selected-object classes (a)/(b)/(c): 1/0/0.** This is one
measured object rejection, not independent per-root verdicts or a
whole-configuration class recount. Earlier sections below are run history.

## End state: event-reader bitfield closures (2026-10-07)

`rb_event_length` and `ring_buffer_event_length` retain their complete
two-body source closure: **2 accepted / 2 running, 16,384 paired cases /
zero differences** in separate four-vCPU KVM guests. Full unsigned lengths
and the null-padding sentinel are compared. The exact object also loads on
the canonical image, with all four subprogram bodies; M2's evidence join
passes. [Report](TYPE-CLOSURE-EVENTS.md), [outcomes](type-closure-outcomes.json).

These are configured-image functions outside the 1,012-function BusyBox
trace. **BusyBox-traced coverage increases by zero.** The initial load
rejection is archived: a private LLVM/ELF helper incorrectly had global
BTF visibility. Invoking the existing C++ ABI/debug pass after
internalization aligns that metadata; both executable sections remain
byte-identical. Public exports still require independent pointer contracts.
No stock verifier change, source rewrite or broad rollout is made.

| Type idiom | Design written | Completed source-closure pilots | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Lists/container-of | Yes | Two predicates; two augmentation callbacks | 4 | 4 |
| Per-CPU | Yes | None completed | 0 | 0 |
| RCU | Yes | None completed | 0 | 0 |
| User copies | Yes | None completed | 0 | 0 |
| Tagged pointers | Yes | None completed | 0 | 0 |
| Unions/bitfields | Yes | Two integer-union roots; three unsigned bitfield readers | 5 | 5 |

**Run counts: 2 accepted / 2 running; selected-pilot classes (a)/(b)/(c)
0/0/0. Lane totals: nine distinct configured-image accepted/running roots,
seven BusyBox-traced roots unchanged; 22,272 distinct paired cases / zero
differences.** Whole-configuration class counts are not remeasured here.
General traversal, shared lifetime, public flexible-tail contracts, pointer
unions and signed/spanning/volatile/atomic extraction or updates remain
open, as do the other type-idiom closure proofs. Earlier sections below
are incremental history.

## End state: source bitfield read (2026-10-07)

`tracefs_d_revalidate` compiles with its complete singleton source closure,
passes stock admission and runs in four-vCPU KVM: **1 accepted / 1 running,
1,024 paired cases / zero differences** against its original Linux body
run separately. The exact object also loads on the canonical image, with
all three program bodies retained in BTF; M2's evidence join passes.
[Report](TYPE-CLOSURE-BITFIELDS.md), [outcomes](type-closure-outcomes.json).

The source's 32-bit storage-unit load and one-bit mask remain. Neighboring
fields and NULL/non-NULL object links vary. This proves one unsigned
private-region read, not general eventfs lifetime or bitfield updates; the
second real bitfield pilot remains open. The diagnostic candidate scan
finds 49 functions / 116 load sites; the other leaf imports configuration
storage. The MM constructor candidate imports per-CPU current-task state.
Their honest selection failures are retained.

The C++ source-closure extractor now visits inline-assembly operands:
external storage passed only through assembly correctly rejects. Its
regression passes, and the successful tracefs closure's bitcode is unchanged.
No source code or stock checker is rewritten; broad rollout stays stopped.

| Type idiom | Design written | Completed source-closure pilots | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Lists/container-of | Yes | Two predicates; two augmentation callbacks | 4 | 4 |
| Per-CPU | Yes | None completed | 0 | 0 |
| RCU | Yes | None completed | 0 | 0 |
| User copies | Yes | None completed | 0 | 0 |
| Tagged pointers | Yes | None completed | 0 | 0 |
| Unions/bitfields | Yes | Two integer-union roots; one unsigned bitfield reader | 3 | 3 |

**End counts: seven distinct accepted / running roots; selected-pilot
classes (a)/(b)/(c) 0/0/0; 5,888 paired cases / zero differences.**
General traversal, shared lifetime, pointer unions and the other type
idiom closure proofs remain open. Earlier sections are incremental history.

## End state: complete container callback closures (2026-10-07)

`free_vmap_area_rb_augment_cb_rotate` and
`__anon_vma_interval_tree_augment_rotate` retain their original -16/-32
byte container-of conversions through complete compiled fixture callers:
**2 accepted / 2 running**, **2,048 cases and 40-word post-states / zero
differences** against original Linux source bodies in a separate four-vCPU
native guest. Every scalar word keeps all 64 bits; pointer identities remain
unchanged. The old/new aggregates differ in 244/334 respective cases.

The exact object also loads on the canonical four-vCPU image. Both source
bodies occur in the admitted program's five BTF subprogram records; M2's
evidence join passes. No native function/object is imported, no verifier
rule or limit changes, and no source branch or callee is cut. The form
retains the constructor's actual enclosing region, offset and lifetime;
it does not create trust from BTF alone. [Report](TYPE-CLOSURE-CONTAINERS.md),
[outcomes for M2](type-closure-outcomes.json).

| Type idiom | Design written | Completed source-closure pilots | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Lists/container-of | Yes | Two anon-VMA predicates; vmap/anon-tree rotate callbacks | 4 | 4 |
| Per-CPU | Yes | None completed | 0 | 0 |
| RCU | Yes | None completed | 0 | 0 |
| User copies | Yes | None completed | 0 | 0 |
| Tagged pointers | Yes | None completed | 0 | 0 |
| Unions/bitfields | Yes | `can_vma_merge_left/right` (integer storage) | 2 | 2 |

General shared-object lifetime, BTF-only casts, tree traversal, pointer
unions and bitfields remain open. These fixtures prove memory-only metadata
callbacks, not an MM owner or live subsystem. Only the known-region subset
is demonstrated; broad rollout remains stopped.

**End counts: six distinct compiled / accepted / running roots; classes
(a)/(b)/(c) 0/0/0; 4,864 distinct paired cases / zero differences.**

## Canonical admission and retained source bodies (2026-10-07)

The integer-union pilot now retains its shared anon-VMA callee as a direct
BPF subprogram: **three source bodies / five total subprograms**. Both
roots still run all 2,048 paired cases with zero differences. Loading that
exact object on the canonical image also passes the stock verifier; its
BTF records include every source member. M2's evidence join confirms the
source/final graphs, loaded object and paired output. The updated
[outcomes](type-closure-outcomes.json) combine that result with M2's
canonical audit of the list pair. [Report](TYPE-CLOSURE-UNIONS.md).

The loader's new `--build` option lets this lane reuse its own build
directory while leaving M2's shared output untouched. No global lock or
resource cap is added. The source-retention flag changes inlining in both
test arms, not Linux source operations or stock verification.

**End counts: four distinct accepted / running roots, classes (a)/(b)/(c)
0/0/0; 2,816 distinct paired cases / zero differences.** The per-idiom
scope and open proofs in the table below are unchanged.

## End state: integer-union closures (2026-10-07)

`can_vma_merge_left/right` compile with their shared original
`is_mergeable_anon_vma` callee, pass stock admission and execute in
four-vCPU KVM: **2 accepted / 2 running, 2,048 paired cases / zero
differences** against the same original source closures in a separate
native guest. Integer and flag-struct alternatives retain the same 64-bit
storage. The final object contains both roots and no external source
dependency. No new compiler rule or broad rollout is needed for this
private-object subset. The default list pair also passes again after the
test-harness generalization. [Report](TYPE-CLOSURE-UNIONS.md),
[closure outcomes for M2](type-closure-outcomes.json).

| Type idiom | Design written | End-state pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Lists/container-of | Yes | `is_mergeable_anon_vma`, `reusable_anon_vma` (predicates) | 2 | 2 |
| Per-CPU | Yes | None completed | 0 | 0 |
| RCU | Yes | None completed | 0 | 0 |
| User copies | Yes | None completed | 0 | 0 |
| Tagged pointers | Yes | None completed | 0 | 0 |
| Unions/bitfields | Yes | `can_vma_merge_left`, `can_vma_merge_right` (integer unions) | 2 | 2 |

The two per-CPU candidates are leaves but depend on actual GS-backed global
state; scalar fixtures cannot prove CPU provenance/context. No per-CPU
closure is claimed. Container conversion, traversal, pointer unions,
bitfields, RCU and user-copy lifetime/fault contracts remain open. The
earlier sections are historical incremental records.

**End counts: four distinct compiled / accepted / running roots, classes
(a)/(b)/(c) 0/0/0; 2,816 paired cases / zero differences.** Counts exclude
the repeated list regression and all historical substitution experiments.

## End state: complete list-predicate source closures (2026-10-07)

The end-state [design](../../docs/design.md) supersedes the earlier native
substitution experiments recorded below. All six type idiom notes now
describe compiled closures and a separate native oracle; the remaining four
effect notes also have their coexistence contracts retired to history.

`is_mergeable_anon_vma` and `reusable_anon_vma` retain their complete source
closures, with no external source callee. Both are admitted and running as
direct BPF subprograms in four-vCPU KVM: **768 paired cases / zero
differences** against the original source bodies in a separate native
guest. Generic LLVM MC lowering handles the private local bit-mask update;
shared, escaped, unaligned and LOCK updates reject. The stock verifier and
its limits are unchanged. [Report](TYPE-CLOSURE-LISTS.md).

| Type idiom | Design written | End-state pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Lists/container-of | Yes | `is_mergeable_anon_vma`, `reusable_anon_vma` (predicates only) | 2 | 2 |
| Per-CPU | Yes | None completed | 0 | 0 |
| RCU | Yes | None completed | 0 | 0 |
| User copies | Yes | None completed | 0 | 0 |
| Tagged pointers | Yes | None completed | 0 | 0 |
| Unions/bitfields | Yes | None completed | 0 | 0 |

Traversal, container conversions, concurrent lifetime and the other five
idioms remain unproven by closure tests. No broad rollout or whole-cohort
gain is claimed. Actual compiler/test-image identities, fixture restrictions
and all failed controls are reported. Obsolete owned build outputs are
removed; finished raw evidence is compressed with checked payloads.

**End counts: 2 compiled / 2 accepted / 2 running; classes (a)/(b)/(c)
0/0/0.**

## Design phase: actual source return views (2026-10-06)

The pilot-only C++ frontend pass carries actual struct-pointer call results
through ordinary inlining. The existing BTF consumer recovers both enclosing
reads. `pid_delete_dentry` moves from negative-offset rejection to stock
admission and **37 compiled calls / zero fallbacks / native-equal output** in
four-vCPU KVM. `memfd_check_seals_mmap` still fails on native `shmem_mapping`;
its calls remain native. The paired container threshold is not met. All six
type designs remain written; other unproven subsets are unchanged.
[Report](SOURCE-RETURN-CONTAINER-PILOTS.md),
[outcomes](source-return-container-pilots-2d3e88d-20261006.tsv).

**End counts: control 0 accepted, classes (a)/(b)/(c) 1/0/1;
typed 1 accepted / 1 running, classes 0/0/1. No whole-cohort count or rollout.**

## Design phase: native-list predicate pilots (2026-10-06)

`is_mergeable_anon_vma` and `reusable_anon_vma` pass their complete read/list
predicate pilots: **2 fresh stock admissions / 2 running**, **675 compiled
calls / zero fallbacks** in the focused workload, native-equal output in
four-vCPU KVM. The default BusyBox workload also runs both (19 calls).
`tracefs_d_revalidate` is freshly admitted and receives 3,552 focused calls;
it stays uncalled in the default workload. One bitfield reader is below the
paired pilot threshold. Traversal, container conversion, writable lists,
RCU lifetime, user-copy and tagged/union designs remain unproven.

The first image admits all three but binds zero: Kbuild retained the previous
cohort because its command did not track LLVM pass inputs read from the
environment. The generic builder now keys its command on those actual inputs.
The rebuilt image has the requested records and binds all three fresh objects.
Optional workload/program inputs enable identical native/composed workloads;
all failed guests remain reported. Product code stays C++ and the stock
verifier/classifier is unchanged. [Report](LIST-PREDICATE-PILOTS.md),
[outcomes](list-predicate-pilots-2d3e88d-20261006.tsv).

**End counts: 3 accepted / 3 running focused / 2 running default;
classes (a)/(b)/(c) 0/0/0. No whole-cohort gain or broad rollout.**

## Design phase: first type idiom pilots (2026-10-06)

The broad retry rollout is stopped. `4d4a6c11` writes all six
[type idiom designs](../../docs/idioms/README.md), with compiler/L1 split,
soundness arguments and limits. Fourteen real new-pin functions are selected;
11 build, four are stock admitted, first classes **5/1/1**. Only the named
current-CPU read design passes its complete pilots: isolated matching-source
2d3e88d9f image, **2 freshly admitted / 2 bound / 2 running / 49 compiled calls /
zero fallbacks**, native-equal BusyBox output in four-vCPU KVM. The other five
designs remain unproven; no broad rollout or whole-cohort admission gain is
claimed. The initial measurement image's missing cohort device and all failed
pilots are retained. The unverified scalar-union draft is reverted and the
owned old build retired. [Pilot report](TYPE-IDIOM-PILOTS.md),
[complete outcomes](type-idiom-pilots-2d3e88d-20261006.tsv).
**End counts: per-CPU pilot 2 accepted / 2 running, classes 0/0/0;
diagnostic selection 4 accepted, classes 5/1/1.**


## Superseding guest resource policy (2026-10-06)

`dc9953d6` removes the global KVM lock from the shared unified load runner.
Guest memory is configurable through `--guest-memory` or
`UNIFIED_GUEST_MEMORY`, without a maximum; the earlier 3 GiB default is
restored. Syntax/CLI checks and a host-only replay with `--guest-memory 6144`
preserve all **790 recorded verdicts / 22 accepted**, without a new guest.
Raw replay diagnostics: `results/v-runner-policy-20261006.tar.gz`
(SHA-256 `f587576f68e33700a4d7171d1e00340e5ad77a721e135706da97dbec32977043`;
content readback and `gzip -t` pass; expanded diagnostics removed).
The completed union run below retains the locks and resources actually used
under the preceding instruction; it is historical execution evidence.
**Latest KVM counts: 22 accepted, classes 60/45/663; 21 clean composed; new admissions 0.**

## Enclosing BTF views through union members on 6531 (2026-10-06)

`ac23a062` follows native struct/union embedding paths while preserving exact
constant offsets and storage-graph checks. Pointer/array alternatives,
bitfields and wrong offsets remain excluded. Five union-container reads,
LLVM API address/guard/attribute checks, idempotence, 2,000 native
differential pairs and existing regressions pass. All **31 container / 24
scalar** targets build in both arms; all 55 control objects exactly match
the preceding census. Five folio reads clear `free_tail_page_prepare`'s
offset-80 page error; its next failure is native `bad_page` permission.
**No fresh target passes load or runs composed.** Stock KVM: **790 built /
22 accepted**, candidate classes **60/45/663**, control **61/45/662**;
residual container/scalar failures **30/24**. Composition: unchanged **22
bound**, observing **21 clean providers / 4,164 compiled calls / zero
fallbacks**, native-equal BusyBox output. `kernfs_active` is exercised this
run; this sample variation adds no admitted provider. Both full
instruction-form audits are clean; the upstream classifier is unchanged.
[Report](BTF-UNION-CONTAINERS.md),
[complete table](btf-union-containers-6531-20261006.tsv).
Raw: `results/v-union-containers-6531-20261006.tar.gz` (content hashes and
compression verified; completed variants removed).
**End counts: 22 accepted, classes 60/45/663; 21 clean composed; new admissions 0.**

## Enclosing BTF views through identical address aliases on 6531 (2026-10-06)

`0332f676` retains an enclosing-record view across PHIs/selects only when all
incoming addresses share the same SSA root and constant offset. LLVM API
checks cover 11 alias cases, exclusions, guards, stores, atomic/volatile
semantics and idempotence; 2,000 native differential pairs and existing
regressions pass. All **32 container / 24 scalar** targets build in both arms;
all 56 control objects exactly match the preceding census. One additional
read clears `insert_vmap_area`'s offset-32 enclosing-type error; its next
verifier log ends at a store. **Zero additional functions pass load or run
composed.** Stock KVM: **790 built / 22 accepted**, candidate classes
**61/45/662**, control **62/45/661**; residual container/scalar failures
**31/24**. Composition: unchanged **22 bound / 20 clean running / 4,850
compiled calls / zero fallbacks**, native-equal BusyBox output. Both full
instruction-form audits are clean; the upstream classifier is unchanged.
[Report](BTF-CONTAINER-ALIASES.md),
[complete table](btf-container-aliases-6531-20261006.tsv).
Raw: `results/v-container-aliases-6531-20261006.tar.gz` (content hashes and
compression verified; completed variants removed).
**End counts: 22 accepted, classes 61/45/662; 20 clean composed; new admissions 0.**

## Native pointer types through finite field choices on 6531 (2026-10-06)

`71aa4d5e` recovers a loaded pointer type when every finite field-index choice
names an exact native field with the same pointee ID and offset. LLVM API
checks cover PHIs/selects, scaling, boolean extension, truncation, overflow,
tags and exclusions; 2,000 native differentials and existing regressions pass.
All **33 container / 24 scalar** targets build in both arms. Three additional
container reads change two executables: `begin_new_exec` next hits native
`down_write` permission; `insert_vmap_area` advances from offset −16 to a
later enclosing access at offset 32. **Zero additional functions pass load
or run composed.** Stock KVM: **790 built / 22 accepted**, candidate classes
**62/45/661**, control **63/45/660**; residual container/scalar failures
**32/24**. Composition: unchanged **22 bound / 20 clean running / 4,604
compiled calls / zero fallbacks**, native-equal BusyBox output. Both full
instruction-form audits are clean.
[Report](BTF-MEMBER-POINTER-FACTS.md),
[complete table](btf-member-pointer-facts-6531-20261006.tsv).
Raw: `results/v-container-member-paths-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 62/45/661; 20 clean composed; new admissions 0.**

## Anchored loop-carried native pointer facts on 6531 (2026-10-06)

`c2ef0bbb` proves a loop PHI from a known incoming native address and checks
all backedges against that private hypothesis. Loads through selected field
addresses require equal native pointee IDs and offsets. The new fixture
checks linked/nullable/selected traversal, guards, exclusions and 2,000 native
differentials; existing regressions pass. Fresh paired replay builds all
**35 container / 24 scalar** targets. Four additional container reads change
two executables and clear two first container errors; both next logs end at
store instructions. **Zero additional functions pass load or run composed.**
Stock KVM: **790 built / 22 accepted**, candidate classes **63/45/660**,
control **65/45/658**; residual container/scalar failures **33/24**.
Composition: unchanged **22 bound / 20 clean running / 1,895 compiled calls /
zero fallbacks**, native-equal BusyBox output. Both full form audits are clean.
[Report](BTF-LOOP-POINTER-FACTS.md),
[complete table](btf-loop-pointer-facts-6531-20261006.tsv).
Raw: `results/v-loop-pointer-facts-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 63/45/660; 20 clean composed; new admissions 0.**

## Native pointer facts versus void debug aliases on 6531 (2026-10-06)

`430623ad` prevents pointee-ID-zero debug aliases from blocking native field
or return facts. A two-origin host fixture reproduces the control failure,
checks both recovered types and an opaque-return exclusion, and passes 2,000
native differentials. Existing regressions pass. Kernel LLVM inspection
confirms `pid_delete_dentry` now carries the native inode fact; its enclosing
proc-inode view remains missing. Fresh paired replay builds all **35 container /
24 scalar** targets; all 59 objects are byte-identical, with no diagnostic or
admission changes. **Zero additional functions pass load or run composed.**
Stock KVM: **790 built / 22 accepted**, classes **65/45/658** in both arms.
Composition: **22 bound / 20 clean running / 1,882 compiled calls / zero
fallbacks**, native-equal BusyBox output. `kernfs_active` and
`tracefs_d_revalidate` are unexercised; the prior run exercised 21 with the
same admitted objects. Both full form audits are clean. An initial initramfs
preparation failure and the successful retry are retained.
[Report](BTF-VOID-POINTER-FACTS.md),
[complete table](btf-void-pointer-facts-6531-20261006.tsv).
Raw: `results/v-void-pointer-facts-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 65/45/658; 20 clean composed; new admissions 0.**

## Duplicate native container records on 6531 (2026-10-06)

`cdd06953` resolves duplicate enclosing-record BTF IDs only when their full
native storage graphs, including nested layouts and tags, agree. Prototype
and pointer identity rules are unchanged. Exact/recursive duplicate fixtures,
layout/tag exclusions, existing regressions and 2,000 native differentials
pass. All 39 remaining container targets compile in both arms; 16 additional
reads change four executables. Four first container errors clear, but
**zero additional functions pass load or run composed**. Their next failures
are two native kfunc permissions and two logs ending at store instructions.
Stock KVM: **790 built / 22 accepted**, candidate classes **65/45/658**,
control **69/45/654**; residual container/scalar first failures **35/24**.
Composition: unchanged **22 bound / 21 clean running / 4,643 compiled calls /
zero fallbacks**, native-equal BusyBox output. Both full instruction-form
audits are clean. Experimental read consumer remains opt-in.
[Report](BTF-DUPLICATE-CONTAINERS.md),
[complete table](btf-duplicate-containers-6531-20261006.tsv).
Raw: `results/v-duplicate-containers-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 65/45/658; 21 clean composed; V gain 0.**

## Inlined parameter container views on 6531 (2026-10-06)

`e0b6ed10` considers an inlined callee's source parameter as a local enclosing
view, while excluding the definition's own parameters and retaining all native
layout/embedding checks. Host address/guard/exclusion checks and 2,000 native
differentials pass. All 41 container targets compile in both paired arms;
four additional reads change three executables. Two first container errors
clear, but **zero additional functions pass load or run composed**.
Stock KVM: **790 built / 22 accepted**, candidate classes **69/45/654**,
control **71/45/652**; residual container/scalar first failures **39/24**.
The two mount functions next lack per-CPU provenance/authority; the RCU-table
function reaches a later container offset. Composition: unchanged **22 bound /
21 clean running / 4,234 compiled calls / zero fallbacks**, native-equal BusyBox
output. Both full instruction-form audits are clean. Default recipe unchanged.
[Report](BTF-INLINED-CONTAINERS.md),
[complete table](btf-inline-containers-6531-20261006.tsv).
Raw: `results/v-inline-containers-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 69/45/654; 21 clean composed; V gain 0.**

## Native definition parameters on 6531 (2026-10-06)

`7895b485` preserves native parameter BTF facts across internal return/status
packing after confirming the original source and physical argument ABI.
Nine LLVM API cases and existing BTF regressions pass. Paired replay freshly
builds all **41 container / 24 scalar** targets. Parameter metadata survives
in the inspected definitions, but all 65 executable pairs are identical;
**zero additional functions pass load or run composed**. Stock KVM remains
**790 built / 22 accepted**, classes **71/45/652** in both arms. Composition:
**22 bound / 21 clean running / 4,534 compiled calls / zero fallbacks**,
native-equal BusyBox output. Both full instruction audits are clean.
[Report](BTF-DEFINITION-PARAMETERS.md),
[complete table](btf-definition-parameters-6531-20261006.tsv).
Raw: `results/v-defined-args-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 71/45/652; 21 clean composed; V gain 0.**

## Native per-CPU storage on 6531 (2026-10-06)

`84583b2e` carries native VAR storage facts through the LLVM per-CPU helper
and subsequent full-width pointer loads. The experimental readonly consumer
remains opt-in. All 84 scalar targets compile in both paired arms; 244
additional reads are typed and 66 paired executables change. The rule clears
57 first scalar errors, but **zero additional functions pass load**.
Stock KVM: **790 built / 22 accepted**, candidate classes **71/45/652**,
control **123/44/601**; residual scalar/container first failures **24/41**.
Composition: unchanged **22 bound / 21 clean running / 4,386 calls /
zero fallbacks**, native-equal BusyBox output. Eight provenance fixtures and
existing BTF regressions pass; both full instruction-form audits are clean.
[Report](BTF-PERCPU-STORAGE.md),
[complete table](btf-percpu-storage-6531-20261006.tsv).
Raw: `results/v-scalar-origins-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 71/45/652; 21 clean composed; V gain 0.**

## Native pointer joins on 6531 (2026-10-06)

`7c3965fe` extends the experimental C++ LLVM/libbpf read consumer through
PHI/select joins whose native pointer origins all agree. Host structural
checks and 2,000 native differentials pass, including null guards and actual
null-join exclusion. Fresh paired replay compiles all 84 scalar targets;
both arms rewrite 44 reads in 12 roots, with **zero additional eligible joins**.
All 84 paired objects are byte-identical. Both full stock KVM loads remain
**790/22**, classes **126/43/599**, with no paired diagnostic changes;
**zero target functions move past load**. Default recipe unchanged.
Composition: **22 bound / 21 clean running / 4,839 calls / zero fallbacks**,
native-equal BusyBox output; admitted objects are unchanged reused objects.
Both full form audits are clean. [Report](BTF-POINTER-JOINS.md),
[complete table](btf-pointer-merges-6531-20261006.tsv).
Raw: `results/v-pointer-merges-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 126/43/599; 21 clean composed; V gain 0.**

## Enclosing-record reads on 6531 (2026-10-06)

Experimental C++ LLVM/libbpf pass `4273e859` recovers 38 reads in 14 residual
container roots, including −32 conversions retained only in debug expressions.
All 47 targets compile; fresh stock KVM loads all 790 objects and remains
**22 accepted**, classes **126/43/599** (control **135/43/590**). Ten first
container errors clear; **zero additional functions pass load**. Default
compiler recipe unchanged. Composition binds 22, exercises/runs **20**,
1,977 compiled calls, zero fallbacks, native-equal BusyBox output. All admitted
objects are unchanged control objects. The full form audit and host tests
pass, including 2,000 native differential inputs. See
[report](BTF-ENCLOSING-READS.md) and
[complete table](btf-enclosing-6531-20261006.tsv).
Raw: `results/v-enclosing-6531-20261006.tar.gz`; parent archive supplies reused
objects. **End counts: 22 accepted, classes 126/43/599; 20 clean composed;
V gain 0.**

## Callable linkage on 6531 (2026-10-06)

`8de8e4de` makes final BTF reflect existing LLVM callable linkage, preserving
source/debug types and executable instructions. All 120 current container
roots rebuild with identical executable bytes. Stock KVM clears the initial
container category in 73 but admits **zero additional roots**. Full exact-object
load: **22/790**, classes **135/43/590** (recorded control **201/41/526**).
Composed KVM: **22 bound / 21 clean running / 4,957 calls / zero fallbacks**,
successful BusyBox output equal to native. The 790-object form audit is clean.
This latest 1,006-root 6531 round has 120 container and 76 scalar baseline rows;
it differs from the earlier 110/67 snapshot. Fresh replay covers 120 roots;
the other 886 build outcomes are explicitly reused. No verifier changes or
deleted generators. See [the report](BTF-CALLABLE-LINKAGE.md) and
[complete table](btf-callable-linkage-6531-20261006.tsv).
Raw: `results/v-container-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 135/43/590; 21 clean composed; V gain 0.**

## Native result origins (2026-10-06)

C++ LLVM producers retain native FUNC/VAR result identity; libbpf recovery
carries complete pointer types through full-width conversions and fields.
Source commits `b6c94689`, `c03714c4`, `56fe285c`, `db39f5fc` are pushed.
Four positive origins, fourteen exclusions and all eighteen raw null tests
pass, including both real emitter paths; existing type/read tests pass.

Fresh paired matching **992-root c850dcfc0** builds both emit **769**; stock
KVM accepts **22** in both, classes **193/42/512**, with identical verdicts
and diagnostics. These new rules recover **zero eligible pointer origins**
in the actual cohort. The existing optional read consumer rewrites 131 reads
in 51 cuts in both arms. KVM binds 22, exercises/runs **20 clean functions**,
1,823 compiled calls, zero fallbacks, native-equal BusyBox output: **V gain 0**.
The original 1,031-root cohort is not rerun; last verified **784/9**, classes
**24/17/734**. [Report](KOPERATION-RESULT-TYPES.md),
[all paired rows](koperation-result-types-20261006.tsv).

Both 769-object form audits are clean with the actual registered no-return
flag. BTF-ID set entries are sorted after resolution: reading a function's
old label address incorrectly gave flags zero in earlier reports. Actual
FUNC-ID matching finds `KF_NORETURN` on the fatal call in both this and the
prior cited runtime image. Prior invalid-terminal/flags-zero claims are
corrected; admission and composition counts remain unchanged.

Raw: `results/v-koperation-types-20261006.tar.gz`; complete objects, compiler
snapshots, focused binary IR, raw KVM transcripts and corrected audits.
All guests use the shared lock and 2 GiB, at most four compiler workers;
no kernel build/LTO link. Completed build/results are removed after content
and gzip archive verification.
**End counts: matching 769/22, (a)/(b)/(c) 193/42/512; 20 clean composed;
V gain 0. Original last verified 784/9, classes 24/17/734, not rerun.**

## Native aggregate storage types (2026-10-06)

The C++ LLVM/libbpf pass now recovers physically matching native array/record
VAR roots and propagates field types through constant-expression addresses.
Source `7203249b` is pushed. Nine emitted-BTF/LLVM cases pass with product and
both frozen plugins; existing type/import checks pass. No removed generator,
checker change or BPF object rewrite is involved.

The complete matching replay adds 1,001 field facts, 172 pointer facts and
28 integer-pointer facts across paired reports but remains **747 compiled /
20 accepted**, classes **71/46/610**, with identical raw load diagnostics.
Real serialized four-vCPU, two-GiB KVM binds 20, exercises 18 and runs **17**
without fallback: **V gain 0**, 1,822 compiled calls and 17 sigaction fallbacks,
BusyBox output equal to native. The fresh original rebuild/load remains
**784/9**, classes **24/17/734**, with identical verdicts and raw diagnostics.
Both full emitted-form audits are clean. Source/storage descriptions alone
do not supply the stock verifier's stored-pointer provenance or bounds.
[Report](BTF-NATIVE-STORAGE.md), [all 2,040 roots](btf-native-storage-20261005.tsv).

Raw: `results/v-btf-native-storage-20261005.tar.gz`. The run preserves completed
rows across two container restarts. KVM uses the shared lock and two-GiB
runner `97dbdc09`; this lane has four compiler workers total and no kernel
build/LTO link. Expanded evidence and the owned build directory are removed
after archive verification.
**End counts: original 784/9, (a)/(b)/(c) 24/17/734; matching c775
747/20, classes 71/46/610; 17 clean composed, V gain 0 this step.**

## Registered native imports retain source type scopes (2026-10-05)

The C++ LLVM/libbpf native-prototype consumer now exempts only the upstream
function registration marker, retains source declaration/parameter scopes
and annotations, and still rejects unsupported signature tags and ABI/layout
mismatches. Source commit `7be0c44c` is pushed. Four new emitted-BTF cases and
existing type/import/record/call-marker checks pass with the product and
frozen cohort plugins; no removed generator or checker change is involved.

The fresh full matching replay recovers 143 additional import prototypes
across 21 roots but remains **747 compiled / 20 accepted**, classes
**71/46/610**, with no gains or losses. Real combined KVM binds 20,
exercises 18 and runs **17** without fallback: **V composed gain 0**,
4,605 compiled calls and 17 sigaction fallbacks, BusyBox output equal to
native. A fresh original-source rebuild/load remains **784/9**, classes
**24/17/734**, with identical verdicts and raw load diagnostics. Both form
audits are clean. [Report](BTF-REGISTERED-IMPORTS.md),
[all 2,040 roots](btf-registered-imports-20261005.tsv).

Raw: `results/v-btf-field-access-20261005.tar.gz`; content/hash checked,
expanded evidence and this lane's build root removed after verification.
**End counts: original 784/9, (a)/(b)/(c) 24/17/734; matching c775
747/20, classes 71/46/610; 17 clean composed, V gain 0 this step.**

## Native registration marker preserves checked pointer contracts (2026-10-05)

The C++/libbpf BTF consumer now recognizes upstream's function-level
`bpf_kfunc` registration marker while retaining all source/native signature
checks. Parameter/value/unknown annotations still block recovery. Seven
emitted-BTF regression cases and the existing type, import and source-record
checks pass. Source commit `23730fa0` is pushed; no removed generator or
checker change is involved.

The full frozen matching c775 replay remains **747 compiled**, with stock
KVM admissions **19 → 20** and classes **72/46/610 → 71/46/610**.
`name_to_int` is the only changed verdict, with no losses. Real combined KVM
binds 20, exercises 18 and runs **17** without fallback, up from 16:
**V composed gain +1**, 4,306 compiled calls and 17 sigaction fallbacks,
BusyBox output equal to native. The original hash-identical objects freshly
reload at **784/9**, classes **24/17/734**; no original-source rebuild or
original composed gain is claimed. Both emitted-form audits are clean.
[Report](BTF-KFUNC-MARKER.md), [all roots](btf-kfunc-marker-20261005.tsv).

Raw: `results/v-btf-record-access-20261005.tar.gz`, hash/content
checked; expanded results and the owned build directory removed afterward.
**End counts: original 784/9, (a)/(b)/(c) 24/17/734; matching c775
747/20, classes 71/46/610; 17 clean composed, V gain +1.**

## Resumable implementation type scopes (2026-10-05)

The C++ LLVM cloning rule now preserves recovered parameter type nodes in
private resumable implementations and emits their actual local signature,
including the continuation pointer. Real-cut LLVM/libbpf checks and the
6,000-case native route differential pass. Both whole-record barriers in
`mutex_trylock` and `down_read_trylock` clear, but atomic compare-exchange
still rejects them. Checker semantics and limits remain unchanged.

The fresh original cut remains **784 compiled / 9 accepted**, classes
**24/17/734**, with identical verdicts; its frozen recipe produces no steps.
The full authorized c775 replay remains **747/19**; classes move
**74/46/608 → 72/46/610** with exactly two changed rejection diagnostics.
Real KVM composition binds 19, exercises 17 and runs **16** without fallback;
BusyBox stdout equals native, with 2,868 compiled calls and 17 sigaction
fallbacks. **V composed gain 0.**

Emitted-form audits are clean on both full object sets. The actual newer
image registers its private terminal-call target `KF_NORETURN`; 80 KOperation
sidecars are metadata rather than invalid registers. An unreachable-to-return
trial produced 20 new stock-checker failures and was reverted completely.
Its 747/19, classes 71/45/612 result is a rejected trial, not the final census.
[Report](BTF-STEP-SCOPES.md), [all roots](btf-step-scopes-20261005.tsv).

Raw: `results/v-btf-intrinsic-params-20261005.tar.gz`, hash/content checked;
expanded results and owned build outputs removed after verification.
**End counts: original 784/9, (a)/(b)/(c) 24/17/734; authorized c775
747/19, classes 72/46/610; 16 clean composed, V gain 0.**

## Native pointer-global type recovery (2026-10-05)

The C++/libbpf BTF pass now recovers erased `.ksyms` pointer globals from
unique matching native VARs, preserves source annotations/scopes, and retains
an existing source CU when recovery makes it reachable. It skips incompatible
storage and ambiguous VARs. Actual emitted native graphs, nested qualifiers
and tags, incomplete stored-pointer targets and repeat idempotence pass;
the committed control fails the new type regression. No removed generator
is restored or called; checker semantics and limits remain unchanged.

The full original pinned 1,031-function rebuild and ordinary FENTRY KVM
reload remain **784 compiled / 9 accepted**, classes **24/17/734**. All
compiler stages and admission verdicts match the recorded baseline. Paired
frozen matching 12cafe builds/loads remain **145/22**, classes **27/17/79**;
all 145 pairs have identical executable bytes. The separate 29-root native
import diagnostic clears every original pointer-global mismatch but admits
**0/29**, classes **1/1/27**, with actual next failures retained. It changes
no authority or verifier rule and is not a composed cohort.

The 784-object / 2,893-function original form audit is clean, with all 784
published entries ending in exits. The earlier 30 form fixes remain at LLVM
origins. The final 12cafe composition attempt ends in real KVM with missing
composition devices/manifest; no functions are bound or run. The initial
original reload's unsupported L1 flag and abandoned scope trials are retained
apart from the final recorded-flag result. [Report](BTF-GLOBAL-IMPORTS.md),
[complete comparison](btf-global-imports-20261005.tsv).

Raw: `results/v-btf-global-imports-20261005.tar.gz`, hash/content checked;
completed trials compressed, expanded results and owned build outputs removed.
**End counts: original 784/9, (a)/(b)/(c) 24/17/734; frozen matching
12cafe 145/22, classes 27/17/79; diagnostic 29/0, classes 1/1/27.
No newer repin is claimed. V composed gain 0.**

## Keep recovered definition parameter nodes consistent (2026-10-05)

The C++ type pass now updates retained parameter variables and debug-value
uses when completing a forward-only definition prototype. Existing annotations
and source scopes are retained; the global-call contract consumer can use the
recovered pointer types. The committed pass fails the new regression; the
repair passes actual emitted pointer/qualifier/annotation checks and repeat
idempotence. Existing type and eight source-record cases also pass.

Paired full frozen d93 builds and stock KVM loads remain **148 compiled /
17 accepted**, classes **(a)/(b)/(c) 22/9/100**. All load verdicts and diagnostics
are unchanged; one object's BTF changes, no executable section does. Two
guests complete 296 loads and 34 positive admission FDs. All form audits
are clean. [Report](BTF-DEFINITION-NODES.md).

Raw: `results/v-btf-definition-nodes-20261005.tar.xz`.
**End counts: frozen d93 148/17, classes 22/9/100. Original last full
784/9, classes 24/17/734, not rerun with this repair; last original focused
cut 73/9, classes 7/20/37, not rerun. No newer-cohort result is claimed.
V composed gain 0.**

## Exact native argument identity with matching L1 services (2026-10-05)

The generic C++ entry rule now uses checked native-context lowering for
ambiguous native struct-pointer names. On the frozen matching d93 cohort,
both arms emit 148 objects and paired stock KVM loads admit **12 → 17**, with
no losses. Gains: `choose_idle_cpu`, `d_op_flags`, `inode_just_drop`,
`kernfs_active`, `tracefs_d_revalidate`. Four have field-reading source bodies;
`inode_just_drop` is empty in this configuration. Classes move **38/8/90 →
22/9/100**. Actual exports, native identity and result channels are preserved;
the upstream checker is unchanged. Eleven entry tests pass, the merged
emitter's nine sampled objects replay identically, and all form audits are
clean. Four guests provide 369 checked loads and 38 positive admission FDs.
See [report](BTF-D93-CONTEXT.md) and
[complete table](btf-d93-context-20261005.tsv).

Raw: `results/v-btf-d93-context-20261005.tar.xz`.
**End counts: frozen 1,028-root d93 cohort 148 compiled / 17 accepted,
(a)/(b)/(c) 22/9/100. Fresh original focused cut 73/9, classes 7/20/37;
last complete original 1,031-root census 784/9, classes 24/17/734, not rerun
with this rule. M2 repinned during the run; no newer-cohort result is claimed.
Composed execution unmeasured; V composed gain 0.**

## Exact native pointer identity at the entry (2026-10-05)

A C++ trial extends checked native-context lowering to arguments whose
native struct name is ambiguous at a global BPF call. Both fresh KVM arms
compile 73 and admit nine. Classes move **24/17/23 to 7/20/37**, with no gain
or loss. Sixteen candidate loads need the L1 scalar result service absent
from this pinned image; some others reach readonly, scalar-field or enclosing
allocation failures in their real private bodies. The result contract is
preserved. All 26 converted objects have a real context export and static
body BTF; final C++ entry validation passes. Eleven entry tests pass, and
both form audits find zero invalid forms. Four guests supply 146 complete
loads and eighteen positive admission FDs. The ineffective rule and fixture
are reverted. See [report](BTF-NATIVE-CONTEXT.md) and
[comparison](btf-native-context-20261005.tsv).

Raw: `results/v-btf-context-20261005.tar.xz`.
**End counts: fresh control 73/9, classes 24/17/23; reverted trial 73/9,
(a)/(b)/(c) 7/20/37. Retained full cut 784 compiled / 9 accepted, classes
24/17/734, including 711 BTF-resolution failures; not reloaded here.
Composed execution unmeasured; V composed gain 0.**

## Equivalent native BTF record trial (2026-10-05)

A generic C++ call-contract guard accepts duplicate native record names only
when their complete graphs agree. The focused trial admits **9/73**, unchanged
from the recorded control; the candidate and its fixtures are reverted.
Twenty class (a) failures become stock BTF-declaration errors for ambiguous
native record names. Classes move **24/17/23 to 4/17/43**, with no admission
gain or loss. Eight candidate pipeline tests pass. All 73 control objects
match the recorded bytes; 25 candidate BTF sections change and no executable
section changes. Two real KVM guests provide all 73 load results and nine
positive admission FDs. The 218-function form audit finds zero invalid forms.
The retained C++ plugin is rebuilt, and the upstream checker is unchanged.
See [report](BTF-NATIVE-ALIASES.md) and
[comparison](btf-native-aliases-20261005.tsv).

Raw: `results/v-btf-linkage-20261005.tar.xz`.
**End counts: fresh reverted trial 73 compiled / 9 accepted, (a)/(b)/(c)
4/17/43. Retained full canonical cut 784 compiled / 9 accepted, classes
24/17/734, including 711 BTF-resolution failures in (c); not reloaded here.
Composed execution unmeasured; V composed gain 0.**

## Native pointer identity in original global definitions (2026-10-05)

The C++ BTF pass now carries the stock untrusted struct-pointer contract into
matching original global definitions in the published admission module.
Actual LLVM/source names, unique native FUNC/record names, LLVM ABI and the
existing source/native graph checks must agree. Source prototypes, argument
contracts and executable IR are preserved; adapters and source-only modules
are skipped. The stock checker and limits are unchanged.

A byte-identical 73-object control and focused KVM reload add two admissions.
The full 1,031-root build and 784 stock KVM loads confirm **784/9**, versus
recorded **784/7**, with no losses or compiler-stage changes. The gains are
configured native bodies: `__x64_sys_rseq` returns `-ENOSYS`, and
`sigaction_compat_abi` is empty. These gains demonstrate call-contract recovery;
they demonstrate no recovered field accesses or composed execution.

Seven host pipeline tests and the existing BTF/import/eight source-record
cases pass. The 784-object / 2,893-function audit has zero invalid forms.
756 objects are byte-identical, 23 change only metadata and five have variable
code layout; old-rule replays also vary in all five, and their loader failures
remain unchanged. All 857 loads in 22 guests have complete case evidence.
See [report](BTF-SOURCE-GLOBALS.md) and
[full table](btf-source-globals-20261005.tsv).

Raw: `results/v-btf-source-globals-20261005.tar.xz`, reusing unchanged inputs
and full control objects in `results/v-btf-parameter-20261005.tar.xz`.
**End counts: full canonical native cut 784 compiled / 9 accepted;
(a)/(b)/(c) 24/17/734, including 711 BTF-resolution failures in (c).
Verifier-resolved rejections 24/17/23. Composed execution unmeasured;
V composed gain 0.**

## Native parameter identity with partial source graphs (2026-10-05)

The generic C++ BTF rule retains source prototypes while recovering the
native pointer kind through nested FWDs, omitted pointer tags and flexible
arrays, anchored to a unique native FUNC/parameter and matching LLVM ABI.
Explicit fields/qualifiers/tags must agree; the outer record must be complete
and its native name unique. Standalone value matching stays strict.

The 73-object control rebuild is byte-identical to recorded objects. The
candidate changes eleven BTF sections and no executable sections, adding
`is_mergeable_anon_vma` with no losses. A complete 1,031-root rebuild and 784
real stock KVM loads confirm **784/7**, versus recorded **784/6**. Compiler
stages stay 205 codegen / 40 entry / two lower. Six pipeline tests and existing
BTF/import/eight source-record cases pass. The 784-object / 2,893-function
audit finds zero invalid forms; the checker and limits are unchanged.
See [report](BTF-PARAMETER-GRAPHS.md) and
[full table](btf-parameter-graphs-20261005.tsv).

Raw: `results/v-btf-parameter-20261005.tar.xz`.
**End counts: full canonical native cut 784 compiled / 7 accepted;
(a)/(b)/(c) 35/7/735, including 711 BTF-resolution failures in (c).
Verifier-resolved rejections 35/7/24. Composed execution unmeasured;
V composed gain 0.**

## Incomplete native parameter graph trial (2026-10-05)

Three generic C++ candidates address nested forward declarations, missing
pointer tags and the LLVM/BTF flexible-array representation difference. Each
compiles 150 captured cut functions and admits seven in KVM. The broad
candidate completes 57 entry prototypes and changes first rejection classes
from **77/10/56 to 46/17/80**; twenty reach ambiguous native BTF record names,
seven reach readonly/range failures, and four reach remaining call contracts.
No admission is gained. The candidates are reverted; the retained compiler
is `46662a6d`. The 450-load measurement, seven candidate pipeline tests,
eleven source-record cases and 551-function form audit are retained.
See [report](BTF-INCOMPLETE-GRAPHS.md) and
[full comparison](btf-incomplete-graphs-20261005.tsv).

Raw: `results/v-btf-incomplete-20261005.tar.gz`.
**End counts: retained captured cut 150 compiled / 7 accepted;
(a)/(b)/(c) 77/10/56. Reverted candidate 150/7, classes 46/17/80.
Composed execution unmeasured; V composed gain 0.**

## Native struct-pointer contracts across global calls (2026-10-05)

The C++ BTF pass now carries matching named native struct-pointer parameters
through generated global exports with the stock `arg:untrusted` declaration
tag. A generated tracing admission root and complete source/native ABI/type
match are required; existing contracts and unknown/incompatible types are
preserved. The rule grants no trust or write permission. No executable bytes,
kernel source, checker or limits change.

Four paired captured-cut KVM arms each compile 150 of the 1,031 roots. Recovery
off and prototype-only arms admit six, with classes **86/4/54**. The final
call-type rule admits **seven**, adding `vruntime_eligible`, with **77/10/56**
and no losses. Earlier compiler failures remain 843 extract, 14 entry and
24 codegen. The reporting parser preserves the cause before the stock global
call summary and is applied identically to all arms. Five pipeline and six
diagnostic tests pass; the 551-function audit finds zero invalid forms.
See [report](BTF-CALL-TYPES.md) and [full table](btf-call-types-20261005.tsv).

Raw: `results/v-btf-export-20261005.tar.gz`.
**End counts: captured typed-export cut 150 compiled / 7 accepted;
(a)/(b)/(c) 77/10/56. Composed execution is unmeasured; V composed gain 0.
Historical diagnostic cut 892/222, classes 101/57/512, not reloaded here.**

## Unified C++ recovery and slot-license origin repair (2026-10-05)

BTF recovery now runs in the prepared unified recipe before entries and after
dispatch, before ABI packing (integration included in `f2e5abd4`). Two real
pipeline regressions and nine existing orchestration tests pass. The paired
1,031-root scalar-slot cut compiles 13 in both arms and admits five in KVM,
with classes **0/1/7 (a)/(b)/(c)**. Recovery restores 98 import prototypes in
31 available cut modules. Five emitted objects change DWARF metadata; all
13 retain identical BTF, executable bytes and verdicts. The erased-import
pipeline fixture verifies actual emitted-BTF recovery.

The stock load exposed the generated GPL license being removed by IR
internalization/DCE. The C++ slot pass now retains it with LLVM used metadata;
the object test's masking whitelist is removed and six slot tests pass.
A final KVM load admits **6/13**, adding `rcu_is_cpu_rrupt_from_idle`, with
**0/4/3 rejection classes**. All executable sections are unchanged; the
27-function audit finds zero callx, R11 or invalid final forms. Earlier
compiler failures remain 843 extract, 168 entry and seven codegen.
See [report](BTF-UNIFIED.md) and [full table](btf-unified-20261005.tsv).

Raw: `results/v-btf-unified-20261005.tar.gz`.
**End counts: narrow unified cut 13 compiled / 6 accepted; (a)/(b)/(c)
0/4/3. Composed execution remains unmeasured; V composed gain 0.
Historical diagnostic cut 892/222, classes 101/57/512, not reloaded here.**

## Source record and typedef graph matching (2026-10-05)

The C++ type pass now requires a unique native graph match for source records
and typedefs, repairing wrong same-size layout descriptions and recovering
matching records among duplicate native names. Eight source-only cases pass,
including the typedef bypass observed in the intermediate fix. Existing BTF,
import and ABI-frame regressions pass. No removed producer was restored or run.

All 100 captured class (a) inputs compile; both intermediate and final KVM
reloads accept zero, with **(a)/(b)/(c) 21/37/42**. All final object sections
match recorded objects, and all second passes retain description counts with
zero new prototype recovery. Descriptions change in 23 modules, including a
gain for `__dequeue_signal`; the net count falls because unmatched graphs are
skipped. The 124-function audit finds zero callx, R11 or invalid terminal
forms. See [report](BTF-SOURCE-RECORDS.md) and
[table](btf-source-records-20261005.tsv).

Raw: `results/v-btf-source-records-20261005.tar.gz`.
**End counts: focused 100 compiled / 0 accepted; classes 21/37/42.
Historical frozen cut census 892 compiled / 222 accepted; classes
101/57/512, not reloaded here. V composed gain: 0. Unified direct-entry
admission and canonical composed execution remain unmeasured.**

## Recursive native BTF graphs and qualified pointers (2026-10-05)

The C++ type pass recovers wrong/erased import pointees, qualifiers,
incomplete records and pointer tags through a recursive BTF comparison. It
also repairs distinct record identities and cyclic callback prototypes in
the importer, and propagates unsupported members through cached graphs.
Native translation-unit, callback-cycle and actual emitted-BTF regressions
pass. No removed producer was restored or invoked.

On 100 retained class (a) inputs it restores **33 import prototypes in 17
modules**, changing BTF in 13 objects and executable bytes in none. All 100
repeat with zero additional prototype recovery; a final source replay matches
every loaded object section. The 124-function form audit finds zero callx,
R11 or invalid terminal forms. Three final four-vCPU KVM batches remain
**100 compiled / 0 accepted; (a)/(b)/(c) 21/37/42**, with no verdict/class
changes against recorded results. The largest scalar cluster remains
**78 compiled / 0 accepted; 14/32/32**, plus one absent input.
See [report](BTF-GRAPH-RECOVERY.md) and
[table](btf-graph-recovery-20261005.tsv).

Raw: `results/v-btf-pointees-20261005.tar.gz`.
**End counts: focused 100 compiled / 0 accepted; classes 21/37/42.
Historical frozen cut census 892 compiled / 222 accepted; classes
101/57/512, not reloaded here. V composed gain: 0. Unified direct-entry
admission and execution remain unmeasured.**

## Native import prototypes and retargeted cut retry (2026-10-05)

The C++ BTF pass now recovers missing/erased native import pointees and omitted
pointer tags after checking their actual symbol and complete LLVM ABI. The
regression verifies actual emitted BTF, skipped ABI mismatches and repeated
pass idempotence. The pointer-tag fixture's attribute placement is corrected
and now asserts that a real BTF tag exists. No removed producer or IR text
rewrite is used.

On the same 100 captured class (a) modules, the committed planner retargeting
fix `dfb3b868` removes the 23 `FENTRY_CALL` backend failures. Control and
candidate both compile **100 / admit 0** in six KVM batches, with
**(a)/(b)/(c) 21/37/42**. All executable bytes and terminal classes agree;
the new import rule changes no cohort prototype. A final-source replay checks
all candidate object sections identically. The 124-function binary form audit
finds zero callx, R11 or invalid terminal forms. An ineffective caller-context
trial was removed before committing. See [report](BTF-IMPORT-PROTOTYPES.md)
and [comparison](btf-import-prototypes-20261005.tsv).

Raw evidence: `results/v-btf-imports-20261005.tar.gz`.
**End counts: historical frozen cut selection 892 compiled / 222 admitted;
(a)/(b)/(c) 101/57/512. V composed gain: 0. The new unified end-to-end result
remains unmeasured.**

## Matching-image BTF as a C++ LLVM pass (2026-10-05)

The optional `ebpfos-btf-types` pass reads libbpf BTF, restores missing LLVM
debug prototypes, and carries descriptive types through full-width integers,
field accesses and source/BTF-consistent container relations. Structural
tests check real emitted BTF and pointer-typed ABI frames, including recursive
records, qualifiers, type tags and bitfields; unsupported declaration tags,
truncated pointers and ambiguous joins are skipped. No product Python
generator, IR text edit or post-codegen rewrite is used.

On the 100 captured class (a) modules it records 572 pointer descriptions,
27 integer-carried descriptions, 416 field accesses and two container
relations. Control and candidate both compile **77 / admit 0** in four KVM
batches, with **(a)/(b)/(c) 14/28/35**; all executable bytes and decision
classes agree. Both have 23 `MCInst 26` failures, identified through LLVM's
instruction table as `FENTRY_CALL` from native instrumentation attributes.
The planner lane's uncommitted origin fix is excluded from this trial.

Additional type descriptions do not provide verifier pointer provenance or
authority, and the value/access metadata has no refinement consumer yet.
This pass is optional and is not counted as an admission fix. See the
[report](BTF-LLVM-PASS.md) and [comparison](btf-type-recovery-20261005.tsv).
Raw evidence: `results/v-btf-pass-20261005.tar.gz`.
**End counts: accumulated selection 892 compiled / 222 admitted;
(a)/(b)/(c) 101/57/512. V source-bearing and composed gains: 0.**

## C++ source-type propagation after the toolchain split (2026-10-05)

`02cf78d1` retains surviving source pointer/member types in generated argument
frames and corrects aggregate-result signatures. `08be9d61` and `21d8a954`
repair ABI debug scopes without cloning source types/CUs or dropping SSA
values, including locations embedded in loop metadata. Their tests no longer
depend on deleted generators or edit IR text. The frame trials on all 101
class (a) roots compile **100 / admit 0**, with **21/37/42 (a)/(b)/(c)** and
one codegen failure. The final scope pass verifies all 182 captured modules;
direct opt/llc emission compiles **163 / admits 0**, with **21/40/102** and
19 unsupported MCInst 26 backend failures. The expanded form retry compiles
**82/88 / admits 0**, with **3/9/70** and six codegen failures; its 547
function audits find zero callx, R11 or invalid final forms. Complete terminal
results were recovered after log-only transport retries. The removed
assembly/ELF Python paths were not restored.

A fresh full pinned KVM reload remains **892 compiled / 222 admitted;
(a)/(b)/(c) 101/57/512**. V adds **0 source-bearing admissions / 0 composed
functions**. Type provenance and authority remain unresolved at the remaining
kernel boundaries. See [the report](ABI-TYPE-PROPAGATION.md),
[frame comparison](abi-type-propagation-20261005.tsv), and
[fresh census](cut-decision-table-abi-types-20261005.tsv).
Raw evidence: `results/v-form-origin-20261005.tar.gz`.

## BTF field recovery and current pinned census (2026-10-05)

A controlled generic LLVM field-recovery trial on all **101 class (a)** roots
compiled **100 / admitted 0**. It recovered 32 constant byte-offset fields in
nine scalar-cluster roots, but all executable sections remained byte-identical
to the typed control. Both variants finish at **21 (a), 37 (b), 42 (c), and
one codegen failure**. The ineffective pass is not integrated; type recovery
remains unresolved. A 100,000-input native fixture and real four-vCPU KVM
loads are retained. See the [trial report](TYPE-FIELD-RECOVERY.md) and
[per-root comparison](type-field-recovery-20261005.tsv).

The terminal parser now preserves six missing typed-entry BTF causes rather
than generic load-cleanup messages (`3faf4674`, three regressions pass).
These are pre-verifier class (c) failures. The stock checker is unchanged.

A complete fresh reload of M2's **892-object** accumulated selection admits
**222**, with zero changed verdicts: **(a)/(b)/(c) 101/57/512** across 670
rejected objects. The [current decision table](cut-decision-table-pinned892-222-20261005.tsv)
includes actual typed candidate diagnostics. Relative to the prior 891/221
selection, M2 adds a readonly `kernel_fpu_end` rejection and the map-only
`mm_free_global_asid` admission. V adds zero source-bearing admissions and
zero composed execution. The source audit splits 222 admissions into 115
source-bearing entries and 107 probes; it is not full native-argument proof.

A shared loader change caused six pre-boot link failures against frozen
libbpf. Their failures are retained; snapshotting the original harness and
loader source let all six batches complete. Every completed guest prints
`F_GUEST_END` before the existing exit-helper `ioperm` failure and init panic.
Raw evidence: `results/v-type-flow-20261005.tar.gz`. Completed build outputs
were compressed and disposable guest filesystem copies removed. The 30
previous focused form retries remain repaired; 88 first-form failures still
exist in the frozen selection. **End counts: 892 compiled / 222 admitted;
(a)/(b)/(c) 101/57/512. V type and composed gains: 0.**

## Compiler form integration and fresh pinned census (2026-10-05)

A fresh nine-batch, four-vCPU KVM reload of the normalized, source-audited
891-object selection admits **221 programs**, with zero verdict changes
against `/workspaces/canonical/20261004-f696333e3/selected891-audited/`.
The earlier 222 loader-success count included `alloc_vfsmnt`, an empty object
with no loadable program. The current terminal table has **670 rejected
objects: (a) 101 / (b) 56 / (c) 513**. Map-linkage normalization performed
before this V run exposes additional access and emitted-form barriers behind
old loader failures; that classification movement is not a V admission gain.
The original 93 (a) rows and 30 invalid-form rows below were selected from
`cut-decision-table-pinned891-222.tsv`, rather than the older, different-image
`cut-decision-table.tsv`.

The standard cut driver now invokes the existing whole-LTO callback discovery
pass before the splitter drops stores and initializers outside each closure.
Source callback signatures and candidate targets then reach the existing
LLVM dispatcher. Its compiler regression covers a callback installed in a
function outside the selected root's closure.

The static-stack rule now runs before **every** LLVM backend attempt,
including assembly, unoptimized and intrinsic retries, and removes unused
snapshots as well as matched restores. A no-op keeps the exact original input.
The historical V implementation delegates to the compiler implementation;
there is one rule. Dynamic allocations and escaped snapshots remain intact.
The regression checks the actual driver ELF and assembly paths, byte identity
for a no-op, and 100,000 native differential inputs.

On the 30 focused roots, stack-final lowering compiled **29 and admitted 0**.
All 29 objects have zero executable R11; 13 still contain `callx`. Adding
whole-LTO discovery on the same compiler inputs compiled **29 and admitted
0**; all 29 objects have zero `callx`, zero R11, and existing terminal
exit/jump forms in every executable section. The remaining root,
`ksys_mmap_pgoff`, stops at a dynamic stack allocation. These comparisons use
Clang/LLVM 18.1.3, F/P/U/ABI revision `655944a7`, identical provider inputs,
exact pinned image `77679238...`, and frozen libbpf `cc0b1e61...`.
The terminal-form retries differ in closure shape from the old selected
objects; no claim isolates a terminal-layout rule, and no exit was appended.

With both integrated rules, matching-image BTF-typed fentry arguments compiled
**92/93 original (a) roots and admitted 0**. Next first barriers are **20 (a),
32 (b), 40 (c), and one codegen failure**. The source-type excerpts retain
struct GEPs and pointer loads; 13 of their 14 referenced globals have no VAR
in the pinned BTF inventory. The casts, negative container offsets, and
scalar output arguments still need real provenance or authority; an LLVM
annotation alone cannot supply it. No type-recovery rule adding admissions
was demonstrated and no scalar retyping or runtime-checked fallback was
selected.

Raw compiler snapshots, tests, source/BTF inventories, disassembly summaries,
focused guests and the complete reload are in
`results/v-type-lowering-20261004/`. Completed guests print `F_GUEST_END`;
the harness subsequently fails its exit helper (`ioperm: Function not
implemented`, init panic, QEMU exit 0), so its nonzero driver status is
retained. All individual case decisions precede that failure.
**Selected cohort: 891 compiled / 221 admitted; (a)/(b)/(c) 101/56/513.
V selected admission gain: 0. No composed BusyBox rerun or gain claimed.**
Arena scratch provides isolation, not verification of kernel-object accesses;
no arena compat result is counted as a new type recovery admission.

The remaining dynamic frame is now repaired at its origin in the generic
[defined-call ABI lowering](../../tools/componentizer/arena_abi_pass.cpp).
Adding an argument-decoding prologue previously left original static allocas
in the second block. LLVM's inliner then generated a dynamic frame and stack
snapshots. The clone now moves only allocations that were static in the
original entry to the new prologue; variable-size and originally conditional
allocations retain their placement. The [regression](../../tools/componentizer/test_abi_static_alloca.py)
checks both cases, emits BPF, and compares 100,000 native inputs. It is part
of the aggregate differential suite.

A same-input control/candidate for `ksys_mmap_pgoff` isolates this eight-line
ABI change: control stops at unsupported dynamic stack allocation; candidate
compiles and has no `callx`, R11, or invalid terminal section. Its real KVM
load admits **0/1**, stopping at missing extern BTF for
`__ebpfos_packed_vm_mmap_pgoff`. Together with the preceding 29-object
census, **all 30 targeted retries emit valid forms, and 0 are admitted**.
No failed candidate replaces a selected object. This is a focused compiler
form result; the current frozen selection exposes 88 emitted-form first
barriers after map normalization, so it is not a claim that every selected
object's forms have been repaired.

The eight newly exposed (a) rows were also compiled with the same typed-entry
pipeline and cached compiler plugins: **8 compiled / 0 admitted**. Across
**all 101 current (a) rows**, typed entries compile **100 and admit 0**;
next decisions are **21 (a), 37 (b), 42 (c), and one codegen failure**.
The [fresh 670-row table](cut-decision-table-pinned891-221-20261005.tsv)
includes these actual typed guest diagnostics and every fresh full-load
terminal. The empty object's `LOAD_RESULT 0` is a class (c) loader result,
not admission. Its lack of any loadable program is recorded by M2's existing
source audit.

Compiler form integration was committed and pushed as `81e40e4b`, and the
ABI fix plus current decision table as `40e7c774`. Raw control/candidate
objects, compiler snapshots, updated typed cases, and nine-batch full-load
output are archived in `results/v-type-lowering-20261004.tar.gz`.
**After the ABI change, selected counts remain 891 compiled / 221 admitted;
(a)/(b)/(c) 101/56/513, with zero V admission or composed gain.**

## Current pinned-image cut and terminal-form retry (2026-10-04)

The latest pinned 1,031-function selection has **891 compiled / 222
stock-verifier diagnostic admissions / 669 compiled but rejected**. The
[current per-function decision table](cut-decision-table-pinned891-222.tsv)
contains all 669 rejected roots: **(a) 93 type/provenance loss / (b) 50
source proof failures / (c) 526 import, ELF/map, arena, or emitted-form
failures**. M2's new `cputime_adjust` object stops at the denied
`_raw_spin_lock_irqsave` import (c/U). It contributes one compilation and
zero admissions relative to the preceding 890/222 selection. The 93 (a)
objects and their typed-entry comparisons are unchanged.

This table uses M2's completed nine-batch KVM load in
`results/m2-p-div64-merged-20261004/full-load/` and its exact-object
`io_serial_in` focused admission in `focused-io-serial-load/`: the full
console parser alone counted 221 admissions, and the focused case supplies
the 222nd. The image and frozen libbpf are the same pinned identities
documented below. The raw results have been compressed in place to `.tar.gz`.

Console NMI output split both the case end for `direct_file_splice_eof`
and the next case's begin/object markers. The table parser previously
attached `splice_direct_to_actor`'s static-map error to the preceding root.
[cut_decision_table.py](cut_decision_table.py) now uses intact libbpf
loading/license object identities to delimit the cases. A raw-log regression
confirmed that neither case includes the other's terminal diagnostic. The
preceding root's verifier output itself is interleaved, so its table row
explicitly cites its earlier clean KVM terminal (`unknown opcode 8d`);
all 668 previously rejected objects are byte-identical between the 890 and
891 selections. Its latest load verdict remains failure.

For the remaining helper-ended terminal forms, a focused generic native-cut
and standard LLVM entry-inlining/O2 retry compiled `prepare_creds` into a
well-formed program with terminal exits/jumps. Its source and generated
entry IR retain returns. The real KVM load admitted **0/1**, ending at
`calling kernel function kmem_cache_alloc_noprof is not allowed` (c/U).
The retry imports the allocator whereas the older selected closure retained
allocator source, so this comparison does not isolate a terminator-lowering
rule. No retry was selected. The object, IR excerpts, disassembly, coverage,
and completed guest log are in
`results/v-cut-forms-20261004/terminal-debug/`. No exit was appended and no
substitute result or runtime-check fallback was introduced.

**Measured movement: M2's new compilation moves 890/222 with (a)/(b)/(c)
93/50/525 to 891/222 with 93/50/526; V's focused retry adds zero admissions.
No composed rerun was made by V.**

## Earlier pinned-image cut after merging M2 and V selections (2026-10-04)

The pinned 1,031-function per-function cut now has **890 compiled / 222
stock-verifier diagnostic admissions / 668 compiled but rejected**. This
selection combines M2's two newly compiled, rejected objects with V's
stock-verifier-admitted `do_mmap` static-stack retry. All 890 objects were
loaded in nine completed four-vCPU KVM batches using the exact image
SHA-256 `7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`
and frozen libbpf SHA-256
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
The [current per-function decision table](cut-decision-table-merged890-222.tsv)
records every rejected function's terminal guest or loader message, source
pattern, owner, and typed-entry comparison. First barriers are **(a) 93
type/provenance loss / (b) 50 source proof failures / (c) 525 import,
ELF/map, arena, or emitted-form failures**.

The merged selection is in `results/v-cut-forms-20261004/merged890-222/`.
Its full load admitted **222 versus M2's 221** on the same 890 compiled
roots; `do_mmap` was the sole changed admission verdict. Relative to V's
earlier 888/222 selection, two more roots compile and neither admits. The
one-variable static-stack control for `do_mmap` is documented below; the
older selected object differs in closure shape, so the full-cohort gain
belongs to the replacement variant. No composed BusyBox rerun was made.

M2's new `alloc_pid` object first fails a denied
`kmem_cache_alloc_noprof` native import in the raw guest case (c/U).
`mnt_get_write_access` first fails a per-CPU pointer provenance check
(a/V); a matching-image BTF-typed entry stopped at P's `atomic_add32`
descriptor requirement before BPF codegen. Across the **93 current (a)**
rows, typed entries compiled **77 and admitted 0**; their next outcomes
are **19 (a), 27 (b), 31 (c), and 16 codegen failures**. The latter include
`mnt_get_write_access`. The new typed compile record is in
`results/v-cut-typed-20261004/selected890-q/`.

One unchanged row, `set_next_task_idle`, had its `F_CASE_BEGIN` text split
by a clocksource printk. [cut_decision_table.py](cut_decision_table.py)
now recovers a completed case only when its intact exact object marker and
matching case-end marker bound the raw verifier log. That row's terminal
message is `R1 invalid mem access 'scalar'`; the stock-verifier verdict
did not change. No runtime check, arena compat behavior, or loader success
is counted as admission. **Measured movement this run: 888/222 with
(a)/(b)/(c) 92/50/524 → 890/222 with 93/50/525.**

## Earlier V selected cut: one static-stack admission (2026-10-04)

The pinned 1,031-function per-function cut had **888 compiled / 222
stock-verifier diagnostic admissions / 666 compiled but rejected** after
selecting one generic static-stack retry. All nine four-vCPU KVM batches
completed with the exact image SHA-256
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`
and frozen libbpf SHA-256
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
The [current 666-row decision table](cut-decision-table-pinned222.tsv)
records each terminal message, source pattern, owner, and typed-entry
effect. First barriers are **(a) 92 type/provenance loss, (b) 50 source
proof failures, (c) 524 imports, ELF/map, arena, or emitted-form failures**.
The emitted forms are 13 R11, 13 `callx`, and four invalid terminal forms.

The [generic static-stack pass](static_stack_save.cpp) removed one balanced
`stacksave`/`stackrestore` pair from `do_mmap` (id 12021) with no dynamic
stack allocation. A same-input control compiled without the pass still
emitted R11 and failed the stock verifier; the retry had no executable R11
and passed in the **same matching-image KVM guest**. Both control and retry
used the same pinned IR, compiler pass revision `cd66fbfe`, provider
coverage and targets, image, and loader. The 14-root provider-variant trial
compiled 13 retries; 12 compiled retries met later import or access
barriers, and one stopped at P-owned inline assembly. Only `do_mmap` was
selected. Raw pass logs and paired guest cases are in
`results/v-cut-forms-20261004/r11-pinned221/`.

The full reload used M2's 888 selected objects with only `do_mmap` replaced
(`results/v-cut-forms-20261004/r11-pinned221/selected222/`). It admitted
**222 versus 221**, with **no lost verdicts**; all 888 case decisions and
the frozen loader are under `r11-pinned221/full-selected-load/`.
The earlier selected `do_mmap` object has eight native calls and 36 closure
definitions, while the replacement has seven and 24. Thus the full-cohort
admission delta belongs to this replacement variant; only the same-input
control pair isolates the static-stack rule's admission effect. No composed
equivalence was measured. Two unchanged objects changed *first diagnostic*
without changing verdict:
`delayed_vfree_work` recovered a terminal scalar error missing from the
earlier guest log, while `find_vmap_area` stopped earlier at missing extern
BTF. The current table follows the new raw messages; the first-barrier
counts move **(a)/(b)/(c) 92/50/525 → 92/50/524**. This is one additional
stock-verifier admission, not a composed BusyBox execution gain.

A matching-image BTF-typed entry was also tested for the newly visible
`delayed_vfree_work` scalar row: it reached a negative `work_struct`
container offset and was rejected. Across all **92 current (a)** rows,
typed entries compiled **77 and admitted 0**; next decisions are **19
(a), 27 (b), 31 (c), and 15 codegen failures**. The prior typed trials and
new guest log are in `results/v-cut-typed-20261004/{pinned221,pinned222}/`.
No runtime-checked fallback or arena compat result is counted as
verification. V did not rerun the composed BusyBox oracle in this step.

The 13 current indirect `callx` first failures were retried with the
existing generic whole-LTO indirect-candidate dispatcher on the same pinned
image and provider inputs. **11/13 compiled** and each emitted object had
zero executable `callx`; two stopped at P-owned inline assembly. In a
paired KVM guest all 11 controls failed `unknown opcode 8d`, while **0/11
retries were admitted**. Their next barriers were three scalar
dereferences, one R11, two recursive-call errors, two denied native
imports, and three libbpf load failures. The guest completed all 22 cases
and printed `F_GUEST_END`; raw compilation and guest logs are in
`results/v-cut-forms-20261004/callx-pinned222/`. No retry was selected.
The full cohort therefore remains **888 compiled / 222 admitted**, with
**(a)/(b)/(c) 92/50/524** first barriers; composed movement was not
measured for this trial. Four invalid-terminal-form rows remain in (c):
their emitted diagnostic entries can end after a helper call. Merely
appending an `exit` would invent a return on a path the source treated as
unreachable, so no such bytecode edit or admission is selected.

## Prior pinned-image cut decision table (2026-10-04)

M2's prior selected cut of the pinned 1,031-function cohort has **888
compiled / 221 stock-verifier diagnostic admissions / 667 compiled but
rejected** in nine complete four-vCPU KVM batches. Its
[per-function decision table](cut-decision-table-pinned221.tsv) contains
all 667 terminal guest or loader messages, source paths, patterns, and
first-barrier classes: **(a) 92 type/provenance lost by lowering or entry,
(b) 50 source operations that full types do not prove, (c) 525 import,
loader, map, compiler-generated arena, or emitted-form barriers**.
The exact pinned image SHA-256 is
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
the frozen libbpf SHA-256 is
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
Selection and raw guest coverage are
`/workspaces/canonical/20261004-f696333e3/selected221/` and
`results/m2-u-provider-pinned-20261004/selected-full-load/`.

| First barrier / owner | Terminal message family and source pattern | Rows | BTF-typed-entry result |
| --- | --- | ---: | --- |
| a / V | `invalid mem access 'scalar'`; map-backed entry, source/global pointer transfer, or `void *` field | 71 | See aggregate below. |
| a / V | Map pointer arithmetic with unbounded diagnostic index | 9 | See aggregate below. |
| a / V | Per-CPU pointer provenance lost at entry or transfer | 7 | See aggregate below. |
| a / V | Unknown effect pointer type | 3 | See aggregate below. |
| a / V | Typed embedded container or field offset | 2 | See aggregate below. |
| b / V | Read-only permission (25), bound/loop/alignment (16), pointer-integer operation (9) | 50 | Full types do not prove the first operation. |
| c / U | Native kfunc permission | 147 | Import denied. |
| c / I | Static map linkage (120), missing extern BTF (110), native-data relocation (63), unsupported call ABI (17), loader/other diagnostic (28) | 338 | Import, loader, or incomplete diagnostic. |
| c / V | Invalid BPF form (31), compiler-generated arena scalar access (9) | 40 | 14 R11, 13 `callx`, four invalid terminal forms; arena has no trusted pointer type. |

Of the 92 (a) rows, 90 use native cut objects and two use provider
variants. A matching-image BTF-typed-entry trial originally included 92
native candidates, two of which register-flow review reclassified as
compiler-generated arena (c). The **92 actual (a) rows compiled 77 and
admitted 0**. The first terminal message changed for 71, stayed the same
for six, and 15 failed codegen. The next decisions were **18 (a), 27 (b),
32 (c), and 15 codegen failures**. Both provider rows (`free_to_pcs`,
`alloc_from_pcs`) changed from unbounded map-pointer arithmetic to
unbounded per-CPU-pointer arithmetic, a subsequent (b) proof failure, and
neither was admitted.
The 18 remaining (a) decisions comprise nine scalar
pointer transfers, six typed container/offset accesses, two per-CPU
provenance failures, and one unbounded map-pointer offset. Those 18 and
the 27 (b) rows are import/loader-clear typed trials; none was admitted.
The diagnostic entry comparison used the same pinned LTO IR, guest image,
CPU features, and static libbpf archive; the two provider variants also
used M2's exact prior coverage and per-root target files. It tests a
BTF-typed verification entry, not execution in place or composed behavior.
All **78 compiled trial cases, including one reclassified (c)**,
have complete `F_CASE_BEGIN/END` and `F_GUEST_END`
markers in `results/v-cut-typed-20261004/pinned221/load/guest-0/guest.log`
and `load-provider/guest-0/guest.log`;
the harness returned nonzero after the completed cases when its `f-exit`
path panicked. No runtime-checked fallback or arena compat access counts as
verification.

Nine first scalar failures trace to compiler-generated
`bpf_arena_alloc_pages` scratch addresses and are classified **(c), V**,
not source/BTF type-loss (a). The rejected register is a scalar allocator
return or its truncated derivative. The remaining 92 (a) rows retain
source/BTF provenance candidates, but the typed trial admitted none. No
generic type-recovery retry was selected; a C/LLVM type annotation cannot
grant verifier pointer ownership to a scalar map value or establish the
enclosing object of a negative container offset. The 31 emitted-form first
failures remain V's rule work; previous generic static-stack and indirect
dispatch tests are documented below. **This run moved the observed
frontier from the earlier priority-image 872 compiled / 205 admitted,
56/32/579 to the pinned-image 888 compiled / 221 admitted,
92/50/525.** Different images, compiler selections, and loader inputs
preclude attributing that delta to V. V did not run a composed BusyBox
oracle in this step.

The largest import/loader-clear residual (a) subcluster is nine scalar
dereferences: six kernel pointers copied into BPF data, two scalar output
arguments, and one `void *` source field. For two of the six globals,
`file_systems` and `emptied_ns`, the exact pinned kernel BTF has no `VAR`
entry (`btf__find_by_name_kind` returned `-ENOENT`; raw probe and output:
`results/v-cut-typed-20261004/pinned221/check_globals.{c,tsv}`). The source
declarations provide C types, but neither a typed fentry argument nor an
LLVM cast grants authority to a pointer loaded from a plain BPF data map.
No verifier-approved, semantics-preserving generic rule was demonstrated
for this cluster in the import-clear trials, so it remains rejected.

## Earlier U priority-image cut decision table (2026-10-04)

U's completed priority-image selection of the pinned 1,031-function per-function cut
has **872 compiled / 205 stock-verifier diagnostic admissions / 667
compiled but rejected** in nine matching-image KVM batches. The
[current decision table](cut-decision-table-u-latest.tsv) records every
rejection, its exact terminal guest or loader message, source path and
pattern, owner, and typed-entry comparison. First barriers are **(a) 56
source/BTF type or provenance lost at lowering or diagnostic entry / (b) 32
source operations the stock verifier cannot prove with full types / (c) 579
import, ELF, map, compiler-generated arena, or emitted-form barriers**.
These are first barriers; removing one can expose another. The table is
reproducible with [cut_decision_table.py](cut_decision_table.py), U's
`results/u-provider-lease-20261004/selected-safe/{coverage,bindings}.tsv`,
the full guest logs in `selected-safe-guest/`, and V's typed trial under
`results/v-cut-typed-20261004/u-latest/`. The image SHA-256 is
`c6bd1e7993ab1808310c0ecbf0e6808dc64b66d1489ab461e1a00e4508f39eb8`;
the frozen static libbpf archive SHA-256 is
`a4b7a53989d2d236ba5f45fc6f44c77de1ae4f617d320b75712e380b5f37c092`.

| First barrier | Source or emitted pattern | Rows | Typed-entry outcome |
| --- | --- | ---: | --- |
| a / V | Scalar dereference: diagnostic map-backed pointer or pointer erased by source/global transfer | 43 | All 43 changed terminal message; none admitted. |
| a / V | Per-CPU pointer provenance lost at entry or transfer | 4 | All four changed; none admitted. |
| a / V | Unbounded map-pointer arithmetic on diagnostic argument | 4 | All four changed; none admitted. |
| a / V | Unknown effect pointer type | 3 | All three changed; none admitted. |
| a / V | Embedded container or typed field offset | 2 | Both changed; none admitted. |
| b / V | Read-only authority, bounds/loop, or pointer-integer operation | 32 | Full types do not prove these first operations. |
| c / I | Static map linkage, missing extern BTF, invalid map FD, native-data relocation, unsupported call ABI, or loader diagnostic | 429 | Import, loader, or incomplete diagnostic. |
| c / U | Native kfunc permission | 105 | Import denied before source proof. |
| c / V | Invalid BPF form or compiler-generated arena scalar | 31 | 26 opcode/R11/terminal form and five arena scratch-pointer accesses. |
| c / I | Other verifier or interleaved diagnostic | 4 | See exact terminal messages in table. |
| c / I | Other libbpf open failure | 10 | Stopped at object open. |

The table's **56 (a)** rows all compiled in a matching-image BTF-typed
fentry trial; **0/56 admitted**. Their next barriers are **seven (a), 25
(b), and 24 (c)**. The same trial also included five rows that were initially
misclassified as (a): the rejected register comes from compiler-generated
`bpf_arena_alloc_pages` scratch storage, which the stock verifier treats as
a scalar, often followed by 32-bit truncation. It compiled all **61/61**
objects and admitted **0/61**. Those five are now **(c), owned by V**;
source/BTF pointer recovery cannot prove an arena scalar address. In the
earlier integrated run, eight analogous rows move from (a) to (c).
These decisions use the verifier's register trace, not the mere presence of
an arena call; `proc_self_get_link` also calls the allocator, but its first
scalar failure instead comes from a BPF data-map value and remains (a).
Arena compat isolation is not counted as static verification.

Among the import/loader-clear typed trials, seven still reach an (a)
diagnostic: three scalar pointer transfers and four container/offset
accesses. The two `pcpu_next_*` scalar cases are `int *` output arguments
that remain scalar in fentry context, `wq_worker_sleeping` reads a `void *`
field, and the four container cases include negative embedded-node access
and `vfsmount`-to-`mount` owner access beyond BTF's `vfsmount` boundary.
The verifier did not admit any of these. A pointer annotation or
`bpf_rdonly_cast` cannot establish the required ownership or writable
provenance, so no type-recovery retry was selected. The typed comparison is
diagnostic: it uses the same pinned IR and actual guest feature capture, but
the original selected objects were compiled with U's separate native cut
driver and deleted provider-coverage input. Raw case logs are retained in
`results/v-cut-typed-20261004/u-latest/load/guest-0/guest.log` (all 61
cases complete). The guest printed `F_GUEST_END`; the harness returned
nonzero after its `f-exit` path panicked, so this is a complete focused
verifier diagnostic, not a full-cohort rerun or a composed execution claim.

The 26 current first invalid-form rows comprise 13 R11, nine `callx`,
and four entries whose last instruction is not exit/jump. This new
first-barrier census overlaps the original 30 cases V tested below; U's
newer selection and earlier
import/loader barriers change which form surfaces first. The previous
static-stack and indirect-dispatch retries admitted two original diagnostic
cases without establishing composed execution. No new generic type rule
passed stock verification in this run. **Measured movement from V's
earlier integrated result is 867/187 with corrected (a)/(b)/(c)
87/50/543 to U's newer selected result 872/205 and 56/32/579; the
different image, loader, and selection mean this is a cohort frontier, not
an effect attributable to V's table correction.** No new composed BusyBox
count was measured.

Three R11 first failures are newly exposed relative to V's earlier
integrated selection. The existing generic static-stack compiler rule was
tried against all three on the current priority image. In the focused
matching-image KVM guest, `alloc_file_pseudo` (12838) changed from `R11 is
invalid` to `fd 7 is not pointing to valid bpf_map`: its snapshot was
removed, but it was **not admitted**. `vfs_statx` (12948) changed from R11
to denied `filename_lookup`; the pass reported no snapshot removal, so that
change belongs to the separate cut compilation and is not attributed to the
rule. `map_anon_folio_pte_nopf` (11937) stopped at P-owned inline assembly
before object emission. The control and two retry cases each completed in
the same guest, which printed `F_GUEST_END`; the harness returned nonzero
after its `f-exit` panic. Raw objects, pass logs, and guest cases are in
`results/v-cut-forms-20261004/r11-new-priority/`. No retry was selected:
the completed cohort remains **872 compiled / 205 admitted**, with first
barriers **(a)/(b)/(c) 56/32/579**. No composed count was measured.

## Earlier V integrated cut decision table (2026-10-04)

The pinned 1,031-function cut has **867 compiled / 187 stock-verifier
diagnostic admissions / 680 rejected** in nine completed four-vCPU KVM
batches. Its [per-function decision table](cut-decision-table-integrated.tsv)
records every rejected function, exact terminal guest message, source
pattern, first-barrier class, and BTF-typed-entry effect. The first-barrier
split is **(a) 87 lost type/provenance / (b) 50 source proof / (c) 543
import, loader, map, or emitted-form**. Of (c), 297 are denied native
kfuncs, 85 emitted forms, 68 native-data relocations, and 29 missing extern
BTF names. The forms are 64 indirect `callx`, 18 invalid R11, and three
helper-ended entries. The matching-source registration image is SHA-256
`290bfa776d8feb92106ecd7426152d8d6f0d9b8bd373e8afb63cc213b984bab6`;
the frozen integrated static libbpf archive is SHA-256
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
Raw cases and guest logs are in
`results/v-cut-forms-20261004/corrected-map-callx-integrated-load/`.

This selection combines I's corrected map-symbol relocations (`bf5f1c62`)
with V's previously verified indirect-dispatch retry for
`special_mapping_close`. The focused same-guest pair in
`results/v-cut-forms-20261004/special_mapping_close-pair-load/` rejects
the base object with `unknown opcode 8d` and admits the retry. Its optimized
diagnostic entry does not execute the source indirect call, so this is an
admission, not a composed execution result.

The original **95** candidate rows were tested with the matching-image
BTF-typed entry: **87 compiled / 0 admitted**. Eight were subsequently
identified as compiler-generated arena scalar accesses (c), leaving **87
true (a)** rows: **82 compiled / 0 admitted**, with 75 changed diagnostics,
seven unchanged, and five codegen failures. The typed entry reached a
subsequent verifier access or operation decision without an import or
loader stop for **60** corrected (a) rows: 48 scalar dereferences, seven per-CPU pointer
cases, four map-pointer arithmetic cases, and one container-offset case.
None passed. The four scalar cases newly exposed by correct map identities
compiled 3/4 and admitted none; the later integrated loader exposed four
more, compiled 2/4 and admitted none. Their retained guest logs are under
`results/v-cut-forms-20261004/type-after-corrected-map-fentry/`,
`type-after-lease-fentry/`, and `type-after-integrated-fentry/`. All typed
trials used the same effective pinned compiler inputs. No runtime-checked
fallback is counted as verification.

The table now records each typed trial's *next* class and message. Among the
87 corrected initial (a) rows, typed entry reaches **22 further (a), 38 (b),
22 (c), and five codegen failures**; 22 + 38 is the 60 import/loader-clear cases
above. The largest residual (a) cluster is ten scalar dereferences: six
kernel pointers loaded from diagnostic BPF data, three pointer-to-pointer
output arguments, and one `void *` source field. A compiler cast cannot turn
any of those scalar values into a verifier-trusted kernel pointer. Nine more
are container/offset accesses: three `vfsmount` owner accesses, three
variable-index accesses, and three negative-offset embedded nodes. The
matching LTO IR for `path_get` and `mnt_put_write_access` has a byte GEP at
`vfsmount + 56` while the debug type still names `struct mount *`; typed
entry reaches the stock verifier's `access beyond struct vfsmount` decision.
The stock [`bpf_rdonly_cast`](../../kernel/kernel/bpf/verifier.c) produces an
untrusted pointer and does not prove the enclosing allocation exists, so
using it to force an admission would not satisfy the static-proof rule. The
remaining two (a) rows lose per-CPU provenance and one has unbounded
map-pointer arithmetic. None of these typed retries was selected.

The two additional emitted-form cases exposed by correct map identities,
`lookup_open` (R11) and `evict` (`callx`), were retried with the existing
generic static-stack and indirect-dispatch passes. Both retries stopped at
P-owned inline-assembly codegen before emitting an object; neither was
selected. The original 30 emitted-form cases and their two admitted
diagnostic retries are documented below. No composed BusyBox run or new
workload `D_L` result was measured.

The integrated load also exposed `shmem_file_splice_read` (id 11332) as an
untested R11 case. The existing generic static-stack pass compiled its pinned
source unit, removed one balanced snapshot, and emitted an entry with no R11.
In the same matching-image KVM guest, the baseline object failed with `R11 is
invalid`; the retry reached `R7 invalid mem access 'scalar'` after
`bpf_arena_alloc_pages`. Both completed cases failed admission. The guest
printed `F_GUEST_END`, but the harness exited nonzero because its `f-exit`
path panicked after the cases; this is a focused verifier diagnostic, not a
completed full-cohort rerun. Raw objects, pass log, and guest output are in
`results/v-cut-forms-20261004/r11-shmem-static-stack/` and
`r11-shmem-pair-load/`. With this case and the earlier `lookup_open` codegen
failure, all 18 current R11 first failures have a static-stack trial. No
retry was selected; the completed integrated cohort stays **867/187**, with
**(a)/(b)/(c) 87/50/543** first barriers.

The 867/187 count uses one frozen integrated libbpf archive. A full load
that used a shared archive while it was being rebuilt also printed 187;
that run is diagnostic and excluded. A separate matched loader pair on
these same 867 objects used U's frozen control and arena-release archives:
**160 admitted, (a)/(b)/(c) 53/30/624 → 172 admitted, 58/30/607**,
with 12 gains and no losses. Those two archives skip a native-data map
section used by this selection, causing 164 and 170 invalid-map-fd first
failures respectively; they are evidence for the arena-lease delta, not
the current type-proof frontier. Raw: `results/v-cut-forms-20261004/`
`corrected-map-callx-{control,lease}-load/`.

## Earlier invalid map-export diagnostic (2026-10-04)

Before the corrected map and loader steps, V's selected cut was **867 compiled / 175 diagnostic
admissions / 692 rejected**, with first barriers **(a) 79 / (b) 43 / (c)
570**; its complete decision table is below. I's later 867/174 map-export
load was invalidated: section-symbol relocations bound private maps to the
first map instead of their own identities. Its
[exploratory decision table](cut-decision-table-invalid-map-export.tsv)
retains all 693 guest diagnostics and the observed split **(a) 87 / (b) 50 /
(c) 556**, but it is **not a valid value-preserving compiler result**.
For example, repaired object `927.o` has three `.maps` definitions but its
three executable map relocations still name the `.maps` section symbol;
their distinct map identities are not encoded in the relocation symbol.
Here (a) is lost source/BTF pointer type, (b) is a source operation that
full pointer types do not prove to the stock verifier, and (c) is an import,
loader, map, or emitted-instruction barrier owned by another lane or by V's
emitted-form work. These are first observed barriers; later ones remain.

The invalid attempt made 119 static-map ELF errors disappear and exposed
eight apparent scalar type-loss cases, seven apparent (b) proof barriers,
and 53 more emitted-form errors. The diagnostic first failures included 62
indirect `callx`, 16 invalid R11, and three helper-ended entries. These
movements cannot be promoted to valid cohort gains. Raw KVM logs are in
`results/i-loader-20261004/map-exports-guest/`.

All **87** exploratory (a) rows were tried with a matching-image BTF-typed
fentry: **82 compiled / 0 admitted**; 75 changed their first diagnostic,
seven did not, and five failed codegen. The eight newly exposed rows compiled
**7/8 and admitted 0/7** in
`results/v-cut-forms-20261004/type-after-map-fentry/`. Their next barriers
were two read-only writes, two infinite-loop proofs, one negative container
offset, and two native import or ABI failures. Thus five of these eight
reached a subsequent verifier access or operation decision without an import
or loader barrier; none was admitted. The 79-row and eight-row typed trials
have identical pinned driver inputs and pass revisions on the same guest
image. This comparison remains diagnostic against the map-export controls,
which use a different cut compiler revision. Neither compiler casts scalar
data into trusted pointers nor counts runtime checks as proof.

The exploratory table's largest (a) cluster is **71 scalar dereferences**. Typed entries
compiled 66 and admitted zero: their next barriers split into 14 further
type/provenance errors, 34 source proof errors, and 18 import/loader or
other-lane errors. Twenty-six of the 66 are read-only/write-authority
failures. For example, `wq_worker_sleeping` receives a BTF-typed
`task_struct *`, then loads a `void *` field whose `struct worker *` cast
does not give the stock verifier pointer provenance; `find_filesystem`
loads a native pointer copied into BPF data as a scalar. Those accesses
need a genuine BTF-typed owner or pointer transfer through the component
contract. A type annotation on the scalar LLVM value alone would not prove
the access. The 22 residual (a) errors after typed entry include such
scalar loads, per-CPU provenance, and variable or negative container
offsets. No new compiler retry passed the verifier in this round.

V's valid full selection completed at **867/175** before map normalization.
A full load of that 175-selection after map normalization
completed its first five 100-object batches, then stopped when its frozen
bindings pointed to a now-removed `canonical-provider/objects/12370.o`.
That partial run is in
`results/v-cut-forms-20261004/map-export-selected-load/`; **175 is not a
measured post-export full-cohort result**. I's 174-admission diagnostic
also uses the invalid map identity transformation and is excluded from the
valid admission trend.

The invalid map-export attempt also exposed four more invalid R11 entries. The existing
generic static-stack pass compiled all four from the pinned IR and removed
the stack snapshot from each synthetic entry; their BPF disassembly contains
no executable R11 instruction. A four-case matching-image KVM load admitted
**0/4**. The next first barriers were two denied native imports, one scalar
dereference, and one indirect `callx`. Raw objects and guest output are in
`results/v-cut-forms-20261004/r11-after-map/` and
`results/v-cut-forms-20261004/r11-after-map-load/`. No verified retry was
selected. At that step, the valid full cohort remained **867/175**, with
**(a) 79 / (b) 43 / (c) 570**; no composed BusyBox run was performed.

## Decision table for V's earlier selected cut (2026-10-04)

The original publish-before-trial census was **867 compiled / 173 admitted /
694 rejected** on U's provider-selected, wide-ABI-retried cut. After the
generic static-stack compiler rule and the existing indirect-dispatch retry
below, the full 1,031-function cohort is **867 compiled / 175 diagnostic
admissions / 692 compiled but rejected**. This is the matching-source
generated-registration KVM image (SHA-256 `290bfa776d8feb92106ecd7426152d8d6f0d9b8bd373e8afb63cc213b984bab6`),
not the original exact image used for the older 867/167 census below.
The [per-function decision table](cut-decision-table.tsv) contains all 692
rejections, their exact terminal guest diagnostic, source path, guest log,
cluster, owner, and typed-entry comparison. It is regenerated by
[cut_decision_table.py](cut_decision_table.py) from
`results/v-cut-forms-20261004/callx-selected-load/` and its
selected compilation table. Of the terminal diagnostics, 465 are verifier
messages, 207 are libbpf open errors, 19 are libbpf load errors, and one
guest case lacks a terminal diagnostic. Loader errors are recorded as loader
errors; they did not reach a terminal verifier decision.

Here **(a)** means source/BTF has pointer type information that the lowering
or the diagnostic entry loses; **(b)** means full pointer types do not prove
the observed C operation to the stock verifier; **(c)** is another lane's
import, ELF/BTF, map, or instruction-form barrier. These are *first observed
barriers*, so a row in (a) can encounter a later (b) or (c) barrier. The
counts are **(a) 79, (b) 43, (c) 570**. One previously obscured loader
diagnostic became an actual scalar-dereference message on the repeat guest
load; that is measurement recovery, not a compiler-induced type regression.
No runtime check or compat result is
counted as admission.

| Class / owner | First terminal message family and source pattern | Rows | BTF-typed entry effect on (a) |
| --- | --- | ---: | --- |
| a / V | `invalid mem access 'scalar'`; diagnostic map-backed pointer root (55), kernel pointer stored in BPF data (6), `void *` field (1), output pointer argument (1) | 63 | First rejection changed in 55, unchanged in 4; 4 typed compile failures. **0 admitted.** |
| a / V | `type=scalar/map_value expected=percpu_ptr_`; per-CPU pointer provenance, including 2 pointers stored in BPF data | 8 | First rejection changed in 6, unchanged in 2. **0 admitted.** |
| a / V | `math between map_value pointer ...`; byte arithmetic on a diagnostic map-backed argument | 6 | First rejection changed in 5, unchanged in 1. **0 admitted.** |
| a / V | effect argument `pointer type UNKNOWN`; pointer type lost at effect binding | 1 | First rejection changed; **0 admitted.** |
| a / V | `ptr_group_info invalid variable offset`; container-of or byte-offset struct access | 1 | First rejection changed; **0 admitted.** |
| b / V | `only read is supported`, `rdonly_mem`, or `!read_ok`; source writes through a pointer without stock-verifier write authority | 20 | — |
| b / V | invalid memory/length pair, unbounded range, misalignment, or infinite loop; source range or loop proof | 15 | — |
| b / V | bitwise/shift/arithmetic operation on a pointer; source pointer tagging or integer operation | 6 | — |
| b / V | unmatched preemption enable; source effect scope | 2 | — |
| c / U | `calling kernel function ... is not allowed`; native direct import lacks kfunc authority | 276 | — |
| c / U | `map is exclusively owned ...`; map ownership/lifetime | 20 | — |
| c / U | kfunc is not registered as a KOperation; effect permission | 3 | — |
| c / I | `unsupported map linkage static`; generated map ELF linkage | 119 | — |
| c / I | `bad map relo`; native global or section relocation | 53 | — |
| c / V | invalid opcode/register/last instruction; emitted BPF form | 28 | — |
| c / I | missing extern BTF for native function or global | 29 | — |
| c / I | libbpf load diagnostic or one interleaved/missing guest terminal | 20 | — |
| c / I | unsupported native call ABI or argument type | 16 | — |
| c / I | libbpf open error without a more specific terminal | 6 | — |

The BTF-typed comparison uses a **matching-image, four-vCPU KVM trial**
of all 79 (a) rows in `results/v-cut-typed-20261004/scalar-fentry/`. It
compiled **75/79 and admitted 0/75**. The generic fentry entry uses the
target's BTF arguments instead of synthetic map-backed arguments. It changed
the first diagnostic for 68 rows, left seven unchanged, and failed to compile
four. This comparison uses the same pinned IR and guest image but a separate
cut-capable compiler pass revision (`1ab88fc3`, F pass `91f7e75`); it does
not establish a one-variable admission delta against U's selected objects.
It also does not model native write authority. Among the 75 typed BPF
objects, the next first barriers were 21 (a), 33 (b), and 21 (c); 26 of
the (b) rows say `only read is supported` or reject a write to read-only
kernel memory. The largest initial (a) family, the 63 scalar dereferences,
compiled 59 and admitted **zero**. Its typed entry is a useful provenance
diagnostic, but no verified replacement object exists. A cast of a scalar
loaded from BPF data cannot create kernel pointer provenance, and fentry's
typed read-only kernel pointer does not confer write authority. The
import/loader-clear subset of that same typed KVM run is:

| Initial (a) cluster | Typed entries reaching a subsequent verifier access or operation decision | Admitted |
| --- | ---: | ---: |
| Scalar dereference | 43 | 0 |
| Per-CPU provenance | 7 | 0 |
| Map-backed pointer arithmetic | 4 | 0 |
| Container offset | 1 | 0 |
| Unknown effect pointer | 0; its sole row reached a denied import | 0 |

These are first subsequent barriers, not proof that no still-later import
exists. No composed run or runtime-checked admission is claimed.

## Static stack snapshots: one new stock-verifier admission

The 30 original emitted-form rows split into 14 indirect `callx` opcodes,
13 invalid R11 registers, and three sections ending without `exit` or a
jump. The 13 R11 cases all came from LLVM's `stacksave`/`stackrestore`
intrinsics. LLVM 18.1.3 lowers a snapshot to pseudo register R11, which
the stock Linux 7.1.8 verifier rejects. The generic
[static-stack pass](static_stack_save.cpp) removes a snapshot only when the
function has no dynamic alloca and every snapshot use is its matching
restore. Dynamic-stack and unknown-use cases stay intact. The
[compiler driver](run_static_stack.py) applies the pass to both direct object
codegen and LLVM's assembly fallback; a no-op pass keeps the original IR.
The [host fixture](test_static_stack_save.py) confirms static removal and
dynamic retention.

On a paired 13-root, same-image KVM run, control compiled 13 and admitted
zero; candidate compiled 13 and admitted one. Every candidate object has
zero executable R11 instructions. `alloc_file_pseudo` (id 12838) passed;
the other 12 reached later verifier barriers. Raw control and candidate
objects, pass logs, and guest logs are under `results/v-cut-forms-20261004/`.
The generic [verifier-only selector](select_verified_retry.py) replaced only
the admitted retry. All nine full-cohort KVM batches then completed:
**867 compiled / 174 admitted**, a gain of **one admission** over U's 173,
with no lost admission. The new first-barrier census is **(a) 79 / (b) 43 /
(c) 571**. No composed BusyBox run was performed, so there is no measured
composed-count gain.

## Indirect-call emitted forms on the selected cut

The 14 original `unknown opcode 8d` rows contain BPF `callx` instructions
from unresolved function-pointer calls. I's existing generic whole-LTO
dispatcher compiled all 14 on the same generated-registration guest image;
all 14 resulting objects have **zero `callx` instructions**. One passed the
stock verifier, `special_mapping_close` (id 12044); the other 13 encountered
later verifier or loader barriers. Raw objects, coverage and the completed
KVM guest log are in `results/v-cut-forms-20261004/callx-dispatch/`.

The admission-only selector added that one object to the prior 174-admission
selection. All nine KVM batches then completed at **867 compiled / 175
admitted**, with exactly that one gain and no lost admission. The current
first-barrier split is **(a) 79 / (b) 43 / (c) 570**. This is a diagnostic
load result: the optimized syscall entry for `special_mapping_close` follows
the synthetic root-map path and does not exercise its indirect source call.
The dispatch trial also used the original image's address table because the
generated-registration image retains no symbol table. Its admission does
not establish correct in-place dispatch or composed execution. No runtime
check was counted as admission.

## Helper-ended entries after BTF-typed entry

The other three original emitted-form rows end after helper call 158
(`bpf_get_current_task_btf`) without a BPF `exit`. Appending an exit to
that dead diagnostic path would create a substitute result, so I tested
the existing generic BTF-typed entry on all three. The matching-image KVM
trial in `results/v-cut-forms-20261004/no-exit-fentry/` compiled **1/3**
and admitted **0/1**. `restore_altstack` now has valid terminal exits and
retains its source subprogram, but the stock verifier rejects its
`_copy_from_user` import. `unshare_files` and `prepare_creds` expose LLVM
codegen errors with their typed bodies. No retry was selected. The full
cohort remains **867 compiled / 175 admitted**, with **(a) 79 / (b) 43 /
(c) 570** first barriers. No composed run was performed.

## Current cut-mode type-proof boundary (2026-10-04)

The pinned 1,031-function selected cut has **867 BPF objects / 167 stock
verifier admissions**. The 700 compiled but unadmitted rows and their first
diagnostics are published in [TYPE-PROOF.md](TYPE-PROOF.md) and
[type-proof-split.tsv](type-proof-split.tsv): 72 first-failure type-provenance
candidates (a), 53 observed constraints that full type information alone
cannot clear (b), and 575 import/ELF/BTF/program-form or unclear failures
outside that source-code dichotomy. An exclusive two-class split of all 700
would mislabel those 575 rows, some of which never reach verifier analysis.

The generic matching-BTF fentry trial compiled 124/125 memory/type roots and
admitted 0; adding the existing generic denied-import source fallback compiled
77/125 and admitted 0. Of the 72 (a) candidates, the latter trial compiled
45 and admitted 0. Exact-image BTF VAR import resolved the only relevant
per-CPU target in a two-root KVM pilot but admitted 0/2 because the pointer
was still loaded from mutable BPF-map data. Raw guest evidence is under
`results/v-type-proof-20261004/`.

The remaining typed-entry scalars have three source patterns:
[eight kernel pointers copied into BPF data, four non-struct output-pointer
arguments, and one `void *` field](typed-scalar-origins.tsv). The stock
verifier's syscall program type has no `btf_struct_access` hook
(`kernel/kernel/bpf/syscall.c`); ordinary `PTR_TO_BTF_ID` writes therefore
hit `only read is supported` in `kernel/kernel/bpf/verifier.c`. No compiler
cast can give a BPF-map scalar trusted kernel provenance or make that native
object writable under the stock verifier. No runtime-checked fallback or
substitute return value was added. The measured selected cohort remains
**867 compiled / 167 admitted**, with **72 (a) first-failure candidates /
53 (b) observed first barriers**; no new composed execution is claimed.

## Persistent 1,031-function matching-image rerun (2026-10-04)

The current cohort is the 1,031 exact-joined BusyBox-executed functions from
Linux `f696333e3`; it is distinct from every 993/999-function result below.
The retained image and linked IR are under
`/workspaces/canonical/20261004-f696333e3/` (SHA-256 image
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`,
IR `c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`).
The paired runs use the same pinned `b691a797` compiler and driver stages,
Clang/LLVM 18.1.3, and the stock Linux 7.1.8 verifier in a real four-CPU KVM
guest. Both include the standard dead-entry retry and its admission-only
merge; the only intended compiler input difference is the exact image's
`native-addresses.tsv` passed to the already committed generic callback
initializer rule (`b320bebd`).

| Full cohort | BPF objects | Stock verifier admissions | Missing BTF | Pointer type | Invalid access |
| --- | ---: | ---: | ---: | ---: | ---: |
| M2 standard, no native-address table | 265 | 101 | 78 | 34 | 33 |
| Same compiler with native-address table | 264 | 101 | 69 | 34 | 34 |

The ordinary runs before dead-entry retry admitted 95 each. The address-table
run moved nine first missing-BTF failures to later failures, including seven
of the eight non-`__SCT__` externs. Its only remaining non-static-call extern
is `vdso_fault` loading the live, assembly-defined scalar `phys_base`, which
has no usable BTF VAR. Four moved rows hit unsupported live tracepoint
sections, two hit scalar dereferences, and `memory_open` reaches an indirect
call owned by lane I; `attach_entity_load_avg` and `d_walk` also moved to
loader section failures. None passed the verifier. The one fewer BPF object
is an intermittent LLVM failure in `down_read_trylock`; the standard object
was verifier rejected. `file_close_fd_locked` changed its first-failure label
even though its two BPF objects are byte-identical, so that class movement
is guest diagnostic variation, not an effect of the address rule.

Raw ordinary and retry objects, coverage, and guest logs are in
`results/m2-canonical-f696-20261004/standard-b691/` and
`results/v-f696-native-address-full-20261004/`; the focused eight-function
trial is `results/v-f696-extern-eight-20261004/`. The audit rows are under
each V run's `audit/` directory and
`results/v-f696-standard-merged-audit-20261004/`. One guest printk interleaved
with a verifier terminal line; `audit.py` now records that raw-log limitation
instead of inventing an error. The baseline has 29 scalar dereferences and
four finite-map range errors among its 33 invalid accesses. Its 34 pointer
rejections include native read-only writes, unbounded map arithmetic,
pointer bitwise operations, and loop rejections. Those require different
typed live-state or effect bindings; casting scalars, widening a diagnostic
map, or changing verifier semantics would not repair them.

**Measured movement of this run: zero additional stock-verifier admissions
and zero newly composed BusyBox functions.** The callback rule was already
committed; no further compiler rule was retained from this rerun. The 101
admissions are a census, not evidence of live composition. Arena compat
isolation is not type verification.

## Canonical-input recovery and remaining externs (2026-10-04)

I rebuilt Linux at the original kernel commit `515e6c58c` with Clang/LLVM
18.1.3 and the recorded full-LTO config (SHA-256
`b4443ef57542ef491f73e8f4f262887388f24f180977e8b07990074f6fb8c485`).
The build used the original `7.1.8+` release, host, and timestamp. A second
build also used the original `/tmp/p-atomicxor8-20261003/` source and output
paths. Both produced the same-size 2,851,840-byte image, but neither matched
the canonical image or IR hashes. The original-path build yielded image
`0fe3e9d410e5000314bb7d1a3dba2ad89f979cbeeba85e1a8b689c4095574dc2`
and IR `721a564306e6f6f1482da07f02a56aaf87605daab89b7f98ccd1e76213e9320e`;
the alternate-path build yielded image
`ae7ac1b1a60bce574dd61283c2f2d5197fac1528f54e2df822d9d42a91ddac13`
and IR `aefcacfb7d421b5c767a4665e9d94a7e2afbbc5be114be0161b39c8388b2c36f`.
Resolved configs match byte-for-byte. The original and original-path rebuild
ELFs have equally sized `.text`, `.rodata`, and `.data` sections but differing
contents, so the rebuilt IR is not a matching-image substitute. Raw build
logs, config and hashes are in `results/v-canonical-restore-20261004/`.
I restored the exact retained guest image (SHA-256
`65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`)
at the canonical path. The required linked IR is still absent.

Lane I's separate completed 999-function Step 5 classified seven rows as
`unresolved_external_btf`. Its raw guest logs show actual missing BTF only
for `vdso_fault` and `pmd_install`, both on assembly-defined `phys_base`.
Four rows first fail on the `i_native_calls` map's unsupported static linkage,
and one first fails on a live tracepoint-section relocation. This is a
diagnostic of a different compiler configuration, not a revised standard
999-function count. A generic import of `phys_base` must read its live scalar
value; substituting its address or a copied map value would change the source
operation. No safe rule was landed. **Measured change this run: 0 newly
compiled, 0 newly admitted, 0 newly composed.** The last completed standard
canonical result remains **260 compiled / 101 admitted**, and the separate
lane I result remains **276 compiled / 109 admitted**. The previously
measured four composed BusyBox functions were not rerun. Neither census is
a new rerun after this recovery attempt. Arena compat provides isolation,
not type verification.

## Native global identity comparison trial (discarded, 2026-10-04)

The retained `set_task_cpu` unit compares a task's scheduler-class pointer
with the live `fair_sched_class` address. The splitter copied that constant
global into its native `__fair_sched_class` section, so libbpf could not
relocate the BPF comparison. I tested a generic splitter rule restricted to
global addresses used only by direct equality comparisons and absent from
copied initializers. It substituted the unique matching-image `System.map`
address, without giving the scalar any verifier pointer type. The generated
unit no longer contains `fair_sched_class` and compares against that image
address.

The focused Linux 7.1.8 / Clang-LLVM 18.1.3 four-vCPU KVM run is
`results/v-address-identity-one-20261004/`. It used the retained original
image (SHA-256 `65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`)
and a previously extracted exact-image `set_task_cpu` unit, indexed as 0 in
this one-unit input. It compiled **1/1** and admitted **0/1**. The first
libbpf failure moved from `__fair_sched_class` to the mutable
`__tracepoints` section, whose live contents cannot be copied into a BPF
map. I discarded the candidate rule and restored the committed splitter.
This was a focused diagnostic, not a 999-function canonical rerun. Measured
gain: **0 verifier admissions and 0 composed BusyBox functions**.

The exact canonical linked IR remains unavailable. Two concurrent rebuilds
produced linked IR SHA-256 values
`9293eb77c7054a2a29ef5ba6124c707648bbfb421684adb77a8a663345559c94`
and `16f05b089f65441cf6a03ad7baeac2dede4c760eea9c57ca77eb1002878caa5c`,
neither the manifest's
`6711fdb806cada815cbcc36441cfd07128a445c75a3a8328a47993f7d574b726`.
The last completed 999-function combined result therefore remains **260
BPF / 101 stock-verifier admissions / 4 composed**. No pointer-type or
invalid-access fix was landed; their last comparable first-failure counts
remain 34 and 31. Arena compat isolation is not verification.

## Native callback addresses in copied initializers (2026-10-04)

The splitter now accepts a matching-image `symbol HEX_ADDRESS` table and
uses native function addresses for function pointers in copied global
initializers. A direct call still targets the copied BPF body. This is one
generic native-identity rule, including when a callback body is also in the
direct-call closure. It removes BPF data relocations that libbpf cannot
resolve against local kernel FUNC BTF. A value loaded from the copied table
remains a scalar to the stock verifier; the rule grants no pointer authority.
The trial table was generated from unique names in the canonical image's
`System.map` (SHA-256
`ebe67123546d8c3e715e6897d8a17fab36c12a613217c6d7ae375a879022935a`).
This image booted with relocation disabled. A relocated image needs actual
runtime addresses before using this rule.

In the exact frozen Linux 7.1.8 / Clang-LLVM 18.1.3 matching image, the
eight-row four-vCPU KVM trial at
`results/v-native-initializer-env-eight-20261003/` compiled **8/8** and
admitted **0/8**. Seven missing-BTF failures cleared: `splice_folio_into_pipe`
and `inode_init_always_gfp` reached scalar dereferences; `set_task_cpu`,
`__resched_curr`, `kick_process`, and `call_timer_fn` reached unsupported
native-global sections at libbpf open; `memory_open` reached an indirect-call
opcode owned by lane I. `vdso_fault` still first fails on mutable `phys_base`,
which has no VAR BTF entry and is a scalar load, not a callback initializer.
Raw guest output and the per-function first failures are in that run's
`guests/` and `audit/` directories. **Measured verifier gain: zero; composed
BusyBox gain: zero.**

An ordinary full 999-function KVM trial at
`results/v-native-initializer-missing-machine-20261003/` compiled **260**
and admitted **95**, the same totals as its ordinary control. Missing-BTF
first failures fell **81 to 72**; all eight previously named non-static-call
rows except `vdso_fault` left that class, and two other rows also moved to
later loader failures. This full trial accidentally used the pinned older
machine-import plugin instead of the already-landed preemption-balance rule:
`set_next_task_idle` consequently returned to its preemption-exit rejection.
Its pointer/invalid first-failure counts (35/32) are not a comparable
before/after attribution. The ordinary full trial is retained as raw KVM
evidence, not promoted to a new combined canonical result.

I started a corrected full run with the committed machine pass, then the
shared `/tmp/p-atomicxor8-20261003/` IR and image disappeared before the
splitter could read the IR. The failed setup log is
`results/v-native-initializer-999-20261003/inventory.log`; it has no guest
result. An exact copy of the image survives at
`.build/m3-slice-runtime/original-bzImage` (SHA-256 `65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`),
but no copy of the original linked IR was found. Two rebuilds from the pinned
kernel commit and Clang 18.1.3 produced image SHA-256 values
`d0f1e4bbee438b026e176471c7b44bd44be0082b0640dfa39377b472cc5382f2`
and `f2c049c3e761fd7d16534a3f8927998ed0191b8a34704fb0a147a8f0794246e1`,
with sizes 6,444,032 and 1,950,720 bytes versus the frozen 2,851,840 bytes.
The first used the config fragment; the second used the saved resolved
BusyBox-minimal config. Neither is the canonical matching build, so neither
was used for a census. Build and config logs are in
`results/v-rebuild-canonical-input-20261004/`; the mismatched temporary
outputs were deleted. The six standard dead-entry retry admissions were not
rerun for this rule. The last **completed combined** frozen-set metric remains **260 BPF /
101 stock-verifier admissions**, with four previously measured composed
BusyBox functions. Neither these trials nor their arena compat maps establish
type verification of arena contents; arena compat provides isolation.

The last comparable pointer-type and invalid-access first-failure counts are
**34** and **31** in `results/v-preempt-balance-999-20261003/`. The retained
guest audit shows distinct causes: `__mod_zone_page_state` loads a per-CPU
pointer from a compatibility map, where it becomes a scalar before helper
154; `get_next_ino` writes through a native read-only BTF pointer; and
`recalc_sigpending_tsk` dereferences a pointer loaded from copied map data.
The current compiler has no value-preserving typed live-object binding for
those edges. No pointer-type or invalid-access rule was added or claimed to
admit a function in this step; the removed canonical IR prevents a new exact
999-function KVM rerun of either class.

## Paired TSC and finite per-CPU index trials (discarded)

I tested a pointer-type first failure on a new matching-image BusyBox trace
after the pinned 999-function image proved too old to contain the existing
non-sleeping `bpf_ebpfos_x86_rdtsc` KOperation. An isolated Linux 7.1.8 image
from kernel `0e7d46a0a` and its linked Clang/LLVM 18.1.3 IR have SHA-256
`476ab1d55e4df2bceebd6364ddeaa8d8af75f4160ebfdec549e0dc2e0d8ea4f8`
and `8a6aa8e33cbc4af681b24d599541ce284fd4670d20fd44ba17849405f9db2b4a`.
The real four-vCPU KVM trace in `results/v-tsc-image-20261003/trace/` has
**989 exact BusyBox-executed function joins**, 105,919 entries, and no dropped
events. This is a different cohort from the frozen 999-function canonical
image, so its counts are not a continuation of that baseline.

The compiler candidate routed only plain `rdtsc` to the existing non-sleeping
KOperation; ordered reads kept their original effect. A focused LLVM test
checked both paths. The full same-image comparison used identical IR, image,
selection, and pinned compiler stages except for that machine-import change:

| 989-function run | BPF objects | Stock-verifier admissions | First missing BTF / pointer type / invalid access |
| --- | ---: | ---: | ---: |
| Committed compiler control | 258 | 91 | 81 / 24 / 27 |
| TSC candidate | 257 | 91 | 81 / 23 / 27 |

Raw objects, coverage and KVM guest logs are in
`results/v-tsc-committed-control989-20261003/` and
`results/v-tsc-candidate989-20261003/`. `update_rq_clock` advanced from
"sleepable within non-preemptible region" to an invalid variable offset into
a typed `cyc2ns` per-CPU pointer, but still failed verification. The one
fewer BPF object was `down_read_trylock`, whose full candidate compilation
reported `llvm_error`; the same candidate compiled that function in an
isolated rerun at `results/v-tsc-downread-repro-20261003/`. I cannot
attribute that intermittent compiler result to the TSC rule. **Admissions
changed by zero.** The trial was discarded; it made no change to composed
KVM execution. The eight non-`__SCT__` missing-BTF first failures named in
the 999-function audit below remain the same eight functions and symbols in
both 989-function arms.

A second generic late-IR trial expanded three volatile loads from a two-entry
per-CPU array with a proven `index & 1` into separate constant-offset reads.
For `update_rq_clock`, the stock verifier then reached unbounded arithmetic
on the synthetic 4096-byte entry-root map and still rejected it. The selected
KVM run is `results/v-tsc-index-one-20261003/` (**1 BPF / 0 admitted**).
This trial was also discarded; the synthetic map cannot supply the live native
pointer or a bound for that later access. Neither trial changed verifier code,
limits, or kernel source. The frozen 999-function result remains **260 BPF /
101 admitted** from the prior run; it was not rerun here because no compiler
rule was retained. No additional composed BusyBox function was measured.

## Full-set pointer-graph guard trial (discarded)

The stock verifier rejects two compiled functions after reading beyond a
synthetic stack mirror: `hrtimer_update_next_event` receives a 56-byte
diagnostic object although a reachable clock-base array access can reach
offset 2048; `__dequeue_entity` can follow a merged tree pointer beyond a
40-byte diagnostic child. The emitted BPF objects and paired two-function
KVM logs are in `results/v-stack-two-baseline-20261003/` and
`results/v-stack-two-guard4-20261003/`. The candidate kept the checked map
input when graph inference failed or a child pointer escaped its modeled
uses. It left the source function bodies and the stock verifier unchanged.

The required 999-function KVM rerun, with the same frozen image/IR and pinned
compiler except for this entry-root pass trial, is
`results/v-root-graph-complete999-20261003/`. **Compiled BPF fell from 260
to 258 and stock-verifier admissions fell from 101 to 93**; there were no
new admissions. Eight prior admissions were lost, including six that
subsequently reached missing-BTF externs. First failures moved from
75/34/31 to 81/23/46 for missing BTF, pointer type, and invalid access,
respectively; one became a verifier timeout. The trial was discarded and
the compiler files restored. This result shows that dropping incomplete
diagnostic mirrors alone cannot supply the missing live object pointers;
the measured change landed in the compiler is **zero**. The earlier four
composed BusyBox functions were not rerun or expanded by this trial.

## Current M2 round and initializer-only native references

The newer `m2-canonical-u-feature-20261003` matching-image KVM round has
999 selected functions, **260 BPF objects**, and **101 stock-verifier
admissions**. Its first-failure classes include 75 missing BTF externs,
35 pointer-type failures, and 30 invalid accesses. The raw audit is
`results/v-current-u-feature-audit-20261003/`; `audit.py` now stops at the
next case marker when a guest log has a complete verifier report but loses
its end marker (observed for `__d_lookup_unhash`).

Eight of the 75 missing-BTF first failures do not name a `__SCT__` static
call: `vdso_fault` (`phys_base`), `set_task_cpu`
(`__traceiter_sched_migrate_task`), `__resched_curr`
(`__traceiter_sched_wake_idle_without_ipi`), `kick_process`
(`native_smp_send_reschedule`), `call_timer_fn`
(`__traceiter_timer_expire_entry`), `splice_folio_into_pipe`
(`page_cache_pipe_buf_confirm`), `inode_init_always_gfp` (`no_open`), and
`memory_open` (`null_lseek`). The old six-row count below belongs to a
different 993-function cohort and an earlier first-failure frontier.

A splitter trial marked function addresses in copied global initializers as
typed `.ksyms` declarations. All nine selected functions compiled in the
real KVM trial at `results/v-btf-init-nine-20261003/`; one passed the stock
verifier, the same one (`__hrtimer_setup`) already admitted in the full
baseline. `kick_process` moved from missing BTF for
`native_smp_send_reschedule` to missing BTF for a `__SCT__` static-call
symbol; **admissions moved 1/9 to 1/9, a gain of zero**. The other seven
non-static-call first failures persisted. For example, the sliced IR has a
typed `.ksyms` declaration for `no_open`, but LLVM emits its address only as
an `R_BPF_64_ABS64` relocation in `.data.rel.ro` and emits no BTF FUNC for
that declaration. This libbpf loader collects program relocations for
instructions and does not resolve a native function address embedded in a
normal data-map initializer. Producing BTF metadata alone would leave that
table field unbound. The trial splitter change was discarded: a generic fix
must preserve the table's live native-function identities through a valid
component binding. `phys_base` is mutable native data and needs a separate
value-preserving import. No verifier rule or limit was changed.

The 35 pointer-type rows are several distinct native/BPF boundary problems,
not one failed pointer analysis. For example, `mnt_put_write_access` passes a
4096-byte compatibility-map pointer loaded from `mnt->mnt_pcp` to
`bpf_this_cpu_ptr`, which correctly requires a per-CPU pointer; six per-CPU
allocator rows form unbounded offsets into finite compatibility maps; and
five rows try to write native kernel pointers that the stock verifier permits
only to be read. Casting these pointers or widening the map cannot establish
the missing identity, ownership, or bounds. The invalid-access examples
below likewise need a typed live-object binding. This follow-up made no
compiler change, so the measured full-set result remains **260 compiled /
101 admitted**, with no new composed KVM execution claim.

For four bounded-map first failures, an 8192-byte diagnostic root was tested
on the same frozen image and IR in a four-function KVM batch at
`results/v-invalid-bounds-four8192-20261003/`. All four compiled and **none
verified**. `mod_node_page_state` advanced to a scalar-versus-per-CPU-pointer
error; `pcpu_block_update_hint_alloc` and both interval-tree insertions still
had map range failures. This confirms that changing this map's size is not
a general invalid-access fix. The measured admission change is **zero**.

## Native function references on the current 999-function cohort

The current matching-image cohort is
`experiments/m2-busybox-set/canonical-executed.tsv` (999 functions). Its frozen
IR SHA-256 is `6711fdb806cada815cbcc36441cfd07128a445c75a3a8328a47993f7d574b726`;
the guest image SHA-256 is
`65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`.
The compiler and driver are pinned to `c713839afe03e70862c33df6f2a7b6d8cb1daf1e`,
with Ubuntu Clang/LLVM 18.1.3 and Linux 7.1.8's stock verifier in real
four-vCPU KVM batches. M2's frozen bound pairs, KOperation IDs, and lowering
table were reused.

The splitter previously emitted an address-referenced source function as a
declaration without its prototype debug type. For a native function with a
matching FUNC BTF entry, the BPF relocation then had no usable typed symbol.
The generic rule retains the source prototype as a `.ksyms` declaration for
functions reached by an instruction address operand but not copied into the
BPF call closure. It also emits referenced globals and closure bodies in
source order, so cloning order does not depend on `DenseSet` layout. No
verifier code or limit changed.

Paired full-set KVM runs, with the same splitter and compiler snapshots except
for an experiment-only on/off switch for the native reference rule, gave:

| Run | Ordinary BPF / admitted | With M2 dead-entry retry | Missing-BTF residue |
| --- | ---: | ---: | ---: |
| Rule off | 259 / 94 | 259 / 100 | 76 |
| Rule on | 260 / 95 | **260 / 101** | **75** |

Raw output is in `results/v-native-ref-control999-20261003/` and
`results/v-native-ref-candidate999-20261003/`, including `btf-retry/`,
`btf-merged/coverage.tsv`, and guest logs. `__hrtimer_setup` is the one new
admission: libbpf resolves `hrtimer_dummy_timeout` to matching-image FUNC BTF
ID 36401 and the stock verifier admits the BPF program. The source-order
change caused LLVM 18.1.3's BPF debug emitter to crash on `down_read_trylock`
in the rule-off control; with the rule on it compiles but fails pointer-type
verification. The published M2 baseline was 260 / 100, so the landed rule's
measured movement is **+0 compiled, +1 admitted** versus that baseline.
The 75 remaining missing-BTF failures include live static-call symbols that
need update-preserving binding; I owns indirect calls. Verifier admission is
not live composed execution, and arena compat isolation is not verification.

## Indexed per-CPU null edge and pointer-type rejections

The machine-import pass turns an indexed per-CPU address into helper 153 and
adds a null branch before using the pointer. That compiler-generated branch
returned immediately even when a source `preempt_disable()` had executed.
For `set_next_task_idle`, the stock verifier reported `BPF_EXIT instruction in
main prog cannot be used inside bpf_preempt_disable-ed region` on that edge.
The generic rule now computes the matched preemption depth through the source
control-flow graph. If every path to the generated branch has the same known
depth, the null edge calls `bpf_preempt_enable()` that many times before
returning. Ambiguous depths retain the old output; valid helper results still
follow the source path. The one-function KVM trial is in
`results/v-preempt-null-one-20261003/`.

A full 999-function rerun with the same pinned compiler, image, IR, and M2
retry is in `results/v-preempt-balance-999-20261003/`. It compiled **260**
and admitted **101**, unchanged from the native-reference baseline. The
pointer-type first failures moved **35 to 34**; invalid-access first failures
moved **30 to 31**. `set_next_task_idle` alone changed class: after the
balanced null edge, verification reaches a scalar dereference of a pointer
loaded from per-CPU compatibility storage. No other per-function compiler or
verifier outcome changed. The measured gain in admitted functions is **0**;
the previously measured four composed BusyBox functions are unchanged.

The remaining invalid-access cases include pointers loaded from copied data
maps that become verifier scalars, and null synthetic entry arguments whose
native typed roots are unavailable. A generic fix needs a value-preserving,
typed component binding for those edges. Reading arbitrary scalar addresses
through a probe helper or casting them to a BTF type would conceal the missing
pointer proof and is not an accepted verifier fix.

## Invalid-access follow-up

The current merged 999-function run has **31** invalid-access first failures:
27 scalar dereferences and four bounded-map offset failures, extracted from
raw guest logs by `audit.py` into
`results/v-preempt-balance-999-20261003/audit/`. For example,
`recalc_sigpending_tsk` loads `t->signal` from a 4096-byte compatibility map
at offset 1488; the verifier correctly treats the loaded bits as a scalar and
rejects the following dereference at offset 80. The source pointer graph has
an external call escape and a 1552-byte root, so its current finite stack
mirror cannot supply that native pointer identity. `lookup_constant` has an
unbounded string traversal and an unbound string argument; it also fails after
a typed fentry trial (`results/v-lookup-fentry-one-20261003/`).

`mod_node_page_state` first accesses a real field at offset 4160, beyond the
4096-byte diagnostic map. An experiment with an 8192-byte map
(`results/v-pgdat-root8192-one-20261003/`) cleared that bounds error but
then failed because a loaded per-CPU pointer was scalar; it admitted **0/1**.
`get_task_pid` with a typed fentry argument cleared its initial scalar access
but then failed on a native `struct pid` refcount write that the verifier
correctly permits only as a read
(`results/v-taskpid-fentry-one-20261003/`, **0/1**). No verifier budget or
semantic rule was changed. The measured movement from these invalid-access
trials is **0 compiled and 0 admitted**; no invalid-access compiler rule is
landed. A live typed pointer binding and a corresponding policy-free write
operation would need to be established before these source operations could
run as composed components.

## Historical 993-function audit

Input: the older 993-function selection in
`results/m2-root-layout-20261003/merged/coverage.tsv` and the raw guest logs
named by each coverage row. `audit.py` extracts the named first missing BTF
symbol or the terminal stock-verifier diagnostic for each of the three
assigned rejection classes. Raw per-function rows and grouped counts are in
`results/v-verifier-canonical-20261003/`.
The guest reports Linux 7.1.8; the matching image SHA-256 is
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The compiler reports Ubuntu Clang/LLVM 18.1.3.

The 74 `unresolved_external_btf` rows have **68 first failures at `__SCT__`
static-call trampolines**, including three packed ABI names. The other six
first fail on `phys_base` (one), `hrtimer_dummy_timeout` (two),
`page_cache_pipe_buf_confirm`, `no_open`, and `noop_llseek`. The existing
dead-entry-pruning retry is included in the merged count. The trampoline
calls are live direct-call relocations in BPF output, so dropping them or
binding them permanently to their initial target would change native static
call behavior. U's section-convention pass owns the generic static-call-key
lowering. The six other imports need value-preserving bindings; the first
failure does not reveal later imports in a closure.

The 35 rows classified `verifier_pointer_type` do not share one terminal
diagnostic: six report unbounded map-pointer arithmetic, six report an
infinite loop, nine report writes to read-only pointers, two report an
untyped atomic-effect argument, and the rest cover pointer operations,
per-CPU argument types, stack reads and a sleepable effect under disabled
preemption. The 31 `verifier_invalid_access` rows have 28 scalar
dereferences and three out-of-range map accesses. These are terminal raw
diagnostics, not assumptions from nearby register state.

No compiler rule or verifier-admission change is claimed by this audit.
The existing 254 BPF / 97 verifier admissions / four composed KVM functions
remain the measured baseline. Arena compat isolation is not verification;
synthetic-entry admission is not live component execution.

## Native storage read consumer (2026-10-06)

The C++ LLVM trial types 489 reads in 133 cuts but gains no admissions;
`89d9b53a` retains it as an experiment, with product-pass edits removed.
Seventeen LLVM/libbpf fixtures pass. Fresh stock KVM on R's frozen 1,062-root
matching image admits **21/791**, classes **205/46/519**, with no verdict change;
21 bind, 18 run clean, **6,324 compiled calls / zero fallbacks**, output equal
to native. None of the admitted objects has a rewritten read. Original
1,031-cohort exact-object reload remains **9/784**, classes **24/17/734**.
The original form audit is clean. Correction: the older matching audit
looked up the fatal-call flags through a stale function label; actual BTF-ID
matching finds `KF_NORETURN`, so its private terminal is valid. See the
[native-result report](KOPERATION-RESULT-TYPES.md). See [the report](BTF-STORAGE-READS.md) and
[complete comparison](btf-storage-reads-20261006.tsv).
Raw: `results/v-btf-storage-reads-20261006.tar.gz`.
**End counts: original 9 accepted (24/17/734); frozen matching 21 accepted
(205/46/519); 18 clean composed, V gain 0.**

## Native pointer-field read consumer (2026-10-06)

The optional C++ LLVM/libbpf pass in `c42ba29d` types 109 reads in 40 cuts;
eight host cases pass, including preservation of original pointer null tests.
Corrected stock KVM on the frozen 1,062-root matching cohort admits **21/791**,
classes **203/46/521**, with no verdict changes. KVM binds 21, exercises and
runs 19 cleanly, with **5,140 compiled calls / zero fallbacks** and native
BusyBox equality. Both already-admitted rewritten providers run. The extra
exercised provider has unchanged executable bytes; **V gain 0**. The initial
wrong-runtime-address-table variant is excluded and retained as a diagnostic.
Correction: actual BTF-ID matching finds `KF_NORETURN` on the old recipe's
private fatal-call terminal, so it is valid. Zero new indirect-call forms or
reserved-register operands occur. The original
1,031 cohort is not rerun and remains last verified **9/784**, **24/17/734**.
See [the report](BTF-POINTER-READS.md), its native KOperation return-type
handoff, and [the complete comparison](btf-pointer-reads-20261006.tsv).
Raw: `results/v-btf-pointer-reads-20261006.tar.gz`.
**End counts: original last verified 9 accepted (24/17/734); frozen matching
21 accepted (203/46/521); 19 clean composed, V gain 0.**
