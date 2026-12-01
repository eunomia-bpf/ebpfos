# Period-counter retries with the entry period preserved

Question: can a back-edge cut make `perf_swevent_set_period` check while preserving the entry period, the once-only period update, and the zero result when a failed exchange observes a negative counter?

WK `221458Z` reports `verifier_limit` on 841 overlapping BusyBox recorded-graph closures; `184705Z`'s BusyBox worklist also lists this body. These are shared closure counts, not 841 direct executions. The current STATUS blockers/next layer and 626 existing prototype READMEs were checked first. No README had measured this question. The earlier extraction stopped before KVM because its module lacked an existing operation descriptor; this experiment resolves the descriptor against an already built image. Memory-copy routines are excluded.

The answer is **yes for the complete body over private event storage**: 1,332 original-native calls and 2,664 compiled comparisons match with zero errors. Each compiled form matches all 73,638 native events and all 512 input words per case. Independent extraction checks every one of 9,450 pending records. Live perf ownership, scheduling and simultaneous writers remain outside this experiment; WK admission credit is zero.

| Form | Load | Verifier instructions processed | BPF slots | JIT bytes | Comparisons |
|---|---|---:|---:|---:|---:|
| Uncut fixture | infinite loop at instruction 41 | 81 | — | — | 0 |
| One step per entry | admitted | 618 | 415 | 2,221 | 1,332 |
| Up to sixteen steps per entry | admitted | 650 | 478 | 2,499 | 1,332 |

The instruction limit stays 1,000,000. Historical WK's complexity failure and this fixture's earlier loop refusal have different contexts; the table is a same-image fixture comparison, not an isolated WK gain. Work counts measure verification, not running speed.

## Setup

The canonical `perf_swevent_set_period` body has four blocks and one retry loop. Its `struct perf_event` is 1,304 bytes, with `sample_period`, `last_period` and `period_left` at bytes 520, 528 and 536. Fixtures place the record at offsets 0, 1,344 or 2,688 in 4,096 private input bytes. Every other input word is poisoned and compared unchanged.

The source reads the **old** `last_period` into `P`, reads `sample_period` into `S`, writes `S` to `last_period`, then reads the volatile counter. For a nonnegative expected counter `E`, it computes `N = ((E + P) mod 2^64) / P` and `D = E - N*P` modulo 2^64. An actual unlocked compare-exchange attempts `E -> D`. Success returns `N`; a failed exchange supplies the next `E`. Initial or returned negative counters return zero. Do not replace the arithmetic with a mathematical ceiling or assume the addition cannot wrap. The 36 zero-period cases have an initial negative counter and never divide; all dividing cases have `P != 0`.

C++ `shape.cpp` performs the LLVM transformation, using the existing generic cut in `integer-parser-verified-steps/shape.cpp`. The existing MC pass emits `local_cmpxchg64` after the existing binding pass resolves image BTF ID 31730. The prototype clones that already emitted call unchanged into the checked word accessor: pointer, desired, expected; returned old value. It preserves its payload, memory-span metadata, barriers and exact opcode. It creates no operation or native entry and does not substitute a locked instruction or a load/store emulation. `reader.bpf.c` is experiment-only private storage/event plumbing; product code is untouched.

Both guests reuse `.build/wk-typed-store-20261014T092314Z/image/arch/x86/boot/bzImage`, SHA-256 `2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`, Linux 7.1.8 #6, LLVM/LLD 18.1.3. This is the current typed-pointer checker image used by WK's `093522Z` scoped run, not the historical `221458Z` image. Existing generic verifier extensions remain; this experiment changes no kernel, check or budget. Programs use the existing operation's registered sleepable syscall program type and the normal kernel JIT.

The native guest executes the original configured LLVM body with the original unlocked x86 CMPXCHG64 and real loads/stores. Its only instruction-site addition is a zero-instruction label. Ptrace stages changes at that instruction and reads the final result and all input words. A separately observed native clone retains the same actual instruction and records ordered effects. It must agree with the original before becoming the event oracle. The compiled guest runs separately and compares the admitted forms with that oracle after every return.

## Exact transformation for workstream U

The original blocks are renamed `period.bb.0` through `.3` in source order; their bodies are retained in raw `scope.ll.gz`.

