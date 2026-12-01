# Abandoned effect-idiom notes

These notes precede the end-state-only design. They are historical records,
not supported mechanisms or current proposals. Native-entry, import and
substitution routes below are abandoned. Current notes are in `docs/idioms/`.

## Archived locking.md

# Locking: verifier-native design

Status: design draft with a scoped plain-spin implementation. Two real pilots compile
but neither is admitted or running. A separate guard diagnostic is admitted; it is not
proof of the real functions. The preceding e8e first-denial sample contains
42 locking/IRQ rows; this is not an idiom census or a payoff prediction.

## Representation

| Native idiom | Verifier-native form |
|---|---|
| Balanced raw spin lock | Linear preemption guard -> spin guard -> preemption guard -> release |
| Spin lock with saved interrupt state | The linear guard protocol plus upstream `bpf_local_irq_save/restore` using a tracked stack flag slot |
| Mutex | A distinct mutex guard; blocking acquisition is `KF_SLEEPABLE`; trylock returns a nullable guard and uses `KF_RET_NULL` |
| Ordinary RCU read section | Upstream `bpf_rcu_read_lock/unlock`, preserving `MEM_RCU` and invalidation at the final unlock |

A guard is a capability to release the particular acquisition, not a new
reference to the lock's enclosing object. For plain spin locks, L1 can return
an opaque view of the existing lock storage; it need not allocate anything.
The view must have the actual lock's size/alignment, forbid program writes,
and be accepted only by the corresponding release operation. Guard classes
must distinguish incompatible modes. Returning the ordinary raw-spinlock
BTF type for every mode allows the wrong release function to consume it.

Do not wrap RCU in an ordinary acquired reference: that would omit upstream
RCU pointer invalidation. Do not replace native locks with BPF map locks:
those would synchronize different storage from native callers.

## L1 versus compiler

L1 exposes policy-free typed guards and the following proposed transitions:

```
preempt_take()                       -> preempt_guard       KF_ACQUIRE
spin_take(preempt_guard, lock)       -> spin_guard          KF_ACQUIRE | KF_RELEASE
spin_drop(spin_guard)                -> preempt_guard       KF_ACQUIRE | KF_RELEASE
preempt_drop(preempt_guard)          -> void                KF_RELEASE
```

`preempt_take/drop` perform the native disable/enable exactly once. The spin
transitions perform the bare lock/unlock, preserving lockdep/contention hooks
but adding no second preemption disable. Each transition consumes exactly
one acquired argument and creates its successor obligation. A spin guard
cannot be consumed by `preempt_drop`, so the caller cannot enable preemption
before unlocking by using that API. Every normal exit must drop the final
guard. This uses the stock consuming/acquiring flag combination already
supported for `bpf_ct_insert_entry`; these new services are not implemented.

The preemption token can reference stable per-CPU opaque storage: disabled
preemption pins its CPU, and each acquisition has a distinct verifier ID.
The spin token views the live lock storage. Neither needs a fallible heap
allocation. Only the typed transitions create these private guard types;
no native entry/global accessor may manufacture an unowned trusted guard.
Guard storage is not program-writable. The first subset takes borrowed lock
arguments: upstream release handling permits only one referenced argument,
so a second independently owned argument requires a separate sound protocol.

Compiler-generated BTF field projections may pass the exact lock member of
a trusted enclosing object; each projection must preserve the enclosing
object's lifetime and check its member's type/layout. An integer address is
not lock authority.

### Implemented plain-spin subset

`tools/componentizer/imports/spin_regions.cpp` recognizes same-function,
balanced `_raw_spin_lock/unlock` calls on constant BTF member projections of
root arguments. The scoped pilot folds the intermediate preemption states
inside the original full native primitives:

```
plain_spin_take(typed_parent) -> private plain_spin_guard   KF_ACQUIRE
plain_spin_drop(guard)       -> void                       KF_RELEASE
```

