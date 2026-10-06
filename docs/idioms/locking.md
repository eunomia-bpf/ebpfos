# Locking: verifier-native design

Status: design draft; no pilot admission or execution claimed. Payoff ranking is pending
M2's completed per-function idiom report. The preceding e8e first-denial sample contains
42 locking/IRQ rows; this is not an idiom census or a payoff prediction.

## Representation

| Native idiom | Verifier-native form |
|---|---|
| Balanced raw spin lock | Acquire a distinct opaque BTF guard with `KF_ACQUIRE`; unlock consumes that guard with `KF_RELEASE` |
| Spin lock with saved interrupt state | The guard above plus upstream `bpf_local_irq_save/restore` using one verifier-tracked stack flag slot |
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

L1 exposes policy-free native lock/trylock/unlock operations with typed guard
results and standard kfunc flags. Compiler-generated BTF field projections
may pass the exact lock member of a trusted enclosing object; each projection
must preserve the enclosing object's lifetime and check its member's type and
layout. No integer address is accepted as lock authority.

The C++ pass links a region's acquire, uses and release into the same component
program, matches object identity and lock mode, threads the returned guard to
each release, and preserves trylock/interruptible-acquisition branches.
It emits the upstream IRQ stack-slot protocol instead of scalar saved flags.
RCU sections emit the upstream RCU operations, not an untyped native import.

`KF_ACQUIRE/RELEASE` checks leaks, releases without a reference and use of the
released guard. It **does not** put custom spin guards into the verifier's
`active_locks` state. A non-sleepable program rejects `KF_SLEEPABLE` calls;
compiler effect analysis must also exclude unannotated sleeping native calls
and yields from the critical region. The generated callable set is part of
that requirement. A mutex program needs a genuinely sleepable entry.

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

Candidate cohort functions: `inode_io_list_del` (nested spin locks),
`get_task_exe_file` (task spin lock plus a callee's RCU file get), and `mutex_trylock`
(linked with a real caller and its unlock). These are candidates, not an
assertion that their other idioms have been handled. M2's census must select
functions with the smallest remaining dependency sets before implementation.

| Design written | Candidate functions | Admitted with this design | Running with this design |
|---|---|---:|---:|
| yes, draft | three above | 0, untested | 0, untested |

`inode_io_list_del` also uses lists and transfers a held writeback-list lock
from `inode_to_wb_and_lock_list`; the entire pair must be linked. A standalone
`mutex_trylock` returns while holding the lock and cannot be treated as a
balanced program. Current L1 typed entries explicitly reject sleepable
programs and hold a non-sleepable RCU binding lease; blocking-mutex pilots
need a sleepable binding/epoch entry design first. No sleepable mutex may be
registered as a non-sleepable ordinary call to work around this.

Pilot evidence must include stock-verifier rejection of omitted/double unlock,
wrong guard mode, unmatched IRQ restore and sleep in a non-sleepable region;
then four-vCPU KVM substitution of the real functions, actual invocation
counts and identical BusyBox output. Synthetic token tests are diagnostics.

## Pinned implementation evidence

The upstream mechanisms are in `kernel/kernel/bpf/verifier.c`:
`check_resource_leak`, `process_irq_flag`, `in_sleepable_context` and
`check_kfunc_call`; RCU helpers are in `kernel/kernel/bpf/helpers.c`.
L1's current entry limitation is in `kernel/kernel/ebpfos/typed_entry.c`.
The original pilot bodies are in `fs/fs-writeback.c`, `kernel/fork.c` and
`kernel/locking/mutex.c`. Read these at the pilot's matching image pin.

The first M2 raw census on 2d3e88d9f records 285 functions with lock acquire
or release candidates. This includes unbalanced leaves and conservative
aggregate-type evidence; it is not 285 functions predicted to pass.
