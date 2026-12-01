# Test count exhaustion before returning a search step

## Question

Can a compiler avoid the empty resume after `strnchr` exhausts its count,
without changing byte reads, pointer results or the full-width count?
The [earlier prototype](../strnchr-verified-steps/README.md) already measured
the generic loop cut. This experiment changes where a pure source exit is
tested relative to that cut.

WK STATUS's BusyBox blockers and next layer were checked first, followed by
existing prototype READMEs and the BusyBox loop/complexity worklist. WK
`184705Z` records `strnchr` as **verifier_limit** on **841 overlapping
BusyBox paths**. That historical reach selects the function; no original
admission gain is predicted. [Priority](priority.csv).

## Setup

Extract just the original canonical Linux `strnchr` body, reading canonical
IR in place. C++ transforms LLVM IR and controls libbpf. Python builds,
orchestrates and reports. Separate four-vCPU KVM boots execute original
native code and compiled BPF through the kernel JIT. A native observation
clone agrees with the original and records its source reads. The compiled
forms use the same checked private byte storage and reader.

The 1,004 cases cover count 0 through 2,049, counts through `UINT64_MAX`
with early matches/terminators, different starting offsets, all 256 target
bytes, negative/wide integer targets, first/last matches, matching NUL,
NUL-before-target and count exhaustion. Source target conversion remains
truncation to a byte. Matching the target is tested before NUL, so a zero
target returns the terminator's pointer rather than NULL.

LLVM/BPF is 18.1.3/v3. The reused image is Linux 7.1.8 #6,
Clang/LLD 18.1.3, SHA-256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It includes the already approved generic checker extensions; verifier
analyses and budgets are unchanged. It differs from historical WK images.
These are private source executions, not a live BusyBox call or a boot of
the compiled kernel. No new KOperation, native entry or product change.

## Exact transformation for U

**Control, variant 1.** The original header `strnchr.bb.1` carries pointer
`p` and full i64 pre-decrement count `n`. It computes `n - 1` with source
wrapping, then returns NULL when `n == 0`, before reading any byte.
Otherwise it reads `*p`, returns `p` for a matching target, returns NULL for
another NUL, or advances the pointer and takes `.bb.3` → `.bb.1`.
The generic cut returns pending on that last edge even when `n - 1 == 0`.
Its next invocation reaches only the count exit and reads no source byte.

**Copied exit, variant 2.** Apply this LLVM transformation before SSA
spilling and the unchanged generic cut:

1. Select the loop header's conditional exit, with one successor outside
   the loop and one inside, and a single back-edge predecessor. Require
   every non-PHI, non-terminator header instruction to have no memory effect
   and be safe to execute speculatively. Reject escaping header definitions
   unless the outside successor represents them with predecessor PHIs.
   Here the eligible calculations are i64 decrement and zero comparison.
2. Create `source.count.exit` on `.bb.3` → `.bb.1`. Map each header PHI
   to its **incoming value from `.bb.3`**, then clone and remap the pure
   header calculations. The mapped condition is precisely **`n - 1 == 0`**,
   using the previous iteration's decrement; no narrowing or new bound.
3. The copied condition's exit arm goes to original exit `.bb.4`; add
   that edge's translated incoming value to every exit PHI. Here the
   returned pointer PHI receives the source NULL. Its continuing arm goes
   to the **original header**, retaining the original count test for
   initial entry and independently checked resumed records. Redirect the
   header PHIs' old predecessor to the new block while retaining their
   original incoming pointer/count values.
4. Remove trivially dead copied calculations. Only the copied i64 zero
   comparison and branch survive. The unused copied decrement does not
   execute. LLVM function/module verification checks the resulting CFG.
   No source load, call, store, matching test or NUL test moves or disappears.
5. Demote cross-block SSA and PHIs with the existing generic cut. The new
   taken back edge is **`source.count.exit` → `strnchr.bb.1`**, replacing
   the control's **`strnchr.bb.3` → `strnchr.bb.1`** cut. Both resume at the
   original header. There is still exactly one cut.

The final copied test runs only after a nonmatching, non-NUL byte. Therefore
it does not bypass a matching last byte or matching NUL. Entry count zero
still completes without a read. A positive exhausted count completes NULL
in the same invocation as its final byte read; only the otherwise empty
resume is removed. Source count arithmetic stays i64, including values
above `INT64_MAX`.

**Saved state and resumption.** Both forms retain **17 words / 136 bytes**,
including eleven conservative source cells. The fixture backs these with
128 words; words 17–127 remain zero.

