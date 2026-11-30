# Repeated bounded-loop calls and verifier work

Ten programs: static/global pairs with 1/2/8/32/128 call sites. LLVM
18.1.3/O2/BPF v3, ordinary program BTF; canonical stock Linux 7.1.8 #10
(`2d3e88d9f`), one-vCPU KVM/4 GiB. Noinline callee masks count to six bits,
repeats unsigned `x = x * 1664525 + 1013904223`; unrolling disabled.
Caller sums results for `seed + i`; Clang fully unrolls its fixed loop.
Volatile inputs retain calls. Raw `sys_enter` entries filter `getpid`.
Level-one logs: 8 MiB buffer; every log complete, under 200 bytes.

Disassembly confirms call counts, one identical nine-slot callee in all ten
objects, and identical caller bytes/pair before ELF relocations. Static/global
BTF linkage/call relocation metadata differ. Source compilation, no bytecode
rewriting/verifier change.

**Result:** ten objects load; each global independently verifies named
`recurrence`. Each matches 2,048 native C++ cases executed in KVM: **20,480
matches**. Counts 0–63/large raw values with those low bits, crossed with
sixteen seeds including unsigned wraparound; count/seed unchanged.

| Call sites | Emitted / translated slots, either linkage | Processed instructions, static / global | Total / peak states, static | Total / peak states, global | JIT bytes, either linkage |
|---:|---:|---:|---:|---:|---:|
| 1 | 19 | 338 / 330 | 7 / 7 | 6 / 6 | 121 |
| 2 | 25 | 676 / 337 | 13 / 13 | 7 / 7 | 148 |
| 8 | 61 | 2,684 / 373 | 54 / 54 | 10 / 10 | 294 |
| 32 | 205 | 10,708 / 517 | 214 / 214 | 22 / 22 | 846 |
| 128 | 781 | 42,804 / 1,093 | 854 / 854 | 70 / 70 | 3,054 |

Maximum states/instruction: 3 all globals/two smallest statics; 4 remaining
statics. Across 2/8/32/128 sites, each additional call adds exactly 334
processed instructions static, six global. At 128, static uses about 39 times
the instruction work. Neither reaches stock 1,000,000-instruction limit.
Verifier work, not execution cycles/load time; no universal growth law or
limit-crossing extrapolation.

**Finding/open:** sharing callee bytes does not share caller-context proof.
Independently bounded global verification costs less here; both linkages
execute every call with equal emitted/JIT sizes. Independent verification
needs enough callee information ([caller-bound control](../global-loop-bounds/analysis.md)).
Toy count mask defines different semantics from arbitrary Linux loops;
zero Linux admissions/product fixes.
[Lesson](../../../../../archive/lessons/px2-repeated-loop-proof-work.md).
Next: do paths to one common static call share more proof work than distinct
sites with equal input ranges?

[Compressed raw](../../../../../results/proto-repeated-loop-calls-20261010) (~2.9 MiB):
exact executed sources/runner, optimized IR, objects/symbols/disassembly, caller
byte comparisons, loader builds, KVM serial/archive, complete verifier logs,
every native comparison/summary. Canonical image/library read in place;
no IR/BTF/image copy or whole-image batch.
[Full report/reproduction](../../../../../archive/history/2026-10-10-proto-repeated-loop-calls-rounds.md).
[Preservation audit](../../../../../results/docs-cleanup-repeated-loop-calls-20261010.tar.gz).
