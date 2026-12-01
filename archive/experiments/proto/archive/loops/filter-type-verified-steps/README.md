# Preserve prioritized trace-type parsing across string searches

Question: can `filter_assign_type` retain its pending substring/comparison state and earlier classification decisions across independently verified steps? WK `wk-20261013T221458Z` lists **841 overlapping BusyBox closures**, `verifier_limit`, and caller state **`not_checked`**. That is a recorded blocker, not a completed own-body rejection of this caller. No earlier prototype README measures it. The scoped unsplit/transformed comparison below measures the actual caller with its helpers inlined.

Setup: canonical five-body closure: classifier, `strstr`, `memcmp`, `strchr`, `strcmp`. `strlen` is already inside `strstr`; initial six-name extraction drops its unused standalone body. C++ LLVM code inlines 15 actual call sites and cuts 33 back edges. Six original literals are relocated, unchanged including NULs, into private input storage in both native and BPF forms. [literals.csv](literals.csv) records actual globals/bytes/offsets: `__data_loc` 512, `cpumask_t` 576, `__rel_loc` 640, `char *` 704, `char` 768, `const char *` 832. They stay unchanged throughout each source call. Native retains the original bodies and direct helper calls; internal helper renaming avoids libc collisions. There is no assembly lowering, new KOperation, native-set entry, verifier change, budget change or product edit.

Separate KVM guests execute the original native code and stock-verified, JIT-compiled BPF. An observed native clone agrees with original results and complete input bytes, and supplies ordered source read/back-edge events. BPF substitutes checked private readers at those source read points. These events are not a CPU-instruction trace. The private memory contract supplies no live typed-object admission or original WK admission credit.

Result: **212 native originals / 424 compiled comparisons, zero errors**. Unsplit rejects at 8,193 jumps after 98,315 processed instructions. Step/group objects admit at **2,109 / 2,177 processed instructions**, with the 1,000,000 limit unchanged. The verifier independently checks `filter_type_step` and, for the group, `parser_group_16`. Counts include readers/entry. All **761,294 source reads** across both forms match, with zero source writes. Native has 192,161 actual back edges, exactly matching single-step pending returns. Group pending returns total 11,918; maxima are 6,183 / 386. Six word-loop cuts have zero dynamic edges; the other 27 are exercised.

Exact transformation for workstream U:

1. Capture the type pointer once in word 6 from argument word 0. Words 1–3 are unused, 4 is phase, 5 is the source classification. Preserve the original priority: data marker plus `char` → 2, otherwise data marker plus `cpumask_t` → 6; relative marker plus `char` → 3; bracket plus `char` → 1; exact `char *` or `const char *` → 4; otherwise 0. Source searches use the entire type string. A pending return does not turn an earlier false test into a new search.
2. Each substring call has five loop cuts. The table names every copied edge. `S` expands to `linux_filter_strstr.bb.` and `M` to `linux_filter_memcmp.bb.`; “self” means that exact block is both latch and header. Finish source reads, updates and PHI stores on the taken edge, set its phase and return pending (0). The diagnostic `source.edge.<phase>` marker precedes the cut. Resume at the named header, preserving the suspended search and caller.

| Search / phases | Literal length | Type length | Candidate window | Equal words | Byte comparison |
|---|---|---|---|---|---|
| data marker / 1–5 | `S1.i73` self | `S3.i75` self | `S6.i78` → `S5.i77` | `M2.i88` → `M1.i87` | `M6.i86` → `M5.i85` |
| char after data / 6–10 | `S1.i56` self | `S3.i58` self | `S6.i61` → `S5.i60` | `M2.i71` → `M1.i70` | `M6.i69` → `M5.i68` |
| CPU mask after data / 11–15 | `S1.i39` self | `S3.i41` self | `S6.i44` → `S5.i43` | `M2.i54` → `M1.i53` | `M6.i52` → `M5.i51` |
| relative marker / 16–20 | `S1.i22` self | `S3.i24` self | `S6.i27` → `S5.i26` | `M2.i37` → `M1.i36` | `M6.i35` → `M5.i34` |
| char after relative / 21–25 | `S1.i5` self | `S3.i7` self | `S6.i10` → `S5.i9` | `M2.i20` → `M1.i19` | `M6.i18` → `M5.i17` |
| char after bracket / 27–31 | `S1.i` self | `S3.i` self | `S6.i` → `S5.i` | `M2.i` → `M1.i` | `M6.i` → `M5.i` |

3. Save the state below for each search. All indices are 64-bit record words. Besides these PHIs, the conservative record keeps cross-block source values and duplicate reloads; [saved-state.csv](saved-state.csv) gives every actual definition and [boundaries.csv](boundaries.csv) gives each header's complete record reads.

