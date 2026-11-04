# Separate the round loop from repeated rotate verification

## Question

Can outlining the repeated scalar rotates admit Linux `chacha_permute`, or
must its round loop be split at the back edge? The scheduler-removal prototype
listed this next. Completed native-aware WK `wk-20261012T212637Z` records the
instruction-processing limit on **845 overlapping BusyBox paths**.
[priority.csv](priority.csv) retains that selection and the next candidate.
Existing prototype READMEs contain no measured ChaCha permutation.

The verifier's message is “BPF program is too large. Processed 1000001 insn.”
Here it means repeated verification reaches the processing budget: the uncut
object contains only 588 function instruction slots, not a million emitted
instructions. The next whole-image run is incomplete; this is a selected
compiler question, not a projected whole-image admission gain.

## Setup

One selected extraction reads canonical LLVM 18.1.3 IR in place. The configured
body has one loop with sixteen i32 word values and an i32 counter. Its 32
`llvm.fshl.i32` sites rotate by 16/12/8/7. It has no assembly sites, source
local allocations or warning block; the prototype removes none. The native
object retains LLVM's normal native rotate emission. No new KOperation,
native registration, product pass, source cap or state encoding is added.

C++ compares five forms: unchanged loop, unchanged loop with four global
rotate helpers, the unchanged generic back-edge cut, a sixteen-call group of
that cut, and the same group with rotate helpers. Outlining replaces each
constant i32 rotate with a call to its corresponding scalar helper. The helper
takes a u64, truncates to i32, performs the original constant rotate, and
returns the zero-extended result; the caller truncates to i32. This supplies a
checked scalar call prototype without changing word arithmetic.

Separate four-vCPU, 1-GiB KVM guests run original native code and BPF JIT code
on private 64-byte states. For each of 608 requests the native guest compares
original, outlined and observation bodies against an independent model that
executes whole quarter rounds in column/diagonal order. The observation body
also matches the unobserved original's full final input image before supplying
its ordered source reads and writes. Compiled access helpers use bounded
private bytes; they grant no live Linux memory authority.

Thirty-two states include zero, all ones, increasing words, alternating bits,
a high bit in each of the sixteen positions and twelve deterministic random
states. Counts include 12/20 plus finite diagnostics: nonpositive signed i32
values, small and odd positive counts, and counts through 1,024. There are 64
usual-count requests and 544 diagnostics. Nonpositive counts perform no source
accesses. Odd positive counts run one extra round because the source advances
by two. Nonstandard counts diagnose this configured body; they do not establish
caller contracts. Source counter overflow is outside the tests.

## Result

| Form | Admission / processed instructions | Function slots | Local stack bytes | Comparisons |
|---|---|---:|---:|---:|
| Uncut | rejects at 1,000,001 | 588 | 256 | unrun |
| Uncut, rotate helpers | rejects at 1,000,001 | 593 | 312 | unrun |
| One step per entry | admitted; 1,307 | 843 | 112 | 608 |
| Sixteen steps per entry | admitted; 1,370 | 906 | 112 | 608 |
| Sixteen steps, rotate helpers | admitted; 1,073 | 951 | 152 | 608 |

The three returning forms have complete named independent `chacha_step`
checks; both groups and all four rotate helpers in the outlined group also
verify independently. The processing limit stays **1,000,000**. Uncut controls
use statistics-only logs to retain the budget failure without tracing a million
instructions; admitted forms retain full named validation logs.

All **1,824 corrected comparisons**, **46,080 ordered accesses** and
**23,040 writes** match separate native execution, zero errors. The native
original, outlined and observation bodies each match the independent model
on all 608 requests. Full input comparisons include poisoned bytes outside the
sixteen state words. All **37,248 pending returns** keep the original input
image, its sixteen initial reads and the completion sentinel. The source
writes its sixteen output words only on completion. Done and invalid-phase
re-entry preserve the entire record and input.

One-step execution has 33,536 pending returns, maximum 511. Each sixteen-call
form has 1,856, maximum 31. These match the finite source count exactly:
`max(ceil(nrounds / 2) - 1, 0)` taken back edges for positive tested counts,
then integer division by the grouping width. Sixteen is a grouping width;
remaining work returns pending rather than completing early.

