# Constant loop counts

A pointer-equality loop may have a known constant number of iterations in
LLVM while its BPF pointer comparison does not prune the backedge in the stock
verifier. The observed assembly pilot is the ten-round table loop in
`blake2s_compress_ssse3`. Its first BPF object reaches a table read at offset
162 of a 160-byte read-only map after following an impossible eleventh round.
LLVM ScalarEvolution reports nine backedges. Raw failure and analysis:
`results/p-asm-blake-20261007/bpf-verifier.log` and `scalar-evolution.log`.

The C++ pass `constant_loop_counts.cpp` uses ScalarEvolution's exact,
unpredicated constant backedge count. It requires a loop preheader, one latch
and that latch as the only exiting block. It keeps every source instruction
and side effect, adds an unsigned 64-bit iteration PHI starting at zero, and
replaces only the latch branch condition with `iteration < backedges` (or its
inverse for the other branch orientation). Symbolic counts, multiple exits
and noncanonical loops remain unchanged. Counts exceeding 63 active bits are
left unchanged so the extra increment cannot wrap.

For every execution reaching the preheader, the original loop traverses its
backedge exactly N times, by the compiler's exact count analysis. Induction
gives iteration k at the kth visit to the header: the PHI starts at zero and
each backedge increments it once. The new condition takes the backedge for
k=0 through N-1 and exits at k=N. Both loops therefore execute the same blocks
in the same order N+1 times, preserving their memory operations, calls and
other effects. An entry branch that skips the loop still skips it. No bound,
runtime cap, failure path, verifier rule or instruction budget is changed.
LLVM's usual dead-code removal can discard the old condition computation only
where it has no other observable use.

## Completing source-bounded loops through the stock helper

[Private scalar temporaries and numeric address observations](../../archive/experiments/u-imports/loop-private-scalars-20261014/analysis.md)
extend the existing step-local storage rule to one integer whose exact-width,
non-atomic accesses all occur in one block after initialization. Its address
cannot escape or be observed; original volatile operations stay on the step's
stack. The shared read-only argument rule runs before outlining hides source
uses. Closed numeric address observations use the existing scalar argument
record and checked readers, retaining no pointer capability in integer state.
The complete four-root jump-limit pair gains one full original load,
`mprotect_folio_pte_batch`, with 502 processed instructions and 560 matching
separate-native representative records. The other three jump roots remain
blocked; containing WK acceptance is pending. No source bound or budget changes.

[Joint cursor periods](../../archive/experiments/u-imports/affine-read-states-20261014/analysis.md)
use the largest modular period for independent constant-stride source words
after the complete read-only progress proof. Exact cached reads get one
initial transition before their values depend only on those cursors; an extra
bit covers that phase without asserting freshness. Narrow backedge values
retain ordinary zero-extension through BPF instruction selection, so unused
register bits do not enlarge the verifier state. Other effects keep their
existing full-state bound or refusal; no memory facts or source caps are added.

[Native iterator imports](../../archive/experiments/u-imports/native-iterator-imports-20261014/analysis.md)
use libbpf’s existing function-name flavor when a retained source definition
occupies a generated native declaration’s name. Original bodies and references
stay intact; native prototype checks and verifier limits remain unchanged.
A conflicting generated declaration refuses before mutation.

[Independent and nested finite loops](../../archive/experiments/u-imports/nested-source-loops-20261014/analysis.md)
plan source bounds before mutation and lower children before parents. Each
child must have its own finite-state proof, and removing known natural
backedges must leave an acyclic traversal. Each loop has independent iterator
storage and original entry/exit effects. A sibling without a proof stays
unchanged. Integral address-word conversions are deterministic operations,
without granting pointer capabilities or memory facts. The complete71-function
comparison gains four bodies/full loads; allocator metadata nullability and
unproved source traversals remain independent stops.

