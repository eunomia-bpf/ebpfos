# Locking: verifier-native design

Status: design draft; no pilot admission or execution claimed. Payoff ranking is pending
M2's completed per-function idiom report. The preceding e8e first-denial sample contains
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

The C++ pass links a region's acquire, uses and release into the same component
program, matches object identity and lock mode, threads the returned guard to
each release, and preserves trylock/interruptible-acquisition branches.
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
wrong guard mode, preemption drop with a spin guard, unmatched IRQ restore
and sleep in a non-sleepable region;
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