The unchanged record is **89 full-width cells, 712 bytes, 83 spills** in all
returning forms. Loaded/JIT sizes are 843/3,713, 906/3,998 and 951/4,484.
Local stack figures come from LLVM; the record lives in the private map. The
4,384-byte map includes input and observation storage and is not a runtime
state-size measurement.

The first run also admits and matches 1,824 comparisons, but the cloned step
inherits `GLOBAL HIDDEN` from Linux. Libbpf gives it caller-context verification,
so it has no named independent step success. Explicit external/default
visibility repairs the intended generated interface. Executable sections and
all native/case/read/call streams are identical; sixteen-call work falls from
18,895 to 1,370, and outlined-group work from 13,668 to 1,073. Both attempts
remain separate in [attempts.csv](attempts.csv) and [metadata.csv](metadata.csv).
A first report read omits the priority file's `.json` suffix and fails before
writing CSVs; the corrected reader changes no execution.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM 18.1.3, BPF `v3`. This existing dirty image differs from pristine upstream
and WK's current L1 image; verifier/JIT semantics and budgets are unchanged.

## Exact compiler shape for U

The only cut replaces the taken edge from original block `36` back to `36`,
renamed `source.bb.2`. It occurs after the complete column/diagonal double
round, `i += 2`, the signed `i < nrounds` decision and stores for next-iteration
PHIs. A false decision retains the original exit and all sixteen final stores.

The unchanged generic rule spills every SSA value used outside its defining
block, PHI edge values, and cross-block uses introduced by PHI demotion. It
keeps 83 full-width cells, including cached word values, word/counter PHIs,
next word results, the count and output addresses where they cross blocks.
No narrower packing is attempted. Cells 0/1 supply state address/count, cells
2/3 are unused, cell 4 is phase and cell 5 is the completion word for this void
source function. Cells 6–88 contain spills.

Phase zero captures both arguments, checks the source's signed positive-count
condition and performs the sixteen initial loads. A taken back edge stores
phase one and returns status zero. Resumption dispatches directly to
`source.bb.2`, reloads the cached word/counter state and starts the next double
round. It does not reload the input words or publish intermediate words.
Completion performs the original sixteen stores, records completion word zero
and phase two, and returns one. Phase two returns one without effects;
invalid phase returns two without effects. A sixteen-call wrapper stops at
nonzero status and returns pending after sixteen pending calls. Rotate helpers
change scalar call boundaries, not cut placement, record layout or resumption.

## What it teaches

Outlining scalar arithmetic alone leaves the unrestricted loop above the
verification budget. The generic cut admits it. Once cut, separately checked
rotates reduce group verification work by 297 processed instructions, while
adding 45 emitted slots, 486 JIT bytes and 40 local stack bytes. This is a
verification/code-size trade-off; no timing benefit is measured.

A split must retain the original cached word snapshot and defer source stores
until the same exit. Separately checking the step also avoids repeatedly
checking it at every group call. Source ownership, caller count contracts,
private state placement, live context and replacement through resumption remain
open. There is no full-run admission gain or BusyBox execution result.

[Analysis](analysis.md) and adjacent small CSVs retain the two attempts.
Compressed raw remains under `results/proto-chacha-rounds-20261013/` and
`results/proto-chacha-rounds-20261013-global/`. Reproduce the corrected form:

```sh
python3 archive/experiments/proto/archive/native-abi/chacha-round-verification/run.py --out results/<new-run>
python3 archive/experiments/proto/archive/native-abi/chacha-round-verification/extract.py --raw results/<new-run>
```

The default source and initial comparison come from retained selected raw.
Regenerate the source with `llvm-extract-18 --recursive --func=chacha_permute`
reading canonical `linked-ir.bc` in place, compress the selected output and
pass `--source`. Never copy the canonical module or images.
Next distinct BusyBox candidate: `trace_probe_match_command_args`, a jump-limit
blocker on 843 completed-WK paths, subject to re-ranking and existing results.
