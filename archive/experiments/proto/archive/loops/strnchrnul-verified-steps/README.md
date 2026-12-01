# Counted string search with exact pointer exits

Question: can `strnchrnul` become separately verified steps while preserving its full-width count and all three pointer exits: a target byte, a NUL byte, or the first byte beyond an exhausted count? The retained measurement is from October 13; this publication audits it without repeating a guest run. All **620 published prototype READMEs** were checked first; this measured question had no README or analysis yet.

Selection: WK `wk-20261013T025513Z` records `verifier_limit` on **843 overlapping BusyBox paths**. The frozen selection also records 1,089 native trace events for `kmem_cache_alloc_noprof` and the recorded call path through tracefs initialization, `tracing_cpumask_write`, `bitmap_parse_user` and `bitmap_parse` to this function. These are selection facts, not an executed call chain or isolated admission gain. WK's later BusyBox worklist still lists this function with the same complexity cause on 841 paths. No original-function or closure gain is claimed.

Setup: one actual canonical Linux leaf, transformed in C++ using the existing generic back-edge cut. Its original native body runs uncut in one KVM guest; an observed native clone records byte-read addresses and values. A separate KVM guest runs stock-verified/JIT-compiled one-step and 16-call forms against those observations. Source loads bind to a separately checked private byte reader; the input itself is never written. No helper algorithm is substituted. No new KOperation, native entry, product rule, kernel/verifier change or increased budget occurs.

Result: **1,212 original native calls / 2,424 compiled comparisons, zero errors**, matching **649,048 ordered compiled byte reads**. All returns are non-NULL: count exhaustion returns the end pointer, not NULL. Uncut admission rejects at **8,193 jumps too complex**, after 61,462 processed instructions. Step/group independently admit at **132/195 processed instructions**, unchanged limit **1,000,000**; 101/164 BPF slots and 553/838 JIT bytes. One cut produces **18 words / 144 bytes**, twelve conservative spills, no remaining source loop. The 148,496-byte diagnostic map includes oversized input/trace capacity. One-step pending totals 323,328; group pending 19,992, maxima 8,191/511.

Exact transformation for workstream U:

1. Capture `(string pointer, size_t count, int target)` in words 0/1/2. In `strnchrnul.bb.0`, retain the original **64-bit** zero-count test. Zero count completes with the original string pointer and **no read**. Otherwise `bb.1` truncates the target from i32 to i8 and computes the original cached `string + count` pointer; the actual LLVM GEP has no `inbounds` flag. Initialize the loop's count/pointer PHIs from the captured inputs.
2. At `bb.2` (original block **8**), read **one byte** at the current pointer. Compare its i8 bits against zero and the saved target byte. Either match returns this current pointer without decrementing the count, advancing the pointer, or reading another byte. Target zero keeps the same NUL exit semantics.
3. On neither match, `bb.3` (original block **15**) computes remaining count minus one as **i64**, advances the pointer by one, and tests the decremented count. Zero completes using the cached end pointer; it must not read the byte at that end pointer. Cut **`strnchrnul.bb.3` → `strnchrnul.bb.2`** only when the decremented count remains nonzero. Save **word 11 → 13** and **word 12 → 14** before phase 1 and pending return (0). The generic exit-join store to word 15 also executes before the cut; it is overwritten by the appropriate source exit on later completion.

| Word | Actual saved value |
|---:|---|
| 0 | String argument |
| 1 | Full i64 count argument |
| 2 | Target argument bits; body captures its low i32 |
| 3 | Unused |
| 4 | Phase: 0 initial, 1 retry, 2 complete |
| 5 | Completed source pointer; sentinel while pending |
| 6 | Captured string pointer |
| 7 | Captured full i64 count |
| 8 | Captured i32 target bits, zero-extended |
| 9 | Target i8 bits, zero-extended |
| 10 | Original cached string + count pointer |
| 11 | Count after the most recent unmatched byte, minus one |
| 12 | Pointer after that unmatched byte, plus one |
| 13 | Remaining-count PHI: word 7 initially, word 11 on the cut edge |
| 14 | Current-pointer PHI: word 6 initially, word 12 on the cut edge |
| 15 | Exit-pointer PHI: original string / current byte / cached end, according to source edge |
| 16 | Generated reload of current-pointer word 14 for its cross-block uses |
| 17 | Generated reload of remaining-count word 13 for its cross-block uses |

4. Resume **directly at `bb.2`**. Load words 14/13 into generated words 16/17, read the next byte, and use target byte word 9. Do not repeat the initial zero-count guard or read the previous byte. Preserve count width and the original pointer arithmetic; truncating to u32 would change the measured large-count cases. [saved-values.csv](saved-values.csv), [source-values.csv](source-values.csv) and [boundaries.csv](boundaries.csv) map the actual storage and source definitions. This is the generic conservative record, not minimum storage.
5. At `bb.4`, copy exit-pointer word 15 to word 5, set phase 2 and return complete (1). Pending leaves word 5 untouched. Executed done re-entry and phase 99 change no byte; invalid returns 2. NULL-state rejection exists in IR but is not executed. The 16-call group invokes the same independently verified step; it adds no whole-search limit. The controller's 32,768-entry diagnostic guard treats exhaustion as failure, never a shortened Linux result.

Cases cover 32 ordinary counts from 0 through 8,192, starts 0/7, eight byte patterns, all 256 target-byte values, and signed/out-of-range int targets. Large-count cases use `2^32-1`, `2^32`, `2^32+1`, `2^63` and `UINT64_MAX`, with early NUL/target positions 0/1/17/129/511 inside the fixture. Eighty calls have counts above `UINT32_MAX`; 56 exercise int-to-byte conversion. These early-exit tests do not establish a readable span for the full large count or valid arbitrary pointer arithmetic. Original exits: 16 zero-count, 182 count-exhausted, 257 NUL, 22 NUL-and-target, 735 target. Placing a target just beyond the count confirms it is not read.

What it teaches: a counted scan needs both its advancing pointer and full remaining count at the cut. The found-byte exit must precede the decrement, and exhausted-count completion must return the cached end pointer without another read. A compiler's finite step size can limit verification work without imposing a total search cap. Static admission and these finite comparisons leave live typed-pointer/span contracts, runtime resumption and whole-call progress open.

Compressed raw: `results/proto-strnchrnul-20261013-preflight/` and `results/proto-strnchrnul-20261013-01/`. The publication audit reproduces every existing CSV byte-for-byte in temporary report storage, checks all measured C++/C/orchestration sources against the frozen run, reconstructs every expected input/read value independently, and checks the exact cut-edge stores. It adds [audit.csv](audit.csv); [analysis](analysis.md), [measurements](measurements.csv), [exits](exits.csv) and [context](context.csv) retain scope and identities. No guest rerun is represented as new evidence. Canonical IR/BTF/images remain in place; no whole-image batch runs.

```sh
python3 experiments/proto/archive/loops/strnchrnul-verified-steps/audit.py --raw results/proto-strnchrnul-20261013-01 --preflight results/proto-strnchrnul-20261013-preflight
# Optional reproduction in fresh output:
python3 experiments/proto/archive/loops/strnchrnul-verified-steps/run.py --out results/proto-strnchrnul-repeat
```