Acquisition computes the exact member address from the parent, calls the
original `_raw_spin_lock` (including its preemption disable), and returns
an opaque view of that lock. Release calls the original `_raw_spin_unlock`
(including its preemption enable). This subset adds no preemption operation,
allocation or fallible acquisition. Its private guard type is accepted only
by the plain release; it does not implement IRQ, mutex or RCU modes.

The LLVM pass checks the original native call address and the constant
member offset. All qualifier-tagged BTF copies must agree on parent size
and that offset's raw-spinlock member. The C++ emitter rechecks the projection
and emits wrapper definitions and one kfunc ID include; the existing L1
generated-set mechanism consumes them. Actual-image BTF is checked again.
Workstream I's native dispatch metadata counts the new transitions; no counter
or native-call reduction is claimed without execution.

This is an opt-in pilot pass, absent from the canonical cohort recipe.
Unsupported projections or ambiguous pairs remain native. Cross-function
pairs require linking/inlining before this subset can recognize them.

The compiler must link a region's acquire, uses and release into the same component
program, match object identity and lock mode, thread the returned guard to
each release, and preserve trylock/interruptible-acquisition branches.
It emits the upstream IRQ stack-slot protocol instead of scalar saved flags.
RCU sections emit the upstream RCU operations, not an untyped native import.

The IRQ-saving sequence is: upstream IRQ save, preemption take, spin take;
then spin drop, upstream IRQ restore, preemption drop. This matches the
pinned `__raw_spin_lock_irqsave` / `__raw_spin_unlock_irqrestore` ordering.
Trylock failure drops preemption and restores IRQs in the original order.
An ordinary `_raw_spin_unlock` wrapper followed by IRQ restore would enable
preemption too early and is not this design.

`KF_ACQUIRE/RELEASE` checks leaks and invalid releases, but private guard
transitions do not set the verifier's `active_preempt_locks`. The initial
spin subset therefore runs only in non-sleepable programs: upstream rejects
`KF_SLEEPABLE` calls, and compiler effect analysis excludes unannotated
sleeping native calls and yields. This restriction is explicit in the
callable authority. RCU and IRQ use their upstream state tracking directly.

An alternative decomposition using upstream `bpf_preempt_disable/enable`
would expose `active_preempt_locks` and reject sleeping calls in a sleepable
program. Those operations cannot simply be added around a full native spin
primitive: that would double the native preemption count. Bare lock calls
would additionally need a verifier-checked dependency on the held preemption
state, including unlock-before-enable ordering. No such general mapping is
claimed here; spin regions in sleepable programs remain unsupported.
Mutex programs need a genuinely sleepable entry.

## Soundness obligations

1. Trusted input denotes live lock storage. Guard construction neither changes
   which lock is held nor grants access to unrelated storage.
2. Every successful acquire creates one verifier reference. Every feasible
   normal exit releases it once, with the matching mode. Nullable trylock
   creates no held lock on failure. An interruptible mutex preserves its
   original error value and does not manufacture a success path.
3. The upstream IRQ protocol restores the saved flags on every path; the
   original `irq` variant that unconditionally enables IRQs is not silently
   replaced with `irqsave`. Its entry-state precondition needs a separate proof.
4. The verifier's RCU state protects RCU-typed values and invalidates their
   authority at unlock. Scheduler-RCU, SRCU and ordinary RCU are not interchangeable.
5. Native ordering, preemption and acquire/release barriers are preserved by
   calling the original primitive. Guard creation introduces no allocation
   failure or runtime fallback absent in the original source.

Pairing alone does not prove deadlock freedom, correct lock ordering or that
all accesses to the protected data are synchronized. These remain source and
component-contract obligations; no broader proof is claimed.

## Pilot plan and present limits

### Measured plain-spin pilots, 2026-10-06

