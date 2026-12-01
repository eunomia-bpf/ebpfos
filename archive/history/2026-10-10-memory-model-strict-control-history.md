# Memory-model control history, through 6aca6a49f

Historical snapshot, not the current rule. [Current model](../idioms/memory-model.md).

# Memory model — approved rule, destination-validity counterexample

Option **(b)** is approved (maintainer, 2026-10-10): generic typed pointer stores,
L1 per-function field authority, unchanged budgets and Linux addresses/layouts.
The real LRU writer now admits and matches native Linux, but a load-only
**NULL destination also admits**. The rule is being extended with destination
nullability (below); the corrected control rejects it. Work continues without
waiting. The temporary diagnostic is not a product kernel rule; no compiler
rollout or WK admission increase is claimed.

## Requirement and approved boundary

Linux loads pointers from objects and writes through them. Stock bounded
`PTR_TO_MEM` loads return scalars; BTF walks preserve supported pointee types
and field facts. Destination permission alone previously admitted scalar 7.
The generic store rule checks pointer-field bounds/width, BTF pointee/interior
offset, address space, effective read-side nullability/trust, modeled lifetime,
and the active global function's authority (`func_info_idx`). It runs before
subsystem write hooks. Nullability uses the same stock field/type predicates
as reads, including facts a later reader obtains inside RCU.

