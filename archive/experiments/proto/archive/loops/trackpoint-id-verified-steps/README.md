# Keep the bounded ID search and cut only the string-length scan

Question: can `trackpoint_is_dt_capable` retain its source-bounded prefix comparison, seven-entry exclusion search and seven-byte ID comparisons, while only its unbounded `strlen` becomes separately verified steps? All 617 existing prototype READMEs were read; none measures this function. WK `wk-20261013T221458Z` records **four overlapping BusyBox paths**, `blocked_subprogram: verifier_limit`, own body **not checked**. STATUS links that full run and the BusyBox worklist. The prototype's control result is distinct; original admission credit is zero.

Setup: extract the actual Linux root, `strlen` and `strncmp`. C++ inlines the three real call sites and obtains source maximum trip counts from LLVM ScalarEvolution. The candidate selection retains proven maxima at most 64 and cuts other loops; this function supplies bounds **10/7/7**, with no bound for `strlen`. This threshold chooses a compiler shape; it does not cap source execution. Native retains the original root, helpers and immutable globals. A separate observed native clone binds copies of the original constant data to private fixture addresses. C++ reads the actual constant initializers to generate [constants.h](constants.h): prefix, seven pointers and all seven excluded IDs. BPF uses the same bytes through checked private readers in a second KVM guest. The helper bodies execute as BPF; no native algorithm fallback, new KOperation, native entry, product rule, verifier change or budget increase is introduced.

Result: **162 native originals / 324 compiled comparisons, zero errors**, preserving all **88,426 ordered source reads**, all observed source edges and all pending/final input bytes. The uncut control rejects at **8,193 jumps**, after 98,303 processed instructions. The independently checked step / 16-step group admit at **4,392 / 4,455 processed instructions**, unchanged limit 1,000,000. One cut saves **eight words / 64 bytes**, including two spills; three source-bounded loops remain in the step. Native executes 35,402 length-scan back edges, exactly matching single-step pending returns. Grouped pending totals 2,141; maxima are 4,095 / 255. There are 44 positive and 118 negative original results.

The first KVM pair is retained: all 162 originals passed, but an overly broad spill selection produced a 136-byte record and made the prefix countdown lose its verifier bound. The step rejected at `infinite loop detected at insn 53`, after 74 processed instructions; zero BPF cases executed. Narrowing spills to values actually used after resumption restored the three bounded loops. Both pairs have identical native cases and complete observed traces. [Analysis](analysis.md) and [attempts.csv](attempts.csv) retain that rejection and the initial host/report corrections.

Exact transformation for workstream U:

1. Inline the actual helpers, retain source early exits and ask ScalarEvolution for each loop's maximum trip count. Preserve the three bounded loops below in ordinary SSA form. Do not spill their countdowns or index merely because their blocks dominate the later resumable scan. For this shape, select outside-loop definitions that dominate the resume header **and have a use reachable from it**, treating a PHI use on its incoming edge. Demote the selected scan's cursor PHI and the original query pointer that its exit still needs. A general compiler implementation must use proper liveness for its supported CFGs; this prototype measures this single selected loop.

| Observed source edge | Actual latch → header | Maximum trips | Treatment |
|---:|---|---:|---|
| 1 | `strncmp.bb.3.i3` → `strncmp.bb.1.i1` | 10 | Keep prefix countdown/cursors in SSA; no pending return |
| 2 | `strlen.bb.1.i` → itself | Unknown | Cut after each non-NUL byte |
| 3 | `strncmp.exit` → `trackpoint_is_dt_capable.bb.4` | 7 | Keep exclusion-table index in SSA; no pending return |
| 4 | `strncmp.bb.3.i` → `strncmp.bb.1.i` | 7 | Keep per-ID countdown/cursors in SSA; no pending return |

2. Capture the query once. NULL returns false without a source read. Phase 0 performs the original ten-byte `strncmp` against `PNP: LEN03`, preserving query-byte-before-prefix-byte order, mismatch, NUL and exhausted-count exits. A mismatch returns false before the length scan or any exclusion-table read. On prefix success, initialize word 7 from the original query in word 6 and enter `strlen` on its original forward edge.
3. Cut only **`strlen.bb.1.i` → itself**, represented after edge instrumentation as **`source.edge.2` → `strlen.bb.1.i`**. After reading a non-NUL byte, calculate the original one-byte successor and store it in word 7 **before** setting saved phase 1 and returning pending (0). The observed source-edge number 2 is distinct from saved resume phase 1; the other edge markers only measure retained loops.

