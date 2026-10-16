# Reuse the product across quotient correction

The final compiler shape removes two repeated IMUL sites, seven machine
instructions and30 JIT bytes from `cputime_adjust`. Its frame falls80→72B and
RBP-based spill accesses25→20. This is emitted-code improvement, not a timing
result; the few-nanosecond target remains unmeasured.

Raw: `results/proto-sched-correction-product-reuse-20261016-01/`.
[Identities](identities.csv) record LLVM18.1.3 BPFv3 objects and the retained
RT component/native ELF/image, all canonical inputs read in place. WK's latest
completed scheduler table at selection is778 compiled/251 own-admitted/83
closure-complete of827 (`wk-sched-compiler-refresh-20261016T013806Z`). This
member remains own-admitted/closure incomplete. The linked diagnostic component
is RT's older135-binding cohort, not a new complete-module compilation.

| Shape | Shared baseline | Final reuse |
|---|---:|---:|
| Instructions / JIT bytes |369 /1197|362 /1167|
| Static IMUL / word DIV sites |13 /5|11 /5|
| Spill slots / RBP accesses |10 /25|9 /20|
| Static PUSH / POP sites |13 /12|13 /12|
| Protected-read / NULL-check instructions |26 /6|26 /6|
| Component slots / processed instructions |3705 /45055|3698 /45037|
| Component functions / JIT bytes |143 /23922|143 /23892|

A generic C++ LLVM pass recognizes `x*y` and `(x±1)*y`, moves an unflagged
base product to their nearest common dominator and emits base±y. The source
has two matches, one in each quotient digit's correction. It adds no CFG edge,
source read/write, division, predicate, call or assumption. Six source loads,
four stores, two assembly blocks, two native calls and43 blocks remain.
The old64-round fallback and both digit corrections remain. [Exact shape](handoff.md).

Both second correction products become SUB. The high divisor word now stays
in RBX: its store and three reloads disappear. The first low-word reload also
disappears; its remaining slot moves from-0x48 to-0x40, and the normalized
upper dividend moves-0x50→-0x48. No DIV push/pop pair is added. [Every instruction](instructions.csv)
and [ordered edits](machine-edits.csv) show the arithmetic, copies and frame
changes. All141 other non-driver functions keep identical normalized code;
remaining driver edits are address relocations. Complete native body/callees,
eight native caller functions and entry readbacks remain in CSV. The native
body still uses one wide MUL and one wide DIV; expanded arithmetic remains
the largest code contributor. The syntactic returning two-DIV-route bound
falls277→270, excluding native callees/old fallback and ignoring scalar
correlations. This is not an executed instruction count or ns estimate.

Semantic review caught an important distinction: duplicating undef y in
`x*y-y` can violate the zero result required by `(1-1)*y`. The first no-freeze
source-input dump is retained as withdrawn generic compiler evidence. A correct
conservative repair freezes both inputs, but costs367 instructions/1189B and
ten slots. Only y gains a use, so the final repair freezes y once per site
unless LLVM already proves it defined; x keeps one replacement use. Both actual
sites need a factor freeze. Final JIT code equals the first source-input dump,
while the generic rule now preserves the undef case. [Placement comparison](freeze-placement.csv).
The optimized semantic control returns0 for original/final and undef after
intentionally removing the freeze. These are compiler diagnostics, not guest
execution of Linux undefined behavior. Old nuw/nsw flags are not copied across
the guard. Ten positive/four negative compiler controls pass1.4million host
diagnostic comparisons, including overflow, undef-factor/zero-result, undef-x/
zero-factor, and an explicitly noundef factor that needs no freeze.

The final and baseline BPFv3 arithmetic forms each match all65,536 separate
native KVM quotient/remainder records:50,686 normalized cases/all32 shifts,
and three invalid-input sentinel controls per BPF form. Final full-result
fixture213→206 slots/454→436 processed/892→864 JIT bytes. The conservative
both-frozen fixture also matched65,536 native records. These are scalar
arithmetic differentials, not original Linux scheduler-state comparisons.
Initial host-test header and copied runner filename errors were corrected
before the affected guest started; their diagnostics and failed setup remain.

Final comparison has four complete-object admissions: two dumps and RT's two
switch copies,143 functions/372 writer rows each. The final controller trial
publishes the same135 bindings(93 logic/42 stubs) under BusyBox with one
rollback journal, observers0/errors0; all540 entry records match, then native
is restored. The conservative form had its own successful controller trial.
Ten guests total include the withdrawn dump and conservative controls. No new
source hits, active-set growth, complete827 switch, added per-call activation
hook or timing study is claimed. Actual caller→ENDBR→direct JMP→JIT and the two
source native lock calls have no new adapter, lookup, lock or instrumentation.

No product/kernel change, verifier rule, check or budget change occurs. The
borrowed image retains its historical2048-subprogram cap, upstream parent256;
loads are diagnostic pending coherent upstream-limit replay. U/P receive the
algebraic rule and freeze/flag obligations; V retains the pointer/lifetime
proofs behind all existing checks. RT owns on-demand activation growth and the
newer typed-global/BPFv4 image path. The remaining native gap is still large.

Finished raw was retired after push and zero readers; [record](cleanup.md).