1. Keep entry block `.0` once: read `P`, read `S`, store `S`, read the volatile initial counter. Its negative exit goes directly to `.3` with result zero.
2. In `.1`, compute the quotient and desired counter, perform the existing exchange, and retain the returned counter separately from the expected value. Its success exit goes to `.3` with the winning quotient.
3. In `.2`, test the **returned** counter's sign. Negative goes to `.3` with zero, discarding the failed attempt's quotient. Only a failed, nonnegative result reaches the back edge.
4. Split `.2 -> .1` as `source.edge.1`. Copy the returned counter into the header PHI's saved word **before** storing phase 1 and returning pending. This is the only cut. There are no loops inside the step.
5. Phase 1 dispatches directly to `.1`. Recompute quotient and desired using saved `P` and the copied returned counter. Do not reload either period field, repeat the entry store, reread the counter before computing, or retain the failed attempt's quotient as the final answer.
6. At `.3`, publish the actual exit PHI into result word 5, store phase 2 and return complete. Already-complete re-entry returns complete without effects; unknown phase returns invalid without effects.

The measured conservative record has **14 eight-byte words, 112 bytes, eight spills**. Physical word order follows the generic pass's SSA demotion, including values needed only at exits. `saved-state.csv` maps each definition.

| Word | Saved value |
|---|---|
| 0 | Event-address argument |
| 1–3 | Unused |
| 4 | Phase: 0 initial, 1 retry, 2 complete |
| 5 | Completed result; sentinel throughout pending |
| 6 | Captured event address |
| 7 | Entry `last_period` value `P`, immutable across retries |
| 8 | Address of `period_left` |
| 9 | Initial volatile counter |
| 10 | Quotient from the most recent attempted expected value |
| 11 | Counter returned by that exchange |
| 12 | Header counter PHI: word 9 initially, word 11 on the cut edge |
| 13 | Exit PHI: winning word 10 on success, zero on either negative exit |

On every pending return, words 11 and 12 equal the returned nonnegative counter, word 13 is zero, word 10 may contain a nonzero failed quotient, and word 5 is still the sentinel. The report reconstructs all 24 captured words, including unused zero words. The sixteen-step form is a straight-line sequence of calls to the same independently checked step, stopping on completion/invalid. It has no total retry limit. The controller's 4,096-entry diagnostic guard is never reached and supplies no source termination proof.

## Result and what it teaches

Nine periods, eight initial counter bit patterns, six failure counts (0/1/2/7/17/31), three write patterns and 36 valid zero-period early exits produce 1,332 cases. Before each planned failure, a staged writer changes the counter **and both period fields**. That makes an accidental period reload or repeated entry store observable. One pattern returns negative on the last failure; another stays near the signed-positive maximum.

The native corpus executes 10,098 exchanges and 9,126 back edges, with 28,188 staged writes, 2,034 source writes and 1,104 wrapping additions. There are 360 initial-negative exits and 270 failed-exchange negative exits. Across attempts, 8,367 failed quotients are nonzero. Both compiled forms preserve every event and input prefix; pending counts are 9,126/324, maximum 31/1. Done/invalid re-entry and pending-result checks also pass.

The transferable rule is to carry loop invariants from **before observable entry effects** and to assign the exit PHI on each actual predecessor. Cutting a retry does not license repeating initialization or publishing an unsuccessful calculation. The tested schedules are finite staged interleavings, not a proof of simultaneous SMP behavior, lifetime, arbitrary native pointers or live perf replacement. Runtime ownership and eventual retry scheduling remain open. Private addresses in this record are scalar offsets resolved only by checked accessors; they are not a product pointer-storage solution.

[Analysis](analysis.md), [measurements](measurements.csv), [cases](cases.csv), [native originals](native.csv), [coverage](coverage.csv), [cut](boundaries.csv), [saved state](saved-state.csv), [priority](priority.csv), [attempts](attempts.csv), [context](context.csv).

Raw evidence: `results/proto-perf-period-20261014-preflight/`, `results/proto-perf-period-binding-20261014-preflight/`, and `results/proto-perf-period-20261014-01/` through `-04/`. The first three numbered attempts fail on the host before any guest; `-04` contains the successful separate KVM pair. Canonical IR, BTF and images are read in place; selected bodies, tools, logs, objects and output are compressed. No whole-image batch runs.

To repeat with the retained selected source and existing image/plugins:

```sh
python3 experiments/proto/archive/loops/perf-period-verified-steps/run.py --out results/proto-perf-period-repeat
python3 experiments/proto/archive/loops/perf-period-verified-steps/extract.py --raw results/proto-perf-period-repeat
```

`run.py --source-canonical` can instead extract this one member from canonical IR in place; it is an orchestration option, not another measured run.
