# Analysis and handoff to U, V, P and WK

The frozen explicit-check hedge remains **286/827** known admitted
original bodies:0 gains and0 losses, compared with150 in the
matched reference without inserted NULL/backedge passes or prototype bounds
rules. Compilation stays778; 337 bodies reject,155 remain
unexamined and49 are uncompiled. This is a partial body count, not an in-place,
closure or workload result. [Every original](functions.csv), [counts](counts.csv).

Raw: `results/proto-sched-memory-use-null-checks-20261016-01/`. Retain WK062409Z,
compiler `fab7fa73a013e09e6e5a2b7946fb80e998873686`, LLVM18.1.3/BPFv4,
image SHA256 `4523b5a21be188f8e51102bd6ed6881672ccde8c428040a72018b97042efd21a`,
image BTF `30e391a06231dfe5bf6ee46aaaea9f0346027cc45f8e614d5f73120bdc3442bb`.
`identity.json.gz`, compressed command logs, `before-units/`, changed `units/`
and `rows/` retain the consumed inputs and pass results. Canonical IR, BTF,
images and the shared cache are read in place. No own `.build` tree.

The C++ pass adds NULL branches at two actual consumers. For a pointer store,
match the destination's typed root and constant byte address against its
existing access description and matching image BTF. Reject ambiguous cells,
unions, bitfields, padding, stale descriptions, partial addresses and unknown
roots. The exact pointer field must have a non-NULL pointee tag or an existing
safe-field schema. This selects where to test the value being stored. It
changes neither schema nor field permission. This stored-value obligation is
already implemented in the product by SCH's `344981c98`; the prototype tests
its composition with the independently measured bounds recipe on frozen
inputs, rather than claiming another product fix or another live replacement.

For a decoded atomic operation, use the existing atomic/locked-bit footprint
decoder and actual registered prototype. Keep the descriptor, instruction
bytes, input/output register constraints, width, flags and memory effects.
Check its original pointer operand immediately before that instruction.
Reuse existing dominating NULL comparisons; LLVM optimization-only promises
or nominal record names supply no new verifier fact. The pass is conservative:
five changed originals already admitted, so candidate guard counts do not
measure the count of necessary checks. No checks are installed at ordinary
native calls, and constant-NULL stores/instruction operands are preserved as
conflicts rather than replaced by an always-taken failure.

On each valid edge, execute the original operation and resume immediately
after it. No save record, repeated source operation or re-entry. An existing
32–64-bit integer diagnostic interface uses−EFAULT; other interfaces/callbacks
use the image's existing terminal operation. This is not a production Linux
failure/cleanup policy, nor evidence that failure cannot occur under BusyBox.
The ordinary verifier retains all other obligations on both paths.

The scan inserts42 branches in36 originals:41 atomic operands and the stored
value in `set_cpus_allowed_common`. Its source loads the new mask from the
context, then writes `task->cpus_ptr` at task offset792. The earlier destination
NULL check does not establish that this loaded value is non-NULL. The new
branch precedes that store; the original value, destination and alignment8
remain. `sched_put_rd` uses its root-domain argument at an atomic operation
before its later source NULL check. The new check precedes that operation,
without moving the later source work or changing its refcount operation.
[Exact sites](sites.csv), [ELF instructions](instructions.csv).

Thirty-six changed units affect183 linked roots, with the same15 source ABI
preparation stops per form. The remaining168 per form receive336 fresh KVM
load attempts in six groups. These are real compiled providers and the same diagnostic
caller, not omitted dependencies or substitute bodies. All827 control statuses
reproduce the previous table. A changed witness is invalidated until its new
named body check completes; unrelated bodies retain unchanged complete-program
witnesses. Full-program admission is separate from independently completed
body checks. [Fresh loads](loads.csv), [preparation stops](preparations.csv),
[verification work and unchanged limits](verification-scope.csv).

