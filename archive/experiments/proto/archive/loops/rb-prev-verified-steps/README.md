# Returning tree predecessor

## Question

Can the unchanged loop cut admit Linux's `rb_prev` while preserving its
rightmost-left-subtree descent, parent climb and detached-node exit?

Completed WK `wk-20261013T025513Z` records an own-body `loop_bound` rejection
for an infinite loop. Its table has a direct `attach_recursive_mnt -> rb_prev`
edge; BusyBox's canonical trace records one `attach_recursive_mnt` event.
The 843 overlapping blocked paths are recorded graph reach, not measured
callee invocations or predicted admission gains. Existing prototype READMEs
contained no measurement of this function. See [priority.csv](priority.csv).

## Small setup

Extract just the canonical function, which takes and returns node pointers.
The configured node is 24 bytes: packed parent/color word at offset 0,
right child at 8, left child at 16. C++ checks this layout. The C++ LLVM
program retains the source control flow and uses the existing
[integer-parser loop cut](../integer-parser-verified-steps/shape.cpp) unchanged.
Compare the uncut function, one returning step, and sixteen ordinary calls
to that step. No source bound, record encoding refinement, native
registration, new KOperation or product compiler change is introduced.

The original canonical Linux body and its observation clone run separately
from BPF in a four-CPU, 1 GiB KVM guest. A recursive in-order traversal of
each fixture supplies the expected predecessor independently of Linux's
iterative algorithm. The BPF guest loads its objects and executes the
admitted entries through `BPF_PROG_TEST_RUN`. No native Linux call supplies
the compiled predecessor.

There are 5,092 cases. Query every node of balanced trees through 255 nodes;
left, right and alternating chains; a long right chain inside a root's left
subtree; and a long left chain inside a root's right subtree. Both color bits
0 and 1 are tested. Six detached-marker cases have the parent word equal
to the queried node's own address, including nodes with populated child fields.
The largest fixture has 257 nodes. These are private parent-linked binary
trees, including skewed shapes; no full red-black balancing claim is made.
The traversal does not use a balancing bound.

The private adapter bounds each source read and records offset, width,
pointer classification and value. Native observations normalize child
addresses and the address portion of packed parent words, preserving color
bits. The source still masks its own parent word. Each compiled entry's
read prefix must match the source observation; every input byte must remain
unchanged. Those scalar addresses establish the fixture's contract, not live
kernel pointer authority or lifetime.

## Exact transformation for U

Source block `1` (`bb.0`) reads the packed parent/color word and tests the
detached marker against the queried node's address. Equality completes with
NULL before any child read. Block `5` (`bb.1`) reads the queried node's left
child once and chooses one of two loops. The two phases are alternatives
within a source call; neither resumes through the other.

| Phase | Taken back edge and condition | Saved state and direct resumption |
|---|---|---|
| 1 | `.preheader1` (`bb.2`) to itself, after reading a non-NULL right child of the current left-subtree node | Save that right child as the descending-node PHI's incoming value before returning pending. Resume at the same header and read this child's right pointer. On NULL, return the current node. Do not repeat the detached-marker or initial left-child reads. |
| 2 | Source block `18` (`bb.4`) to `.preheader` (`bb.3`), after a non-NULL decoded parent was found and the current node equaled that parent's left child | Save the decoded parent as the ascending-node PHI's incoming value before returning pending. Resume by reading this saved node's packed parent word, clearing its low two bits, and testing the next parent. Do not repeat the initial guard or left-child read. |

The parent word is read and masked in the original parent header before its
NULL test. A NULL parent completes with NULL without a child read. Otherwise
the source reads `parent->left`; inequality completes with this parent, the
predecessor on a valid fixture. That comparison remains before the returning
edge. The record holds decoded node pointers after the mask, while the
observation retains the source's original packed-word reads and color bits.

The existing cut demotes cross-block values and PHIs, then repeats cross-block
demotion after PHI demotion. Predecessor stores execute before each pending
return. It redirects only the two taken back edges. Its record is 14 existing
64-bit cells / 112 bytes, including eight spills. Two source loops become
zero loops in the returning step.

