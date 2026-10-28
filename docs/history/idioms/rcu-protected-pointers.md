# RCU-protected pointers

The [October19 SRCU continuation](../../../experiments/v-verifier/TYPE-CLOSURE-SRCU-20261019.md)
uses the current production instruction binder: both reader bodies now emit
BPF with both GS counter updates and both full barriers retained. The old
two-site diagnostic was missing that pass. The real dynamic/static owners
still expand to 5,065/5,064 source definitions with unresolved dependencies;
input construction, typed current-CPU storage and admission remain open.
There is no new read-side execution or lifetime claim.

## Verifier-native form

Retain `__rcu` BTF tags, nullable types and the actual lifetime domain.
Qualifying field loads in a stock-compatible RCU scope yield
`PTR_TO_BTF_ID | MEM_RCU`. Keep NULL refinement. Stock
`bpf_rcu_read_lock`/`bpf_rcu_read_unlock` describe verifier-tracked scopes;
recognized field relations and context determine protected pointer kinds.
An enclosing cast cannot recreate protection after unlock.

This is a verifier-state contract, not a function-name convention. The
pinned verifier recognizes special kfunc IDs, tracks `active_rcu_locks`,
and at the outermost unlock changes protected register, spill and iterator
states from `MEM_RCU` to `PTR_UNTRUSTED`. An ordinary direct BPF call to
compiled Linux `rcu_read_lock` does not perform that verifier transition.
Preserving `__rcu` tags is necessary but insufficient: qualifying field
loads also depend on parent trust, NULL refinement and an active scope.
The source BTF contains 107 distinct `rcu` TYPE_TAG records; missing tags
are not the only obstacle.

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

The open end-state obligation is a compiled protection implementation whose
entry and field contracts establish the lifetime that stock admission can
track. It must retain the source's real read-side state changes and ordering.
Neither renaming a compiled call to a special kfunc nor invoking an opaque
RCU wrapper discharges this obligation. A private fixture's own allocation
may prove ordinary bounded access for its duration, but does not prove an
RCU scope, acquired reference, grace period or concurrent reclamation.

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
has passed. [Status](../../../experiments/v-verifier/STATUS.md).

The [pinned-source audit](../../../experiments/v-verifier/TYPE-CONTRACT-AUDIT.md)
examines `get_task_cred`: its IR has one body,
defined `__preempt_count` storage and seven assembly sites. Its original
preemption updates, protected load, retry and reference increment all remain
obligations. One assembly site calls `preempt_schedule_thunk`, whose body is
absent from its LLVM direct-call graph; the apparent one-body closure is not
machine-code complete. `__legitimize_mnt`'s source/storage expansion reaches
many address-referenced functions and unresolved indirect sites; a small
direct-call graph does not make that a completed closure. Neither is admitted
or executed by this audit.

The [read-side compilation attempt](../../../experiments/v-verifier/TYPE-CLOSURE-RCU-READ-SIDE.md)
selects original enter/read/exit bodies together. All eight unsupported
assembly sites in the initial attempt are reported, and native code generation confirms live
scheduler-thunk relocations missing from the IR call graph. This remains a
compiler failure before admission or KVM execution; no complete RCU pilot
is claimed.

The retry puts the existing section interpreter before MC. Its source
`.smp_locks` metadata no longer blocks the supported reference compare-and-swap;
both the old value and success flag remain. Seven assembly sites still stop
the complete enter/read/exit group. The original MC dependency census records
both scheduler-thunk edges. The 600,000 host atomic comparisons are compiler
diagnostics, not RCU execution or stock-admission evidence.

The [callback-list data closure](../../../experiments/v-verifier/TYPE-CLOSURE-RCU-CALLBACK-LISTS.md)
now compiles all four original initializer/enqueue/transfer/dequeue bodies
together. The source exports build the private list and callback pointer
fields. Ordinary LLVM inlining keeps those fields in the allocating frame;
the separate-callee control retains its stock cross-frame spill rejection.
The final object passes canonical admission and 2,048 paired four-vCPU KVM
cases with zero return or forty-word state differences. The unchanged join
excludes the inlined measured roots, so this adds diagnostic evidence and
zero confirmed functions. Private list mutation does not establish read-side
protection, callback execution, publication, grace periods or reclamation;
the requested RCU read-side pilot is still incomplete.

The [full-barrier lowering and SRCU selection](../../../experiments/v-verifier/TYPE-CLOSURE-RCU-FENCES.md)
reduce a smaller original read-side group to two unsupported GS-relative
counter increments. `__srcu_read_lock` and `__srcu_read_unlock` have no
scheduler or machine callees; both real full barriers now lower without
removal. Current-CPU storage and owner/context construction still prevent
admission, so this is not a completed read-side pilot. The same compiler
lowering admits and executes the named `rcu_segcblist_init` and
`rcu_segcblist_add_len` closure: 2,048 paired KVM cases, zero differences,
with the unchanged coverage join. This proves private constructor and ordered
scalar-field behavior, not read-side lifetime, grace periods or reclamation.

The [closure selection repair](../../../experiments/v-verifier/TYPE-CLOSURE-ASSEMBLY-DEPS.md)
now follows named machine callees before LLVM extraction. An assembly-only
reference also retains its actual body through native optimization. Original
RCU selection reports the missing scheduler-thunk body directly. The smaller
SRCU group still requires current-CPU storage and owner construction; neither
the successful dependency inventory nor the ordered-counter KVM regression
completes that read-side implementation.

The [nested file-assembly call lowering](../../../experiments/v-verifier/TYPE-CLOSURE-RCU-CALLS.md)
now retains a call when the source supplies its nullary void C prototype.
Saved registers can restore caller state; live unbound call-clobbered values
remain errors. The original scheduler thunk reaches an unbound direction-flag
failure in its inline caller ABI. Its scheduler and execution context remain
obligations. The successful compiler-fixture KVM comparison adds no Linux
read-side protection, lifetime or closure coverage.

The [source direction-flag analysis](../../../experiments/v-verifier/TYPE-CLOSURE-RCU-DF.md)
now binds that flag for the two selected C callers by following their actual
instructions and CFG. The decoded thunk retains the real `preempt_schedule`
call. Whole-source dependency selection gets past it and stops at unresolved
`__top_init_kernel_stack` storage. Unknown or disagreeing caller states still
reject. The compiler fixture passes stock admission and 2,048 paired KVM
cases, zero differences; it provides no RCU protection or Linux closure
coverage. Genuine current-CPU storage, scheduler execution and owner/context
construction remain required.

The [linker-storage prerequisite](../../../experiments/v-verifier/TYPE-CLOSURE-RCU-STORAGE.md)
now supplies the original zero-filled reservation and the frame view at its
source offset. It does not supply an aligned hardware stack or execution
context. Whole-source selection gets past that symbol and stops at the
assembly-defined `init_top_pgt` initializer. The storage compiler fixture
passes 2,048 paired KVM cases with zero differences; no Linux read-side
admission or execution is added.

The [continued dependency scan](../../../experiments/v-verifier/TYPE-CLOSURE-RCU-DEPENDENCIES.md)
now reports the known failures past that first declaration. The conservative
enter/read/exit inventory reaches 5,067 defined functions, fifty missing
storage definitions and 1,052 unresolved indirect sites. The SRCU pair alone
has two bodies, but adding its real static or dynamic owner again expands
to thousands of dependencies. These inventories neither establish a minimum
closure nor supply admission, current-CPU context or lifetime protection.