Matching source pin: **2d3e88d9f**, LLVM **18.1.3**, native image built with
the C++ entry/binding passes and four generated guard kfuncs. The kernel's
verifier is unchanged; both admission and composition use four-vCPU KVM.

| Form on the same scoped image | Real functions | Compiled | Admitted | Running |
|---|---|---:|---:|---:|
| Unlowered native lock imports (control) | `ptrace_may_access`, `d_instantiate` | 2 | 0 | 0 |
| Plain-spin guards | same two | 2 | 0 | 0 |

The control rejects `_raw_spin_lock` permission. The guard version reaches
the registered acquisition, then rejects **`R1 must be referenced or trusted`**.
The source argument decoded from FENTRY is `ptr_task_struct()` or
`ptr_inode()`, with no trusted/reference qualifier. BTF layout recovery does
not establish lifetime. Registration and a correct projection cannot turn
that argument into a trusted pointer. Two first diagnostics changed; **zero
functions moved past load**. Allocation and reference pilots remain untested.

The separate C diagnostic uses upstream `bpf_get_current_task_btf`, a genuinely
trusted source, solely to test the guard protocol. The stock verifier admits
its balanced case and rejects missing release, double release, a task pointer
cast to a guard, and use after release. An invalid member offset is rejected
by the C++ emitter. These are diagnostics, not additional cohort admissions.
The current-task helper must not substitute for an arbitrary task argument.

Composition installs no rejected object: **0 bound /0 compiled calls /0
running**. Native output is identical, but no guard pilot ran in place, so
the idiom is **not proven** and cannot be rolled out. Later native import
contracts and counted-call fault exits still need checking after admission
can reach them; a successful protocol diagnostic does not discharge them.

Next prerequisite: a sound borrowed native-argument handoff through the
invocation lease, jointly with type recovery. A typed getter would have to
return the original argument from the active, prototype-checked native call,
check the program/argument type and null contract, and preserve caller-held
lifetime until exit. It must return no authority outside that invocation;
it cannot be a caster accepting an arbitrary address. This is a design
obligation, not an implemented service or a reason to change the verifier.

Raw evidence: `results/u-spin-pilots-2d3e-20261006.tar.gz` (control,
original-function admission/composition, diagnostic verifier logs, generated
includes, reproducible-driver replay and compiler identities). Active image
and build cache: `.build/u-effect-active/work/native/kernel-build/`.

The latest full composed cohort remains R e8e: **839 compiled /26 admitted /
23 running**, with **no measured gain** from this pilot. The current 1,012-root
2d3e census is not a new full composed result.

