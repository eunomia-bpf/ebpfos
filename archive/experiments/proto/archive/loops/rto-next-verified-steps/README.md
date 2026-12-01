# CPU bitmap scan with a saved CPU sample

Question: can the outer retry in `rto_next_cpu` become separately verified steps while preserving the CPU sampled before the loop and the cursor/generation writes made before restarting? WK `wk-20261013T221458Z` records `loop_bound: infinite loop detected` and **841 overlapping BusyBox closures**. This is a selection count, with zero original admission credit. All existing prototype READMEs were read before selection; none measured this function.

Setup: one canonical Linux body, transformed by C++ LLVM code. Its bitmap search is already inlined and source-bounded to eight CPU bits; the extracted `_find_next_bit` body is unused and removed. Existing machine/count passes lower TZCNT. The existing machine pass leaves the GS load unbound without a kernel CPU descriptor; the prototype uses that pass's existing MC decoder to recognize the original GS MOV32 and binds its memory address to a private CPU cell with GS base zero. It adds no KOperation, native declaration, verifier rule or budget change. Native keeps the actual GS load, TZCNT, volatile generation read and compiler barrier. Its original body and a separately observed clone run in one KVM guest; BPF runs in a second KVM guest. The clone agrees with the original's result and all final input bytes. Source reads/writes become checked accesses to private fixture bytes in BPF. This CPU cell supplies a test label; it does not identify the physical CPU executing the guest.

Result: **4,640 native originals / 9,280 compiled comparisons, zero errors**. The unsplit control rejects at `infinite loop detected at insn 47`, after 1,448 processed instructions. Single-step and 16-step group objects admit at **609 / 684 processed instructions**, with the unchanged 1,000,000 limit. Their global step, and the group's global wrapper, are independently checked for any matching arguments. The record is **19 words / 152 bytes**, including 13 conservative spills and one cut. Both forms match 61,604 ordered reads (8,082 volatile), 25,678 source writes and all final/pending input bytes combined. Native executes 2,427 back edges: 696 self skips and 1,731 generation retries. The single-step form returns pending exactly 2,427 times; maximum three per call. All stable cases finish within the 16-step group, so that group has no pending returns in this run.

Exact transformation for workstream U:

1. Derive the layout from the consumed IR. Here `root_domain` is 1,816 bytes; `rto_loop` is at 156, `rto_cpu` at 160, `rto_loop_next` at 164 and the inline CPU bitmap word at 176. Private scalar bindings for `cpu_number` and `nr_cpu_ids` occupy offsets 2,048 and 2,056 outside that record. Production CPU/context binding remains a separate obligation.
2. Phase 0 captures the root pointer and **samples the current CPU once**, before the loop. It also computes the four root-field addresses. Demote cross-block SSA/PHIs into persistent words. Word 0 is the input root pointer; words 1–3 are unused; word 4 is phase; word 5 is the zero-extended 32-bit source result (`4294967295` represents source `-1`). Words 6–18 have the exact meanings below. This is a conservative record, not a minimal live-value layout; the fixture reserves 1,024 bytes for it but the transformation uses 152.

| Word | Saved source value |
|---:|---|
| 6 | Captured root pointer |
| 7 | One-time sampled CPU label |
| 8 | `rto_cpu` address |
| 9 | Bitmap word address |
| 10 | `rto_loop_next` address |
| 11 | `rto_loop` address |
| 12 | Current iteration's 32-bit cursor plus one |
| 13 | Current bitmap word filtered by cursor and the low-eight-bit mask |
| 14 | Selected set-bit index computed by existing TZCNT lowering |
| 15 | Selected 32-bit CPU, copied from bitmap-result PHI word 17 |
| 16 | Volatile generation value sampled on the exhausted path |
| 17 | Bitmap-result PHI: selected bit index or eight |
| 18 | Exit-result PHI: selected CPU or `-1` |

The actual definitions and conversions are in [saved-state.csv](saved-state.csv). Words 12–18 are recomputed at their original source points on later iterations; they are not fresh entry arguments. The logical loop cursor lives in the source `rto_cpu` field, whose completed stores survive the return.

3. The original merged latch **`rto_next_cpu.bb.8` → `rto_next_cpu.bb.1`** joins two retry paths. The diagnostic `source.edge.1` block marks that same edge in both forms. Cut its outgoing edge **after the source cursor/generation stores and the diagnostic marker**, store phase 1 and return pending (0). Resume directly at `rto_next_cpu.bb.1`, which loads `rto_cpu` through saved address word 8, computes cursor+1 into word 12, and tests the source upper bound before reading the bitmap. Retain word 7 and the root-field addresses; do not restart phase 0 or sample another CPU. [boundaries.csv](boundaries.csv) records the labels and reads.
4. On the self-skip path, first store the selected CPU in `rto_cpu`, then compare it with the previously sampled CPU. Equality takes the cut immediately, before reading `nr_cpu_ids`. Resumption advances from that already stored CPU. Do not reset the cursor, repeat the initial CPU sample or insert a runtime CPU-count read on this path.
5. On the other path, reload `nr_cpu_ids` at its original source point and return the selected CPU if it is below that value. Otherwise store `-1` in `rto_cpu`, perform the original volatile `rto_loop_next` read and compiler barrier, then read `rto_loop`. Equality returns `-1`. Inequality **stores the sampled generation in `rto_loop` before taking the cut**. Resumption starts the bitmap again from cursor `-1`; it does not repeat the completed generation comparison/store. Preserve 32-bit arithmetic and equality, including negative generation bit patterns; no monotonicity assumption is used.
6. Completion stores the source result in word 5, phase 2, and returns complete (1). Completed re-entry changes nothing. Phase 99 and NULL state return invalid (2) without source work. The group makes at most 16 ordinary calls to the same independently verified step. There is no total source-iteration cap; the controller's 65,536-call diagnostic guard fails on exhaustion.

Cases include every low-eight-bit bitmap for every CPU label, empty/self-only/all/alternating/high-bit masks, initial cursors `-1`, current CPU, seven and eight, runtime CPU counts one through eight, equal/changed generations and negative generation bit patterns. An independent report reconstructs every source read, write and edge, including the placement of volatile reads. The controller compares complete source memory after each pending return against the native write prefix and checks all final bytes against an independent model. Done and invalid re-entry preserve the complete fixture.

What it teaches: the retry cursor is persistent source memory, while the CPU sample is a persistent local value. A cut must preserve both and occur after the retry's field writes. The existing eight-bit bitmap bound does not establish termination of the outer generation retry. Splitting answers the per-program termination/proof question in this private contract. Concurrent generation changes, acquire ordering across resumption, live typed root-domain ownership, CPU migration and whole-call completion remain unmeasured. Stable cases are differential execution evidence, not a proof of those properties.

Compressed raw: `results/proto-rto-next-20261014-preflight/`, `results/proto-rto-next-20261014-01/` and `results/proto-rto-next-20261014-02/`, described in [analysis](analysis.md) and [attempts.csv](attempts.csv). LLVM 18.1.3 and the existing diagnostic Linux 7.1.8 image are recorded separately from WK's compiler/image. Canonical IR/BTF/images are reused in place; no whole-image batch runs.

```sh
python3 experiments/proto/archive/loops/rto-next-verified-steps/run.py --source results/proto-rto-next-20261014-preflight/source.bc.gz --out results/proto-rto-next-repeat
python3 experiments/proto/archive/loops/rto-next-verified-steps/extract.py --raw results/proto-rto-next-repeat
```
