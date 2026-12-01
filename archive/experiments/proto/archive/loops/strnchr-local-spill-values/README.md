# Keep saved values in SSA during a search step

## Question

Can the compiler avoid repeated reads of its saved-value record within one
`strnchr` step while retaining every physical record store, field and cut?

WK STATUS's BusyBox blockers and next layer were checked first, followed by
the remaining worklist and existing prototype READMEs. WK `184705Z` records
`strnchr` as **verifier_limit** on **841 overlapping BusyBox paths**.
The [original cut](../strnchr-verified-steps/README.md) is already measured.
Earlier [record compaction](../../../continuation-live-spills/README.md) removes
storage for cells never needed on entry. This experiment instead keeps every
cell/store and forwards both carried and temporary values within one entry.
[Priority](priority.csv).

## Setup

Use the complete original canonical Linux body, with no ordinary callees or
assembly to lower. C++ transforms LLVM IR and controls libbpf; Python builds,
orchestrates and reports. Separate four-vCPU KVM boots execute original
native code and BPF through the kernel JIT. A native observation clone agrees
with the original and records every byte read. Both compiled forms use the
same checked private bytes and reader.

The 1,004 cases cover counts 0–2,049, counts through `UINT64_MAX` with early
matches/terminators, different starting offsets, all target bytes, negative
and wide integer targets, first/last matches, matching NUL, NUL before a
later match and count exhaustion. Both forms retain the original back-edge
cut, including its final zero-count pending return. The preceding
[count-exit experiment](../strnchr-exhaustion-before-cut/README.md) is a
separate transformation; its cut-placement change is not combined here.

LLVM/BPF is 18.1.3/v3. The reused image is Linux 7.1.8 #6,
Clang/LLD 18.1.3, SHA-256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It includes the already approved generic checker extensions; analyses and
budgets are unchanged. It differs from historical WK images. These are
selected source executions with private buffers, not a live BusyBox call or
compiled-kernel boot. No new KOperation, native entry or product change.

## Exact transformation for U

**Required property:** the record is compiler-owned, exclusively used by
this active step, and disjoint from source memory and effects of its calls.
Its cell accesses are ordinary nonvolatile, nonatomic scalar loads/stores;
the cells do not escape. The prototype's checked reader accesses only the
separate input bytes and writes only control/trace storage. It cannot modify
the record. General source/callee disjointness is a compiler obligation,
not a fact supplied by the global function's memory-safety verdict.

After the existing generic back-edge cut and SSA demotion:

1. Identify constant-address record fields 6 through the end. Require every
   use to be a direct ordinary i64 load/store of that field. Keep fields
   0–5 (entry arguments, phase, result) unchanged.
2. For each fresh/resumed dispatch arm, follow all paths until a return or
   the cell's first store. If any path reads the cell first, mark it as an
   incoming value for that phase. The analysis walks the cut CFG and does
   not follow a pending return into a later invocation. This is the same
   read-before-overwrite analysis used by the earlier compaction control.
3. Create a temporary local cell for each saved field. Put each phase's
   incoming record loads in a new block **on its dispatch edge**, before
   the original source header. Initialize only the marked local cells.
   Cells written before their first read need no incoming load. Completed
   and invalid-phase arms have no such loads.
4. Replace original loads of saved fields with loads from their local cells.
   For each original physical store, add a matching local assignment and
   **retain the original store at its original position**. Do not postpone
   stores until pending or completion and do not compact or share fields.
5. Use LLVM's ordinary `PromoteMemToReg` on those local cells. This creates
   SSA values and joins while leaving the record stores in place. Values
   can remain live across the source reader because that call cannot change
   this private record. Verify the resulting function and restore matching
   debug/BTF information for the same record type. No source back edge is
   reintroduced.

For this function, only phase 1 needs incoming loads:

| Word | Phase-1 input | Use within the entry |
| ---: | --- | --- |
| 9 | Captured target byte | Compare after the next source byte read; truncate the incoming word to i8 as before |
| 13 | Header's current pointer | Supply that source read and the following pointer advance/result |
| 14 | Header's pre-decrement count, i64 | Preserve wrapping decrement and the zero-count no-read exit |

The new **`reload.phase.1` → `strnchr.bb.1`** edge loads these three words.
Phase 0 still captures arguments and initializes the source PHIs normally;
its computed values feed the same header through SSA joins. The other eight
saved fields are defined before being read in that invocation. None needs
an initial record read. [Incoming cells](incoming-cells.csv).