Follow-up cohort candidates: `inode_io_list_del` (nested spin locks),
`get_task_exe_file` (task spin lock plus a callee's RCU file get), and `mutex_trylock`
(linked with a real caller and its unlock). These are candidates, not an
assertion that their other idioms have been handled; none has been tested
with this design.

`inode_io_list_del` also uses lists and transfers a held writeback-list lock
from `inode_to_wb_and_lock_list`; the entire pair must be linked. A standalone
`mutex_trylock` returns while holding the lock and cannot be treated as a
balanced program. Current L1 typed entries explicitly reject sleepable
programs and hold a non-sleepable RCU binding lease; blocking-mutex pilots
need a sleepable binding/epoch entry design first. No sleepable mutex may be
registered as a non-sleepable ordinary call to work around this.

Pilot evidence must include stock-verifier rejection of omitted/double unlock,
wrong guard mode, preemption drop with a spin guard, unmatched IRQ restore
and sleep in a non-sleepable region;
then four-vCPU KVM substitution of the real functions, actual invocation
counts and identical BusyBox output. Synthetic token tests are diagnostics.

## Pinned implementation evidence

The upstream mechanisms are in `kernel/kernel/bpf/verifier.c`:
`check_resource_leak`, `process_irq_flag`, `in_sleepable_context` and
`check_kfunc_call`; RCU helpers are in `kernel/kernel/bpf/helpers.c`.
L1's current entry limitation is in `kernel/kernel/ebpfos/typed_entry.c`.
The measured pilot bodies are in `kernel/ptrace.c` and `fs/dcache.c`;
follow-up bodies are in `fs/fs-writeback.c`, `kernel/fork.c` and
`kernel/locking/mutex.c`. Read these at the pilot's matching image pin.

The first M2 raw census on 2d3e88d9f records 285 functions with lock acquire
or release candidates. This includes unbalanced leaves and conservative
aggregate-type evidence; it is not 285 functions predicted to pass.

Pilot scope also excludes `CONFIG_GENERIC_LOCKBREAK` variants until their
interrupt/preemption behavior is mapped from the pinned headers. Guard
transitions are native L1 calls and must be counted in import/D_L evidence.

## Design priority from M2's first completed census

Start with locking. In M2's conditional coverage sequence it is part of the
second bundle (260 additional candidate-covered functions), after field
writes/native effects/per-CPU and alongside lists, loops, indirect calls and
unknown effects. The 260 is the bundle's coverage, not the gain from locks.
The first pilot target is a balanced spin region with borrowed input and no
remaining unresolved idiom; cross-function and blocking-mutex cases follow.


## Archived allocation.md

# Allocation, free and ownership transfer: verifier-native design

Status: design draft; pilot counts below are untested. Census ranking is
pending M2. The previous e8e sample has 76 first-denial rows for pointer-result
lifetime; this combines allocation and borrowed lookup results and is not an
allocation census.

## Representation

A native allocation returns its exact BTF object type with
`KF_ACQUIRE | KF_RET_NULL`; an operation that frees or transfers it consumes
that reference with `KF_RELEASE`. Null follows the source allocation's error
path. Ownership is separate from pointer validity: a trusted borrowed pointer
does not carry a reference that a release operation may consume.

A transfer into an existing kernel structure must be an explicit operation:

```
owned object -> consuming transfer -> kernel-owned slot
kernel-owned slot -> take operation -> owned object
owned object -> consuming free -> no live object
```

A raw pointer store is not a transfer. Standard release tracking invalidates
BPF aliases, but L1 must actually retain the object's allocation/reference in
the destination. Typed native slots cannot be replaced by BPF map kptrs when
native code still accesses the original layout.

## L1 versus compiler

L1 supplies native allocation/free operations and a typed ownership-slot
primitive driven by compiler-emitted field/type/ownership tables. The table
identifies the actual destination, referent type, publication ordering,
synchronization and destruction contract. A generated typed entry validates
arguments through ordinary upstream BTF checking. There are no subsystem
special cases, integer pointer tokens or arbitrary writable destinations.

The C++ compiler emits object acquisition, initialization, failure cleanup,
consuming publication and subsequent take/free operations. It retains the
allocator's flags, cache, size, alignment, zeroing, charging and error semantics.
It uses M3's field ownership information plus an analysis of transfers and
destruction; a field's writer identity alone does not establish ownership.

A consuming operation must consume on **every** runtime outcome. For a
conditional insertion, either prove the published call cannot fail after its
preconditions, or use a consuming operation that returns the object/receipt
on failure as a fresh acquired reference. The existing stock combination
`KF_ACQUIRE | KF_RET_NULL | KF_RELEASE` is exemplified by
`bpf_ct_insert_entry`, which frees its input on failure and returns a new
owned reference on success. An API that retains its input on failure needs
a different contract: consume the input on both outcomes, return it as a
fresh acquired reference on failure, and return null on successful transfer
(with a separate, typed status if the source needs it). This is a proposed
L1 operation, not an assertion that the netfilter API implements it. Do not mark a bool-returning, sometimes-consuming native function
`KF_RELEASE`: the verifier releases unconditionally.

A slot replacement additionally has to return or destroy the old owner.
Taking requires a synchronized removal, not a borrowed load relabelled as
acquired. RCU removal must retain the native grace-period/destruction rules.

## Soundness obligations

1. Each successful allocation creates exactly the native resource and one
   BPF ownership reference; each failure creates neither.
2. Every exit frees, transfers or returns each owned resource through an
   entry contract the caller can satisfy. Borrowed pointers cannot be freed.
3. Transfer consumes the BPF reference while establishing exactly one owner
   in the real native structure, with its matching lifetime/destructor.
4. Taking removes that owner atomically under the required synchronization
   and creates one acquired reference. Reading a slot creates no ownership.
5. All program aliases become unusable after consumption; no unchecked field
   write can recreate authority. Field type, bounds and ownership are checked.
6. Publication and reclamation preserve the original memory-ordering and
   RCU/lock requirements. No additional fallible reservation is hidden in a
   formerly infallible operation.

These are resource- and memory-safety obligations, not proof that arbitrary
Linux ownership patterns have been automatically recognized.

## Pilot plan and present limits

Candidates: `anon_pipe_put_page`, `anon_pipe_buf_release`, `fd_install`.
They are real cohort functions; they exercise cached-page transfer, release
from an owning buffer and publication into a file-descriptor table. They do
not yet form a proven pilot set. Allocation producers and cleanup callers
must be linked where ownership crosses these entry boundaries.

| Design written | Candidate functions | Admitted with this design | Running with this design |
|---|---|---:|---:|
| yes, draft | three above | 0, untested | 0, untested |

The pipe code retains a page in `tmp_page` or calls `put_page`. Its buffer
release reads `buf->page` without clearing that field; the owning validity
state is in the caller's protocol. Clearing the field to imitate a BPF kptr
would change source behavior. The compiler must link that protocol and prove
when the stale pointer ceases to be usable before lowering the transfer.

`fd_install` documents consumption but its `FMODE_BACKING` warning branch
returns without publication. A faithful transform cannot label that entire
native function unconditionally consuming. A pilot must establish the
constructor/caller precondition or retain and analyze the warning branch.
It also requires RCU, the resize slowpath's spin lock and typed field writes.

Current native pointer-return entries do not universally support owning
returns. Do not discard an owned pointer and return scalar zero to obtain an
admission. The native return handoff needs a matching verified ownership
contract before producer functions may run in place.

Four-vCPU KVM pilots must exercise allocation failure, transfer and free,
compare the native output, and report actual substituted invocation counts.
Verifier diagnostics must reject double consumption, missing cleanup and
post-transfer alias access. A unit testing only allocation/free is not proof
of kernel-structure transfer.

## Pinned implementation evidence

BTF flags: `kernel/include/linux/btf.h`. Release and acquired return handling:
`kernel/kernel/bpf/verifier.c:check_kfunc_call`. Consuming/acquiring example:
`kernel/net/netfilter/nf_conntrack_bpf.c:bpf_ct_insert_entry`.
Pilot source: `fs/pipe.c` and `fs/file.c`, at the matching canonical pin.

The initial M2 raw census labels 74 functions with allocation candidates.
This is own-body incidence, not predicted admission gain, and excludes
callee-effect allocation labels unless also detected in the root.

Investigate ownership after the locking/reference interfaces are settled.
M2's conditional sequence separates free (53 more candidate-covered
functions), native allocation/per-CPU effects (53), and allocation/escape
plus native reference effects (49). These are dependent coverage bundles,
not allocator-only predicted gains. Transfer pilots also need synchronization
and field authority; allocation/free-only pilots cannot establish transfer.


