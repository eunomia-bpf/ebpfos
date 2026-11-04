# Remove a literal reject scan before cutting strcspn

Question: when an actual Linux call passes an immutable reject string, can
source-bound recovery remove `strcspn`'s inner scan while its input scan still
uses a saved step? The earlier [two-cut prototype](../../../../../archive/experiments/proto/archive/loops/strcspn-compiled-steps/README.md)
is the control. It did not measure literal specialization or this one-cut
form. WK's named blockers and next layer already have measured prototypes;
its `184705Z` worklist records `strcspn` as a loop failure on **841 overlapping
BusyBox paths**. [priority.csv](priority.csv) retains selection, with zero
original WK/BusyBox admission gain.

Setup: C++ reads only `strcspn`'s actual direct calls in canonical LLVM 18.1.3
IR, then extracts its original body and two referenced immutable byte arrays.
There are five constant-argument calls: space at `sysrq_sched_debug_show`,
`parse_options` and `dump_stack_print_info`; comma at `iommu_setup` and
`param_array_set`. The first and third space callers occur in WK's recorded
BusyBox worklist, each on 841 overlapping paths. The other three calls are
source controls without a claimed BusyBox reach. [callers.csv](callers.csv).
Only two bytes, including the source NUL, are needed for each reject string.

One KVM guest runs the unchanged original Linux `strcspn` and its observation
clone on private strings. A separate KVM guest verifies and executes the
uncut generic body, the generic two-cut form, and two literal one-cut forms.
The original keeps its runtime reject argument. Each specialized comparison
supplies exactly its selected literal's bytes. C++ performs LLVM changes and
libbpf calls; Python only orchestrates and reports. No new string algorithm,
source cap, native entry, KOperation or product edit is added.

Result: **1,154 original native calls / 2,308 compiled comparisons, zero errors**.
Every result and all 2,064 input/reject bytes match. The generic form preserves
all 32,766 native byte reads. The two literal forms together preserve the exact
**16,400 input reads** and remove **16,366 reads of immutable reject bytes**.
Every pending prefix is checked, including the result sentinel and untouched
source bytes. The report independently reconstructs the original read order
and both source backedges from input bytes. All **14,698 specialized pending
records** have all **128 words** checked against a source-level model, including
the exit-PHI predecessor store and unused words. The generic control checks
its common words, unused tail and control words; it has no full spill model.

| Form | Comparisons | Verifier work | Record | Cuts | BPF slots | JIT bytes | Pending |
|---|---:|---:|---:|---:|---:|---:|---:|
| Uncut generic | unrun | rejects after 87,396 | 48 B adapter | 0 | — | — | unrun |
| Generic two cuts | 1,154 | 261 | 184 B | 2 | 155 | 832 | 29,944 |
| Space literal | 577 | 157 | 112 B | 1 | 107 | 545 | 7,349 |
| Comma literal | 577 | 157 | 112 B | 1 | 107 | 545 | 7,349 |

The uncut body rejects `The sequence of 8193 jumps is too complex.` All three
step functions and their reader receive named independent checks; the
instruction limit remains **1,000,000**. The fixed 35,888-byte fixture map also
holds inputs and traces and is separate from the record sizes. There is no
elapsed-time measurement or original unrestricted-function admission claim.

Each literal's 577 fixtures include empty input, every nonzero byte 1–255,
short matching suffixes, missing/first/middle/last matches through 1,023 bytes,
and NULs with unread bytes after them. Generic pending phases occur 14,698
times at the outer edge and 15,246 at the inner edge. Literal specialization
removes exactly those **15,246 inner returns**. Maximum pending counts are
2,045 generic and 1,022 specialized; the source has no chosen input-length cap.

## Exact transformation for U

1. At a call, require the reject operand to resolve to an actual constant
   global byte array plus a constant in-bounds offset, with a source NUL
   inside that allocation. C++ discovery checks these properties. Preserve
   the caller/global/offset relation; do not specialize arbitrary runtime
   reject arguments by observing their bytes. Here both offsets are zero:
   `.str.3.24830` contains `20 00`, `.str.25243` contains `2c 00`.
2. Replace that clone's reject formal with the actual constant global. Tag
   load origins before replacement so remaining input reads stay identified.
   Form LoopSimplify and LCSSA. Select the innermost loop containing reject
   loads, header **`strcspn.bb.3`**, latch **`strcspn.bb.4`**.
3. Its maximum header visits are bounded by the source literal including
   NUL: **two** here. If the input byte equals the delimiter, the outer
   comparison exits before this loop. Otherwise the first inner visit loads
   the next reject byte, NUL; the second visit exits on that already-loaded
   byte. This places no bound on the input string.
4. LLVM `peelLoop` peels two visits with `PreserveLCSSA=true`, retaining the
   residual loop and every exit. InstCombine, SCCP and SimplifyCFG fold actual
   constant loads and remove the residual inner loop. The compiler refuses
   this experiment if any reject load or more than the input loop remains.
   It never redirects an unproven residual edge. Install the private checked
   input reader after this folding; generic control instruments both inputs.
