# XArray conflict iterator: preserve writes across three loop cuts

## Question

Can the existing generic back-edge cut make canonical `xas_find_conflict`
acceptable without changing verifier limits, while preserving the iterator
writes through initial descent, range scanning and later subtree descent?

WK's completed `wk-20261013T025513Z` rejects its own body with `loop_bound`.
Its table places it behind 843 overlapping BusyBox paths. The measured trace
has 29 `shmem_get_folio_gfp` events; recorded call edges are
`shmem_get_folio_gfp -> shmem_add_to_page_cache -> xas_find_conflict`.
These are closure reach counts, not dynamic counts for this callee or predicted
admission gains. No earlier prototype README measured this function.
[priority.csv](priority.csv) retains that selection.

## Setup

Extract only this canonical leaf and its real `xas_start` helper from
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`. C++ LLVM code in
[shape.cpp](shape.cpp) inlines the helper for observation and BPF emission,
then uses the unchanged cut from
[integer-parser-verified-steps](../integer-parser-verified-steps/shape.cpp).
The separately executed native original retains the actual helper call.
Python prepares the runs and extracts reports; the C++ controller uses
libbpf's C API to load and execute BPF entries with `BPF_PROG_TEST_RUN`.

The private fixture contains a 56-byte iterator, a root and 576-byte nodes
with 64 pointer slots at node offset 40. Checked BPF access functions read
the fixture and permit source writes to `xa_offset` (iterator byte 18) and
`xa_node` (iterator pointer at byte 24). They record the ordered accesses.
An observed native clone supplies the access sequence after its result and
entire final input image match the original native body. The compiled run
is a separate KVM run, consuming that saved oracle; native code does not
service the compiled operation.

There are 816 fixtures: direct roots, one- and two-level trees, restart and
current-node entries, NULL and error states, empty ranges and occupied slots
inside, at the end and beyond the range. Returned non-node entries include
ordinary pointers, value 247 and retry 1026. Twelve three-level fixtures
force the later descent through two internal nodes. Sibling masks exercise
range limits and final offset subtraction. **The measured canonical IR has
no sibling-skipping branch**, although the current C source contains one;
this experiment makes no claim about that branch or its configuration.

Clang/LLVM 18.1.3 emits BPF v3. Both KVM runs use the existing diagnostic
image, Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This is a dirty diagnostic image with stock verifier analyses and unchanged
budgets, not pristine upstream or WK's current L1 image.
[context.csv](context.csv) records the identities. No image, verifier or
KOperation change is made.

## Exact transformation for U

Label the original function's basic blocks before inlining. The labels below
refer to those original blocks, not optimized machine instruction addresses.
At each taken back edge, execute the source effects and predecessor PHI
stores, save the phase and return pending. Dispatch on that phase enters
the loop header with the saved values. Forward exits remain ordinary exits.

| Phase | Exact cut | State and effects before returning | Resumption |
|---|---|---|---|
| 1 | Original block 29, `xas_find_conflict.bb.5`, to itself: initial descent has loaded another encoded node | Save the encoded child, cached `xa_index`, cursor and field addresses, and exit values. The source decodes the current node by subtracting 2, selects `(index >> node.shift) & 63`, reads the child, and writes `xa_node` and `xa_offset` before pending. | Decode the saved child and select its slot using the saved index. Do not restart at the root or repeat the preceding node's writes. |
| 2 | Original block 77, `bb.14`, to original block 58, `bb.9`: scan loaded NULL, or parent climb found a parent | Save the next offset, current node, cached node shift, requested shift and iterator addresses. The source offset increment or parent/offset updates and the next node-shift read occur before the cut. | Test the saved offset and shift at the outer header, then scan, climb or finish. Do not reread the starting iterator or move the next-shift read across the return. |
| 3 | Original `.preheader`, `bb.16`, to itself: later subtree descent has loaded another encoded node | Save the encoded child, cursor field addresses and outer/exit values. The source writes the decoded current node to `xa_node`, writes zero to `xa_offset`, and reads slot zero before pending. | Decode the saved child, perform that child's original node/zero-offset writes and read its slot zero. Do not replay the previous node or restart the outer scan. |

A NULL parent follows the original forward exit; it does not return pending.
Range completion retains the original `xa_offset -= xa_sibs` cleanup.
The iterator's source writes remain visible before every pending return;
the caller's result cell changes only on completion.

The unchanged record uses **64 full-width 64-bit cells, 512 bytes**:

| Cells | Meaning |
|---|---|
| 0; 1–3 | Original iterator argument; reserved unused arguments |
| 4; 5 | Phase (0 start, 1–3 resume, 4 complete); result |
| 6–40 | 35 cross-block source values, including cached index, field addresses and loaded nodes |
| 41–59 | 19 original PHIs, including loop inputs and forward-exit joins |
| 60–63 | Four generated cross-block PHI reloads, from cells 42, 46, 49 and 47 |

In particular, cell 43 is the initial encoded-child PHI; cells 47, 48 and
49 are the outer offset, cached shift and node; cell 53 is the later
encoded-child PHI. Cells 51–52 hold the next outer offset/node; 54–56 hold
the later descent's exit offset/node/entry; 57–59 hold final cleanup and
return joins. [saved-values.csv](saved-values.csv) maps every saved cell to
its exact source definition and all PHI incoming values;
[source-values.csv](source-values.csv) supplies the surrounding definitions.
These reports describe the existing representation without refining it.

One entry calls the loop-free step once. The other calls it up to 16 times
through ordinary finite BPF calls, stopping on completion or invalid state.
There is no new source-work bound. Step returns are 0 pending, 1 complete,
2 invalid/null record; complete and invalid reentries make no changes.

## Result

| Form | Load | Instructions processed / unchanged limit | BPF instruction slots | JIT bytes | Comparisons | Pending returns |
|---|---|---|---|---|---|---|
| Uncut observed source | Rejected: infinite loop at instruction 162 | 219 / 1,000,000 | — | — | 0 | — |
| One step | Accepted | 782 / 1,000,000 | 569 | 3,132 | 816 | 19,737 |
| Up to 16 steps | Accepted | 845 / 1,000,000 | 632 | 3,417 | 816 | 1,146 |

The global `conflict_step` verifies independently in both accepted objects;
the 16-call global group also verifies independently. All **1,632 compiled
comparisons** match the separate Linux execution, including **143,778 ordered
accesses: 98,770 reads and 45,008 writes**. Every returned entry's entire
65,536-byte input image matches replay of the native access prefix. Final
images, results, pending result preservation and complete/invalid reentries
also match, with zero errors.

The one-step form returns 146 times at phase 1, 19,579 at phase 2 and 12 at
phase 3. Thus every cut both returns and resumes through a real BPF entry.
The grouped form returns only at phase 2 in these fixtures; its other phases
resume inside its ordinary calls. Maximum pending counts are 260 and 16.
[measurements.csv](measurements.csv), [coverage.csv](coverage.csv),
[writes.csv](writes.csv) and [cases.csv](cases.csv) retain the counts.

## What it teaches

This mutable iterator needs the same generic cut as read-only walks, but
testing only results would miss misplaced iterator writes or a moved read.
Save incoming PHI values before returning, preserve cached shift/index loads,
and resume the exact header. Check the ordered write prefix and partial
object image at every return. A two-level fixture can traverse the later
descent without taking its back edge; a three-level subtree is needed here
to establish that returning edge's execution.

This measures stable private trees. It does not establish live XArray locking,
RCU/lifetime, typed source write authority, runtime state placement, CPU/context
preservation or component replacement. Fixture access checks are observation
transport, not product memory lowering. No whole-image gain is measured.

## Evidence and reproduction

[analysis.md](analysis.md) describes every retained attempt and raw directory;
[inputs.csv](inputs.csv) and [attempts.csv](attempts.csv) index them. Raw output
is compressed under untracked `results/`; the whole canonical IR and images
are not copied. Executable source sections are unchanged across the failed controller
build, two-level pair and final pair ([code-comparison.csv](code-comparison.csv)).
Full ELF files may differ in debug paths.

From the repository root, with the recorded preflight leaf and image available:

```sh
python3 experiments/proto/archive/loops/xas-conflict-verified-steps/run.py --out results/proto-xas-conflict-rerun
python3 experiments/proto/archive/loops/xas-conflict-verified-steps/extract.py --raw results/proto-xas-conflict-20261013-03 --earlier results/proto-xas-conflict-20261013-02 --failed results/proto-xas-conflict-20261013-01 --preflight results/proto-xas-conflict-20261013-preflight
```

`run.py --source` accepts a compressed selected-leaf bitcode file; it never
runs a whole-image batch. The extract command reproduces the committed final
tables from the recorded attempts. Its saved-value mapping is reporting code;
it does not change the LLVM transformation or any executed object.
