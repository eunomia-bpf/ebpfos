# Xstate table selection and compacted offsets in verified steps

Question: can `xstate_calculate_size` become separately verified steps while preserving its prefetched table entry, last selected feature, and 32-bit compacted offset? Completed WK `wk-20261013T221458Z` records `verifier_limit` on **one BusyBox closure**. Current STATUS/scoped failures and all 614 prior prototype READMEs were checked first. Other remaining lookup/parsing blockers already have measured prototypes; this function was unmeasured. Selection receives **zero original admission credit**.

Setup: the actual canonical root and its actual `xfeature_get_offset` callee. The native original keeps the helper call; the observation clone and BPF inline the same body. Four mutable source tables each contain twenty i32 entries: offsets, sizes, flags and traversal order. The native controller initializes the real exported globals; the observation clone/BPF map those same table values to private regions at 0/128/256/384. No replacement helper algorithm is compiled. C++ performs the LLVM transformation and uses the libbpf C API; Python runs tools and extracts reports.

Existing section interpretation selects capability **234 (`XCOMPACTED`) = 1** before existing MC lowering. Native original and observed clone retain their actual BSR, TZCNT and auxiliary capability test, with the original 336-byte CPU global initialized to the matching bit: byte **77**, mask **4**. Native disassembly retains that exact relocation and test. This is a configured data fixture, not a guest CPU capability census or hardware state-save execution. Capability zero is unmeasured. Instruction-only preflight leaves the auxiliary alternative unresolved (changed2/unmapped1); including the existing section pass gives changed2/unmapped0. No KOperation, native entry, verifier rule or budget is added.

The reused zero-count pass already exposes the helper's **proved 62-visit bitmap bound**; [U's earlier work](../../../../../../experiments/u-imports/bitmap-start-20261012.md) owns that recovery. Both uncut and cut arms use it. This prototype measures the composed table search and offset calculation, not a second recovery of that bound. Its proof counter is retained across cuts. There is no new arbitrary source-length or retry cap.

Result, final KVM pair: **2,280 original calls / 4,560 compiled comparisons, zero errors**. Both compiled forms preserve **60,848 four-byte table reads**, zero source writes, every input byte, and all **96,888 read/edge events**. In **328 originals / 656 compiled calls**, the last enabled feature in table order differs from the highest enabled bit. **85 originals / 170 compiled calls** resume with a near-maximum i32 offset and wrap during 64-byte alignment. Uncut verification rejects: `The sequence of 8193 jumps is too complex.`, after 77,821 processed instructions. Step/group independently admit at **4,197 / 4,260 processed instructions**, unchanged limit 1,000,000; 541/604 BPF slots and 2,719/3,004 JIT bytes. Three cuts require **42 words / 336 bytes**, 36 conservative spills, no private array. Single-step pending returns match 4,412 selected-entry, 7,468 skipped-entry and 6,140 compacted-scan back edges. Group pending returns total 708; maximum pending counts are 17/1.

Exact transformation for lane U:

1. Capture the u64 feature mask and Boolean requested format. Preserve the original highest-set-bit operation and its i32 result. A highest bit at 0/1 returns **576** without reading a table, regardless of requested format. Fixtures use 57 nonzero masks with bits below 20; zero masks and out-of-range table indices are not tested or granted a production contract.
2. For noncompacted format, load order entry zero once in `xstate_calculate_size.bb.2`. The selected feature starts as the highest enabled bit, so an empty table or no enabled listed entry uses that fallback. In `bb.5`, test the current cached feature against the mask, increment the table index as i32, then **read the next entry before branching on the current feature's membership**. Keep that prefetch and sentinel comparison; do not move the read to resumption.
3. **Selected-entry cut: `xstate_calculate_size.bb.7` → `bb.4`, phase 1.** This edge exists only when the current entry is enabled and the prefetched next entry is not −1. `source.edge.1` stores **20→29, 19→30, 41→31 before** phase 1 and pending (0). Word 31 becomes the current enabled feature; words 29/30 retain the prefetched feature and incremented index. Resume at `bb.4`, then enter `bb.5` with that cached next entry, rather than rereading it or restarting the table.
4. **Skipped-entry cut: `xstate_calculate_size.bb.6` → `bb.5`, phase 2.** This edge exists only when the current entry is disabled and the next entry is not −1. `source.edge.2` stores **20→32 and 19→33 before** phase 2 and pending. Preserve the previous selected feature in words 31/40. Resume directly at `bb.5` with the prefetched entry and incremented index. A disabled feature must not become the selected feature. When next is −1, exit from the current branch: select the current feature only if it was enabled, otherwise retain the earlier selection/fallback.
5. Noncompacted exit `bb.8` loads `offsets[selected]`. It does not assume numerical feature order matches storage order. The shared final block loads **`sizes[selected]`**, adds in i32 and preserves unsigned wrap. Do not use the initial highest-bit index for that size when table traversal changed selection.
6. For compacted format, the actual helper starts at cursor **2**, offset **576** and the existing proved-bound counter zero. Filter bits below the cursor, select the least remaining set bit and read its flags. If flag bit 1 is set, calculate **`(offset + 63u) & ~63u` as i32**. If that feature is the root's highest bit, return the aligned offset to the root before adding its size there. Otherwise read that feature's size, add it as i32, and advance the bit cursor to selected bit + 1.
7. **Compacted cut: `xfeature_get_offset.bb.6.i` → `bb.3.i`, phase 3.** Preserve the source exits and the existing mathematically justified bound predicate. `source.edge.3` stores **17→25, 16→26, 15→27 before** phase 3 and pending. These are the advanced proof counter, next bit cursor and newly accumulated i32 offset, respectively. Resume at `bb.3.i`; do not repeat the previous feature's alignment or addition. Truncate/re-extend word 27 at its original i32 width. The targeted arithmetic fixture sets size[2] to `0xfffffdb0`: starting at 576 leaves `0xfffffff0` across the cut, and a following aligned feature rounds it to zero.