5. Apply the unchanged cross-block-SSA/PHI spill and backedge cut to the
   remaining input loop. The immutable constants leave a direct delimiter
   comparison, 32 or 44. No hand-written predicate replaces source control.

**Specialized cut: `strcspn.bb.6 → strcspn.bb.2`, phase 1.** Increment the
input pointer once and read that next byte before deciding to continue. A NUL
there takes the original completion edge, with no pending return. Otherwise
store the advanced pointer in word **8**, loaded byte in **9**, then copy
**9→10**, **8→11**, **8→12** before phase 1 and pending status 0.

Resume at `bb.2` using the already-loaded byte in word 10 and its pointer in
11. Compare it to the compiled delimiter. Do not reread it, advance it again,
restart at the input base, or scan reject bytes. If it matches, complete at
that pointer. If it differs, execute `bb.6` for the following byte. The saved
exit-pointer word 12 is written on the predecessor even on a pending path;
its presence does not publish a source result.

Both literal forms use exactly **14 full-width words / 112 bytes**:

| Word | Meaning |
|---:|---|
| 0 / 3 | Unused common envelope words |
| 1 | Input argument |
| 2 | Common fixture reject argument; unused by the specialized source |
| 4 / 5 | Phase / completed source length; sentinel while pending |
| 6 / 7 | Captured input base / first input byte |
| 8 / 9 | Advanced pointer / byte already read there |
| 10 / 11 | Outer header's byte / pointer PHIs |
| 12 | Source exit-pointer PHI, including predecessor stores |
| 13 | Outer pointer PHI reload, retaining the prior cursor at pending |

At a specialized pending return after reading input position `i ≥ 1`, words
8/11/12 hold `base+i`, words 9/10 hold `input[i]`, and word 13 holds
`base+i-1`. Word 7 still holds `input[0]`. All words 14–127 remain zero in
this fixture. The independent report checks these values at every return.
Narrow byte values zero-extend on storage and truncate on reload.

Completion at **`bb.7`** stores the source exit pointer minus captured base
in word 5, sets phase **2**, and returns complete (1). Done re-entry returns 1
without effects; invalid phase returns 2 without effects. Phase 0 captures
arguments once. The external 65,536-entry diagnostic guard reports failure on
exhaustion, never a completed prefix. NULL-record refusal is present in IR;
no NULL reject/input behavior is claimed.

The **generic control** retains two cuts and 23 words / 184 bytes:

| Phase | Taken edge | State copies and resume |
|---:|---|---|
| 1 | `bb.6 → bb.2` | Store next input pointer/byte in 12/13, then 13→14, 12→15 and 12→19. Resume the outer comparison with the cached byte/pointer. |
| 2 | `bb.4 → bb.3` | Store advanced reject pointer/loaded byte in 10/11, then 11→16, 10→17 and 10→18. Resume the NUL test of that loaded byte, retaining outer input byte/cursor and initial reject byte. |

Generic words 6/7 hold captured input/reject bases; 8/9 hold their initial
bytes; 10–13 are the advanced reject/input pairs above; 14/15 are outer
byte/pointer PHIs; 16/17 inner byte/pointer PHIs; 18 is the matched-reject
pointer join; 19 the source exit-input-pointer join; 20–22 are the necessary
outer-pointer/outer-byte/inner-pointer reload spills. Completion uses phase
3. [boundaries.csv](boundaries.csv), [saved-state.csv](saved-state.csv) and
[source-values.csv](source-values.csv) give every actual copy/definition.

What it teaches: a source constant can close an inner scan without bounding
its containing input scan. Resolve and fold that constant before introducing
saved state and read adapters; the smaller graph then needs one cursor and
loaded byte across returns. A header may resume with a byte already read at
its predecessor, including a delimiter. Reloading it would change the source
read sequence. The generic form remains necessary for unresolved reject data.

The measured image is Linux **7.1.8 #6**, Clang/LLD **18.1.3**, SHA256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It contains approved generic typed-store/global-call contracts; checks and
budgets are unchanged. Each guest has four vCPUs and 1 GiB. Private checked
map reads leave live caller pointer authority, lifetimes, typed saved pointers,
concurrent mutation and compiled runtime re-entry open. Call-site integration
and any admission gain belong to U/WK. No whole-image batch is run.

[Short analysis](analysis.md), [measurements](measurements.csv),
[pending audit](pending-audit.csv), [coverage](coverage.csv),
[native results](native.csv), [compiled comparisons](cases.csv),
[attempts](attempts.csv). Three compressed raw roots are cited in the analysis.
Canonical IR/BTF/images are reused in place. Temporary work is removed and no
`.build` tree is created.

```sh
python3 experiments/proto/archive/native-abi/strcspn-literal-inner-bound/run.py --out results/<fresh-run>
python3 experiments/proto/archive/native-abi/strcspn-literal-inner-bound/extract.py --raw results/<fresh-run>
```

The default source is the retained small selected extraction. Regenerate it
by building/running `discover.cpp` on canonical IR, extracting `strcspn` and the
two reported literal globals with `llvm-extract-18`, stripping debug information
and running `globaldce`; compress only the selected output and use `--source`.
