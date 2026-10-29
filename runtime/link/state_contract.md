# Shared state at link admission

L6 object choices, L7 handles and L8 views can execute different methods over
one allocation. Equal BTF layouts alone do not make their states compatible.
`state_contract.h` describes a shared object domain, its complete BTF layout,
its entry lock/lifetime protocol, and named fields. Each field declares its
meaning and accepted unsigned interval; source derivation adds the interval
of every possible store, or records that the field is never written.

`tools/componentizer/effects/state_contract.cpp` consumes the two versions'
original LLVM source IR, their native BTF and a declaration for each version.
It checks the argument's source type and size, matches every access to a
source and BTF member with the same name, offset and width, and derives store
bounds with LLVM KnownBits. Every memory operation in every supplied body
must be covered. Immutable scalar tables are permitted only when the accepted
field range proves every source index in bounds; all initializer values bound
the result. Field ranges are analysis-only entry assumptions, made inductive
by checking every store; no annotated IR or instruction is emitted. The test's
old methods use eight-entry successor tables, so a peer leaving a value above
seven would cause a real out-of-bounds source read. BTF booleans accept only
their zero/one representations; widening a declaration cannot hide an invalid
byte store. Existing source load-range assumptions are retained: a wider
declaration cannot erase facts already used by the original compiler.
Calls, pointer stores, atomics, bitfields and unknown address
flows need a stronger contract derivation; this scalar implementation does
not claim them. They do not become Native or prevent code loading.
Meanings and the owner's entry lock/lifetime obligations are declarations.
Accepted intervals are declared and checked against BTF representation and
source index requirements. The original owner must establish
the initial invariant and supply all writers and co-running versions.

A declaration has `symbol` (a C identifier), `object`, `record` (the BTF struct
name), `protocol`, `functions` (all source bodies), and `fields`. Every field
has `name`, `meaning`, `minimum` and `maximum`; bounds are unsigned decimal
strings. The reader emits a C constant, without instructions on the call
path. Layouts include by-value member offsets, sizes, integer encodings,
array extents and enum values; pointer targets retain their kind and name.
The supported mutator class accesses only declared scalar fields through its
first source argument. Locks and lifetime are obligations of its original
caller, not inferred or added by this reader.

After code loading, `rt_kernel_rule_link_state` checks each version against
the first original supplied for its object domain. Families supplied by
different components can name the same object; they share that original
instead of being checked in isolation. A family starts with the original,
then versions that can run beside it, including retained
handles, queued work and cached views. Fields have a canonical common order.
`rt_state_compatible` requires equal layouts, meanings and entry protocols,
and checks every store against both versions' accepted ranges. The accepted
ranges may differ. `rt_state_admit_peer` additionally proves that every state
accepted by the original satisfies the peer's entry invariant. For example,
an original accepting 0..7 may share with a peer accepting 0..15 and writing
only 0..3. Reversing those initial-state assumptions is unsafe even though
the writes are compatible. No live data is read to establish this implication.
Every writer stays in the original envelope, and that envelope implies every
peer's invariant, so all peers preserve one another. This does not assume
transitivity between adjacent releases. Failed
admission changes no object and publishes no rule. It is a shared-state
safety decision, separate from the compiler, verifier, JIT and program tier.

V's integration point is this shared rule-link function: L6 object bindings,
L7 handle bindings and L8 prepared view choices all publish through that
interface. Owners with unchanged state effects keep their existing source
contracts; changed shared-state methods supply the derived families. The
low-level BPF syscall and legacy `rt_kernel_rule_link` remain privileged
interfaces, not enforcement of arbitrary caller-supplied source summaries.
Complete automatic Linux writer discovery and enforcement against a
malicious privileged loader are not established by this interface.

`formal/Core/StateContract.lean` defines the finite check and proves
`checked_mutual_preservation`, `checked_initial_acceptance`, `checked_family_covers`, and
`checked_cross_scope_noninterference` (guarantee 3). Arbitrarily interleaved
steps preserve the original invariant and every admitted peer's invariant,
and each scope projects to its own
execution with only declared shared writes from other scopes.
`checkDomain` checks every member across component fragments naming the same
object; `checked_grouped_family_covers` and
`checked_grouped_cross_scope_noninterference` connect that finite domain check
to the combined source-user set and guarantee 3. A locally valid singleton
cannot hide a writer that violates another fragment's reader invariant.
`private_memory_unobservable` gives the relational private-memory result.
The source-summary connection, complete writer coverage, initial invariant,
locking/atomicity, object lifetime and compiler/JIT correctness are explicit
premises. The Linux verifier supplies memory separation only to the extent
of its recorded guarantee options; trusted and Native code assume it.
The Lean checker is a specification of the C check, not a verified extraction
of the C implementation. The scalar proof does not establish arbitrary
relational invariants, effect commutation or full functional equivalence.