**Cut and saved state:** both forms cut exactly
**`strnchr.bb.3` → `strnchr.bb.1`** after a nonmatching, non-NUL byte and the
source pointer advance. Before pending, copy **12 → 13** and **10 → 14**,
retain the predecessor's NULL assignment to return-PHI cell 15, then set
phase 1. The optimized form forwards the corresponding SSA values into
these identical stores. Resumption loads the saved next pointer and full
count once, keeps the captured target, and executes the original header.
It does not reread a previous byte or restart argument capture.
[Exact stores](boundaries.csv), [all record-store positions](record-stores.csv).

Both use **17 words / 136 bytes**, with eleven conservative saved cells:

| Word | Contents |
| ---: | --- |
| 0 / 1 / 2 | Original pointer bits / full i64 count / integer target bits |
| 3 | Unused |
| 4 / 5 | Phase / pointer or NULL result; sentinel while pending |
| 6 / 7 / 8 | Captured pointer / count / target truncated to i32 and zero-extended |
| 9 | Target truncated to i8 and zero-extended |
| 10 | Header's i64 decremented count |
| 11 | Last source byte, zero-extended |
| 12 | Advanced source pointer |
| 13 / 14 | Header pointer/count PHIs |
| 15 | Pointer-return PHI |
| 16 | Current header-pointer cross-block reload |

The fixture backs these with 128 words; words 17–127 remain zero. Phase 0
starts, 1 resumes, 2 completes. Pending returns 0 and preserves the result
sentinel. Completion writes result and phase 2 and returns 1. Completed
re-entry returns 1 unchanged; NULL/invalid phase returns 2. The count remains
full width; no source-work cap is added. A zero remaining count can still be
saved pending and then complete without a byte read on its next invocation.
The controller's 32,768-call guard fails instead of publishing a shortened
answer. [Every saved definition](saved-state.csv).

## Result

| Form | Processed instructions | BPF slots | JIT bytes | IR record loads / stores |
| --- | ---: | ---: | ---: | ---: |
| Uncut | Rejects: 8,193 jumps; 61,461 processed | — | — | — |
| Repeated record reads | 140 | 103 | 544 | 18 / 18 |
| Local SSA values | 112 | 97 | 516 | 7 / 18 |

Both steps and readers have actual named independent verification; the
processed limit remains 1,000,000. Saved-field load sites fall **14 → 3**;
three argument loads and the phase load account for the other four.
All 18 record-store sites retain their block/field ordering. Record size
stays 136 bytes, map size 74,768 bytes, and backend stack allocation zero.
[Measurements](measurements.csv), [record accesses](record-accesses.csv).

**1,004 native originals / 2,008 compiled comparisons, zero errors.** All
192,440 compiled byte reads retain their native order and values, and every
source input byte stays unchanged after every invocation. The report rebuilds
the initialized inputs, native reads, exits and returned pointers. Matching
NUL is preserved, as are negative/wide target conversion and counts above
32 bits. Each form returns pending 95,352 times, maximum 2,049, including
120 final zero-count resumes.

All **192,712 pending/completed snapshots** match independent models of all
128 backing words and two control words. The models use source arguments,
byte histories, exit cases and predecessor stores, not an emitted-IR
interpreter. Every common pending and completed record also matches the
other compiled form word for word. Done/invalid re-entry preserves the full
fixture. [Record audit](record-audit.csv), [case exits](exits.csv),
[short analysis](analysis.md).

## What it teaches

Cross-block SSA demotion need not force repeated memory reads within the
same finite step. Reload the carried inputs for the selected resume phase,
then retain current values in SSA while preserving physical stores. This
improves proof work and code size here without changing record layout or
pending boundaries. It complements the earlier storage-removal analysis.
No runtime-cycle improvement is measured.

The optimization requires exclusive ownership and source/callee disjointness
of compiler-private state. The fixture supplies those properties; live kernel
alias/effect inference, source buffer typing/lifetime and compiled runtime
resumption remain open. No original WK admission gain is claimed.

```sh
python3 experiments/proto/archive/loops/strnchr-local-spill-values/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/strnchr-local-spill-values/extract.py --raw results/<fresh-run>
```

Compressed raw: `results/proto-strnchr-local-values-20261014-preflight/` and
`-01/`. Both preparations and the first KVM pair pass. `--source` can reuse
the small compressed selected module. Canonical IR/BTF/images stay in place.
Temporary work directories are removed; no workstream build tree is created.