[Ordinary reader calls and pointer returns](../../archive/experiments/u-imports/finite-readers-20261014/analysis.md)
retain finite-state source bounds after load outlining. One shared check of
the actual ordinary reader body replaces dependence on its memory attributes;
volatile or opaque helpers refuse. The caller still needs source progress and
nonsynchronization. Inline iterators preserve address-space-zero pointer
returns and NULL branches without encoding them or adding any memory fact.
The complete71-function group gains seven bodies and four full loads; one
remaining regression body also passes, with its strcmp callee still rejected.

[Source-bounded caller loops and exit repair](../../archive/experiments/u-imports/caller-loop-iterators-20261014/analysis.md)
keep a large loop inline with stock numeric iterators when an actual callee
also loops. An unpredicated constant maximum from ScalarEvolution supplies
the complete count; the selection threshold changes representation only.
All source effects remain, including volatile accesses. It needs no progress
or nonsynchronization premise for that known bound. Each iterator exit splits
all edges from one predecessor together, preserving PHIs and performing one
cleanup even for parallel switch edges. Unknown bounds retain their existing
lowering. The five-regression group gains two complete loads; eleven shared
exit-splitting crashes regain compilation, with their admissions pending.

[Step-local argument arrays](../../archive/experiments/u-imports/step-local-packets-20261014/analysis.md)
retain their physical stack storage when their complete initialization,
single checked read call and full-object lifetime fit in one basic block.
Both caller and callee uses must exclude address observation, capture and
mutation. The allocation dominates every resumed path; its original effects
stay in that block and no array state crosses a backedge cut. Larger or
unproved objects retain the existing restrictions. This adds no source cap
or pointer/field contract.

[Separate source loops](../../archive/experiments/u-imports/sequential-loop-group-20261014/analysis.md)
are planned together before generated calls change source memory attributes.
Every unbounded loop must have its own complete-state bound; nested or
unproved loops withhold this shape. Each loop retains its source effects,
private iterator lifetime and outside cleanup. The same71-function group gains
one additional complete load, thermal_thresholds_handle; unchanged artifacts
reuse exact KVM receipts. No execution cap or memory contract is added.

[Read-only carried state](../../archive/experiments/u-imports/busybox-loop-group-20261014/analysis.md)
extends the same complete-state proof to multiple integer or pointer PHIs.
The source must already promise progress and nonsynchronization; ordinary
reads must be deterministic. Existing single-counter periodic forms remain
unchanged. The full71-function BusyBox loop group gains three named bodies
and two complete loads; missing source promises and memory contracts remain
independent stops. Annotations+0; containing WK acceptance is pending.

[Finite ordinary effects/CSV](../../archive/experiments/u-imports/numeric-effect-loops-20261013.md)
extend source bounds to a nonsynchronizing progress loop whose real helper
graph has only deterministic operations and fixed integer write cells.
`finite_memory_loop_iterators.h` counts the header's carried bits and every
mapped writable cell; repeating their state with unchanged ordinary initialized
memory would violate the source progress contract. The complete2^w-1 bound
uses existing stock numeric iterators rather than a source work cap. Unknown
or variable effects refuse. Source instructions/calls and outside cleanup
remain in place; context, stack, field nullability and lifetime checks stay
independent. The allocator caller's320-bit bound passes its named global check;
the real metadata scan still rejects nullable arithmetic. No field read or
annotation is promoted, and containing WK acceptance remains pending.

[Saved-value and writer contracts](../../archive/experiments/u-imports/callback-buffer-regression-20261013.md)
are retained before outlining hides source accesses. The existing bounded
writer ABI supplies checked writable extent/non-NULL requirements to wrapper
and step. A constant-start/stride affine header PHI with a nonwrapping unsigned
range of2^b values uses private storage of `v-low` in b bits, decoded by adding
`low`. This reconstructs every valid source resume and bounds every physical
input to an independent step. Other ranges keep their representation. Linux
fields, pointer capabilities, source checks and loop counts are unchanged.

