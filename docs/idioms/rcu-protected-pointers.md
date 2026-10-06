# RCU-protected pointers

## Verifier-native form

Retain `__rcu` BTF tags, nullable types and the actual lifetime domain.
Qualifying field loads in a stock-compatible RCU scope yield
`PTR_TO_BTF_ID | MEM_RCU`. Keep NULL refinement. Stock
`bpf_rcu_read_lock`/`bpf_rcu_read_unlock` describe verifier-tracked scopes;
recognized field relations and context determine protected pointer kinds.
An enclosing cast cannot recreate protection after unlock.

Escape requires a genuine acquired reference to the same object, with
stock acquire/release semantics. Link successful source refcount operations
to that reference; retain failures and retries. `READ_ONCE` does not acquire
a reference. RCU, SRCU and tasks-RCU domains are not interchangeable.

## Compiler and runtime responsibilities

C++ CFG/call-graph analysis preserves scopes, protected loads, ordering and
exceptional exits. Link cross-function scopes into one verified closure or
a supported reference contract. Callee metadata cannot transfer caller
verifier state. Re-entry retains protection through the last source use;
loads cannot cross lock/unlock boundaries.

Publication, grace periods, reclamation and reference exports are compiled
components. The owner supplies field/lifetime relations; the compiled
runtime supplies context and epoch coordination. Code-version protection
is not data protection. Existing RCU pointer kinds identify required stock
contracts, not permission to omit the RCU implementation from the closure.
U's ownership design must cover escape and reclamation.

## Soundness and limits

The same protection covers the same object through its last use. Unlock
or release invalidates permission. Preserve publication ordering, failures
and reclamation boundaries. Bounded tests cannot prove every concurrent
schedule; the memory-order/lifetime argument remains necessary.

Unrecognized fields, untrusted parents, missing tags, scope continuity
across steps, unsupported domains and incompatible sleeping operations
remain unresolved. No trust-producing cast or execution-time validation
is a path to admission.

## Closure pilots

`__get_file_rcu` and `__legitimize_mnt` need their entire reference and
publication closures. Construct objects through owner exports, exercise
acquire success/failure and reclamation after readers finish, and compare
with a separately run native Linux oracle. If these closures are too large,
select smaller real users without cutting callees. No complete RCU closure
has passed. [Status](../../experiments/v-verifier/STATUS.md).
