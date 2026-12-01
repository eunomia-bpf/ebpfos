# ACPI global-lock flag update across verified retries

Question: can `__acpi_acquire_global_lock` become separately verified steps while preserving its conditional flag update and returning the decision from the successful attempt? Completed WK `wk-20261013T221458Z` records `loop_bound` on **841 overlapping BusyBox closures**. Current STATUS/scoped failures and all 612 prior prototype READMEs were checked first; this function was unmeasured. The overlap is selection evidence, with zero original admission credit.

Setup: the actual canonical Linux body, transformed in C++ by the existing generic back-edge cut. Existing MC lowering supplies both four-byte LOCK CMPXCHG sites as system-scope sequentially consistent LLVM atomics. The configured IR has a peeled first attempt and a retry loop. No helper, native-set entry, KOperation, verifier rule or budget is added. C++ uses the libbpf C API; Python runs commands and extracts reports.

Separate KVM guests run the original native body and BPF. The original retains its volatile i32 read and both actual LOCK CMPXCHG32 instructions; assembler labels add no instructions. A C++ parent uses `ptrace` to stage four-byte writes immediately before selected original exchanges, preserving the neighboring four bytes in the ptrace word. An observed native clone retains the exchanges and agrees with the original's return and every input byte; its ordered events supply the separate BPF guest's oracle. BPF uses checked private addresses and a separately checked u32-index accessor emitting stock `cmpxchg32_32`. This measures deterministic staged interference on private memory, not live firmware access or simultaneous SMP execution.

Result: **864 original calls / 1,728 compiled comparisons, zero errors**. Both compiled forms match 1,728 volatile reads, 18,432 atomic attempts, 16,704 staged external writes, 1,728 successful source writes and all 90,720 ordered events. Every pending/final input byte agrees. **432 originals / 864 compiled calls return a different acquisition decision from the initial sample**, demonstrating why the winning expected word must supply the result. Uncut verification rejects at `infinite loop detected at insn 48`, after 102 processed instructions. Step/group independently admit at **547 / 613 processed instructions**, unchanged limit 1,000,000; 375/438 BPF slots and 1,850/2,135 JIT bytes. One cut produces **13 words / 104 bytes**, seven spills. Native executes 7,632 back edges, matching single-step pending returns; grouped pending returns total 288, with maximum pending counts 30/1.

Exact transformation for workstream U:

1. Capture the aligned four-byte lock address once. `__acpi_acquire_global_lock.bb.0` performs the source's **one volatile i32 read** and first exchange. For expected word `old`, calculate `val = (old >> 1) & 1` and `new = (old & ~3u) + 2 + val` with **32-bit arithmetic**. This clears the old pending bit, sets owned, and sets pending iff the previous owned bit was set; bits 2–31 remain unchanged. The optimizer expresses the addition as disjoint ORs. Preserve the source atomic scope, ordering and compiler barriers supplied by existing lowering.
2. Leave that peeled first exchange outside the cut. Success goes directly to `bb.2`, with its own `val`. Failure places its returned old word in retry PHI word **11** from word **8**, then enters `bb.1` in the same step. It does not reread the initial volatile word. The first entry can execute two attempts before returning pending.
3. At `bb.1`, use the retry PHI as expected, recompute `val` and `new`, and attempt the second source exchange site. Success selects this attempt's `val` for the exit PHI. Cut only the failed-exchange self-edge **`__acpi_acquire_global_lock.bb.1` → `bb.1`**. `source.edge.1` marks the edge after the failure test and retained trailing compiler barrier. Copy word **10 → 11**, truncating/zero-extending the returned i32 pattern, **before** phase 1 and pending return (0). Do not save a previous desired word as the next expected word. [boundaries.csv](boundaries.csv) records the exact edge and header loads.

| Word | Saved value |
|---:|---|
| 0 | Lock argument |
| 1–3 | Unused |
| 4 | Phase: 0 initial, 1 retry, 2 complete |
| 5 | Completed i32 result as a zero-extended bit pattern; sentinel until completion |
| 6 | Captured lock address |
| 7 | Initial attempt's `val`, 0 or 1 |
| 8 | First exchange's returned old word, zero-extended i32 |
| 9 | Retry attempt's `val`, recomputed from word 11 |
| 10 | Retry exchange's returned old word, zero-extended i32 |
| 11 | Retry expected-word PHI: word 8 on first entry, word 10 after a cut |
| 12 | Exit `val` PHI: word 7 from the first attempt, word 9 from a retry |

4. Resume directly at `bb.1`, loading expected word **11** and address **6**. Recompute word 9 and the desired flags from that expected value; attempt the same **four-byte** exchange. Neither the initial read nor the peeled exchange repeats. The private cases include address offset 4, which has four-byte but not eight-byte alignment; widening the operation would also corrupt neighboring bytes. [saved-state.csv](saved-state.csv) and [source-values.csv](source-values.csv) map all stored definitions and original PHIs. There is no saved array.
5. On success, `bb.2` reads word **12** and returns `val - 1` as the original i32: **−1** when previously unowned, **0** when already owned. The diagnostic record represents −1 as `0xffffffff`; it does not change the source return width. Word 12 may contain a failed attempt's decision while pending, but resumption recomputes and replaces it before a successful exit. Do not derive the result from initial word 7, the desired word (owned is always set), or a new memory read.
6. Completion stores word 5, sets phase 2 and returns complete (1). Pending preserves the result sentinel. Done re-entry is effect-free; phase 99 returns invalid (2) without source work. The IR also rejects NULL state before dispatch. The 16-call group invokes the same independently verified step and imposes no total retry cap. The controller's 65,536-entry diagnostic guard fails if exhausted. For **F** planned failures, the peeled layout executes **max(F−1, 0)** back edges: a single failure reaches a successful first retry without crossing the cut.

Cases cross 16 initial words (0–7, `0x7ffffffc`–`0x7fffffff`, `0xfffffffc`–`0xffffffff`), 0/1/2/7/17/31 planned failures, three interference schedules and three addresses (0/4/128). Schedules cycle low flag bits while retaining upper bits, alternate high-word patterns while cycling flags, or toggle owned. Every staged value differs from expected. There are 384 acquired and 480 already-owned originals, 144 first-attempt successes, 144 first-retry successes without a cut, 576 cases crossing the cut and 288 four-byte-only-aligned cases. The independent report reconstructs every read, expected/desired/observed word, source/external write and back edge. The controller compares the exact write prefix against all 1,024 input bytes after every pending/complete return, then checks the independent final model, done/invalid re-entry and result sentinel.

What it teaches: when a retry loop has a peeled first attempt, its first failure is not a back edge. Save the failed retry's observed word, recompute the conditional flag update after resumption, and retain the successful attempt's flag decision through the exit PHI. Per-program admission and finite comparisons leave live lock-object authority/lifetime, firmware memory access, simultaneous SMP ordering, runtime continuation and whole-call completion open.

Compressed raw: `results/proto-acpi-lock-20261014-preflight/` and `results/proto-acpi-lock-20261014-01/`; [analysis](analysis.md), [attempts](attempts.csv), [measurements](measurements.csv), [coverage](coverage.csv). The first build/KVM/report sequence passes. Canonical IR/BTF/images are reused in place; no whole-image batch or product change.

```sh
python3 experiments/proto/archive/loops/acpi-lock-verified-steps/run.py --source results/proto-acpi-lock-20261014-preflight/source.bc.gz --out results/proto-acpi-lock-repeat
python3 experiments/proto/archive/loops/acpi-lock-verified-steps/extract.py --raw results/proto-acpi-lock-repeat
```