`bounded_loop_callbacks.h` handles a function's natural loops when the compiler proves
a maximum backedge count for every loop. It uses the unpredicated ScalarEvolution maximum,
or the unsigned recurrence `x -= min(x, C)` with constant positive C and a
latch that continues exactly when the new x is nonzero. The latter never
underflows: each continuing traversal subtracts C, and the last subtracts
the remaining x. For a w-bit x, at most `ceil((2^w-1)/C)` traversals suffice.
An entered zero terminates in its first traversal too.

`periodic_read_loops.h` supplies another source maximum. It requires the
original loop's `mustprogress` contract, a nonsynchronizing function,
one integer header PHI of at most64 bits, one latch and outside predecessor,
and a nonzero constant modular increment of that PHI. Nested loops, volatile or
atomic reads, writes within the loop, opaque calls (including machine-state intrinsics),
explicit undefined/poison operands and unsupported operations refuse.
The accepted loop contains only deterministic value computations, ordinary
integer reads and branches. A call to an existing checked reader also qualifies
when inspection of its exact body proves a single ordinary integer load.
Read permission alone does not establish determinism: volatile reader bodies
refuse. The loop's effects, rather than the enclosing function's conservative
memory summary after ABI conversion, establish its read-only behavior.
[Complete regression check and separate-native differential](../../archive/experiments/u-imports/loop-reader-regressions-20261014/analysis.md).
This adds no pointer, extent or field fact.