## Archived reference-counts.md

# Reference counts: verifier-native design

Status: design draft; no pilot admission or execution claimed. Ranking awaits
M2's idiom census. Pointer-result denial counts do not distinguish counted
references from borrowed pointers.

## Representation

An ordinary get operation returns the exact BTF object type with
`KF_ACQUIRE`; an increment-unless-zero operation also has `KF_RET_NULL`.
A put consumes that acquired reference with `KF_RELEASE` and invokes the
native put/destructor path. Each acquired reference has its own verifier
identity even when two gets refer to the same underlying kernel object.

The original refcount may have saturation, resurrection rules, memory
barriers and a last-put destructor. Plain BPF arithmetic or an atomic add
alone does not implement that contract. Preserve the kernel primitive's
semantics. BPF `bpf_refcount_acquire` applies to its supported BPF object
layout, not arbitrary native `refcount_t` or Linux `file_ref_t` fields.

A non-owning RCU lookup remains RCU-typed until a real get succeeds. Acquiring
from that pointer must use the upstream RCU contract and the correct native
increment primitive. Null or a failed increment creates no ownership.

## L1 versus compiler

L1 exposes generic effect operations with exact BTF types, acquisition/null
flags, optional `KF_RCU` and matching consuming put operations. A compiler
emits any required typed adapters from BTF and proven contracts; the kernel
provides the actual native lifetime operation. It does not interpret IR or
infer ownership from function names.

