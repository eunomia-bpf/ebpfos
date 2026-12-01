# Latched seek position: discard failed samples and publish after validation

Question: can the `SEEK_DATA` path of `devkmsg_llseek` become separately verified steps while preserving two-copy selection, complete counter validation and the delayed user-sequence store? All 618 existing prototype READMEs were read; none measures this seek path. WK `wk-20261013T221458Z` records a `loop_bound` rejection on **one BusyBox path**. This is a **whence=3 call-site experiment**, with zero full-function admission credit. `SEEK_SET`, `SEEK_END` and other whence values are not measured.

Setup: extract the actual Linux root. C++ substitutes the known `SEEK_DATA` argument and folds the switch identically in both native and BPF preparations, before any loop transformation. Offset remains variable. Native runs that original call-site body without a loop cut; BPF runs uncut, one-step and 16-step forms. No unselected ringbuffer algorithm is replaced by a fixture function. A generic compiler applying this cut to the full root must retain its other cases and exact callees. No new KOperation, native declaration, product rule, verifier change or budget increase is introduced.

The actual file layout is 168 bytes, with `private_data` at byte 24. The source latch is 24 bytes: unsigned 32-bit counter at zero, eight-byte copies at 8/16. Fixture bindings put the file at input zero, the user's sequence at 512 and the latch at 16384. Native uses the same private bindings while retaining the original volatile loads/store and compiler barrier. A label immediately before the second counter load adds no machine instruction. A C++ parent single-steps the original with `ptrace`, verifies the destination is still untouched, and stages copy/counter changes there. A separately observed native clone agrees with original results and every input byte. BPF runs in a separate KVM guest with the same staged schedule and checked, aligned 32/64-bit map accesses. This is deterministic staged interference, not an SMP publication proof.

Result: **330 native originals / 660 compiled comparisons, zero errors**. All **2,880 original validation attempts** leave the user sequence unchanged before validation. Both compiled forms match **17,940 ordered source reads, 540 source stores, 15,660 staged external writes** and every pending/final input byte. The uncut control rejects at `infinite loop detected at insn 31`, after 54 processed instructions. Step / group independently admit at **491 / 547 processed instructions**, unchanged limit **1,000,000**. One cut produces **11 words / 88 bytes**, including five spills; no source loop remains in the step. Single-step pending equals 2,610 original back edges; group pending totals 90. Maximum pending counts are 31 / 1.

Exact transformation for workstream U:

1. Preserve the source call context and field layout. Whence is constant 3 in this experiment; it is not a newly accepted value for other calls. Phase 0 captures file/offset and loads `file->private_data` once, before the source offset test. Nonzero offset returns the original i64 `-ESPIPE` (-29), without a counter read or source store. Preserve the captured user pointer across retries rather than reloading the file field.
2. In the retry header, perform a fresh **volatile i32** counter read. Select the copy by `counter & 1`, zero-extend that index and read its i64 value. Preserve the compiler barrier, then perform the second **volatile i32** counter read. Compare the **complete 32-bit values**, not just their low bits. An odd counter is valid and selects copy 1; it does not by itself mean pending.
3. Cut only the mismatch back edge. In the full extracted root it is **`devkmsg_llseek.bb.3` → itself**; after call-site folding and relabeling it is **`devkmsg_llseek.bb.1` → itself**, instrumented as `source.edge.1` → that header. Finish the failed read attempt, leave source output untouched, set saved phase 1 and return pending (0). There is no retry PHI requiring an incoming edge copy: resumption resamples both counter and selected data.

| Word | Actual saved value |
|---:|---|
| 0 | File argument |
| 1 | Raw i64 offset argument |
| 2 | Whence argument slot, 3 in fixtures; body is already specialized |
| 3 | Unused |
| 4 | Phase: 0 initial, 1 retry, 2 complete |
| 5 | Completed raw i64 return (0 or -29); sentinel while pending |
| 6 | Captured file pointer |
| 7 | Captured offset |
| 8 | Captured `file->private_data` pointer, the destination for the final store |
| 9 | Most recently read copy value; failed samples are overwritten on resumption |
| 10 | Return-join value: -29 on entry, 0 after a successful publication |

4. Resume directly at `devkmsg_llseek.bb.1`. **Read a new counter and newly selected copy**, overwriting word 9, then validate against a new second counter read. Do not publish the saved failed sample, reuse its counter, wait merely because a counter is odd, or restart the file/offset prelude. The record is the generic conservative output, not minimum storage; [saved-state.csv](saved-state.csv) and [source-values.csv](source-values.csv) give the exact definitions.
5. On full counter equality, load captured user pointer word 8 and validated sample word 9; perform the original **single volatile i64 store** to the user's sequence. Only then set return-join word 10 to zero, copy it to word 5, mark phase 2 and return complete (1). Checked word-index accessors preserve actual 32/64-bit access widths; the diagnostic does not split the publication into byte stores. Both accessors and the step verify independently. [boundaries.csv](boundaries.csv) maps the full-root/scoped edge and resume operation.
6. Pending leaves word 5 untouched. Completed re-entry and phase 99 are executed and change no byte; invalid returns 2. NULL state rejection exists in IR but is not executed. The group makes at most 16 ordinary calls to the same checked step, with no total source retry cap. The controller's 65,536-entry diagnostic guard fails on exhaustion.

The 270 zero-offset cases cross initial counters 0/1/`0x7fffffff`/`0xfffffffe`/`0xffffffff`, 0/1/2/7/17/31 forced failures, increments 1/2/3 and three copy-value patterns (distinct values, high-bit/all-ones values, and zero/small values). Before each forced failed validation, the actor writes both next copy values, then the 32-bit counter. All staged validation counters differ from their first sample. These histories test reader semantics without claiming that every staged write is a complete Linux writer transaction. Sixty nonzero-offset controls cover ±1 and both i64 extremes. Stable odd counters complete in **27 originals / 54 compiled comparisons**; **75 originals** reject same-parity counter changes and retry; **87 originals** wrap the counter through 32 bits. Every original destination check passes. The report independently reconstructs every sample, selected index, actor write, validation, back edge and final volatile store; the controller checks the full trace/write prefix and all 32-KiB input bytes after every return.

What it teaches: a failed latch attempt contributes no publishable value. A cut after failed equality must restart the whole read attempt while retaining the original output pointer. Two-copy latches differ from readers that wait on odd sequence values: full equality validates the sample, while the low bit only selects its copy. Static step admission and these finite comparisons leave live typed-field authority/lifetime, SMP writer ordering, the other seek cases, runtime resumption and whole-call completion open. WK admission gain is zero.

Compressed raw: `results/proto-devkmsg-latch-20261014-preflight/` and `results/proto-devkmsg-latch-20261014-01/` through `-03/`, described in [analysis](analysis.md) and [attempts.csv](attempts.csv). Host C-header syntax failure, unused-global map discovery failure and an unavailable host session remain recorded. The latter resumed from frozen objects without assigning a cause. LLVM 18.1.3 and the diagnostic Linux image are recorded separately from WK's image. Canonical IR/BTF/images are reused in place; no whole-image batch runs.

```sh
python3 experiments/proto/archive/loops/devkmsg-latch-verified-steps/run.py --source results/proto-devkmsg-latch-20261014-preflight/source.bc.gz --out results/proto-devkmsg-latch-repeat
python3 experiments/proto/archive/loops/devkmsg-latch-verified-steps/extract.py --raw results/proto-devkmsg-latch-repeat
```