[saved-state.csv](saved-state.csv) and [source-values.csv](source-values.csv) map every definition and PHI; [boundaries.csv](boundaries.csv) records the edge stores and exact header-load sequences. Integer words below retain their original widths by truncation and zero extension.

| Word | Saved value |
|---:|---|
| 0–1 | Mask / requested format arguments |
| 2–3 | Unused |
| 4 | Phase: 0 initial, 1 selected entry, 2 skipped entry, 3 compacted continuation, 4 complete |
| 5 | Completed u32 size; sentinel until completion |
| 6–7 | Captured mask / format bit |
| 8 | Original highest-set-bit result, i32 |
| 9 | First order-table entry |
| 10 | Helper's cached-offset branch value; inactive in executed root cases with fixed capability on |
| 11 | Remaining feature word after filtering below compacted cursor |
| 12–13 | Expanded trailing-zero result / its low-32-bit feature index |
| 14 | Aligned-or-unchanged compacted offset for the selected feature |
| 15–17 | Offset after size addition / next low-32-bit cursor / advanced existing proof counter |
| 18 | Root highest-bit size-table index |
| 19–21 | Incremented order index / prefetched next entry / next-is-sentinel Boolean |
| 22–24 | Final selected-feature index / fixed offset read from table / final i32 size addition |
| 25 | Existing proof-counter PHI: 0 initially, word 17 after phase 3 |
| 26 | Compacted cursor PHI: 2 initially, word 16 after phase 3 |
| 27 | Compacted offset PHI: 576 initially, word 15 after phase 3 |
| 28 | Helper offset-return PHI: cached word 10, aligned word 14, added word 15 or prior offset word 38 according to the source exit |
| 29–30 | Outer order-entry / index PHIs: words 9/0 initially, words 20/19 after phase 1 |
| 31 | Previous selected feature: word 8 initially, current feature word 41 after phase 1 |
| 32–33 | Inner order-entry / index PHIs: words 29/30 on outer entry, words 20/19 after phase 2 |
| 34 | Selected-feature exit PHI: original highest word 8, previous selection word 40 or current feature word 41 |
| 35–36 | Final size index / offset join between compacted and noncompacted paths |
| 37 | Return PHI: 576 on legacy path, word 24 after final addition |
| 38–41 | Extra demoted reloads of words **27, 25, 31, 32**, respectively; retained across nested resumption |

Completion stores word 5, sets phase 4 and returns complete (1). Pending preserves the sentinel. Done re-entry returns complete without effects; phase 99 returns invalid (2) without effects. NULL-state rejection is present in IR, not a separately executed case. The 16-call group repeatedly invokes the same independently verified step. The controller's 65,536-entry guard fails if exhausted.

Cases cross 57 masks, five orders (ascending, descending, permuted, sparse and empty), four size/offset/flag profiles and both requested formats. There are 120 legacy returns, 1,080 noncompacted and 1,080 compacted extended-feature calls, 216 empty-order fallbacks, 700 calls applying alignment, 30 with u32 addition wrap and 85 with u32 alignment wrap. Large sizes and alternative orders are arithmetic/data-structure controls, not claimed hardware-produced configurations. Original/clone return values and untouched source globals agree. The independent report reconstructs every table read and each selected/skipped/compacted edge, not only final sizes. BPF matches all 1,024 input bytes after every pending/complete return, plus done/invalid re-entry and the result sentinel. Table mutation while a call is suspended is unmeasured; these source tables are configured read-only after initialization.

What it teaches: a prefetched entry and the previous selection have different lifetimes. Save both, update selection only on the enabled branch, and use the selected feature consistently for the final offset and size. Compacted resumption must preserve wrapped i32 arithmetic and an existing proof counter. Live table authority/bounds, configured feature agreement, runtime continuation and whole-call progress remain compiler/runtime obligations.

Compressed raw: `results/proto-xstate-size-20261014-preflight/`, `results/proto-xstate-size-20261014-01/` and `results/proto-xstate-size-20261014-02/`; [analysis](analysis.md), [attempts](attempts.csv), [measurements](measurements.csv), [coverage](coverage.csv). The first KVM pair passes all 2,280 originals/4,560 comparisons, but its initial report correctly finds no rounding-overflow case. The failed report remains. Only one fixture size changes for the second pair; compiler transformation and reader sources are identical. Final CSVs refer to the second pair. Canonical IR/BTF/images are reused in place; no whole-image batch.

```sh
python3 experiments/proto/archive/loops/xstate-size-verified-steps/run.py --source results/proto-xstate-size-20261014-preflight/closure.bc.gz --out results/proto-xstate-size-repeat
python3 experiments/proto/archive/loops/xstate-size-verified-steps/extract.py --raw results/proto-xstate-size-repeat
```
