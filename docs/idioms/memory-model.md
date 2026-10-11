# Memory model: checked typed pointer stores

Option **(b)** is approved (operator, 2026-10-10). Work continues without an
operator wait: counterexamples correct the end-state rule, and the operator may
redirect it. Linux addresses/layouts stay unchanged; the generic upstreamable
verifier extension adds checks and changes no budget. [Design](../design.md#verification).

## Rule

Kernel code loads pointers from objects and writes through them. Stock
`PTR_TO_MEM` loads return scalars; supported BTF walks retain pointee types.
Component arguments use actual BTF global contracts, trusted only where source
entry/caller invariants justify it. L1 checks the active function's exact IR
write set, including inlined writes (`func_info_idx`), not a union of globals'
permissions. Every pointer store checks width/bounds, BTF pointee/interior
address, nullability, address space and modeled reference/RCU/ownership lifetime
before any subsystem write hook. Acquired references cannot escape without
modeled transfer; expired or explicitly untrusted values reject. Other object
lifetimes follow preserved Linux locking/RCU/refcount discipline and are **not
proven in general**.

Every pointer field has one image-wide nullability fact shared by its readers
and writers. Non-null requires every writer to store a verified non-null
pointee. Initializers, partial/bulk/assembly writes and unresolved aliases must
be included; an unverified writer makes the field nullable. NULL or maybe-NULL
cannot enter a published non-null field. A nullable reload stays maybe-NULL;
a write through it requires the **source's** NULL check. The compiler inserts
no check, mask or substitute representation. Exact type/field authority alone
never establishes a valid destination.

Fresh, exclusively owned, unpublished objects may contain NULL during
construction; publication requires every non-null field initialized and
modeled lifetime intact. Source nonzero/poison addresses are never pointee
proofs. PX2's [phase control](../../experiments/proto/list-tree-writer-phases/README.md)
observes NULL sort links/hlist terminators/tree children and poisoned deleted
links. Stronger linked/mutation-phase facts require checked obligations, not
blanket list annotations. Switches preserve those facts or quiesce, migrate
and reverify all affected users.

Last-resort annotations live in one separate file, with a justification each,
at type/field level only. They add obligations checked at every store, never
unchecked assumptions or per-function exceptions. [SSA origin accounting](../../experiments/u-imports/pointer-origins-20261010.md)
excludes integer addresses and unproved loads/calls. Effective facts stay
nullable. **Annotations added: 0; no read promotion or general phase proof.**

## Current decisive control

Four-vCPU KVM, LLVM 18.1.3, pahole 1.31, unchanged limits:
**12 admit / 38 reject**, two prerequisites unmeasured. Actual program BTF and
independent global contracts are checked. Negative programs are never executed.
[Every verdict/message and identities](../../experiments/u-imports/typed-store-landing-20261010.md),
[52-row CSV](../../experiments/u-imports/typed-store-landing-20261010.csv).

| Case | Result; verifier message/instructions |
| --- | --- |
| NULL publication/reload/unchecked destination | Reject, 8: `R3 invalid mem access 'ptr_or_null_'` |
| Same expression with explicit source NULL condition | Admit, 13; load only |
| Loaded-pointer write unchecked / source checked | Reject, 5 / admit, 10 |
| Complete source-checked insertion | Admit, 13; 64/64 full topology/effects match separate native Linux |
| Canonical two-level read (`device_is_bound`) | Trusted/untrusted admit, 16; 64/64 native read results match |
| Scalar 7 / immediate or atomic 7 | Reject: `stored value is not a BTF pointer` / `immediate is not a nullable null pointer` |
| Incompatible pointee / address space / partial store | Reject: `incompatible BTF pointee` / `incompatible address space` / `cannot access ptr member prev ... size 4` |
| Missing field / authority only for another global | Reject, 5: `field authority missing for func#1` |
| Expired RCU / expired reference / acquired-reference escape | Reject, 7/10/8: untrusted or expired / not a BTF pointer / ownership transfer required |
| Live RCU pointer into ordinary field, directly / after an ordinary parent walk | Reject, 7/9: `RCU lifetime would escape through ordinary field` |
| NULL into stock-never-NULL task fields | Reject: `NULL violates read-side nonnull field`; cgroups field absent, unmeasured |
| Invalid global argument, correct BTF | Reject, 2: `Caller passes invalid args into func#1` |
| Loaded pointer into global `task_prio` | Untrusted contract admits, 9; trusted rejects, 3 after conservative nullable reload |
| Canonical LRU, includes list add/del | Reject, 29: `R1 invalid mem access 'ptr_or_null_'` |
| Canonical hlist add / delete | Add rejects, 21: `R4 pointer arithmetic on ptr_or_null_ prohibited`; delete unresolved `kfree`, no verifier verdict |
| Canonical rbtree insert / erase | Reject, 9/16: `R3/R4 invalid mem access 'scalar'` from integer parent addresses |
| Original-storage per-CPU struct read/write | Admit, 4/5; load controls only |
| Current-task helper / actual slot | Helper admits, 9; slot rejects, 4: `R1 invalid mem access 'scalar'` |
| Scalar CPU slots | Reads admit, 4; writes reject, 3: `R0 cannot write into rdonly_mem` |

The [typed-area control/CSVs](../../experiments/u-imports/percpu-area-20261011.md)
now admits scalar-field reads/writes through the original section's typed
base: 3 admits / 6 required rejects, 1,024 private-field effects matching
separate native Linux. Bounds, wrong pointees, missing authority and
NULL-reload destinations reject. Area metadata remains opt-in until compiler
bindings and writer tables migrate; no canonical admission, annotation or
read-side promotion is claimed.

## Implementation and remaining obligations

Kernel **`094d11884` is pushed**: generic stored-value/lifetime checks,
per-function L1 authority, conservative nullable reloads and RCU field contracts.
The eleven-instruction RCU publication counterexample now rejects directly and
after an ordinary parent walk. The private execution fixture stays outside the
kernel gitlink. Earlier real-LRU matches do not establish strict admission.
[Historical controls](../history/2026-10-10-memory-model-strict-control-history.md).

[C++ writer accounting](../../experiments/u-imports/pointer-field-facts-20261010.md)
visits all 20,965 canonical functions and resolves 2,824 pointer slots, including
NULL stores/initializers and conservative unresolved writers. Effective facts
remain nullable: **no read promotions**. Named write sets bind to final global
records before load. Fixed-array destinations keep original source bounds
checks; LRU reaches its unchecked nullable destination and rejects at 29.
[Compiler-to-loader evidence](../../experiments/u-imports/load-authority-20261011.md)
retains 12 admits / 38 rejects / two unmeasured prerequisites. Construction,
publication and tagged-parent proofs remain open.

[Compiler object readers](../../experiments/u-imports/typed-object-arguments-20261011.md)
now emit stock untrusted BTF argument contracts for source read-only,
scalar-returning globals with matching accessed layouts. Canonical read:
17 instructions, 64/64 separate native matches; loaded task pointer into global
`task_prio`: admit, 8, load only. Writer emission is withheld after the LRU
candidate rejects at its caller. Typed writer producers, pointer exports and
CPU storage now follows the original-symbol rule below. Writer producers and
pointer exports remain open; no non-null/ownership fact or annotation is added.

[Original-symbol CPU lowering](../../experiments/u-imports/percpu-symbols-20261011.md),
kernel **`0a490e24d`**: KVM admits five valid producer/read/write cases and
rejects six malformed-origin, bounds, nullable-destination or wrong-value
cases ([each verifier message](../../experiments/u-imports/percpu-symbols-20261011-verdicts.csv)).
Direct reads remain single GS instructions; explicit selection preserves its
source point. Canonical RCU global admits (23 processed instructions);
compiler-emitted current-task/source `task_prio` matches 5/5 separate native
priority cases. Original scalar slots remain read-only. The final-name binder
now recognizes WK's exact reversible function encoding and rejects ambiguous
owners: canonical `rq.idle_state` write reaches `stored value is not a BTF
pointer`; authority assigned only to the caller still rejects `field authority
missing for func#1`. Neither write executes. Shared deltas, remote/allocation
producers and remaining GS RMW/cmpxchg remain open; no WK gain claimed.

[Immediate GS stores](../../experiments/u-imports/percpu-stores-20261011.md)
reuse that same field table and generic stored-value check: four widths and
NULL admit; missing/another-global authority, scalar pointer poison, invalid
origins/bounds, malformed immediates and NULL-reload destinations reject.
The separately executed instruction-family source matches 1,024 native record
effects; its canonical core caller emits, with WK admission still pending.
Annotation count remains **0**; no field is promoted to non-null.

[Register GS stores](../../experiments/u-imports/percpu-register-stores-20261011.md),
kernel **9aa2fda47**, preserve the actual input type through selection in
explicitly clobbered r6. KVM admits six cases and rejects twelve; the
[verdicts](../../experiments/u-imports/percpu-register-stores-20261011-verdicts.csv)
retain every message. The source global's unchecked nullable IO rejected;
an explicit diagnostic source check repairs it. Its 1,024 separately executed
native records match; canonical `cr4_init` only emits so far. No pointer fact
or annotation is added; whole-image gain remains pending.

[Proof/native scratch repair](../../experiments/u-imports/locked-bits-20261011.md),
kernel **545b245f4**: local and locked bit operations now clear their scratch
register in both proof and native emission. An LLVM clobber alone left a
different verified value; both initialized-stack counterexamples returned
777 before repair and zero afterward. All 20 final controls pass, with eight
required refusals; 1,024 separate-native source effects match. No pointer fact,
lifetime promotion or annotation is added.

[GS arithmetic and write footprints](../../experiments/u-imports/percpu-arithmetic-20261011.md),
kernel **e87ba7d05**: 24 valid forms / 10 refusals, two canonical accounting
globals admitted, 1,024 separate-native records. Vector u64 lanes and source
constant joins retain destination authority; no stored-value, lifetime or
non-null fact is inferred. Annotations **0**; WK gain pending.

Typed JIT reads can yield zero where native Linux faults or exception recovery
retains a sentinel. Valid-object differentials do not resolve that semantic
difference. WK `001808Z` screened 4,216/20,965 potentially relevant first failures
(20.1%), **not predicted admissions**; overlapping blocked closures cannot be added.
[Earlier options](../history/2026-10-10-memory-model-before-store-control.md).
