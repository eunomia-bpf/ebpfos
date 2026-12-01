# Forward and reverse threshold scans with saved successors

Question: can `thermal_thresholds_handle` become separately verified steps while preserving its forward upper-bound scan, reverse lower-bound scan and aliased output writes? Completed WK `wk-20261013T221458Z` records `loop_bound` on **841 overlapping BusyBox closures**. Current STATUS/scoped failures and all 611 prior prototype READMEs were checked first; none measured this function. This is selection evidence, with zero original admission credit.

Setup: one actual canonical Linux body and a C++ LLVM transformation using the existing generic back-edge cut. In this configured IR, notification paths and last-temperature checks are absent; the complete remaining body is the two boundary scans. There are no helper calls to replace, hardware operations, private arrays or new KOperations. Separate KVM guests execute original native Linux code and BPF. A native observed clone records ordered reads, writes and back edges and must agree with the original on every input byte and both bounds. BPF uses checked private address encodings and no native fallback. The independent report rebuilds every fixture and the complete ordered effect sequence, including changes observed through aliased pointers.

Result: **1,624 original calls / 3,248 compiled comparisons, zero errors**. Both compiled forms preserve **335,224 reads, 1,076 writes**, both output values and every pending/final input byte. In the entry-temperature alias cases, 5,920 reads of those cells see earlier output writes; **564 entry visits** read a changed threshold. The uncut control rejects at `infinite loop detected at insn 63`, after 195 processed instructions. Step/group objects independently admit at **584 / 647 processed instructions**, unchanged limit 1,000,000; 430/493 BPF slots and 2,193/2,478 JIT bytes. Two cuts retain **21 words / 168 bytes**, including fifteen conservative spills. Native executes 28,280 back edges in each scan, exactly matching the single-step phase counts. Grouped pending returns total 3,080; maximum pending counts are 128/8.

Exact transformation for workstream U:

1. Capture the zone, low-output and high-output pointers once. Derive layouts from the consumed IR/BTF: this zone is **992 bytes**, current temperature is the i32 at **696** (field 15), and the two-pointer list head is at **976** (field 31). A threshold entry is **24 bytes**: next at 0, previous at 8, temperature at 16 and direction at 20. LLVM has merged this entry shape under the name `struct.irq_pin_list`; the source fields and offsets determine its use here. Fixture entries have 32-byte spacing. Private scalar encodings grant no live list/zone authority.
2. Phase 0 samples current temperature once, then reads `head.next`. The forward loop reads an entry temperature; only if it is **strictly greater** than the sampled temperature does it read direction, then the current high bound if the upward bit (1) is set. Store that threshold to `*high` only when the existing high bound is strictly greater. Preserve these conditional reads and immediate four-byte stores. An entry equal to current temperature does not update either bound.
3. Cut **`thermal_thresholds_handle.bb.6` → `bb.2`**. The source has already performed that entry's possible high update, loaded its **next pointer**, and established that it is not the list head. `source.edge.1` marks the edge. Copy word **14 → 17** before phase 1 and pending return (0). Resume at `bb.2` using the saved successor, then read that entry's temperature freshly. Do not reread the previous entry's link or replay its output update. [boundaries.csv](boundaries.csv) records exact assignments and all header loads.
4. When the forward scan reaches the head, execute `bb.1`: read **`head.prev` after the forward scan's writes** and test it against the head. Do not restart phase 0, resample temperature, reuse `head.next` or pre-read `head.prev` at the start of the call. This forward edge into the reverse scan is not a cut. An invocation of a step may finish the forward scan and begin reverse work before returning pending.
5. The reverse loop reads the selected entry's temperature; only if it is **strictly less** than the sampled temperature does it read direction, then the current low bound if the downward bit (2) is set. Store the threshold to `*low` only when the current low bound is strictly less. Preserve signed i32 comparisons and the source's read/write order, including when bounds alias each other or entry fields.
6. Cut **`thermal_thresholds_handle.bb.11` → `bb.7`**, after the possible low update, the **previous-pointer load**, and its non-head test. `source.edge.2` marks this edge. Copy word **16 → 18** before phase 2 and pending return. Resume at `bb.7` with that saved predecessor and a fresh entry-temperature read. Do not re-read the previous entry's previous link or repeat any completed low update.

