# Compare the bitmap word index directly

## Question

Does replacing a scaled loop guard by an equivalent word-index guard reduce
proof work in `do_compute_shiftstate`? The [preceding prototype](../../loops/keyboard-selective-loop-cut/README.md)
keeps the finite bitmap loop and cuts only the selected-key loop. Its word
loop verifies, but costs more proof work than cutting both loops. This new
question changes one comparison, not the cut choice or amount of source work.
Existing prototype READMEs were checked; none measures this guard rewrite.

WK STATUS's current BusyBox blockers and next layer were checked first.
The saved next-layer causes are not loop failures. The remaining worklist
records this keyboard function as `loop_bound` on 841 overlapping BusyBox
paths (`184705Z`); that historical reach is not an expected admission gain.
[Selection](priority.csv).

## Setup

C++ [shape.cpp](shape.cpp) uses the same actual canonical keyboard body and
`_find_next_bit`, already extracted and MC/count-lowered in
`results/proto-keyboard-shift-20261013-01/`. The original native body retains
its actual instruction and helper call. Both BPF controls use the same
outer cut, 216-byte record, local SSA forwarding and checked fixture memory.
No new machine lowering, KOperation, native registration or product rule.
Canonical IR/BTF/images are not copied; no whole-image batch runs.

One KVM guest executes the original native body and observation clone.
Another admits and executes both compiled forms through libbpf and the
kernel JIT. The 5,376 fixtures cover all single selected bits 0–255,
empty/dense/sparse bitmaps, word boundaries, runs of empty words, ignored
symbol types, shift/lock/caps-shift symbols, byte-counter wrap and nonzero
initial source state. The source model checks native accesses and results;
every compiled entry checks native access prefixes and replays source writes
into its expected input image. Python only orchestrates and reports.