| Word | Saved value |
|---:|---|
| 0 | Query argument |
| 1–3 | Unused |
| 4 | Phase: 0 initial, 1 length scan, 2 complete |
| 5 | Completed boolean 0/1, sentinel while pending |
| 6 | Captured original query pointer |
| 7 | Length-scan cursor PHI: original query on entry, advanced cursor after a cut |

4. Resume directly at `strlen.bb.1.i`, load word 7 and read its next byte. Do not repeat the NULL test or prefix comparison. On NUL, subtract original query word 6 from that terminating pointer using the original i64 pointer difference. Length below 12 returns false. Otherwise derive `query + 5` from the captured query and run the original table search. Do not replace the full length scan with a twelve-byte check: the transformed form preserves all measured original reads.
5. Keep the seven-entry search and seven-byte comparisons inside this same verified call. Each comparison reads the query byte, then the selected ID byte. A match returns false immediately; a mismatch advances the source table index. A seventh mismatch returns true without another table load. Preserve `add nuw nsw`, index comparison with 7, and count decrements/exits. No table or comparison counter is stored in the continuation record. [source-values.csv](source-values.csv) and [saved-state.csv](saved-state.csv) map the actual expressions and all eight words.
6. Completion stores the source boolean in word 5, phase 2, and returns complete (1). Pending leaves the result sentinel untouched. Completed re-entry and phase 99 are executed and change no byte; invalid phase returns 2. NULL state rejection exists in IR but is not executed. The group makes at most 16 ordinary calls to the same independently checked step. It imposes no total string-length cap; the controller's 65,536-entry diagnostic guard fails on exhaustion.

The original immutable data remains the native oracle's data. The observed clone/BPF fixture uses prefix offset 8192, seven strings at 8208–8256 and the seven-pointer table at 8264, all derived from source constants. Query bytes start at 256 in a 16-KiB input region. These are private test bindings, not a production data-copy rule. [constants.csv](constants.csv) records every copied initializer cell; [boundaries.csv](boundaries.csv) records both cut and retained edges. Native and BPF pointer observations are normalized to the same private address encoding.

Cases include NULL; every excluded ID at lengths 12/13/31/127/1023; five accepted IDs through length 4095; a mismatch at each of the first twelve positions of every excluded ID; and truncations at positions 0–11. Long suffixes contain bytes `0x80`/`0xff`. All seven exclusion positions execute, including first/last matches and complete seven-entry scans. Seventy prefix mismatches read no length/table data; two matching-prefix short strings return false before the table. The independent report reconstructs every pointer/byte read and all 1,089 prefix, 35,402 length, 369 table and 2,443 ID-comparison back edges. The controller checks the complete trace prefix and all input bytes after every pending/complete return, plus the result sentinel and effect-free done/invalid re-entry. Source writes are zero.

What it teaches: preserving a source bound requires preserving its induction value in a form the verifier can follow. Dominance alone is too broad a reason to spill a value: a completed prefix loop's countdown is not live at a later scan's resume point. Keeping bounded work in SSA admits this shape with only the query and current string pointer saved. Live string bounds/lifetime, object authority, legal runtime resumption and whole-call completion remain open; these finite comparisons are not a proof of arbitrary input completion or a WK gain.

Compressed raw: `results/proto-trackpoint-id-20261014-preflight/`, `results/proto-trackpoint-id-20261014-01/` and `results/proto-trackpoint-id-20261014-02/`. LLVM 18.1.3 and the reused diagnostic image are identified separately from WK's image in the analysis. Canonical IR/BTF/images are reused in place; no whole-image batch runs.

```sh
python3 experiments/proto/archive/loops/trackpoint-id-verified-steps/run.py --source results/proto-trackpoint-id-20261014-preflight/source.bc.gz --out results/proto-trackpoint-id-repeat
python3 experiments/proto/archive/loops/trackpoint-id-verified-steps/extract.py --raw results/proto-trackpoint-id-repeat
```
