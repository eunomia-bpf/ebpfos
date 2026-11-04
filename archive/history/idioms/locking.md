# Locking: end-state design

Status: proposed verifier contracts, not a completed closure proof.
The [design](../../../docs/design.md) requires the lock implementation and all its
callees to be compiled code. Only individual machine operations may be
KOperations.

## Verifier-native representation

A guard represents one acquisition of a particular live lock, with its mode
and release obligation. Existing stock acquire/release tracking supplies a
model for leak and double-release checks; a callee declaration alone cannot
create that state. Private guard types must distinguish spin, IRQ-saving,
mutex and trylock modes. A borrowed lock is not an owned object reference.

A proposed linear preemption/spin protocol is:

```
preemption acquisition -> preemption guard
spin acquisition      -> spin guard, consuming preemption guard
spin release          -> preemption guard, consuming spin guard
preemption release    -> no outstanding guard
```

These transitions must implement the source primitive as a compiled closure
and have a stock-supported reference/state representation. They are not
implemented by wrapping a machine-code Linux lock function. If the stock
contract cannot describe a transition, the mapping remains unresolved.
Ordinary RCU retains the verifier's RCU scope/invalidation, not an ordinary
owned guard.

## Compiler and runtime

C++ CFG/call-graph analysis links acquisition, uses and release, proves
object identity and mode, and preserves failure/trylock/interruptible paths.
Typed lock-member projections require the enclosing object's lifetime and
exact layout; integer addresses establish no authority.

IRQ save/restore uses the stock tracked stack-slot protocol. Preserve source
ordering: IRQ save, preemption disable, lock; unlock, IRQ restore,
preemption enable. Do not add a second disable or enable early. Blocking
mutexes require sleepable context. A reference token alone does not set the
verifier's preemption state, so sleeping exclusions need a genuine supported
context/state proof over the whole closure.

The retained `u-entry-context` analysis reports **declared preemption calls**,
not a hardware-context proof. An unresolved external callee, numeric helper,
callback or nonempty assembly leaves its caller unresolved; memory-effect
attributes do not establish an execution-context contract. Known stock
primitive declarations need the exact void/no-argument signature, and compiled
definitions are inspected rather than bypassed by their names. Empty compiler
barriers and the listed debug/lifetime/memory intrinsics add no declared
preemption calls. Their memory operations can still affect source state;
ordinary writes to the source preemption count are outside this analysis.
No summary grants sleeping permission, manufactures a guard, balances a
source region, or authorizes an external implementation. Cyclic or unequal
exit effects remain unresolved. The analysis preserves the complete input IR.

The compiled runtime supplies context and re-entry. Lock loops, lockdep,
contention and scheduling callees remain in the closure. MC lowering supplies
atomic/barrier instructions or single-opcode KOperations. Re-entry cannot
drop a held guard, change CPU or lose saved IRQ state.

## Soundness and limits

Every successful acquisition creates one release obligation; every normal
exit discharges it once with the same object and mode. Failure preserves its
source error and holds no lock. Keep acquire/release barriers, source
preemption count and IRQ state. Pairing proves neither deadlock freedom nor
source lock ordering; those remain additional obligations.

Cross-function pairs, nested locking, sleepable spin contexts, IRQ variants,
`CONFIG_GENERIC_LOCKBREAK`, lock-dependent loops and unproved guard producers
are unresolved. No admission or execution claim follows from token-only tests.

## Closure pilots

Candidates include `ptrace_may_access`, `d_instantiate`, `inode_io_list_del`
and `mutex_trylock`, subject to complete closure size and other idioms.
A trylock-returning leaf must be linked with a caller that releases it.
Construct lock objects through owner exports. Admit complete closures and
exercise them in four-vCPU KVM, comparing state and outputs with a separate
native oracle. Diagnostics must reject missing/double unlock, wrong mode,
unmatched IRQ restore and invalid sleeping. No complete closure proof yet.
Historical route experiments are retained only in
[history](../2026-10-06-effect-idiom-transitional-notes.md).