The measured result is zero gains and zero losses, with two advances.
`set_cpus_allowed_common` passes its nullable stored-value rejection and then
rejects `pointer store: stored value is untrusted or expired`. The loaded
context mask needs a real lifetime/producer fact before publication into the
task's non-NULL field. `sched_put_rd` passes its nullable atomic operand and
then rejects `arg1 expected pointer to func` at the callback boundary. Its
source obtains the address of `free_rootdomain` through the registered
function-reference producer, casts it to a pointer, and passes it to
`call_rcu`; a NULL test does not create the required function-pointer fact.
P/SC get that exact source producer/boundary, not an invented callable value.
`inactive_task_timer` only changes its diagnostic register from R9 to R7 at
the same negative offset−84; do not count that as progress. Both complete
program counts remain4 among168 attempts per form. All230 retained final
instruction-stat records keep limit1,000,000, maximum665 processed, and no
truncated log. Objects contain at most58 functions. The stored-value body
grows57→60 ELF slots and the atomic example18→22. This is code-size evidence,
not a latency estimate. [Changed first failures](changed-bodies.csv),
[loads and limits](verification-scope.csv), [actual code growth](code-deltas.csv).

Both forms install identical pre-load field declarations, including the ten
previously compiler-derived per-CPU rows. The frozen writer compiler is also
run before/after all36 changed units:72 diagnostics, zero newly derivable rows
and zero installed additions. The guard does not manufacture write authority
or pointer lifetime. The C++ source-operation reader confirms unchanged store
width/volatility/alignment/access descriptions and atomic instruction bytes,
register constraints, prototypes and constant operands across all36 pairs.
[Writer summary](writer-summary.csv), [common declarations](authority.csv),
[source-operation readback](operation-preservation.csv).

The five deliberate NULL native callers—`setup_proxy_exec`, `sched_cpu_dying`,
`setup_sched_thermal_decay_shift`, `dequeue_task_idle`, `__sched_clock_work`—get
zero new guards. Their original live calls and corresponding interface
refusals remain visible. A bound or NULL check cannot resolve a native contract
that rejects a source's intentional NULL argument. [Explicit controls](deliberate-null-callers.csv).

No scheduler source body is executed, and no new timing runs. Earlier same-image
fixtures measure NULL+0.3125ns, word+0.625ns, fixed-array selection+0.625–1.875ns,
per-CPU selection+0.234375–1.171875ns and record-field word−0.302734375..+0.625ns
(with identical-code variation−0.302734375..+0.3125ns). The old iteration-budget
fixture's13.4–24.5ns over16–128 iterations uses a different image. The separate
whole checked PELT/native comparison and its timer scopes also remain separate.
These prices are window averages and cannot be added into this cohort's
whole-body cost or relabeled as individual-call tails. Exact code growth here
is size evidence only. [Cost scopes](prior-check-costs.csv), [ELF changes](code-deltas.csv).

Fifteen host controls cover stale descriptions, wrong roots/field types,
partial cells, missing descriptions, original literal NULL, escaped values,
volatile stores, repeated stores, existing checks, decoded instruction width
and a second pass. Repeat equality normalizes only ModuleID and the order of
metadata attachments, preserving every attachment/value and instruction.
Retained host failures are a mixed `auto` pointer declaration, an incomplete
Module include in the audit, and an overly strict attachment-order assertion;
all corrected before counting their controls. [Controls](controls.csv), [attempts](attempts.csv).

U/V should place the check at the actual value/operand and retain the original
pointer facts and writer declarations. P should retain the ordinary typed
field and argument checks on the valid edge. WK gets the updated partial
frozen census; no comparison to a different current compiler/image is causal.
All ordinary verifier semantics, budgets and the image/JIT remain unchanged.
The image has the two approved generic type rules and historical2048-function
cap, unused by objects below upstream256. Nothing enters the product path.


After analysis and CSV push `be29f432d`, the completed raw tree was retired
(7,351 files; 1,069,051,904 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