| Cells | Exact contents |
|---|---|
| 0 | Original node argument |
| 1–3 | Reserved argument cells, unused |
| 4 | Phase: 0 first entry, 1 right descent, 2 parent climb, 3 complete |
| 5 | Final predecessor pointer bits, written only at completion |
| 6 | Captured original node |
| 7 | Original left child |
| 8 | Right child loaded during descent |
| 9 | Parent pointer after clearing the packed word's low two bits |
| 10 | Descending-node PHI incoming value: initial left child, then right child |
| 11 | Ascending-node PHI incoming value: original node, then decoded parent |
| 12 | Exit-node PHI: NULL, decoded parent, or rightmost descending node |
| 13 | Ascending-node PHI reload saved for the child comparison in another block |

Status is 0 pending, 1 complete, 2 null record or invalid phase. Pending
returns leave the final result untouched. Completed and invalid phases
perform no further source reads or mutation. The sixteen-call group stops
on completion or invalid status; later entries continue a pending source
call. It imposes no maximum source iteration count. The diagnostic limits
of 32,768 driver entries and 2,048 observed reads fail rather than publish a
shortened result. The largest
measured walk has 254 taken back edges, 255 source steps and 512 reads.

## Result and what it teaches

| Form | Load | Processed instructions, limit 1,000,000 | Executed comparisons |
|---|---|---:|---:|
| Uncut | Infinite loop at instruction 26 | 34 | 0 |
| Returning step | Accepted; named global step independently checked | 160 | 5,092 |
| Sixteen-call group | Accepted; named step and group independently checked | 223 | 5,092 |

All 10,184 comparisons match original Linux and its observation clone,
including 48,864 ordered reads and 4,278 pending returns. Per form, 5,028
predecessors are non-NULL and 64 are NULL. All detached-marker cases return
NULL after one packed-word read, with no child read. Result, access,
read-prefix, input-byte, pending-result, completion and invalid-phase errors
are zero.

The one-step form returns pending 1,626 times during right descent and
2,514 times during parent ascent. The group returns pending 46 / 92 times.
Those counts match the source's independently observed taken back edges,
grouped sixteen at a time. The maximum pending counts are 254 / 15.

The compiler lesson is to save the next traversal node after the edge's
source test and resume that loop's original header. The climb uses a decoded
parent and repeats the next packed-word read; the descent uses the loaded
right child. Both preserve the original exit PHI and avoid restarting the
initial guard. The result answers that control-flow question on private
trees. Live node lifetime, concurrent tree mutation, legal caller context,
record placement and compiled runtime re-entry remain compiler/runtime
obligations. Whole-image admission and closure gains are unmeasured.

Clang/LLVM 18.1.3 targets BPF v3. Both guests reuse Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3 / binutils 2.42.
[context.csv](context.csv) records the unchanged image hash. Its verifier
analyses, JIT and budgets are unchanged. This is the existing dirty diagnostic
image, distinct from the completed WK selection's L1 image.

## Evidence and reproduction

[analysis.md](analysis.md), [measurements.csv](measurements.csv),
[native.csv](native.csv), [cases.csv](cases.csv),
[boundaries.csv](boundaries.csv), [empty-nodes.csv](empty-nodes.csv)
and [coverage.csv](coverage.csv) retain the results. `cases.csv` keeps every
comparison and error field; fixture descriptors join by ID to `native.csv`.
Each CSV is below 1 MB. Compressed raw source, objects, commands, native
observations, verifier logs and KVM outputs remain untracked under
`results/proto-rb-prev-20261013-preflight/` and
`results/proto-rb-prev-20261013-01/`. Canonical IR, BTF and images were reused
in place. The first native/BPF pair completed without a repair.

```sh
python3 experiments/proto/archive/loops/rb-prev-verified-steps/run.py \
  --out results/proto-rb-prev-rerun
python3 experiments/proto/archive/loops/rb-prev-verified-steps/extract.py \
  --raw results/proto-rb-prev-rerun \
  --preflight results/proto-rb-prev-20261013-preflight
```
