# Kobject reference acquisition with saved zero and saturation decisions

Question: can `kobject_get_unless_zero` become separately verified steps while preserving a failed 32-bit exchange's returned count, zero exit, saturating store and object-or-NULL result? Completed WK `wk-20261013T221458Z` records `loop_bound` on **842 overlapping BusyBox closures**. Current scoped blockers and all 610 prior prototype READMEs were checked first; none measured this function. The count is recorded-graph selection evidence, with zero original admission credit.

Setup: one actual canonical Linux body, transformed in C++ by the existing generic back-edge cut. Existing MC lowering supplies its aligned 32-bit LOCK CMPXCHG as a system-scope sequentially consistent LLVM atomic. The source's saturation helper is **already inlined to a volatile four-byte store** in this configured IR; no warning call remains. All actual source branches are retained and exercised. No helper body, native-set entry, KOperation, verifier rule or budget is added.

Separate KVM guests run original native Linux code and BPF. The original retains its volatile read, actual LOCK CMPXCHG32 and volatile saturation store. One assembler label adds no instruction. A C++ parent uses `ptrace` to apply planned four-byte count writes just before selected original exchanges, retaining the neighboring four bytes in the ptrace word. An observed native clone retains the original instructions and agrees with the original's return and every input byte; its ordered events supply the separate BPF guest's oracle. This measures deterministic staged interference, not simultaneous SMP execution. BPF uses checked private addresses and a separately checked u32-index accessor emitting stock `cmpxchg32_32`.

Result: **504 original calls / 1,008 compiled comparisons, zero errors**. Both compiled forms match 972 volatile reads, 8,976 atomic attempts, 8,352 staged external writes, 840 source writes (including **216 saturation stores**) and every pending/final input byte. All neighboring object bytes stay unchanged. In **120 originals / 240 compiled calls**, a failed exchange observes zero and returns NULL with no source write. Uncut verification rejects at `infinite loop detected at insn 26`, after 50 processed instructions. The step/group independently admit at **777 / 832 processed instructions**, unchanged limit 1,000,000; 498/561 BPF slots, 2,497/2,782 JIT bytes. One cut produces **15 words / 120 bytes**, nine spills. Native executes 4,056 back edges, exactly the single-step pending count; grouped pending returns total 144. Maximum pending counts are 31/1.

Exact transformation for workstream U:

1. Capture the kobject argument once. This consumed layout has a 64-byte object, its four-byte reference count at byte **56** (field 6), and neighboring flags at byte 60. Derive production fields and extents from IR/BTF; the private scalar fixture grants no live kobject authority. NULL returns immediately without any source access. A non-NULL argument performs the source's **one volatile i32 count read**. Initial zero bypasses the exchange and returns NULL.
2. At `kobject_get_unless_zero.bb.2`, retain the expected count as **i32**. Compute `old + 1` with the original 32-bit arithmetic and attempt the same four-byte exchange. Preserve its returned old word and success decision. Success enters the source exit join with the winning expected count. Failure enters `bb.3`, tests the returned count against zero and exits with count zero when it observes zero; that exit performs neither another exchange nor saturation.
3. Cut **`kobject_get_unless_zero.bb.3` → `bb.2`**, only on the failed-exchange branch whose newly returned count is nonzero. `source.edge.1` marks the edge after that test. Copy word **9 → 11**, retaining the 32-bit bit pattern through truncation/zero extension, **before** phase 1 and pending return (0). Do not cut the zero-observation exit or restart the initial count read. [boundaries.csv](boundaries.csv) records the edge and all header loads.

| Word | Saved value |
|---:|---|
| 0 | Kobject argument |
| 1–3 | Unused |
| 4 | Phase: 0 initial, 1 retry, 2 complete |
| 5 | Completed object pointer or NULL; sentinel until completion |
| 6 | Captured kobject pointer |
| 7 | Address of the four-byte reference count |
| 8 | Initial volatile count, stored as its zero-extended i32 bit pattern |
| 9 | Latest returned old count from compare-exchange, same representation |
| 10 | Selected object-or-NULL pointer |
| 11 | Retry expected-count PHI: word 8 initially, word 9 after a cut |
| 12 | Exit-count PHI: winning word 11 on success, zero on initial/observed-zero exits |
| 13 | Return-pointer PHI: word 10 on non-NULL-object path, zero on NULL-argument path |
| 14 | Demoted reload of word 12, retained for the saturation test and object selection |