For a w-bit state, a nonzero modular increment repeats within2^w states
(an odd increment has period2^w). The loop writes
no memory and has no external observation or synchronization. On a defined
sequential source execution, its ordinary initialized reads see unchanged
memory; racing or invalid accesses are not justified by this argument.
After a full period the same state, invariant inputs, addresses, reads and
branches would repeat forever. That contradicts the source's progress
contract. Therefore every defined traversal exits before that repeated
header, and2^w-1 maximum backedges suffice. The original wrapping comparison
and early result remain intact; a small diagnostic input bound is not used.
This is our finite-state inference from LLVM's
[progress semantics](https://www.llvm.org/docs/LangRef.html#llvm-loop-mustprogress-metadata),
not a new LLVM or verifier guarantee. Ordinary memory, caller and lifetime
obligations still apply at every generated call.

The [two-core and real-caller check/CSV](../../archive/experiments/u-imports/core-loop-progress-20261013.md)
records full2^64 coverage through three synchronous helper levels for the
original bitmap. Its caller admits too; the allocator still rejects nullable
metadata, and its caller retains an unproved outer restart loop.

The rule reuses the returning-step cut and runs it through synchronous stock
`bpf_loop` callbacks. For a loop with maximum B backedges per entry, its
containing loop permits at most B+1 entries of each child. In preorder, multiply
each B by its containing entry counts and sum the products. Top-level loops
have one entry; a path through the acyclic graph left after cutting the
backedges cannot revisit their headers. With this aggregate maximum B,
B+1 callbacks suffice to reach
the original return. Each cut saves the original progress; early source exits
stop the helper. The wrapper retains the ordinary function signature and
returns the saved source result. Source arguments are evaluated once and
saved in its private stack record. Pointer values remain typed stack spills;
source objects stay at their original addresses. The helper has no scheduling
or asynchronous callback boundary, so the caller stack and execution context
remain live for the complete operation. Stock context, reference, lock, stack
and memory checks still apply.

Counts above one helper's 8,388,608-callback limit use up to three nested
synchronous callback levels. Each outer callback invokes at most 8,388,608
inner callbacks, then stops when the saved source phase is complete. Ceiling
division chooses enough groups to cover B+1; a source return stops all levels
before rounding adds any traversal. The compiler uses checked 128-bit
arithmetic for products, sums and ceiling division; the generated counters
remain ordinary helper counts. Three levels cover at most 2^69 visits,
including aggregates larger than 64 bits, without increasing a helper limit
or truncating an operation.

Selection requires either at least 8,192 aggregate maximum backedges or a
proved loop with at least eight backedges and three conditional branches,
nonconstant selects or switch alternatives. The latter can multiply verifier
paths even with a short source count; independent step verification checks
its choices once. These are compiler profitability thresholds, never source
work limits. Selection also requires a representable three-level B+1,
no source stack allocation, void or integer returns,
integer or pointer arguments, and a record of at most 256 bytes. These are compiler selection
limits: unsupported functions retain their original bodies. The helper count
must cover the proved source maximum; it never supplies an early source exit.
Every nested loop needs its own proof. Overflow or any unproved loop refuses
the entire function. The refinement pipeline
invokes `ebpfos-bounded-loop-callbacks` before type preparation.

The callback is internal, has a static BTF description and retains both named
parameters after debug-builder finalization. The wrapper keeps existing source
parameter annotations; the rule grants no argument, field, lifetime or writer
permission. A state containing only integer cells may use an independently
checked global step with its bounded record and original arguments passed
separately. Its source parameter types and checked annotations survive; the
record never supplies pointer values. Pointer-containing state, pointer/integer
casts and integer address arguments retain the static callback treatment.
The global step is acyclic and every caller must satisfy its actual prototype;
source completion still follows the original proved count and return.

The compiler describes the actual callback before inlining source calls into
it. Its call-site location lets LLVM preserve the source's inlined locations;
adding a scope only afterward loses required direct-call descriptions. This
changes debug construction, not source instructions, state or contracts.
[The regression cohort and separate-native control/CSV](../../archive/experiments/u-imports/callback-debug-20261013.md)
retain 28 repaired preparation failures, three named original KVM successes
and 512 matching complete source-control calls. Containing WK acceptance and
remaining pointer/closure failures stay open.

Wider source interfaces use the existing scalar argument packet ABI for the
generated step as well as the original function. The loop compiler checks the
shared physical layout before changing a body: memory pointers, the state
pointer and every checked pointer/byte-count pair remain in actual argument
registers; only scalar values enter the immutable caller-owned packet. Source
types and parameter tags survive the existing remapping pass. An interface
that cannot preserve those relations retains its original body. The private
record selection limit still includes all original arguments; actual combined
stack use remains checked by the verifier. This adds no pointer, nullability
or memory permission. [Wider interfaces and separate-native control/CSV](../../archive/experiments/u-imports/wide-loop-callbacks-20261013.md)
record the original zone-watermark admission and 2,048 complete matching calls;
containing WK acceptance remains pending.

`scalar_shift_counts.h` also outlines large single-input scalar calculations
in the refinement stage after loop-bound selection. It requires at least ten
pure nodes in one basic block, one32- or64-bit scalar input and a scalar
result. Loads, stores, pointer operations and ordinary calls remain outside
the helper. Shared nodes remain when still used. The helper keeps the exact
calculation, has no memory effects, and drops context-only flags/metadata.
Each generated helper is verified as an ordinary function; no property of a
pointer or object follows from its scalar return. The existing shift-count
mode remains available; the general mode is `ebpfos-scalar-computations`.

[Scoped native-caller pairs and separate-native differential/CSV](../../archive/experiments/u-imports/bounded-loop-callbacks-20261013.md) record two
original admissions and 560 representative matches. [Long source bounds/CSV](../../archive/experiments/u-imports/nested-loop-callbacks-20261013.md)
extend the helper composition with 148 separate-native matches, including
group boundaries. The allocator now reaches its nullable field rejection;
the earlier last-bit load had no completed verdict. [Independent scalar steps/CSV](../../archive/experiments/u-imports/scalar-loop-steps-20261013.md)
now admit the original last-bit scan at505 processed instructions, with all
real global bodies checked. The six-function group leaves five other loops
open; containing WK acceptance and remaining bitmap/allocator obligations
stay open. The rule retains both earlier delay admissions and matches1,219
scalar-operation records plus148 complete calls against separate native Linux.

This is a scalar induction-variable transformation keyed by IR and an existing
compiler analysis. It has no function-name cases or assembly-text matching.
Its execution coverage is recorded in the assembly workstream's
[status](../../../experiments/p-asm-files/STATUS.md); host tests alone are compiler
diagnostics, not kernel admission or an equivalence proof.

For sparse bitmap enumeration, `bitmap_scan_bounds.h` proves a different
bound before the zero-count intrinsic is expanded. The cursor starts at a
proved constant C below the source limit;
ANDing with an all-ones word shifted by that cursor clears every earlier bit.
A source check excludes the zero word. Its least set bit is therefore at least
the cursor and below the word width; adding one strictly advances the cursor.
The source unsigned backedge comparison supplies the maximum cursor. A
redundant iteration test exposes B-C visits for source limit B while retaining source exits and
effects. A merged cursor is accepted only when source zero checks prove its
progressing input reaches the backedge. The rule grants no memory fact.
[Core regression and separate-native control](../../archive/experiments/u-imports/bitmap-scan-regression-20261011.md).
[Nonzero starts and separate-native control](../../archive/experiments/u-imports/bitmap-start-20261012.md)
remove the earlier zero-only restriction: xstate starts at2 and permits62 visits.

The source may mask its cursor after adding one. That mask must retain the
largest possible `cttz(filtered_word)+1`, derived from the filtered word's
known high zero bits. AND 255 bounds that sum by eight: AND 15 preserves it,
while AND 7 can wrap it to zero and is refused. An unrestricted 64-bit word
still requires retaining 64. This refines the scalar progress proof and
grants no memory, phase or pointer fact. [CPU-scan regression pair and
separate-native control](../../archive/experiments/u-imports/bitmap-cpu-regressions-20261012.md).

For a carried bitmap, `bitmap_word_progress.h` proves progress by the number
of set bits. The source must check the initial word is nonzero and take the
backedge only when the updated word is nonzero. The update must clear one
bit selected by the exact word's low-bit scan. A carried index must match
its word on both the initial and backedge inputs. The rule recognizes the
zero-count intrinsic or the complete scalar/vector binary-search arithmetic:
each successive low-bit zero test chooses the shifted or unchanged word,
and distinct power-of-two terms encode those choices without carries.
Unresolved index/word relations, stale scans and malformed terms refuse.
Literal undefined or poisoned initial words also refuse.

For a nonzero word this scan returns one of its set-bit positions. Clearing
that bit preserves every other bit and decreases the number of set bits by
exactly one. A32- or64-bit word therefore permits at most32 or64 visits.
The compiler retains the source branch and adds a redundant iteration
predicate at the latch. Source exits, accesses and effects remain; the rule
changes no verifier limit and proves no valid array access, pointer, publication
state or lifetime. The arithmetic recognition does not rewrite the scan.
[Timer core and separate-native control](../../archive/experiments/u-imports/bitmap-word-20261012.md)
records one focused original admission, with next WK acceptance pending.

An array scan is a different loop: loading the next bitmap word does not
decrease the population of one carried word. Arbitrary array lengths and
allocator retries cannot inherit the 32/64-visit proof. Where no short source
bound is established, `returning_loop_steps.h` cuts every natural-loop
backedge into a pending return. The C++ tool `whole_kernel/returning_steps.cpp`
emits that implementation and optional groups of up to sixteen finite calls;
it leaves the original function and its callers intact.

Those physical calls do not preserve a source invocation's stack frame or
return slot. Returning steps and bounded callbacks therefore refuse explicit
return-address, frame-address, return-slot and saved/restored-stack intrinsics
before moving the body. The same source check applies to selected children
and reused implementations. A saved address would still name an implementation
frame, so it cannot justify source completion. The
[frame regression controls](../../archive/experiments/u-imports/returning-source-frames-20261017/analysis.md)
retain the native caller-result counterexample and the valid-loop comparisons;
this does not supply a logical frame mapping for those refused functions.

The compiler spills only values that survive a cut into a private invocation
record. It models dispatch to every resume header and checks whether each
definition still dominates its uses; a PHI operand is used on its predecessor
edge. Header PHIs retain persistent state, while other joins and transient
values stay in SSA when every traversal executes their definitions before use.
The temporary analysis entry is removed before emitting code. This preserves
iteration-local loaded pointers without inventing pointer storage; captured
pointers and values used after an inner-loop resume still need their original
typed storage. [Live-value evidence](../../archive/experiments/u-imports/live-loop-values-20261013.md)
retains the scoped bitmap/allocator checks and separate-native comparisons.
PHI edge stores run before a cut;
the compiler recomputes latch edges after demotion splits critical edges.
Resumption dispatches to the original header, so initial reads and effects
run once, nested-loop state survives, and source exits save the exact result.
Scalar locals with no escaping address may use the same record. A fixed
source stack object stays on the stack when its whole lifetime ends before
every resume header and all its address uses are unreachable from those
headers. Only its allocation moves to the physical entry; initialization,
lifetime markers, calls, comparisons and source address stores stay on the
original initial path. Values used only on that path stay in SSA instead of
becoming persistent spills. An ended lifetime alone is insufficient: live
or escaping objects outside this proved prefix, variable-sized locals,
unsupported carried types and cycles not covered by
natural-loop latches refuse. Removing all covered backedges leaves an acyclic
step. A group calls that independently verified step and returns immediately
on completion; its quantum limits one entry's work, not the source operation.
The [source-object compiler control](../../archive/experiments/u-imports/prefix-locals-20261013.md)
retains ACPI stack bookkeeping and records the diagnostic memory transport,
separate-native results and remaining original-entry obligations.

Induction over completed source edges establishes correspondence: at each
pending return the saved values equal those on the removed source edge;
dispatch restores its successor and values without replaying earlier effects.
At a source return the saved result and visible effects equal the original.
Completed records are idempotent. Pointer spills retain pointer type; pure
argument-relative addresses are rebuilt from the original typed arguments.
No stored scalar gains pointer authority. Cloned prototypes preserve source
parameter types, names and checked BTF contracts at the same argument indices.
The physical step/group cannot retain the source's `nocapture` promise:
an argument may now live in the private record after a pending return.

A cursor PHI with one initial pure base and constant-stride GEP backedges
may instead save its byte offset and rebuild the exact pointer from that
base. Retaining a cursor is a zero displacement. Integer width, signed
displacements and wrapping follow the source data layout; duplicate edges
from one predecessor reuse their incoming scalar value. Existing integer
casts are rebuilt only for these cursor bases, without replaying their
producers or granting pointer authority. Genuine typed pointer loads and
unsupported strides retain their pointer-storage obligations. No range or
nonnull fact follows from the scalar offset. Original bounds, lifetimes,
argument qualifiers and context must still be checked. Private layout
changes require fresh invocation records and the existing whole-call epoch
rules. The [relative cursor compiler and separate-native control](../../archive/experiments/u-imports/relative-cursors-20261013.md)
record both reduced and increased storage costs; original entries stay intact.

Between source loops, an acyclic pointer PHI whose incoming addresses all
share the exact same original root may retain its choice as an integer offset
PHI. GEP offsets follow the source data layout and incoming edges; rebuilding
the address adds no memory read or source effect. Cyclic joins, different
roots (including a NULL alternative), address-space changes, loads and calls
refuse this normalization. A captured field is never reread. No pointer is
cast to an integer and no scalar receives pointer authority.
[Multiple-loop counts, the pointer-join counterexample and separate-native
execution](../../archive/experiments/u-imports/multiple-loop-callbacks-20261013.md)
record the generic extension and its remaining original-function limits.

Entering a header directly can bypass an existing dominating argument NULL
check. Before mutation the compiler captures those exact branch facts; only
active resumption repeats the checks on the original immutable arguments.
Initial entry keeps the existing NULL exit and effects, and completed entry
keeps idempotence. An invalid active NULL argument returns private failure
without changing source state or progress. No unchecked argument, mutable
field or saved pointer gains a fact. Child polling uses the recorded header
phase even when dispatch passes through this check. The
[source-check repair and separate-native control](../../archive/experiments/u-imports/resume-null-checks-20261013.md)
record both successful guarded execution and remaining typed-record failures.

The eight-byte-aligned record must belong exclusively to this invocation and remain disjoint
from source storage. The completion dispatcher must retain the original
arguments, CPU, interrupt/preemption state, locks, references, RCU scopes and
code epoch until source completion, and satisfy the verifier's pointer and
lifetime obligations at each entry. A pending result is never published as a
source result. Ordinary caller replacement requires compiled continuation
propagation through the caller chain; finite-step admission alone does not
satisfy that dependency. The tool therefore keeps original source entries and
their callers intact. [Scoped Linux steps and separate-native
control](../../archive/experiments/u-imports/returning-steps-20261012.md) records those
limits and the next WK measurement obligation. No verifier budget changes.

[Retained source bindings](../../archive/experiments/u-imports/retry-source-bindings-20261017/analysis.md)
are required throughout this selected call graph. Cloning a weak definition
can bypass native symbol resolution and report completion with the wrong
result. Inspect selected children before both parent emission and reuse;
existing generated implementations need the same retained definition.
Local-storage relocation must also inspect retained forwarding definitions
with the actual call prototype and calling convention. Equivalent ODR bodies
remain supported. This is a compile-time semantic obligation,not a runtime
check or a stronger memory contract.

Within selected implementations, `returning_call_steps.h` translates ordinary
calls to child initialization, polling and result reconstruction. Each call
site has disjoint child storage. The parent saves the suspended-call phase
before invoking the child, including its first entry; errors return a protocol
status without writing a source result or completion phase. Original argument
evaluation and effects run once. Integer results retain their original bits,
including subsequent signed extension; void calls have no source value.

A scalar local passed only through original no-capture parameters of these
child calls may live in the parent record until the logical call completes.
The real child bodies must use its address only for memory and NULL tests;
observing pointer identity, unknown forwarding or other escapes refuses.
The eight-byte slot layout refuses stronger local or callee alignment promises.
Unresumed PHIs used only within their own block
stay in registers, including their incoming-edge values; they cross no saved
edge and need no persistent pointer storage. Actual carried pointers retain
their type and all verifier obligations.

Non-null contracts on private child implementations require a grounded source
proof at every emitted caller. The compiler uses the shared source argument
rule, including owned local addresses and exact source NULL checks; LLVM
optimization attributes do not seed it. New contracts are BTF tags checked by
L1 at every actual call, and are withdrawn if another emitted caller lacks
proof. Original Linux interfaces and all-writer field tables gain no fact from
this private graph. [Caller steps and separate-native control](../../archive/experiments/u-imports/returning-calls-20261012.md)
retain the source completion and context obligations above.

## Bounds supplied by actual constant callers

`finite_loop_calls.h` selects ordinary direct calls whose actual integer
literals make every natural callee loop's unpredicated LLVM maximum small.
It inlines those calls while retaining the general callee unchanged. After
optimization it recomputes source bounds in changed callers, exposes a
redundant header-visit predicate and uses LLVM's unroller for small innermost
loops. Unknown bounds retain their original source flow; selection/code-size
limits are not operation limits. All early exits, memory effects, objects and
execution context remain governed by the source and ordinary verifier checks.

A shifted unsigned comparison uses the exact masked quotient identity,
including wrapping inputs; the mask disappears only with a proved source
range or known high zero bits. It supplies no pointer or field permission.
[Proof, failures, grouped check and separate-native differential](../../archive/experiments/u-imports/finite-loop-calls-20261013.md)
record the final rule. The unchanged general bitmap interface acquires no
inferred maximum from a subset of callers.
