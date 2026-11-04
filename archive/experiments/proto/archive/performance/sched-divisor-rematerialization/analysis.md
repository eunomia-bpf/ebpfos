# Divisor words: fewer spills, more instructions

Recomputing two divisor words removes two frame slots and nine RBP-based spill
accesses. It adds four instructions/six bytes overall, including one additional
push/pop pair around a word DIV. This is a useful register-pressure shape, not
an established speed improvement. No new timing study was run.

Raw: `results/proto-sched-divisor-rematerialization-20261016-01/`.
[Identities](identities.csv) record the retained RT component, native ELF/image
and generated BPFv3 objects. LLVM18.1.3 is used for both forms. WK's latest
completed scheduler table at selection is778 compiled/251 own-admitted/83
closure-complete of827 (`wk-sched-compiler-refresh-20261016T013806Z`).
`cputime_adjust` remains own-admitted and closure incomplete. This diagnostic
linked object is the older RT135-binding cohort, not the latest complete827.

| Code shape | Shared decisions | Recomputed words |
|---|---:|---:|
| Body instructions / JIT bytes |369 /1197|373 /1203|
| Frame slots / bytes |10 /80|8 /64|
| RBP-based spill accesses |25|16|
| Static PUSH / POP sites |13 /12|14 /13|
| Protected-read / NULL-check instructions |26 /6|26 /6|
| Source native calls / static word DIVs |2 /5|2 /5|
| Component BPF slots / proof work |3705 /45055|3706 /45061|
| Component functions / JIT bytes |143 /23922|143 /23928|

The original full divisor is already live for a multiplication used to
reconstruct the middle dividend. Nevertheless, its extracted words occupy two
additional slots across quotient corrections. Baseline offsets765 and804 save
low/high words to-0x48/-0x40; seven later reloads consume them. Offset812 saves
the normalized upper dividend at-0x50. Recomputing high/low words removes the
first two slots and all nine associated RBP accesses; the upper dividend now
uses-0x40. The seven source/argument/lock-result slots remain. The backend
changes register assignment, adding a PUSH/POP pair at offsets954/969 around
the second wide-path estimate. [Every spill access](spill-accesses.csv) and
[frame counts](frame.csv) distinguish those two kinds of stack traffic.

A generic C++ LLVM transform clones each pure extraction immediately before
its cross-block operand consumer, or before a PHI's incoming predecessor
terminator. One pair/eight operand uses match in each source/fixture function.
It inserts no memory access, division, condition or assumption. All43 source
blocks and source effects remain: six loads/four stores/two assembly blocks/
two native calls. The old64-round fallback and both digit corrections remain.
[Exact U/V/P/RT shape and caveats](handoff.md). Three positive/eight negative
matcher controls pass, including correct PHI-edge placement; rewritten modules
verify. The matcher has no Linux function-name rule.

[All369/373 JIT instructions](instructions.csv), [ordered machine edits](machine-edits.csv),
[all143 body counts per form](bodies.csv), the complete61-instruction native
body, native lock/unlock callees and eight complete native caller functions are
retained as CSV. All141 non-source/non-driver functions have identical normalized
code; driver changes are map-address relocations. Debug source attribution maps
the expanded product/division to the native body's actual MUL/DIV instructions.
The attributed arithmetic regions total264→268 instructions; native performs
that arithmetic with one wide MUL and one wide DIV on its arithmetic path.
These source locations include scheduling and register allocation, and are not
strict causal or executed-instruction counts. Static alternate/fallback paths
are included. The returning two-DIV-route syntactic bound grows277→281,
ignoring scalar correlations, excluding old fallback and native callee bodies.
No nanoseconds follow from these counts.

That comparison ranks the remaining selected-body costs: expanded wide
arithmetic dominates emitted code, followed by access-check sequences and
register/frame traffic. The categories overlap when arithmetic spills; summing
them would double-count. Both native calls are the original lock operations.
There is no added lookup, lock, boundary dispatcher, global-storage read, saved
inter-program loop state or per-call instrumentation. Every recorded source
call site reaches native ENDBR+patched direct JMP+the ordinary JIT entry. Its
argument copies and frame are visible, rather than omitted from the comparison.
This is a static census of this body, not a new whole-set latency ranking.
The earlier whole-path and arithmetic prototypes retain their separate results.

Both BPFv3 arithmetic forms match all65,536 quotient/remainder records from
separate native KVM execution, including50,686 normalized cases and all32
normalization counts. Each BPF form rejects three invalid fixture inputs and
preserves output sentinels. The full-result fixture grows213→215 BPF slots,
454→462 processed instructions and892→894 JIT bytes. This is a separate scalar
arithmetic oracle, not a Linux scheduler-state differential. One copied report
path initially still named the prior prototype directory; it was corrected
before final comparison. An intermediate report completed before the last
guest output arrived; the final report requires all three arithmetic outputs.
Neither reporting issue changes code or execution evidence.

Two dump loads and RT's two switch copies admit with143 functions and372 writer
rows each. Under BusyBox, the same135 bindings(93 logic/42 stubs) publish with
one journal, observers0/errors0; all540 native/JIT entry records match and the
controller restores native. Six guests total: two dumps, three arithmetic arms,
one existing switch protocol. No new hits, active-set growth, complete827
activation, native scheduler-state comparison or per-call timing is claimed.
RT retains ownership of that milestone and the latest full-object blockers.

The borrowed image's historical2048-subprogram cap, upstream parent256, remains
visible in [verifier-limit.csv](verifier-limit.csv). No limit, verifier rule,
bytecode, JIT or product path changes. These are diagnostic admissions; a
coherent upstream-cap image replay remains open. U/P should evaluate this as a
pressure-sensitive backend option, while retaining the smaller shared-decision
form as the code-size baseline. Typed access proofs belong to V/U; the checks
cannot simply be deleted. Eight spill slots and a large native instruction gap
remain, and the few-nanosecond target has not been demonstrated.

Finished raw was retired after push and zero readers; [record](cleanup.md).
