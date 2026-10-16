# Complete accounting product: instruction removal, without a timing study

The complete product rewrite removes12 static instructions from the accounting
body, but it does not reduce its spill slots. This answers the narrow question
left by the two-digit division prototype. It does not establish near-native
speed or complete the scheduler replacement milestone.

The raw run is `results/proto-sched-wide-product-carries-20261016-01/`.
It reads RT's retained `20261015-07` component, field table, entry table and
native image in place; exact hashes are in [identities.csv](identities.csv).
LLVM/Clang18.1.3 emits BPFv3 for the component, matching the previous instruction
ledger. P's newer BPFv4 defaults and U's newer typed globals are not silently
mixed into that retained cohort. WK's last completed scheduler refresh
`wk-sched-compiler-refresh-20261016T000746Z` reports778 compiled,253 own-admitted
and83 closure-complete of827; `cputime_adjust` is own-admitted but closure
incomplete. These counts do not transfer to this older linked object.

The old source `MUL64r` lowering builds four partial products, reconstructs the
low word, and separately collects carries for the high word. The new C++ LLVM
prototype recognizes BOTH output expressions and emits one low-word multiply
plus a shorter sequential carry calculation for the high word. Only one member,
`cputime_adjust`, matches in both versions of this component. The earlier signed
eligibility prototype did not cover this two-output source-instruction shape.

| Component form | Body JIT bytes | Static body instructions | Spill slots | Stack operands |
|---|---:|---:|---:|---:|
| Old product, old bit divider |614|177|7|14|
| New product, old bit divider |579|165|7|14|
| Old product, inlined two-digit divider |1343|414|10|27|
| New product, inlined two-digit divider |1309|402|10|28|

These are actual ordinary JIT dumps, not estimated machine code or timings.
[All functions](bodies.csv), [source instructions](instructions.csv),
[every before/after machine edit](machine-edits.csv) and
[unchanged-body comparison](changes.csv) preserve the full evidence. Within each
pair all141 non-driver/non-source functions keep the same normalized machine
code. Driver differences are map-address relocations. There are still six source
loads, four stores, two inline-assembly blocks and two source native calls in
all four forms; [source-effects.csv](source-effects.csv) records them.

The original partial-product region has38 instructions; the new region has27,
excluding the unchanged source addition that the backend interleaves with the
product. It trades low reconstruction and masked cross-term sums for one word
multiply and two carry chains. Register allocation also changes loop-counter
code. The old64-round divider remains in the product-only form; its syntactic
returning-path instruction bound changes1936→1798, mostly because two moves per
round disappear. With the inlined digit divider, the corresponding bound changes
320→310; native is60. Bounds ignore scalar branch correlations, include a source
CALL as one instruction, exclude callee bodies and traps, and are not executed
instruction counts. Do not convert them to nanoseconds or add gains from other
compiler cohorts. [paths.csv](paths.csv) and [whole paths](whole-path-bounds.csv)
keep that scope explicit.

The complete native body, both native lock/unlock bodies and all actual native
callers were dumped from the same ELF. Every selected source call-site byte
matches the previous caller census. See [native body](native-instructions.csv),
[native callees](native-callees.csv), [caller instructions](caller-instructions.csv)
and [call path](call-path.csv). Native source CALL/tail-JMP reaches the existing
entry, whose ENDBR and patched direct JMP reach the JIT body. There is no new
argument adapter, per-call lookup or lock in that entry path. The JIT still has
its normal entry slots/frame and the accounting source still calls the same two
native lock operations. The remaining gap is inside the compiled body, rather
than another activation wrapper removed by this prototype.

Remaining extra work is explicit in the ledger: word arithmetic for multiply
and divide,26 protected-read instructions around three source reads, six NULL
check instructions, saved arguments, JIT register saves and14/28 stack operands.
No global loads are added here. The composed body has no new outlined arithmetic
call or saved inter-program loop record. Its ten spill slots remain; the extra
stack operand means the register-pressure part of the question has a negative
answer. The normal JIT's word-DIV sequence also saves/restores its fixed native
registers. None of these counts licenses removing a required access check or
changing a stock JIT instruction contract.

Five positive IR controls match, including reassociation, flagged arithmetic
and additional partial-product users; eight malformed masks, shifts, carries
and products refuse. The actual rewritten arithmetic fixture matches all65,536
separate native-MUL result pairs in KVM, comparing both high and low words.
The directly written formula matches the same inputs, and a million host
native-MUL cases match. These are arithmetic checks; the algebraic argument is
in [arithmetic.md](arithmetic.md). They are not Linux scheduler-state comparisons.
The transformed scalar fixture admits at41 processed instructions/48 BPF slots,
207 JIT bytes. Inputs are full-width, including maximal and limb-boundary values;
no narrow operand assumption is granted by the fixture.

Four component dump loads and two group-controller copies admit. The composed
component has143 functions,3737 BPF slots,24034 JIT bytes and47873 processed
instructions, versus3748/24068/43330 before the product rewrite. Smaller code did
not reduce verifier work in this composition. Writer metadata remains372 rows
per copy; both copies total744, not372. The retained image's historical cap is
2048 subprograms, while its upstream parent is256. The unchanged actual compare
instruction is recorded in [verifier-limit.csv](verifier-limit.csv). No check or
budget is changed here; coherent upstream-limit replay remains open.

RT's existing controller switches the same135 bindings(93 logic/42 stubs) under
BusyBox. One journal records publication, cancellation, reactivation and rollback;
all540 native/JIT entry checks match, observers0 and errors0. This is binding
coverage, not evidence that all135 bodies executed. No new hit count, growth of
the active source set, per-call cost or complete827-member switch is claimed.
RT still owns that milestone. [switch.csv](switch.csv), [journal.csv](journal.csv),
[entry-code.csv](entry-code.csv) and [switch-admissions.csv](switch-admissions.csv)
retain the result.

The first attempt to apply the matcher to the small fixture refused because it
required low-before-high source order. Clang emitted high first there. Inserting
before the earlier output fixes that without changing arithmetic recognition;
final controls pass and final replays have identical LLVM IR (except ModuleID)
and BPF text to the loaded scheduler variants. Full object byte equality was
not assumed: the composed replay differed in debug/type metadata, recorded in
`final-replay.json.gz`. The initial refusal and final build logs remain raw.

The actionable source integration is the generic decoded MUL64r producer,
shared where appropriate with the existing unsigned high-word builder. It needs
no verifier extension. Further progress toward the few-nanosecond target needs
register-pressure work and real typed-input proofs for the protected reads;
blindly dropping their checks, freezing CPU selection across migration or
inventing a private multiply-high JIT instruction would not be a valid shortcut.

Finished raw files were retired after the analysis and CSVs were pushed,
with zero readers; [retirement record](cleanup.md). Retained RT inputs remain
in place and owned `.build` trees remain0.
