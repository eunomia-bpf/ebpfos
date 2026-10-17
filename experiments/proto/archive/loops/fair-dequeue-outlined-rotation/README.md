# Keep a complete rotation callback separate before cutting tree removal

Question: does keeping Linux's finite `min_vruntime_cb_rotate` body as a
separately verified function reduce `__dequeue_entity`'s saved state and proof
work while preserving its writes? The earlier
[tree-removal prototype](../fair-dequeue-verified-steps/README.md) inlined this
callback before six cuts. This experiment measures the callback boundary;
its six-cut form is the control. Existing READMEs contain no measurement of
this effectful rotation boundary.

WK's named blockers and next layer already have prototypes. Its `184705Z`
BusyBox worklist records `__dequeue_entity` as a loop failure on **842
overlapping paths**; the completed `181433Z` scoped per-function row still
rejects its own body with `loop_bound`. [priority.csv](priority.csv) retains
both observations. This experiment adds zero original WK/BusyBox admissions.

Setup: extract only the actual canonical LLVM 18.1.3 definitions of
`__dequeue_entity`, `__rb_erase_color` and `min_vruntime_cb_rotate`. The latter
has nineteen blocks and no loop. One KVM guest runs the unchanged native
caller/helpers and an observed clone. A separate guest verifies and executes
the uncut form, all-inlined six-cut control, and callback-retaining six-cut
form. Both accepted forms use the same private checked readers/writers and
the unchanged generic spill/cut. C++ performs transformations and libbpf calls;
Python orchestrates and reports. No new helper algorithm is written.

Result: **867 original native calls / 1,734 compiled comparisons, zero errors**.
Both compiled forms preserve every one of **135,840 ordered accesses**,
**35,704 writes**, and all final source bytes. An independent report checks
every native read against preceding writes, replays each write, checks final
red-black-tree membership/parents/colors/black height, cached first node,
aggregates and scheduler sums, then compares the actual compiled events and
images. All **3,970 pending images**, each **17,408 bytes**, equal the initial
image plus the exact native write prefix. Pending trees need not satisfy the
completed-tree invariants. Common record words, unused tail and control words
are audited too; there is no full compiler-private spill-value model.

| Form | Verifier work | Record | BPF slots | JIT bytes | Pending |
|---|---:|---:|---:|---:|---:|
| Uncut | rejects after 71 | 48 B adapter | — | — | unrun |
| All source helpers inlined | 3,826 | 2,352 B | 2,622 | 13,928 | 1,985 |
| Complete rotation kept global | 2,590 | 1,344 B | 1,705 | 8,931 | 1,985 |

Uncut rejects `infinite loop detected at insn 39`. Each complete step,
reader and writer has a named independent check; the retained rotation has
one too. The instruction limit stays **1,000,000**. The caller has zero
backend stack bytes; the retained callback has **24**, within unchanged
limits. Its local state does not survive a pending return. The fixed
119,840-byte map contains inputs/traces as well as the record. No timing
measurement or universal runtime completion claim.

The inherited raw column `quantum` selects variants 0/1/2 here; both admitted
forms execute one step per entry.

The same 867-request cohort as the earlier experiment removes every node
from complete all-black trees of 1/3/7/31/63 nodes and inserted red-black
trees of 5/10/31 nodes, with ascending/descending/alternating/balanced insertion
orders. Three data profiles cover virtual-time signed boundaries/wrap and
weight shifts 0/10/63. Slice values are equal within each tree; differing
slice aggregates remain unmeasured. Four phases execute; the two cached-first
walk cuts remain in the verified graph but have no pending returns here.

## Exact transformation for U

1. Resolve the real rotation callback passed into `__rb_erase_color`. Inline
   that erase body into `__dequeue_entity`, preserving its source blocks,
   pointers, stores and calls. The control also inlines the six resolved
   rotation call sites; the new form retains them. No indirect target is
   invented or replaced with a declaration.
2. Check that the actual rotation body is finite: nineteen source blocks,
   no natural loop, two node-pointer arguments and a void return. Clone that
   body into **`rotation_complete(i64 old_node_address, i64 new_node_address)
   -> void`**, with ordinary BPF calls. The integer arguments are this
   private fixture's pointer bits; accesses use the same bounded adapters as
   the control. This is no production typed-pointer contract.
3. Convert each original call's two pointer operands to i64 in the same
   block and call the new global. Preserve argument order: both are
   **`rb_node` addresses**, not enclosing `sched_entity` bases. Restore
   external/default visibility, C calling convention, named scalar parameter
   metadata and `noinline` after cloning. The helper itself is verified.
4. Keep all source reads/writes in their original order. The callback first
   reads `old+32` (minimum virtual time) and writes it to `new+32`, then
   recomputes the old node's three aggregates. Relative to its rb_node,
   virtual time is at +104, slice at +128, right/left links at +8/+16;
   minimum virtual time/minimum slice/maximum slice are at +32/+40/+48.
   Child accesses follow the original NULL tests and comparisons. Signed
   virtual-time subtraction and unsigned slice comparisons remain source IR.
5. The helper runs to return before its caller can suspend. It has **no
   phase, saved record or pending status**. Its private intermediates use
   ordinary registers/24-byte backend stack. Keep caller state across the
   call in the normal BPF calling convention; save caller values needed at
   later loop cuts using the existing rule. This is no claim of atomicity
   against interrupts or other CPUs.