Both four-vCPU/1-GiB guests use Linux 7.1.8 #6, Ubuntu Clang/LLD 18.1.3,
SHA256 `2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
This image includes approved generic typed-store/global-argument extensions,
not pristine upstream. Verifier analyses and budgets are unchanged.
LLVM/BPF is 18.1.3/v3, syscall entry. Raw `quantum` means variant identifier;
each entry calls its step once.

## Exact guard transformation for U

Run after inlining the actual helper, cutting the outer loop and forwarding
private saved values into SSA within the entry. The compiler must establish
exclusive saved-record ownership and disjoint source/callee effects for that
forwarding; this fixture supplies those properties. They are not consequences
of independent memory-safety admission alone.

Match this LLVM shape without function-name tests:

1. One header PHI, two incoming edges and one latch. The outside incoming
   value has a statically known unsigned range. The latch's incoming value
   is exactly `next = phi + 1`, computed in the header.
2. The header branches on unsigned `(next << S) < C`, with constant `S` and
   nonzero `C`, `0 < S < integer width`, and `C` divisible by `2^S`.
3. The true successor remains in the loop and dominates the latch; the false
   successor exits. Thus every backedge passes the true guard.
4. Let `B = C >> S`. Require `0 < B < UINT_MAX` for that width and prove
   the outside incoming range lies in `[0,B)`. LLVM `LazyValueInfo` is queried
   with undef disallowed, at the outside predecessor's terminator. Refuse
   the rewrite if the range is unknown or insufficient.
5. Replace the existing comparison's operands by `next < B`. Keep its
   unsigned predicate and branch destinations. Add no predicate, range hint,
   wrap flag, counter or unrolling. Keep the shifted value for its original
   record/base-index uses.

The static argument is inductive: initially `phi < B`. Therefore
`next` lies in `[1,B]`, its addition and shift cannot wrap, and
`(next << S) < C` is equivalent to `next < B`. A true edge restores the
invariant for the next iteration; false exits at the same source point.
This proof comes from source ranges and control flow, not fixture lengths.

Here the remaining header is **`_find_next_bit.bb.3.i`**. The source first
checks `start < 256`; initial word index `start >> 6` has LLVM range **[0,4)**.
The PHI's latch value is its increment, and the loop reads another word only
on the true guard. Replace exactly:

```llvm
%guard = icmp ult i64 %shifted_next_index, 256
; with
%guard = icmp ult i64 %next_index, 4
```

The actual width is 64, `S=6`, `C=256`, `B=4`, entry min/max 0/3. The next
index is 1–4; its shifted value is at most 256. The source still checks before
any possible fifth word read. [guard-proof.csv](guard-proof.csv) records the
analysis result and proof conditions. The two function IR bodies differ
only in those two comparison operands; all record accesses and source calls
remain at their original positions.

## Exact cut and saved state

Both forms retain the same outer backedge cut:
**`do_compute_shiftstate.bb.4 -> do_compute_shiftstate.bb.1`**. Complete the
selected key's source counter/mask writes, copy **24 -> 18** (selected shift
accumulator) and **17 -> 19** (selected bit plus one), save phase 1, return
pending (0). The forwarding pass supplies the corresponding SSA values to
those physical stores.

Resume through `reload.phase.1`, loading only **6 / 18 / 19**: sampled
key-table pointer, accumulated mask and next key index. Re-enter `.bb.1`,
apply the original low-32-bit start conversion and its `start < 256` guard.
Do not clear counters or resample the table. A selected bit 255 still
suspends with next key 256, then completes without another bitmap read.

The inner **`_find_next_bit.bb.4.i -> .bb.3.i`** edge stays an ordinary
backedge in both forms. It saves the same PHI cells, advances the word index
and performs the rewritten or original guard before a further read. It
never returns pending. At most four source words are examined; initial
partial-word masking and the nonzero-word bit-count operation are unchanged.

Both records have **27 eight-byte words / 216 bytes**:

| Words | Contents |
|---:|---|
| 0–3 | Unused; the source has no arguments |
| 4 / 5 | Phase / diagnostic completion; source returns void |
| 6 | Key-table pointer sampled once after the original clears |
| 7–10 | Low-32-bit start, initial word index/mask/base bit |
| 11–13 | Next word index, shifted base bit, new word |
| 14–17 | Selected bit, raw symbol, new shift mask, next key |
| 18 / 19 | Outer accumulator and next-key PHIs |
| 20 | Inner word-index PHI |
| 21–24 | Selected word base/nonzero word/helper result/selected accumulator |
| 25 / 26 | Existing accumulator/helper-result reload spills |

No field is compacted. All 29 saved-field store sites, four record-load
sites and 32 total record-store sites stay unchanged. Words 27–255 of the
fixture backing remain zero. Phase 0 starts, 1 resumes, 2 completes.
Completion saves diagnostic result 0 and returns 1; pending preserves its
sentinel. Done/invalid re-entry returns 1/2 unchanged. The external guard
reports failure instead of truncating work. [Saved fields](saved-state.csv),
[entry loads](incoming-cells.csv), [boundaries](boundaries.csv),
[all stores](record-store-sites.csv).

## Result

| Form | Admission | Processed instructions | BPF slots | JIT bytes |
|---|---|---:|---:|---:|
| Original two loops | Refuses at 1,000,001 processed | 1,000,001 | — | — |
| Outer cut, original scaled guard | Accepted | 8,740 | 387 | 1,885 |
| Same cut, word-index guard | Accepted | 11,773 | 389 | 1,897 |

Both step/read/write functions have named independent verification, with the
processed limit unchanged at 1,000,000. Total states rise **812 -> 1,066**,
peak states **105 -> 112**, maximum states per instruction **4 -> 5**.
Both retain 24 backend stack bytes, a 216-byte record and a 55,328-byte map.
This is a **negative optimization result**: proof work, BPF slots and JIT size
all increase. The fresh scaled-guard control's executable sections match the
preceding prototype's outer-only form. [Code controls](code-control.csv).

All **5,376 original native calls / 10,752 native-BPF comparisons pass**,
zero errors, preserving **544,780 source accesses / 176,264 writes**. Each
form has **59,856 pending returns**, maximum 256, followed by 5,376 completions.
The one-time clears/table sample, ignored symbols, caps-shift mapping and
byte-counter wrap remain intact.

All **130,464 snapshots** form **65,232 exactly equal pairs** across every
256-word backing record and all four controls, including the phase/result
words without normalization. Every returned source image also matches an
independent replay of native writes. Internal saved cells have pairwise
comparison, not an independent native spill model. Source results and effects
are separately checked against the original native code and source model.
No runtime timing was measured. Both preparation and the first KVM pair/
complete report pass; no retry or source repair was needed.

## What it teaches

A source-derived induction proof can justify rewriting a scaled loop test
without adding checks or assuming an iteration cap. That logical simplicity
does not predict cheaper BPF or verifier work. The shifted value is still
needed for its original stores/base-index calculation, and the different
guard produces more code and explored states here. Keep the original guard
for this caller. The recorded range/control-flow conditions describe a legal
compiler rule, not a recommended default optimization.

These are private source objects. Live key-table/bitmap typing, the source
lock, object lifetimes, general alias/effect inference and compiled runtime
resumption remain separate obligations. There is no WK-total or run-time
speed claim.

[Short analysis](analysis.md), [measurements](measurements.csv),
[accesses](record-accesses.csv), [records](record-audit.csv) and
[attempts](attempts.csv) accompany compressed raw
`results/proto-keyboard-guard-20261014-preflight/` and `-01/`. Selected
workspaces are removed by the runner; no workstream `.build` tree is created.
Reproduce with `python3 experiments/proto/archive/native-abi/keyboard-word-index-guard/run.py --out results/<fresh-run>`,
then `python3 experiments/proto/archive/native-abi/keyboard-word-index-guard/extract.py --raw results/<fresh-run>`.
