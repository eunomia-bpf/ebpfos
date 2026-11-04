# Proc directory lookup with a saved tree and comparison position

## Question

Can the unchanged generic loop cut admit Linux `pde_subdir_find` together
with its real `memcmp` body, preserving length-first tree ordering, child
selection and the returned directory-entry pointer?

WK `212637Z` records an infinite-loop rejection and 843 overlapping BusyBox
closure paths. The direct trace records six `proc_root_lookup` events; WK's
recorded path is `proc_root_lookup → proc_lookup_de → pde_subdir_find`.
The callee itself has no direct trace entry. [priority.csv](priority.csv)
retains this distinction; graph reach is not a measurement of 843 executed
searches or a predicted admission gain. Existing prototype READMEs contain
no measured answer for this function.

## Setup

Extract only this leaf and its real comparison helper from durable canonical
LLVM 18.1.3 IR. Whole-program optimization already changed the first physical
argument into the directory's **tree-root node pointer**; the prototype uses
that actual interface, followed by query pointer and unsigned 32-bit length.
It does not pass a directory object where the extracted body expects a node.

C++ inlines the real comparison and reuses the
[existing backedge cut](../integer-parser-verified-steps/shape.cpp) unchanged.
The helper has an eight-byte comparison loop followed by a byte loop. All
three resulting loops are cut. The existing frozen assembly/bit-scan passes
are reused and have no instruction to lower in this closure. No new KOperation,
native registration, source cap or carried-state encoding is introduced.

A native KVM guest runs both the extracted original and an observation clone;
an independent length/unsigned-byte model checks the chosen entry. A separate
guest runs the stock BPF JIT. Each pending return checks the native read prefix,
input image and untouched result sentinel; completion checks the full trace
and exact normalized pointer result. Native code handles no compiled call.

The 699 inputs cover empty trees, median-balanced search trees, both one-sided
search paths through 256 nodes, hits/misses, length-before-byte ordering, name
aliases, unsigned bytes, lengths around 8-byte boundaries, and all eight
alignment offsets. Name lengths reach 255, matching the stored byte field.
Zero-length comparisons need no query read; requested lengths 256 and
UINT32_MAX take length-only branches. Embedded-NUL names and one-sided trees
are comparison/traversal diagnostics, not claims about valid proc directory
names or red-black balance.

## Result

| Calls per entry | Admission / processed instructions | BPF slots / JIT bytes | Comparisons / pending returns |
|---:|---|---|---|
| Uncut | infinite loop; 413 | unrun | unrun |
| 1 | admitted; 347 | 279 / 1,586 | 699 / 26,533 |
| 16 | admitted; 410 | 342 / 1,871 | 699 / 1,505 |

Both accepted forms independently verify `proc_subdir_step`; the sixteen-call
group also has a named independent check. The processed-instruction limit
remains 1,000,000. All **1,398 compiled comparisons and 144,768 ordered reads**
match the separate native execution, with zero result, trace-prefix, input,
access, pending-result, completion, invalid-phase or test-run errors.

The native trace independently reconstructs 5,110 tree backedges, 1,736
eight-byte backedges and 19,687 byte backedges. These equal the single-call
phase counts. It records 2,890 mismatching wide-word pairs and 1,937 visits
whose unequal lengths skip the name pointer and comparison reads. Maximum
pending returns fall from 1,821 to 113 with grouping; no source work is capped.
Completed and invalid-phase re-entry preserve the whole record/input/trace.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM 18.1.3/BPF `v3`, four-vCPU/1-GiB KVM. The dirty diagnostic image differs
from pristine upstream and WK's current L1 image; verifier/JIT/limits are
unchanged. No whole-image or BusyBox closure gain follows from these entries.

## Exact compiler shape for U

Blocks are named in original IR order before inlining. The original helper
is renamed `linux_proc_memcmp` to keep the controller's libc comparison
separate; its body is unchanged.

| Phase | Taken edge cut | State and resumption |
|---:|---|---|
| 1 | `pde_subdir_find.bb.8` (original block 25) → `bb.2` (6) | The length/comparison result already selected a left or right link, that child pointer has been read and is non-NULL. Save the child as the incoming node and resume its length test. |
| 2 | `linux_proc_memcmp.bb.2.i` (11) → `bb.1.i` (`.preheader`) | An equal eight-byte pair has advanced both pointers by eight and reduced the remaining count by eight; enough bytes remain for another word. Save those incoming values and resume the next wide read pair. |
| 3 | `linux_proc_memcmp.bb.6.i` (29) → `bb.5.i` (`.loopexit6`) | An equal byte pair has advanced both pointers by one and reduced the remaining count by one. Save those incoming values and resume the next byte pair. |

The empty-root, NULL-child and matching-entry exits remain normal source
exits. Unequal name lengths choose the child without reading the name.
A **mismatching wide word does not exit the comparison**: the byte loop
starts at that same pair of addresses with the remaining count intact.
Its unsigned-byte subtraction determines which child to choose. Preserve that
transition, including repeated reads; do not compare the wide integers as
a substitute for source byte order.

The unchanged full-width record uses **48 cells/384 bytes**: cells 0–2 capture
root node, query pointer and unsigned length; 3 is unused; 4 selects phase and
5 holds the result. Cells 6–47 are 42 demoted cross-block integers/pointers.
They retain the query and length, current/incoming tree node, name address,
left/right link choice, both wide and byte cursors/counts, sampled word/byte
values, comparison results, and PHI/exit joins, including redundant copies.
The same two-pass SSA/PHI demotion stores incoming values before each pending
return; no compact record or new liveness encoding is substituted.

Phase 0 captures and enters the original body; 1–3 dispatch to their own
headers; 4 is complete. Taken edges return 0 after saving state/phase.
Completion writes the entry pointer (including source container offset -128)
and phase 4, then returns 1. NULL/invalid phase returns 2. Pending never
publishes a result. Sixteen finite ordinary calls group steps without bounding
the tree depth or total comparison work.

## What it teaches

A tree continuation must retain an in-progress helper's cursors as well as the
current node. Returning from an inner comparison loop must finish that same
comparison before selecting a child. Returning from tree descent must start
at the child already read, not restart the root search. The source's initial
length comparison also matters: it can bypass every string read.

The fixture uses private original-layout storage and checked readers; live
proc node types/lifetimes, the caller's `proc_subdir_lock`, memory ordering
and legal compiled re-entry remain separate obligations. These are finite
semantic tests, not a red-black depth proof or runtime timing result.

The first attempt stops during source snapshot setup. The second completes
native answers but overflows five 4,096-event observation buffers; no BPF
guest runs. The third stops on retirement of WK's published archive. The
fourth uses the already captured WK selection/path and an 8,192-event
observation buffer. Source inputs, cut and saved-state encoding are unchanged;
the complete native observation is rerun because the earlier traces truncated.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native traces and derived counts](native.csv), [boundaries](boundaries.csv),
[coverage](coverage.csv), [inputs](inputs.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-proc-subdir-20261013-preflight/` and
`results/proto-proc-subdir-20261013-01/` through `-04/`.

```sh
python3 experiments/proto/archive/loops/proc-subdir-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/proc-subdir-verified-steps/extract.py --raw results/<completed-run> --failed results/<first-attempt> results/<second-attempt> results/<third-attempt>
```

After WK raw retirement, `--selection` reads the small prior selection/path
record; it does not switch measurement cohorts. Canonical IR/BTF/images stay
in place. C++ transforms LLVM and controls libbpf; Python orchestrates/reports.