4. Resume directly at `bb.2`, loading word 11 and count address word 7. Form the next i32 increment and attempt the original exchange. Retain the actual four-byte access; widening it would overwrite neighboring flags. Keep the source barriers and atomic scope/order supplied by existing lowering. [saved-state.csv](saved-state.csv) and [source-values.csv](source-values.csv) map all stored definitions and original PHIs. There is no private array.
5. At `bb.4`, perform the source's **32-bit** test of `old | (old + 1)`. If its sign bit is set, `bb.5` stores `0xc0000000` to the same four-byte count before selecting the return. The check uses the winning expected count from word 12, not an initial sample or a failed iteration's desired count. It covers negative old counts and positive increment overflow. An old count of `0xffffffff` can exchange to zero, then saturate and still return the object: selection uses **old != 0**, not the incremented value. Already saturated counts also pass through the actual exchange and saturation store; do not replace this configured source behavior with an early saturated return.
6. In `bb.6`, select NULL iff exit count is zero, otherwise the original captured object. `bb.7` completes the pointer PHI, stores it in word 5, sets phase 2 and returns complete (1). Pending leaves word 5 unchanged. Done re-entry changes nothing; phase 99 and NULL state return invalid (2) without source work. The 16-call group repeatedly calls the same independently checked step; it adds no total source-retry cap. The controller's 65,536-entry diagnostic guard fails if exhausted.

Cases cross nine initial raw counts (0, 1, 2, `0x3fffffff`, `0x7ffffffe`, `0x7fffffff`, `0x80000000`, `0xc0000000`, `0xffffffff`), 0/1/2/7/17/31 planned failures, three schedules and three object locations (0/128/256). Schedules use successive positive counts, zero on the last failed exchange, or alternating sign/bit-8 changes. Eighteen NULL-argument plans bypass their schedules entirely. There are 54 initial-zero cases, 108 saturation cases, 54 all-ones cases and 336 cases crossing the cut. Every planned write differs from the expected count. The independent report reconstructs every read, expected/desired/observed word, successful source write, saturation store and back edge. The controller compares the exact write prefix against all 1,024 input bytes after each pending/complete return and checks independent final memory and the result sentinel.

What it teaches: the failed exchange's returned i32 count is both the next expected value and a possible NULL exit. Save it only after the source nonzero test, preserve the original width, and retain the winning old value for later signed saturation and pointer selection. Per-program admission and finite staged comparisons leave live object lifetime, reference ownership, simultaneous SMP ordering, runtime resumption and whole-call completion open. No warning-output behavior from another kernel configuration is claimed.

Compressed raw: `results/proto-perf-period-20261014-preflight/`, `results/proto-kobject-get-20261014-preflight/` and `results/proto-kobject-get-20261014-01/`; [analysis](analysis.md), [attempts](attempts.csv), [measurements](measurements.csv), [coverage](coverage.csv). The period preflight stops at an absent existing local-exchange binding; no low-level replacement was built. The first KVM pair passes. The report initially failed because default LLVM 18 disassembly printed `<unknown>` for the v3 32-bit atomic; `--mcpu=v3` names the same unchanged bytes correctly. Both dumps and the initial report are retained; no execution rerun was needed. Canonical IR/BTF/images are reused in place; no whole-image batch.

```sh
python3 experiments/proto/archive/loops/kobject-get-verified-steps/run.py --source results/proto-kobject-get-20261014-preflight/source.bc.gz --out results/proto-kobject-get-repeat
python3 experiments/proto/archive/loops/kobject-get-verified-steps/extract.py --raw results/proto-kobject-get-repeat
```