Block names after the first occurrence retain the `thermal_thresholds_handle.` prefix. The complete conservative record is below; [saved-state.csv](saved-state.csv) gives each stored definition and [source-values.csv](source-values.csv) the original expressions and incoming PHIs.

| Word | Saved value |
|---:|---|
| 0, 1, 2 | Zone, low-output and high-output arguments |
| 3 | Unused |
| 4 | Phase: 0 initial, 1 forward, 2 reverse, 3 complete |
| 5 | Void-source completion token 0; sentinel until completion |
| 6, 7, 8 | Captured zone, low-output and high-output pointers |
| 9 | List-head address |
| 10 | Sampled current-temperature i32 bit pattern, zero-extended for storage |
| 11 | Initial `head.next` value |
| 12 | `head.prev` value read after forward completion |
| 13 | Current forward entry's temperature sample |
| 14 | Next pointer loaded at the forward latch |
| 15 | Current reverse entry's temperature sample |
| 16 | Previous pointer loaded at the reverse latch |
| 17 | Forward cursor PHI: word 11 initially, word 14 after its cut |
| 18 | Reverse cursor PHI: word 12 initially, word 16 after its cut |
| 19, 20 | Demoted reloads of forward cursor word 17 and reverse cursor word 18 |

7. No bound accumulator replaces memory: each eligible entry reads the then-current `*high` or `*low`, and each source store is visible before the next link is read. In particular, the fixture can put `*high` in the last entry's temperature and `*low` in the first entry's temperature; later visits must see earlier output writes. Do not snapshot the entire entry array or assume output pointers are disjoint.
8. Source completion stores token 0 in word 5, sets phase 3 and returns complete (1). Pending leaves word 5 untouched. Completed re-entry changes nothing; phase 99 and NULL state return invalid (2) without source work. The group makes at most 16 ordinary calls to the same independently checked step. No total list-length cap is added; the controller's 65,536-entry diagnostic guard fails on exhaustion. A valid N-entry circular list crosses each cut `max(N-1, 0)` times.

Cases use 0/1/2/7/31/65 entries; current temperatures −50,000/−750/0/750/50,000/INT_MIN/INT_MAX; four profiles (both direction bits, alternating up/down, all combinations with unrelated bits, no direction bits) with broad/tight/inverted/equal initial bounds; and forward/reversed physical storage while retaining sorted logical list order. Output modes are distinct cells, one shared bound cell, high/low aliasing zone temperature, and bounds aliasing the last/first entry temperatures. The entry-alias mode requires a nonempty list. There are **336 shared-bound cases**, **280 entry-temperature alias cases**, 224 empty lists and 464 signed-extreme temperature cases. In shared-bound mode the high initialization supplies the one shared cell. Temperature aliases retain their actual initial zone temperature; entry aliases retain their initial entry temperatures. All 8,192 private input bytes, list links, output prefixes and untouched bytes are checked after every return. The report independently reconstructs every conditional read, immediate write, fresh reverse-head read and source edge.

What it teaches: a list walk needs the successor already selected by the source, its direction/phase, sampled outer values and output pointers. The compiler must distinguish a saved **pointer** from entry fields that the source reads later: aliasing can change those fields before the visit. The scan transition must retain prior writes and its later head read. Static per-program admission and finite differential execution leave live list lifetime, lock state, typed write authority, runtime continuation and whole-call completion open. No notification behavior from another configuration is claimed.

Compressed raw: `results/proto-thermal-thresholds-20261014-preflight/` and `results/proto-thermal-thresholds-20261014-01/`; [analysis](analysis.md), [attempts](attempts.csv), [measurements](measurements.csv), [coverage](coverage.csv). First builds, KVM pair and report pass. LLVM 18.1.3 and the existing diagnostic Linux 7.1.8 image are identified separately from WK's image. Canonical IR/BTF/images are reused in place. No whole-image run, product change, native-set addition or new KOperation.

```sh
python3 experiments/proto/archive/loops/thermal-thresholds-verified-steps/run.py --source results/proto-thermal-thresholds-20261014-preflight/source.bc.gz --out results/proto-thermal-thresholds-repeat
python3 experiments/proto/archive/loops/thermal-thresholds-verified-steps/extract.py --raw results/proto-thermal-thresholds-repeat
```