The C++ pass recognizes the native counter/get/put protocol from IR and its
contract, preserves success/failure control flow and threads the acquired
SSA value to uses, puts and ownership transfers. BTF records types and some
annotations; an unannotated pointer result does not establish whether a get
occurred. It must never be blanket-registered as acquired.

Pairs spread over source functions must be linked into one component, with
local subprograms/inlining where upstream ownership state cannot cross an
independently verified global boundary. A native entry accepting an owned
reference and a native return delivering one need explicit caller/callee
ownership handoff, beyond ordinary trusted argument/return type checking.

## Soundness obligations

1. Each success performs precisely the source get and creates one verifier
   reference; failed increment-unless-zero returns null with no reference.
2. Each consuming put performs the source decrement and its actual last-put
   destruction. The verifier invalidates aliases to that acquired reference.
3. Additional successful gets represent additional native references; release
   of one does not invalidate the other object's independently held lifetime.
4. A borrowed field/RCU load never manufactures an acquired reference. Do not
   add a fake acquire that merely casts a pointer to satisfy the checker.
5. Returning or publishing a reference transfers the existing native count;
   it does not silently increment again or compensate with an extra put.
6. Native barriers, saturation and destructor effects remain intact, including
   sleeping or deferred cleanup. Sleepable operations need sleepable entries.

Verifier ownership is an obligation count, not an assertion that the native
numeric counter equals one. Source-only uniqueness tests such as
`page_count(page) == 1` require their original synchronization and cannot be
inferred from the existence of one BPF reference.

## Pilot plan and present limits

Candidates: `__get_file_rcu`, `get_task_exe_file`, `put_pid`. They cover a
race-rechecked file get, RCU lookup with acquired result, and a last-put path.
Their counter and destructor callees remain linked or typed native effects;
no pilot may replace the entire candidate body with one native import and
count that as compiled execution.

| Design written | Candidate functions | Admitted with this design | Running with this design |
|---|---|---:|---:|
| yes, draft | three above | 0, untested | 0, untested |

`put_pid` accepts an existing owned reference, so its present ordinary trusted
entry pointer is insufficient for `KF_RELEASE`. The caller must transfer that
reference through a verified entry contract or be linked into the pilot.
`__get_file_rcu` retries after a changed slot, releasing each rejected
candidate; both its RCU and loop idioms must be implemented. Returning the
owned file pointer from `get_task_exe_file` requires a real native ownership
handoff; a scalar return masquerading as a pointer is not admissible.

Pilot proof includes rejected double put, missing put and use after put,
failed-get cleanup and a concurrent RCU-slot change; then real four-vCPU KVM
substitution with identical output and actual function invocation counts.
Concurrent stress complements verification; it is not a proof of all races.

## Pinned implementation evidence