| Word | Value |
| ---: | --- |
| 0 / 1 / 2 | Original pointer bits / full count / integer target bits |
| 3 | Unused |
| 4 / 5 | Phase / completed pointer or NULL; result sentinel while pending |
| 6 / 7 / 8 | Captured pointer / count / target truncated to i32 then zero-extended |
| 9 | Target truncated to i8 then zero-extended |
| 10 | Header's full-width decremented count |
| 11 | Last byte read, stored at byte width in a word |
| 12 | Advanced source pointer computed in `.bb.3` |
| 13 / 14 | Header pointer/count PHIs |
| 15 | Pointer-return PHI |
| 16 | Cross-block reload of the current header pointer |

On a continuing edge, copy **12 → 13** and **10 → 14** before setting
phase 1 and returning pending (0). The return-PHI cell 15 also receives
NULL from the predecessor, including when that exit is not taken. The
new block makes these stores before its branch, so they occur on its
count-exhaustion exit as well. Resume phase 1 reloads pointer/count from
13/14, preserves the captured target, performs the original header test
and reads the next byte only if the saved count is nonzero. The old form
can save count zero; the new form never returns pending with zero count.

Phase 0 captures once; phase 1 resumes; phase 2 is complete. Source completion
writes word 5 and phase 2 and returns 1. Done re-entry returns 1 unchanged;
NULL/invalid phase returns 2. No source iteration cap is introduced. The
controller's 32,768-call guard fails on exhaustion; it does not return a
source answer. [Edges and stores](boundaries.csv), [all saved definitions](saved-state.csv).

Conservative final spill contents can differ without changing source
behavior. On a NUL miss, the control writes advanced pointer/count PHIs
in `.bb.3` even though it exits; the new form exits before reaching those
stores in `source.count.exit`. At count exhaustion, the control's extra
header computes wrapping `0 - 1` and reloads the one-past pointer; the new
form completes before that header. The independent record model includes
these differences rather than requiring dead private fields to be equal.
All common pending records do match word for word.

## Result

| Form | Processed instructions | BPF slots | JIT bytes | Pending returns |
| --- | ---: | ---: | ---: | ---: |
| Uncut | Rejects: 8,193 jumps; 61,461 processed | — | — | — |
| Original cut | 140 | 103 | 544 | 95,352 |
| Count exit before cut | 156 | 107 | 559 | 95,232 |

Both cut forms independently admit the step and reader; the processed limit
remains 1,000,000. Record size stays 136 bytes, map size 74,768 bytes and
step backend stack zero. Maximum pending count falls **2,049 → 2,048**.

**1,004 native originals / 2,008 compiled comparisons, zero errors.** All
192,440 compiled byte reads match source order and values; every source byte
stays unchanged. The report reconstructs each input and native read stream,
exit reason and pointer result. All **120 positive count-exhaustion cases**
save exactly one invocation. The other 884 cases, including 16 zero-count
cases and 80 wide-count cases, preserve their pending counts.

All **190,584 pending and 2,008 completed snapshots** are independently
modeled across **all 128 backing words and two control words**. There is no
emitted-IR interpreter. The model derives cells from the captured arguments,
source byte history, selected exit and the documented predecessor stores.
Done/invalid re-entry preserves the complete fixture. [Measurements](measurements.csv),
[case exits](exits.csv), [record audit](record-audit.csv), [analysis](analysis.md).

## What it teaches

A pure header exit can be tested before a loop cut without adding a source
bound or replaying memory effects. It saves an otherwise empty entry here,
at the cost of a larger step and slightly more proof work. This is a measured
tradeoff, not a runtime speed result or a reason to apply it to every loop.
Effectful header operations cannot use this recipe without a separate
ordering argument. Live buffer authority/lifetime and compiled runtime
resumption remain open; no original WK admission gain is claimed.

Default LLVM loop rotation was checked in preparation and left this loop
unchanged. The final experiment uses the explicit exit-copy transformation
above. All preparation outcomes are retained in [attempts.csv](attempts.csv).

```sh
python3 experiments/proto/archive/loops/strnchr-exhaustion-before-cut/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/strnchr-exhaustion-before-cut/extract.py --raw results/<fresh-run>
```

Raw roots: `results/proto-strnchr-rotation-20261014-preflight/`,
`-preflight-02/`, `-preflight-03/`, and `-01/`, all compressed.
`--source results/proto-strnchr-rotation-20261014-preflight-03/source.bc.gz`
reuses the small selected module. Canonical IR/BTF/images stay in place.
Temporary work directories are removed; no workstream build tree is created.
