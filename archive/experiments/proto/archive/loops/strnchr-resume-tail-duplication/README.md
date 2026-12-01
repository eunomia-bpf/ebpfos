# Duplicate the finite search tail for resumed entry

## Question and setup

After cutting `strnchr`'s loop, does giving fresh and resumed entry separate
copies of its finite search tail reduce verifier work? Both copies stay in
**one verified function**. This differs from the earlier
[phase-function experiment](../../native-abi/xattr-phase-functions/README.md), which added
separately verified calls, and from [local SSA forwarding](../strnchr-local-spill-values/README.md),
which is present in both controls here.

WK STATUS's blockers and next layer were checked first. The remaining
BusyBox worklist `184705Z` records `strnchr` as **verifier_limit** on **841
overlapping paths**; its basic cut is already measured. This experiment
answers only the new tail-duplication question. [Selection](priority.csv).

C++ LLVM code transforms the actual complete canonical source body. C++
uses libbpf's C API; Python builds, orchestrates and reports. Separate
four-vCPU, 1-GiB KVM boots run the original native body and JIT-compiled BPF.
A native observation clone agrees with the original and records every byte
read. Both BPF forms use the same checked private byte reader.

The 1,004 cases cover counts 0–2,049, counts through `UINT64_MAX` with early
matches/terminators, different starting offsets, every target byte, negative
and wide integer targets, matching NUL, a NUL before a later match and count
exhaustion. LLVM/BPF is 18.1.3/v3. The reused image is Linux 7.1.8 #6,
Clang/LLD 18.1.3, SHA256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It includes the previously approved generic checker extensions; analyses and
budgets are unchanged. This is selected-source execution, with no live
BusyBox closure or original WK admission gain. No product change, native
registration or new KOperation.

## Exact transformation for U

Both controls first use the same generic back-edge cut and local SSA
forwarding. Their record is compiler-private, exclusive to the active step,
and disjoint from source/reader effects. Ordinary nonvolatile, nonatomic
record accesses do not escape. The reader accesses only separate input,
trace and control storage. These are fixture properties, not implications
of the verifier's global-function safety verdict.

The new C++ rule in [shape.cpp](shape.cpp) changes the finite CFG:

1. Follow the generated `reload.phase.1` block's unique outgoing edge to
   the common source header. Require exactly two header predecessors and an
   already loop-free cut function.
2. Collect every block reachable from that header. Require the header to
   dominate them all, no other external entry, and no SSA value defined in
   the region to have a user outside it. The region ends at its existing
   pending/completion returns; it has no outgoing CFG edge.
3. Clone the region once, with `.resume` block suffixes. Map each header
   PHI to its incoming value from `reload.phase.1` in this copy. Remap all
   other internal instructions, PHIs and successor edges to copied values
   and blocks; retain dominating external operands, including record addresses.
4. Redirect only the reload block's outgoing edge to the copied header.
   Remove that predecessor from the original header's PHIs and replace each
   now single-input PHI with its fresh-entry value. Do not add a test, call,
   bound, saved field or return boundary. Validate IR and absence of loops;
   regenerate matching debug/BTF information.

The actual region is **`strnchr.bb.1`, `.2`, `.3`, `.4`, `pending`**:
44 original instructions, including the three header PHIs eliminated in
both copies. The three joins carry target byte, current pointer and full
count. Fresh capture enters the original `.1`; `reload.phase.1` reads
**words 9, 13, 14** and enters **`strnchr.bb.1.resume`**. Each result PHI
still joins the three original exit reasons inside its own copy. The
NULL guard, phase dispatch, invalid and already-complete blocks stay shared.
There are no added LLVM/BPF functions or independent proof boundaries.
[Copied blocks](duplicated-blocks.csv), [selected joins](selected-joins.csv).

**Cut:** the original edge is **`strnchr.bb.3 -> strnchr.bb.1`**, taken after
a nonmatching, non-NUL byte and source pointer advance. The cut retains the
predecessor's **12 -> 13** next-pointer and **10 -> 14** remaining-count
copies and NULL return-PHI store, then writes phase 1 and returns pending.
The resumed copy has the identical `.3.resume -> pending.resume` path.
The next invocation dispatches through the same reload block to the resumed
header. Neither source argument capture nor the previous byte read repeats.
The original header's count decrement and zero test remain, including its
wrapping decrement and no-read completion for count zero. A final saved zero
count still requires its separate empty completion entry. [Boundaries](boundaries.csv).

