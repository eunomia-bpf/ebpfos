# Tag descent after the source's retry test

The selected callee comes from completed WK `wk-20261012T212637Z`:
`radix_tree_tag_get` is a loop-bound rejection on 843 overlapping recorded
BusyBox paths. The checked path is `alloc_pid -> idr_replace ->
radix_tree_tag_get`, with seven events for the traced root. These counts
select the question; they do not establish direct callee execution or a
whole-image admission gain. Historical WK metadata is read in place from
the nested completed-run member of `results/wk-history.tar.gz`.

`results/proto-radix-tag-20261013-preflight/` contains one selected canonical
leaf extraction and configured IR, without execution claims.
`results/proto-radix-tag-20261013-01/` contains the frozen C++ transforms and
controller, unchanged generic cut, existing assembly plugin, compressed
objects and logs, and two completed real KVM runs. Every CSV is below 1 MB.
The original Linux body retains its memory bit-test instruction and has no
observation calls. The observed native body uses the existing instruction
lowering to expose the tag-word read. Each agrees with the independent
fixture model on all 1,716 cases, with unchanged source bytes.

The first native/BPF pair completes with zero guest errors. The uncut body
rejects for an infinite loop at instruction 72 after 113 processed
instructions. The unchanged single-back-edge cut admits at 316 processed,
and its sixteen-call group admits at 406; the limit remains 1,000,000.
The verifier explicitly checks the named global step, and independently
checks the sixteen-call group, for arguments matching their prototypes.
The checked private-data contract does not grant live kernel pointer
authority.

All 3,432 BPF comparisons preserve result and all 46,272 ordered reads,
including 5,460 pending returns in the one-step form. The group needs only
one entry for each measured tree. Every source node tag is read after the
selected child slot, including on clear-tag returns. All 64 bit positions
of all three tags are observed. The 264 retry cases per form return from
the original retry branch with no later node read. There are 1,032 true and
684 false cases per form. Input, result, access, prefix, completion and
invalid-phase checks all pass.

Preparation diagnostics remain explicit. LLVM warns about importing a BPF
lowered module into the native module for observation: the input triples
and layouts differ. The destination stays x86-64, checked root/node field
layouts agree, and the original and observed native bodies pass the same
case model. The archived assembly description inherited PAUSE wording from
the preceding runner; the actual canonical instruction and lowered IR show
one BTQ lowering, zero unmapped instructions. The committed runner corrects
that description only. The first report assertion incorrectly equated a
neighboring query bit with the fixture's set tag bit; extraction now checks
the actual selected key bit. These are preparation/report diagnostics, not
failed verifier loads or execution mismatches. See [preparation.csv](preparation.csv).

The exact edge, predecessor update and all 18 existing full-width cells are
recorded in the README. No tree height limit was added to the function. The
result teaches U to save the encoded child only after the tag and retry
tests, then resume the original internal-node header. Live RCU lifetime,
tag/deletion exclusion, legal entry context and compiled runtime re-entry
remain open. The reused image's dirty identity is in [context.csv](context.csv);
this prototype changes neither the verifier nor any product code.
