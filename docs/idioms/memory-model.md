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

Fresh, exclusively owned and unpublished objects may contain NULL during
construction. Reads cannot use published non-null facts during that phase;
publication requires all non-null fields initialized. Construction waives no
reference/RCU/ownership check. Any exclusive mutation phase also needs a checked
obligation before stronger facts apply: canonical `list_sort` stores NULL into
`list_head.next`, so blanket non-null list annotations are unsound. Switches
retain compatible shared facts or quiesce, migrate and reverify all affected
readers/writers before publication.

Where inference is incomplete, one separate file may hold justified **type- or
field-level** safety-proof annotations, never per-function exceptions. Every
store must satisfy them; they add obligations, never unchecked assumptions.
Source nonzero integer addresses, including Linux list poison, are no pointee
proof. **Safety-proof annotations added: 0.** No annotation enables a read promotion.

Linked, exclusively mutating and inactive/poisoned objects are distinct states:
PX2's [native phase control](../../experiments/proto/list-tree-writer-phases/README.md)
observes NULL sort links, hlist terminators/tree children and nonzero deleted
links. A source NULL test cannot establish validity of a nonzero poison value.
No blanket field annotation can erase those states. The compiler's
[SSA-origin correction](../../experiments/u-imports/pointer-origins-20261010.md)
excludes integer addresses through selects, PHIs, GEPs and freezes, and unproved
loads/calls, from non-null candidates. Effective facts remain nullable; this
accounting establishes neither a live phase nor permission to store poison.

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

## Implementation and remaining obligations

Kernel **`094d11884` is pushed**: generic value/lifetime checking, per-function
L1 authority, conservative nullable reloads and RCU field contracts; the
destination-only hook is removed. A new load-only counterexample admitted an
RCU pointer into ordinary `task_struct.last_wakee` at eleven instructions.
The rule now rejects that scope erasure, even after an ordinary parent walk.
The private test-run fixture stays under tests, outside the kernel gitlink.
The old real-LRU match does **not** establish current strict admission.
[Historical controls](../history/2026-10-10-memory-model-strict-control-history.md).

[C++ whole-image writer accounting](../../experiments/u-imports/pointer-field-facts-20261010.md)
visits all 20,965 canonical functions, finds 2,824 resolved pointer-field slots,
and includes NULL stores/initializers and conservative unresolved writers.
Nine safety controls and 25 existing scalar controls pass. Facts remain
candidates, `effective_nullable=1`: **no read promotions**. This is IR analysis,
not a second compilation/admission batch. The libbpf C binder carries named
write sets to the final function indices; eight ownership-binding checks pass.
Construction/publication proof, non-null read promotions, tagged parent
provenance and typed current-task/scalar per-CPU storage remain to implement.
WK alone measures gains; no admission gain or all-eBPF boot is claimed.

[Compiler-to-loader integration](../../experiments/u-imports/load-authority-20261011.md)
now carries the combined destination table through WK's pre-load adapter.
Fixed-array destinations retain source bounds checks; the real LRU control
again reaches the unchecked nullable destination and rejects. The replay
retains 12 admits / 38 rejects / two unmeasured prerequisites, and no unsafe
admission. Facts remain nullable and annotation count remains zero.

Typed JIT reads can yield zero where native Linux faults or exception recovery
retains a sentinel. Valid-object differentials do not resolve that semantic
difference. WK `001808Z` screened 4,216/20,965 potentially relevant first failures
(20.1%), **not predicted admissions**; overlapping blocked closures cannot be added.
[Earlier options](../history/2026-10-10-memory-model-before-store-control.md).