[The approved design](../../docs/design.md#verification) requires live references, RCU
scope or ownership transfer **where the verifier models them**. Other object
lifetimes follow preserved Linux locking/RCU/refcount discipline and are not
proven in general. The previous same-owning-allocation requirement on *every*
store exceeded this boundary. The corrected diagnostic permits ordinary
borrowed-object publication, rejects explicitly untrusted/expired values,
requires read-side trusted fields to receive trusted values, checks live RCU
scope, and rejects acquired-reference escape without modeled transfer.
No read analysis or budget is weakened.

### Strict destination rule

Every pointer field has an image-wide nullability fact. A field is non-null
only when every writer, including initialization and bulk/assembly writes,
stores a pointer verified non-null; unresolved aliases or unverified writers
make the field nullable. Compiler proofs are candidates until all reached
writers pass the generic check. The L1 image table is shared by readers and
writers and stays consistent across linking, replacement and migration.
NULL or a maybe-NULL value cannot enter a published non-null field. A load
from a nullable or unknown field retains `PTR_MAYBE_NULL`; using it as a
write destination requires the original source's NULL check. The compiler
inserts no check, mask or substitute representation.

Fresh, exclusively owned and unpublished objects have a construction phase:
their fields may be NULL before initialization. Non-null facts cannot be
used for reads during construction, and publication requires initialization
of all non-null fields. Reference/RCU/ownership checks remain independent
obligations; construction does not waive them. Epoch replacement must retain
the same facts or reverify all readers and writers with the migrated state.

## Initial decisive matrix, 2026-10-10

Linux **#2**, kernel base `39766d799e0f`, diagnostic L1, SHA `1fd938cf3f334496…`;
LLVM 18.1.3, pahole 1.31, canonical configuration, four vCPUs, unchanged limits.
**41 actual verdicts: 14 admit, 27 reject; one untested prerequisite.** The ledger
includes a repeated rejected LRU load. Source functions and raw writers have
usable program BTF, named global parameters and independent validation.
Successful messages below are `processed N insns (limit 1000000)`; rejected
messages omit the common `pointer store:` prefix.

| Case | Verdict / decisive verifier message |
| --- | --- |
| Original unadapted `__bpf_lru_node_move_to_free`, trusted global | Reject, 13: `stored value is untrusted or expired`; source-view follow-up below admits |
| Same real writer, untrusted global / no field table | Reject, 13: `destination is not writable` / `field authority missing for func#1 type=28802 off=56 size=8` |
| Loaded-pointer write (`next->prev`), independently checked raw global | Admit, 7; complete four-store insertion admits, 11 |
| Omitted field / authority belonging only to another global | Both reject: `field authority missing for func#1 type=37458 off=8 size=8` |
| Scalar 7 / immediate 7 / atomic add of 7 | Reject: `stored value is not a BTF pointer` / `immediate is not a nullable null pointer` |
| Incompatible pointee / per-CPU value in ordinary pointer field | Reject: `incompatible BTF pointee` / `incompatible address space` |
| Partial pointer store | Reject: `cannot access ptr member prev with moff 8 in struct list_head with off 8 size 4` |
| Live RCU publication / store after actual RCU unlock | Admit, 9 / reject, 7: `stored value is untrusted or expired` |
| Acquired reference published then released | Reject, 8: `acquired reference needs ownership transfer` |
| Store after actual `bpf_task_release` | Reject, 10: `stored value is not a BTF pointer` |
| Invalid argument to actual global `task_prio`, correct BTF | Reject, 2: `Caller passes invalid args into func#1 ('task_prio')`; `R1 type=scalar expected=ptr_, trusted_ptr_, rcu_ptr_` |
| Invalid context argument to independently checked writer | Reject, 2: `arg#0 expects pointer to ctx` |
| Two-level canonical `device_is_bound`, trusted/untrusted globals | Both admit, 16; `Validating device_is_bound() func#1...` |
| Loaded `group_leader` passed to global `task_prio`, trusted/untrusted | Both admit, 9; `Validating task_prio() func#1...` |
| Current-task typed helper into actual global `task_prio` | Admit, 9; helper typing, not GS-slot lowering |
| Nullable list-field NULL | Admit, 8; never executed |
| NULL to never-NULL `group_leader`, `real_parent`, `cpus_ptr` | All reject, 5: `NULL violates read-side nonnull field` |
| Immediate NULL to `group_leader` | Reject, 5: `immediate is not a nullable null pointer` |
| NULL to `cgroups` | **Not tested:** field absent with canonical `CONFIG_CGROUPS=n` |
| Per-CPU `rcu_data.cpu` field read / write | Read admits, 4; write admits, 5; load controls only |
| Current-task slot load then dereference | Reject, 4: `R1 invalid mem access 'scalar'` |
| Scalar `cpu_number` / `this_cpu_off` read / write | Reads admit, 4; writes reject, 3: `R0 cannot write into rdonly_mem` |

[Full CSV](../archive/experiments/u-imports/typed-store-modeled-lifetime-20261010.csv),
[identities, source and raw evidence](../archive/experiments/u-imports/typed-store-modeled-lifetime-20261010.md).
The initial wrong-NULL counterexample and the overconservative retry remain
[historical evidence](../archive/experiments/u-imports/typed-store-read-facts-20261010.md).

## Source-view follow-up and decisive stop

The same #2 four-vCPU KVM image supplies **42 further verdicts: 10 admit,
32 reject; one untested prerequisite**, including repeated matrix checks.
A source-derived zero-offset `list_head *` argument for the embedded node
passes stock global-call checking (7); wrong task/scalar arguments reject (2).
The real writer then rejects dynamic `counts[]` addressing (19). Generic
fixed-array branch emission retains the original dynamic block as fallback;
source bounds let the verifier prove it unreachable. With this diagnostic
emission, the independently checked **real LRU admits (68)** and **64/64**
list topology/effect snapshots match unchanged original canonical IR in a
separate native guest. Source layout and addresses stay unchanged. The physical
prototype gains one subobject argument; these are C++ test helpers, not a
landed compiler rule. Earlier insertion and read comparisons match 64/64 each.

| Additional decisive case | Verifier result |
| --- | --- |
| NULL stored to nullable `list_head.prev`, reloaded, then used as a pointer-write destination | **Admit, 10**, `Validating writer() func#1...`; after reload `R3=ptr_list_head()`, then `*(u64 *)(r3 +8) = r2` accepted |

**Never executed.** This demonstrates an invalid destination admission, not an
observed crash. NULL is a permitted stored value here; reloading it loses its
nullability. Exact BTF type and field authority do not establish a valid
write destination. Ordinary walked pointers were designed for protected reads;
allowing writes through them exposes a different safety obligation. The final
guest stops at controller exit 3 and executes no writers. Earlier required
wrong-value, authority, expired-scope/reference and global-argument negatives
still reject, but they did not cover this edge.

**Chosen (maintainer, 2026-10-10; maintainer: do not stop to wait):** extend the
generic model to retain and check nullable destination facts (field nullability
from all writers in the image, construction phase for exclusively owned objects),
rather than scoping destination validity to Linux source invariants. Operator
(2026-10-10): keep safety as strong as possible; where the compiler cannot
infer a fact, a small safety-proof annotation may state it. Annotations are
type- or field-level (never per function), kept in one separate file with a
justification each, and checked: every store must satisfy them, so they add
proof obligations and never act as unchecked assumptions. The approved ordinary-lifetime
assumption alone is not evidence that arbitrary admitted bytecode can safely
write through an ordinary walked pointer. No alternate representation,
read-trust waiver or narrow binding is adopted. [Follow-up CSV and exact
messages](../archive/experiments/u-imports/typed-store-source-views-20261010.csv),
[execution/identities/raw](../archive/experiments/u-imports/typed-store-source-views-20261010.md),
[64 LRU differential pairs](../archive/experiments/u-imports/typed-store-lru-differential-20261010.csv).

Current-task slots, scalar per-CPU writes and whole-DATASEC typing remain open.
Epoch changes must quiesce affected users and migrate/publish compatible code
and live objects together. Typed JIT reads can yield zero where native Linux
faults or exception recovery retains a sentinel; valid-object checks do not
resolve that semantic difference. WK `001808Z` screened **4,216/20,965 (20.1%)**
potentially relevant first failures, not predicted admissions. WK alone measures
a landed rule. [Earlier options](2026-10-10-memory-model-before-store-control.md)
retain why arena confinement and kptr layouts were not selected.

## Strict destination retry, 2026-10-10

The diagnostic conservatively retains `PTR_MAYBE_NULL` on component field
reloads without an established whole-image non-null fact. Four-vCPU KVM on
current L1 base `070ca0e24`, unchanged limits: **12 admit, 36 reject**, two
prerequisites unmeasured. NULL publication/reload/unchecked write now rejects
(8): `R3 invalid mem access 'ptr_or_null_'`; the explicitly source-checked
version admits (13). Wrong values, unrelated authority and expired-reference
negatives still reject. Complete explicitly checked insertion admits (13),
64/64 topology/effect snapshots match separate original native Linux; canonical
two-level reads match 64/64. No source checks are inserted into canonical IR.

Canonical LRU (list add/del) rejects (29), `R1 invalid mem access 'ptr_or_null_'`;
hlist add rejects (21), `R4 pointer arithmetic on ptr_or_null_ prohibited`;
hlist delete has unresolved `kfree`, **no verifier verdict**. Rbtree insert/erase
reject (9/16), `R3/R4 invalid mem access 'scalar'` from integer parent addresses.
Per-CPU struct read/write admit (4/5); actual current-task slot still loads a
scalar. Trusted loaded-global argument now rejects; the untrusted chain admits.
[All verifier messages, identities and remaining general obligations](../archive/experiments/u-imports/typed-store-nullable-destination-20261010.md),
[CSV](../archive/experiments/u-imports/typed-store-nullable-destination-20261010.csv).
The corrective choice is checked image-wide facts and construction/publication
state, rather than assuming non-null list links or inserting guards. The generic
kernel rule and compiler rollout continue; this conservative retry alone does
not complete either, and the private fixture must not land in L1.

The [C++ all-writer accounting](../archive/experiments/u-imports/pointer-field-facts-20261010.md)
visits all 20,965 canonical functions without compiling/loading a second batch.
It records 2,824 resolved pointer-field slots and conservatively preserves
nullable facts for unresolved aliases/assembly, partial/bulk writes and initializers.
Canonical `list_sort` stores NULL into `list_head.next`: no blanket non-null
list annotation is sound. Construction/publication and exclusive mutation
obligations must be checked before any stronger field fact is consumed; the
current compiler output promotes no read. Work continues on that generic model.

## Intermediate CPU bindings and effects, 2026-10-11

Historical scope before original-area migration; zero annotations applies to
these earlier controls, not the current rule.

[Compiler object readers](../archive/experiments/u-imports/typed-object-arguments-20261011.md)
now emit stock untrusted BTF argument contracts for source read-only,
scalar-returning globals with matching accessed layouts. Canonical read:
17 instructions, 64/64 separate native matches; loaded task pointer into global
`task_prio`: admit, 8, load only. Writer emission is withheld after the LRU
candidate rejects at its caller. Typed writer producers, pointer exports and
CPU storage now follows the original-symbol rule below. Writer producers and
pointer exports remain open; no non-null/ownership fact or annotation is added.

[Original-symbol CPU lowering](../archive/experiments/u-imports/percpu-symbols-20261011.md),
kernel **`0a490e24d`**: KVM admits five valid producer/read/write cases and
rejects six malformed-origin, bounds, nullable-destination or wrong-value
cases ([each verifier message](../archive/experiments/u-imports/percpu-symbols-20261011-verdicts.csv)).
Direct reads remain single GS instructions; explicit selection preserves its
source point. Canonical RCU global admits (23 processed instructions);
compiler-emitted current-task/source `task_prio` matches 5/5 separate native
priority cases. Original scalar slots remain read-only. The final-name binder
now recognizes WK's exact reversible function encoding and rejects ambiguous
owners: canonical `rq.idle_state` write reaches `stored value is not a BTF
pointer`; authority assigned only to the caller still rejects `field authority
missing for func#1`. Neither write executes. Shared deltas, remote/allocation
producers and remaining GS RMW/cmpxchg remain open; no WK gain claimed.

[Immediate GS stores](../archive/experiments/u-imports/percpu-stores-20261011.md)
reuse that same field table and generic stored-value check: four widths and
NULL admit; missing/another-global authority, scalar pointer poison, invalid
origins/bounds, malformed immediates and NULL-reload destinations reject.
The separately executed instruction-family source matches 1,024 native record
effects; its canonical core caller emits, with WK admission still pending.
Annotation count remains **0**; no field is promoted to non-null.

[Register GS stores](../archive/experiments/u-imports/percpu-register-stores-20261011.md),
kernel **9aa2fda47**, preserve the actual input type through selection in
explicitly clobbered r6. KVM admits six cases and rejects twelve; the
[verdicts](../archive/experiments/u-imports/percpu-register-stores-20261011-verdicts.csv)
retain every message. The source global's unchecked nullable IO rejected;
an explicit diagnostic source check repairs it. Its 1,024 separately executed
native records match; canonical `cr4_init` only emits so far. No pointer fact
or annotation is added; whole-image gain remains pending.

[Proof/native scratch repair](../archive/experiments/u-imports/locked-bits-20261011.md),
kernel **545b245f4**: local and locked bit operations now clear their scratch
register in both proof and native emission. An LLVM clobber alone left a
different verified value; both initialized-stack counterexamples returned
777 before repair and zero afterward. All 20 final controls pass, with eight
required refusals; 1,024 separate-native source effects match. No pointer fact,
lifetime promotion or annotation is added.

[GS arithmetic and write footprints](../archive/experiments/u-imports/percpu-arithmetic-20261011.md),
kernel **e87ba7d05**: 24 valid forms / 10 refusals, two canonical accounting
globals admitted, 1,024 separate-native records. Vector u64 lanes and source
constant joins retain destination authority; no stored-value, lifetime or
non-null fact is inferred. Annotations **0**; WK gain pending.