Native examples: `kernel/fs/file.c:__get_file_rcu`,
`kernel/kernel/fork.c:get_task_exe_file`, `kernel/kernel/pid.c:put_pid`.
Upstream typed acquire/release: `kernel/kernel/bpf/helpers.c:bpf_task_acquire`
and `bpf_task_release`; flags and lifetime state are in `include/linux/btf.h`
and `kernel/bpf/verifier.c`, at the chosen pilot's matching image pin.

M2's refined census labels 113 functions with reference-count candidates.
The initial aggregate-layout detector labelled 240; its false
`rw_verify_area` counter candidate has been removed. These are observed
idioms, not admission forecasts. Kernel-field writes and native effects are
separate dependencies, so reference counts alone do not establish a pilot.

Investigate references after locking: M2's conditional sequence adds 31
candidate-covered functions when reference counts join the preceding bundle.
That depends on all preceding designs and does not predict 31 admissions.
Select actual get/put regions; merely reading a structure that contains a
counter does not exercise this design.


## Archived kernel-writes.md

# Kernel field and global writes

Status: scoped scalar-field design proven on two complete source-body pilots:
two stock admissions, two running in place, native-equal BusyBox output.
No rollout. Matching source: the 1,012-function `2d3e88d9f` canonical cohort.
The stock verifier's memory, lifetime and bounds checks remain unchanged.

## Authority and representation

Ownership supplies permission to change a particular field, not permission to
dereference an arbitrary address. The [architecture](../../docs/design.md) separates
these obligations:

1. A native entry or an acquired object supplies a live BTF pointer with its
   original type and lifetime. A layout recovered from integer bits supplies
   neither lifetime nor write authority.
2. The component contract identifies the fields that this component may
   mutate. During migration native implementations may still implement that
   same contract; a writer census alone does not prove exclusive ownership.
3. The publisher supplies immutable per-program declarations of native BTF
   type ID, byte offset and access width at `BPF_PROG_LOAD`. They are scoped to
   this program and the actual loaded kernel's BTF.
4. The program-type `btf_struct_access` callback checks the declaration and
   delegates member/width/type validation to the ordinary BTF walker.

The pinned L1 has this callback for component FENTRY, RAW_TRACEPOINT and
SYSCALL programs. It accepts only exact scalar fields of widths 1/2/4/8,
and rejects `MEM_RDONLY`, `PTR_UNTRUSTED` and nullable pointers. CAP_SYS_ADMIN
controls declarations. This is the existing program-type access interface,
not a new verifier rule. A grant cannot override a readonly pointer or make
a pointer-field store a scalar write.

For this pilot the reviewed permission input states which scalar fields the
two source functions may update. C++ resolves it against actual-image BTF.
That explicit pilot authority is not automatic ownership inference. The
production compiler must derive and review the same contract using the
component ownership analysis; `single_source_candidate` is not `owned`.

## What the compiler emits

The source LLVM loads and stores remain loads and stores. Preserve the
original address, width, volatile/atomic semantics and control flow. A
read-modify-write remains ordered with the source's other effects; do not
move it to a later writeback phase or copy the object into private storage.
The BPF backend emits ordinary BPF memory instructions on the same object.
The compiler emits the declaration data, while libbpf passes it to L1 before
checking and loading that exact program.

An independently verified global BPF subprogram can lose the actual caller's
pointer facts. When that contract cannot express a native borrowed argument,
the complete source body must be private in the checked native-context entry
and verified in that caller context. The opt-in borrowed-entry policy reuses
the existing checked-context path; it does not change register trust. The L1 context marshaller must
enter the same verified root with the original arguments. No cast, helper or
metadata assertion may upgrade an untrusted value. This pilot tests that
entry choice separately from field permission.

The declaration is necessary but not sufficient: a source-valid borrowed
root or trusted accessor result, caller-held lifetime, a nonnullable source
argument and the component's
synchronization protocol still matter. Permission neither acquires a lock
nor transfers a reference. Faulting after a visible write cannot be followed
by re-executing native code unless rollback restores the original state;
the first subset therefore contains no fallible service after a write.

