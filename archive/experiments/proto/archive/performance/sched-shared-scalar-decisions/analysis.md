# One comparison for two scalar results

Four pairs of scalar selections can share their decisions. The ordinary JIT
then emits four fewer comparisons and four fewer jumps, shortening the real
accounting body by25 instructions and69 bytes. It removes one stack access,
but does not reduce the ten-slot frame. This answers the compiler question;
there is no new timing result or claim of near-native speed.

Raw: `results/proto-sched-shared-scalar-decisions-20261016-01/`.
The exact retained RT component/native ELF/image and generated objects are
recorded in [identities.csv](identities.csv). Both component forms use LLVM18.1.3
BPFv3. The baseline reproduces the previous normalization result; newer U typed
globals/P BPFv4 image paths are not silently substituted. WK's latest completed
scheduler table has253 own-admitted/83 closure-complete of827. This member is
admitted, closure incomplete; the diagnostic object is an older cohort.

| Body/code | Before | Shared decisions |
|---|---:|---:|
| JIT bytes |1266|1197|
| Static instructions |394|369|
| Comparisons / jumps |30 /54|26 /50|
| Stack operands / spill slots |26 /10|25 /10|
| Protected-read / NULL-check instructions |26 /6|26 /6|
| Source native calls / static word DIVs |2 /5|2 /5|
| Whole component BPF slots |3726|3705|
| Whole component processed instructions |44953|45055|

The old emitter independently resolves the same condition for shifted value
and shift count. A generic C++ LLVM transform replaces each pair with one
frozen branch and two PHIs. All inputs dominate the insertion point; original
computations, effects and access checks remain. [Exact shape](handoff.md).
The new diamond survives ordinary inlining and arithmetic cleanup. The backend
also removes operand/boolean copies, beyond the eight CMP/Jcc instructions.
No bytecode, verifier, JIT or instruction contract changes.

The source-attributed normalization region has46→22 instructions; the complete
body loses25, including register-allocation changes elsewhere. Source lines
include normal scheduling, not an executed trace. [Every instruction](instructions.csv)
maps expanded arithmetic to the native body's actual MUL or DIV; [all machine
edits](machine-edits.csv) retain exact bytes and order. All141 non-source/non-driver
functions keep identical normalized code; driver edits are map-address relocations.
Source effects remain six loads/four stores/two assembly blocks/two native calls.
The two-digit returning-route syntactic bound changes302→277 instructions,
ignoring scalar correlations and excluding callee bodies/old fallback. Native
is60 in the prior identical-ELF readback; these are not retired counts or ns.

The complete native body, native lock/unlock callees and eight actual source
call sites were re-dumped. Every call-site byte matches the census. RT's source
call reaches the original ENDBR+direct JMP and normal JIT entry; no new lookup,
lock or argument adapter is inserted. Word-DIV register saves, product/digit
arithmetic,26 protected-read instructions, six NULL-check instructions and both
source native lock operations remain. No inter-program loop-state record is
added, and no required source operation is removed.

Three positive and nine negative compiler controls pass: independent same/mixed
widths and extra users accept; different predicates, direct/indirect dependent
inputs, intervening call/load, pointer/wide results, constant poison and separate
blocks refuse. Each changed control verifies, with new branch conditions frozen.
The direct dependency audit confirmed LLVM's Value/Instruction dominance API
already rejects a value at its own use; the initial expectation of a missing
refusal was wrong, so no matcher weakening or redundant check was added. One
initial C++ auto-declaration error was fixed before source rewriting. Raw audit
and build diagnostics are retained.

Each BPF form matches all65,536 native quotient/remainder records in separate
KVM guests, including50,686 normalized cases and every shift0–31. Both reject
three invalid fixture inputs while preserving output sentinels. The same
explicit BPFv3 target is used for both scalar fixtures: shared decisions reduce
218→213 slots,509→454 processed instructions and917→892 JIT bytes there. These
full-result checks are separate from the quotient-only scheduler counts and
do not establish scheduler-state equivalence. The old64-round fallback, both
digit corrections and native fault obligations remain unchanged.

Two complete-object dump loads and the controller's two copies admit with143
functions/372 writer rows per copy. The new component has23922 JIT bytes. The
same135 bindings(93 logic/42 stubs) publish under BusyBox with one journal,
zero observers/errors and540 matching entry records, then restore native.
This is binding coverage, not new source hits, active-set growth, a complete827
switch or a per-call cost. RT owns the complete-module milestone.

The retained image's historical2048-subprogram cap, upstream parent256, is
recorded in [verifier-limit.csv](verifier-limit.csv). No check or limit is changed;
coherent256-cap replay remains open. The remaining native instruction gap and
ten-slot frame still need compiler work; no few-nanosecond claim follows.

Finished raw output was retired after analysis/CSV push and zero readers;
[retirement record](cleanup.md). Owned `.build` trees remain0.