**Saved state:** both retain **17 words / 136 bytes**, eleven saved cells:

| Words | Contents |
| --- | --- |
| 0–3 | Pointer bits, full i64 count, integer target bits, unused word |
| 4–5 | Phase and pointer/NULL result; result sentinel while pending |
| 6–9 | Captured pointer, count, target as zero-extended i32, target as zero-extended byte |
| 10–12 | Decremented count, last byte, advanced pointer |
| 13–14 | Header's current-pointer and pre-decrement-count PHIs |
| 15–16 | Pointer-return PHI and current-header-pointer cross-block reload |

Words 17–127 in the backing fixture remain zero. Phase 0 starts, 1 resumes,
2 completes. Status 0 is pending, 1 complete, 2 invalid. Completed/invalid
re-entry preserves the entire fixture. The 32,768-call controller guard
reports failure rather than manufacturing a shortened answer; no source
count or total work cap is added.

## Measured result

| Form | Processed instructions | BPF slots | JIT bytes | Total / peak states |
| --- | ---: | ---: | ---: | ---: |
| Uncut | Rejects: 8,193 jumps; 61,461 processed | — | — | 826 / 826 |
| Shared finite tail | 112 | 97 | 516 | 8 / 8 |
| Separate fresh/resumed tails | 168 | 128 | 657 | 11 / 11 |

Both transformed steps and readers have actual named independent checks;
the processed limit stays **1,000,000**. Record bytes 136, map bytes 74,768
and zero backend stack stay unchanged. IR load sites remain seven. Static
store sites rise **18 -> 30** because twelve stores occur in both copies;
each invocation still traverses only one copy. [Accesses](record-accesses.csv).

**1,004 original native calls / 2,008 compiled comparisons, zero errors.**
All 192,440 compiled byte reads preserve native order and values; source
inputs remain unchanged after every invocation. Each form retains **95,352
pending returns**, maximum 2,049, including all **120 final zero-count
resumes**. Native originals, observation clones and independent expected
answers agree. Matching NUL and full-width counts remain covered.

All **192,712 snapshots** (190,704 pending / 2,008 complete) match independent
source-based models of all 128 backing words and two controls. The model
uses native read histories and the source predecessor stores, not an IR
interpreter. Every corresponding pair of records also matches exactly.
Completed and invalid-phase re-entry preserve the entire fixture.
[Coverage](coverage.csv), [case results](cases.csv), [record audit](record-audit.csv).

The first preparation, KVM pair and report pass. All executable sections
match preparation; the uncut, shared-tail and native controls also match
the preceding published experiment's corresponding sections. This excludes
recipe drift from the measured comparison. [Code controls](code-control.csv).

## What it teaches

Removing the three fresh/resumed joins by duplicating their reachable tail
**increases** proof work by 50% and code size here. Keep the shared tail for
this shape. A join is not automatically the expensive part of a proof;
copying its downstream alternatives can cost more. This result supports no
general prohibition on duplication and no runtime-speed claim.

The earlier loop cut already makes both forms admissible. No new BusyBox
or original-function admission is claimed. Private-state alias/effect
inference, typed source-buffer lifetime and compiled runtime resumption
remain compiler obligations outside this fixture. The finite differential
cases are evidence of preservation, not proof for every source input.

[Short analysis](analysis.md), [measurements](measurements.csv),
[record audit](record-audit.csv), [static record stores](record-stores.csv),
[code controls](code-control.csv), [attempts](attempts.csv).

```sh
python3 experiments/proto/archive/loops/strnchr-resume-tail-duplication/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/strnchr-resume-tail-duplication/extract.py --raw results/<fresh-run>
```

Raw outputs are compressed under
`results/proto-strnchr-tail-duplication-20261014-preflight/` and `-01/`.
`--source` can reuse a small compressed selected module. Canonical IR, BTF
and images remain in place; selected workspaces are removed after each run.
No workstream `.build` tree is created.
