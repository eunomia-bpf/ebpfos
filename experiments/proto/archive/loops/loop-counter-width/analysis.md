# Loop counter width

**No WK gain or product rule.** Eight programs: ascending `[1,3,7,15,23,31,47,63]`/reversed masks × local 32/64-bit arithmetic × static/global linkage. Eight branches select mask, mixed seed and result addition before one shared call. Arguments/result stay 64-bit; callee masks count with 63, then repeats unsigned `x = x * 1664525 + 1013904223`. Noinline, unrolling disabled. Either width represents all iterations; masks define toy semantics, not Linux work limits.

LLVM 18.1.3/O2/BPF v3, ordinary program BTF; stock Linux 7.1.8 #10, one-vCPU KVM, 4 GiB. C++ loader attaches raw sys_enter/getpid and compares native 64-bit recurrence in guest.

**Eight loads passed; 4,096 native cases each, 32,768 total.** Every object: 71 emitted/translated slots, nine-slot/two-argument callee, one shared call in optimized IR/machine code. Caller bytes match across widths before relocation; callee bytes match within linkage pairs. Narrow versions retain i32 counter in IR and 32-bit mask, zero test, initialization, increment/comparison in emitted/loaded BPF. Recurrence stays 64-bit.

| Mask assignment | Linkage | Processed instructions, either width | Total / peak states, either width | Max states/instruction | JIT bytes, 64 / 32 |
|---|---|---:|---:|---:|---:|
| Ascending | Static | 679 | 23 / 20 | 4 | 372 / 368 |
| Ascending | Global | 381 | 11 / 11 | 3 | 372 / 368 |
| Descending | Static | 668 | 20 / 18 | 4 | 372 / 368 |
| Descending | Global | 381 | 11 / 11 | 3 | 372 / 368 |

Four globals report independent recurrence success; no stock limit reached (processed limit 1,000,000). Complete level-one logs: 101 bytes/static, 169/global. Load return zero; saved errno 22 is retained from libbpf probing, not failed load. Inputs: every branch, counts 0–63/large counts with same low bits, four seeds, large selectors; fields unchanged. Cycles/load time unmeasured; bounded execution checks only.

**Open:** narrow arithmetic saves four JIT bytes, leaves proof/state/BPF-slot counts and static/global difference unchanged; no speedup established. Width/code generation and verifier cost are separate ([lesson](../../../../../archive/lessons/px2-loop-counter-width.md)). Countdown versus upward counting is measured in the [next prototype](../loop-counter-direction/analysis.md).

**Evidence:** [compressed sources, IR, objects/disassembly, commands, KVM/verifier logs, translated BPF, native outputs and audited summary](../../../../../results/proto-loop-counter-width-20261010) (~2.7 MiB). Initial host report inspected first IR definition instead of named static callee; audit.py corrects metadata from saved IR and retains original runner/summary plus final sources. Guest program/measurements unchanged. Canonical image/library read in place; no whole-image compile/load.

The runner's shared-helper import was subsequently repaired with the
[direction prototype](../loop-counter-direction/analysis.md); it could select
WK's audit module instead of the local audit. Original sources remain in
the raw directory; the repaired import was checked against this saved run.

[Full report/reproduction](../../../../../archive/history/2026-10-10-proto-loop-counter-width-rounds.md). [Preservation audit](../../../../../results/docs-cleanup-loop-counter-width-20261010.tar.gz).