6. Apply the unchanged cross-block-SSA/PHI cut to the caller's six loops.
   The helper's internal values no longer become caller record cells.
   Keep writes already performed by the caller/helper when returning pending.
   Resumption must not replay a completed rotation.

The six calls are in `__rb_erase_color.bb.{5,16,21,25,35,40}.i` after erase-body
inlining. [calls.csv](calls.csv) gives each actual old/new operand;
[source-values.csv](source-values.csv) gives their definitions. The exact
retained callback instructions are in [helper-values.csv](helper-values.csv).
There is one shared complete body, not six copies or native registrations.

The new form retains these **taken backedges**, all after source effects and
predecessor stores. `a→b` denotes a saved-word copy. Incoming PHI values are
loaded before overwriting their destinations, preserving parallel-copy meaning.

| Phase | Latch → header | State and resumption | Pending |
|---:|---|---|---:|
| 1 | `__dequeue_entity.bb.3 → .bb.3` | Read next left child into 12; copy 12→100 and prior 100→102. Resume cached-successor left descent. | 0 |
| 2 | `__dequeue_entity.bb.5 → .bb.4` | Copy already-read parent 13→101/102. Resume cached-successor parent climb. | 0 |
| 3 | `__dequeue_entity.bb.19 → .bb.19` | Next left cursor 26→105; prior cursor 105→106; prior 105→107 and prior 106→108 preserve exit values. Resume successor descent with its parent. | 96 |
| 4 | `__dequeue_entity.bb.40 → .bb.21` | Parent bits are loaded/masked into 47, then 47→109. Preserve source exit copies 28→116, 145→117, 146→118, 27→119. Resume aggregate recomputation toward the successor. | 57 |
| 5 | `__dequeue_entity.bb.67 → .bb.48` | Parent bits loaded/masked into 70, then 70→124. Resume aggregate recomputation toward the root. | 359 |
| 6 | `__rb_erase_color.bb.13.i → .bb.1.i` | Selected next parent 135→80→131; prior parent reload 163→132 becomes deficient child. Resume black-height repair with both values. | 1,473 |

The stop tests stay before suspension: reaching the successor/root, finishing
left descent, or completing color repair takes the original exit. Every call
has identical phase counts in both forms, maximum ten pending returns. Source
successor splicing, prior rotations, cached-first handling and final weighted
subtraction execute once in their original positions.

The new record is **168 full-width cells / 1,344 bytes**, 162 spills:

| Words | Contents |
|---|---|
| 0 / 1 | Runqueue / entity arguments |
| 2 / 3 | Unused envelope words |
| 4 / 5 | Phase / completed void-result marker (zero); sentinel while pending |
| 6 / 7 | Captured runqueue / entity pointers |
| 8–70 | Caller cross-block source values: node/root/cursors, field addresses, aggregates and parent/color bits |
| 71–99 | Inlined erase-body cross-block values; rotation's internal values are absent |
| 100–143 | Source cursor/aggregate/color/exit PHIs |
| 144–167 | Cross-block PHI reload spills required when entering a saved header |

All [saved-state.csv](saved-state.csv) cells map to emitted source stores;
[boundaries.csv](boundaries.csv) includes every latch store/header load for
both layouts. Pointer bits are fixture addresses; narrow values retain their
original truncation/extension. Generic control has 294 cells/288 spills.
Both forms use phase 0 for first entry, 1–6 for resumption and 7 for complete.
Pending returns 0; source completion writes zero to word 5, phase 7, and
returns 1. Done re-entry returns 1 without effects; invalid phase returns 2
without effects. The diagnostic 65,536-call guard reports failure on exhaustion,
never a completed prefix. NULL-state refusal is present in IR, not executed.

What it teaches: keeping a finite effectful callee separate before cutting its
caller saves both duplicated code and caller spill cells. The call boundary
keeps a complete source update inside one step while the containing walks
still suspend. Preserve the actual body and ordered effects; a smaller record
alone would not establish that preservation.

Actual image: Linux **7.1.8 #6**, Clang/LLD **18.1.3**, SHA256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
The image includes approved generic typed-store/global-call contracts;
checks and budgets stay unchanged. Guests have four vCPUs/1 GiB each.
Live runqueue protection, object lifetime, typed saved pointers, caller
contracts, switching and compiled same-context re-entry remain open.
No product/kernel change, new KOperation/native entry or whole-image run.

[Short analysis](analysis.md), [measurements](measurements.csv),
[pending-image audit](pending-audit.csv), [comparisons](cases.csv),
[native results](native.csv), [attempts](attempts.csv),
[metadata repair code control](code-control.csv). Three compressed raw roots
are described in the analysis. Canonical inputs/images are reused in place;
temporary work is removed and no `.build` tree is created.

```sh
python3 experiments/proto/archive/loops/fair-dequeue-outlined-rotation/run.py --source results/proto-fair-rotation-20261014-preflight/source.bc.gz --out results/<fresh-run>
python3 experiments/proto/archive/loops/fair-dequeue-outlined-rotation/extract.py --raw results/<fresh-run>
```

Omit `--source` to extract the same three actual definitions from canonical
IR in place. This needs no saved historical WK payload or copied image.