| Search | Captured needle length | Literal/type length cursors | Remaining haystack / window | Word type/literal/count | Byte count/type/literal |
|---|---|---|---|---|---|
| data | 9 | 109 / 110 | 111 / 112 | 113 / 114 / 115 | 122 / 123 / 124 |
| char after data | 24 | 126 / 127 | 128 / 129 | 130 / 131 / 132 | 139 / 140 / 141 |
| CPU mask | 39 | 143 / 144 | 145 / 146 | 147 / 148 / 149 | 156 / 157 / 158 |
| relative | 54 | 160 / 161 | 162 / 163 | 164 / 165 / 166 | 173 / 174 / 175 |
| char after relative | 69 | 177 / 178 | 179 / 180 | 181 / 182 / 183 | 190 / 191 / 192 |
| char after bracket | 87 | 197 / 198 | 199 / 200 | 201 / 202 / 203 | 210 / 211 / 212 |

4. Length cuts follow a non-NUL byte read and cursor advance. Resume the next byte, keeping the original type pointer/literal base for the final pointer difference. The candidate-window cut follows a complete failed comparison, decrement of remaining haystack length and one-byte window advance, only when another window can fit the needle. Preserve captured needle length and that window across inner comparison cuts. Never restart length scans or move the window merely because a comparison returned pending.
5. A word-comparison cut follows equal unaligned eight-byte reads, eight-byte cursor advances and count decrement, only if more than seven bytes remain. Unequal words fall into the byte comparison **at the same current pointers/count**, not after eight-byte advancement. Equal words enter the byte tail with advanced pointers/count. Byte cuts follow equal byte reads, one-byte advances and decrement, only if bytes remain. Resume that next pair. The source performs 458 equal-word prefixes and 53,714 unequal-word fallbacks in native cases; the report checks their exact read order. All literals are at most ten bytes, so phases 4/9/14/19/24/30 cannot take another-word back edge in these valid calls. Those emitted phases are independently verified, but have no dynamic back-edge coverage.
6. Phase **26** cuts `linux_filter_strchr.bb.2.i` → `linux_filter_strchr.bb.1.i`. It carries cursor **195** and the **already-read byte 194**. The latch advances, reads the next byte and compares it with `[`. If not `[`, it cuts even when that byte is NUL. Resume the header's NUL test using the saved byte; do not read it again. The first host report placed the marker before this prefetch and failed after both guests passed. Its script/assertion remain in raw; correcting the report uses the same executable/guest outputs.
7. Phases **32/33** cut `linux_filter_strcmp.bb.3.i3` → `.bb.1.i1`, and `.bb.3.i` → `.bb.1.i`, respectively. Save type/literal cursors **214/215** and **216/217**. Cut after equal non-NUL bytes and both pointer advances; resume the next pair. Preserve NUL completion and unequal-byte exits. No suffix, whitespace or extra pointer character is accepted by the exact tests.
8. Completion stores the source enum in word 5, phase **34**, and returns complete (1). Completed re-entry is effect-free; phase 99 and NULL state return invalid (2) without effects. The group performs at most 16 ordinary calls to the same independently verified step. There is no total source string-iteration cap.

Conservative state is **284 words / 2,272 bytes, 278 spills**, without private arrays. The fixture reserves 16 KB of frame storage; only 2,272 bytes carry state. Tests comprise 32 type strings with 0/1/7/31/127/255 bytes of padding on both sides, plus 20 repeated near-match strings. They cover overlapping markers, priority, bracket scans, all six returned classes, exact pointer types, empty input, high-bit bytes and word/byte tails. Class counts are 0:106, 1:41, 2:23, 3:17, 4:2, 6:23. Every pending trace/input prefix and final byte matches; the result sentinel stays unchanged until completion. The independent report reconstructs the complete read/edge order, including literal scans and the prefetched bracket byte.

What it teaches: keep the caller's selected search, captured lengths and candidate window through nested comparisons; preserve word-to-byte fallback and prefetched PHIs. Phase dispatch retains earlier decisions without replaying their reads. Live pointer ownership/lifetime, literal storage, legal resumption, concurrency and whole-call completion remain open. The 65,536-call controller guard reports failure on exhaustion, never source completion.

All attempts are retained and explained in [analysis](analysis.md) / [attempts.csv](attempts.csv): compressed `results/proto-filter-type-20261014-preflight/`; `-01/` host refusal for an unused controller helper, no guest; `-02/` native-only observation overflow; `-03/` complete native/BPF pair and initial/repaired report. The overflow drops 771 events from one 17,155-event case in a 16,384-event buffer. Final diagnostic capacity is 20,000. That changes observation storage, not source completion or verifier limits, and is not an identical-object comparison. Canonical IR/BTF/images are reused in place; no whole-image batch runs.

```sh
python3 experiments/proto/archive/loops/filter-type-verified-steps/run.py --source results/proto-filter-type-20261014-preflight/clean.bc.gz --out results/proto-filter-type-repeat
python3 experiments/proto/archive/loops/filter-type-verified-steps/extract.py --raw results/proto-filter-type-repeat
```