## Globals and per-CPU globals

Native globals must remain the native storage. A BPF `.data` map copy would
change visibility and is excluded. A kernel `__ksym` scalar/array is normally
readonly memory; a struct-field declaration does not override that flag or
authorize raw-buffer writes. A struct global needs a lifetime-valid root,
the particular global's authority, and the same scalar-field declaration.

For scalar/array globals, L1 needs a narrowly authorized native storage
operation or a stock-verifiable writable buffer capability rooted in that
specific global. Its C++ authority table must restrict global identity,
offset, width and permitted operation. It cannot take a caller-supplied
integer address and turn it into writable kernel memory. No such general
global capability is implemented or proven by these field pilots.

Per-CPU globals additionally need `MEM_PERCPU`, a genuine current/selected CPU
projection and a CPU-stability contract matching the original operation.
Preserve preemption/IRQ state, atomicity and compiler ordering. The read-only
per-CPU pilots do not prove writable per-CPU storage. Field permission does
not authorize scheduler/preemption counters or IRQ state. These remain a
separate, unproven subset with native transitions counted.

## Scoped pilots

| Source function | Observed idioms | Writes | Native caller context |
| --- | --- | --- | --- |
| `bprm_stack_limits` | `kernel_field_write` | `linux_binprm.argmin` | Exec preparation owns the live binprm |
| `vm_stat_account` | `kernel_field_write` | `mm_struct.total_vm`, `exec_vm`, `stack_vm`, `data_vm` | MM accounting retains the caller's original synchronization |

Both are BusyBox-executed canonical roots with no other observed idiom and
no native import in their inlined source bodies. Their previous first
failures end at stores; that log ending alone is not a causal proof.
Check the original complete bodies, not replacement implementations.

Paired four-vCPU KVM evidence, using the same final objects:

| Declaration input | `bprm_stack_limits` | `vm_stat_account` |
| --- | ---: | ---: |
| Absent | Rejected | Rejected |
| Width 4 instead of source width 8 | Rejected | Rejected |
| Exact actual-image fields | Admitted | Admitted |

Both final programs run together: **4 + 42 = 46 compiled calls**, zero
fallbacks, native-equal BusyBox output, first divergence **−1**. No source-body
probe or per-call copy/writeback is used. The unchanged stock verifier checks
the ordinary stores and all original control flow. In the retained global
subprogram control, the binprm is `untrusted_ptr_linux_binprm`; even an exact
field grant rejects that store. Native-context verification preserves the
borrowed entry pointer without upgrading an untrusted value. The MM root
already used checked context because of duplicate native BTF record names.

This is a bounded source-valid execution demonstration. It does not exhaust
all argument values, concurrency states or write branches. Global readonly
storage is not tested as writable. Globals, pointer fields,
bitfield updates, atomics, allocation/RCU ownership and concurrent publication
are outside this first subset. [Pilot report](../../experiments/m2-busybox-set/WRITE-PILOTS.md)
retains the controls, source/entry identities and reproduction inputs.

## Implementation references

- `kernel/kernel/bpf/syscall.c`: `ebpfos_btf_struct_access` and load attributes.
- `kernel/kernel/trace/bpf_trace.c`: program-type access callbacks.
- `kernel/kernel/bpf/verifier.c`: ordinary BTF register access checking.
- `tools/componentizer/imports/cut_authority.cpp`: existing field declarations;
  only confirmed `owned` records produce load grants.
- `tools/componentizer/function_route/route_publish.cpp`: checked context and
  private callee entries, preserving source bodies and caller facts.
- `kernel/kernel/ebpfos/typed_entry.c`: native-context entry and epoch lease.

The existing mechanisms are inspected at the matching pin. Arena compat
isolates; it does not verify native kernel writes.
