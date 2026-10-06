# RCU-protected pointers

## Verifier-native form

Keep `__rcu` BTF tags and trusted/nullable native entry contracts. Within a
stock RCU critical section, qualifying pointer field loads produce
`PTR_TO_BTF_ID | MEM_RCU`, with nullability where applicable. Retain the
source null branch. Use `bpf_rcu_read_lock` / `bpf_rcu_read_unlock` for an
explicit compatible scope; never erase an existing source scope because a
non-sleepable program happens to run under another read-side section.

The [stock verifier](../../kernel/kernel/bpf/verifier.c) tracks RCU state,
recognizes selected safe field relations and `__rcu` tags, rejects disallowed
sleeping calls and downgrades RCU pointers at unlock. An untrusted enclosing
cast does not preserve `MEM_RCU`: carry the original protected pointer for
APIs needing its lifetime contract. A cast returning a layout is not a way
to regain RCU trust after unlock.

An escaping pointer requires a real ownership/reference operation with a
stock acquire/release contract. A successful source refcount increment may
permit escape only when mapped to an actual acquired reference of the same
object; its failure/null result must stay visible. U's allocation/reference
idioms supply that effect contract. `READ_ONCE` alone does not acquire a
reference or make an object safe after grace-period reclamation.

## Compiler and L1

LLVM preserves tagged pointer types, acquire-load/`READ_ONCE` behavior,
scopes and every exceptional exit. Scope validation operates on the CFG and
call graph, not source text. Scopes split over functions must be linked into
one verified component or have a genuine runtime reference contract; simply
attaching metadata to a callee cannot transfer verifier state.

L1 provides normal entries/epochs and any generic scope continuity needed
for re-entry, without verifier changes. Runtime epoch protection is protection
of the provider implementation, not automatically of every native RCU object
it reads. SRCU, tasks-RCU and ordinary RCU are different domains; their scopes
cannot be interchanged. New native-call registrations must retain real
reference semantics and program-context restrictions.

## Soundness and limits

The same source synchronization protects the same native object throughout
its last use. Typed loads establish layout, while the stock RCU state/ref
tracking establishes when the pointer may be used or passed to a kfunc.
Unlock/release invalidates that permission. Compiler transformations must
not hoist a protected load across lock or retain a usable protected value
past unlock, including loop re-entry and exceptional branches.

Arbitrary native fields absent from stock recognized lifetime relations,
untrusted parent pointers, missing tags, caller-held scopes not expressed in
the verified entry, reference-transfer operations not mapped by U, and
sleepable user copies inside the scope are unresolved. No generic trusted
RCU cast is proposed as an unchecked assertion.

## Real pilots

`__get_file_rcu` combines RCU observation with a file-reference attempt;
`__legitimize_mnt` combines a protected mount with reference validation.
Both are current-cohort functions. Their complete bodies, including reference
failure/retry paths, must be admitted and executed, not replaced by a
handwritten RCU wrapper or a native call to the whole function. Results and
remaining effect dependencies: [pilot status](README.md).

**Pilot result: 2 built / 0 admitted / 0 running.** The current image
rejects a scalar file-pointer access and cannot resolve the acquire-spin-lock
wrapper. No RCU lifetime design is established by these failures.
