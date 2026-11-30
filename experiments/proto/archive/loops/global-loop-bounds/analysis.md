# Caller loop bounds across a global BPF call

Six fixtures: LLVM 18.1.3/O2/BPF v3; canonical stock Linux 7.1.8 #10
(`2d3e88d9f`), one-vCPU KVM/4 GiB. Noinline callee repeats unsigned
`x = x * 1664525 + 1013904223`, `n` times, unrolling disabled. Caller passes
`data.count & 63` or constant 63; callee global/static. Two globals bound their
own source: return seed if `n > 63`, or use `n & 63`. Ordinary program BTF;
one raw `sys_enter` entry filtered to `getpid`; no BTF fallback/verifier change.

Global/static masked callees have identical eight-slot loop bytes. LLVM
specializes static constant to fixed countdown, removing count parameter;
global retains both scalars. Masked pair better isolates verification boundary.

**Result:** four loaded objects match 2,048 native C++ cases each: 8,192 total.
Counts 0–63 and large raw values covering those low bits, crossed with sixteen
seeds including wraparound; count/seed unchanged. Rejected objects never executed.

| Callee / caller count | Emitted slots, object / callee | Stock verdict | Processed instructions | Total / peak states | Native matches |
|---|---:|---|---:|---:|---:|
| Global / masked | 19 / 8 | Reject, instruction-work limit | 1,000,001 | 10,003 / 10,003 | 0 |
| Static / masked | 19 / 8 | Load | 336 | 8 / 8 | 2,048 |
| Global / constant 63 | 18 / 8 | Reject, instruction-work limit | 1,000,001 | 10,003 / 10,003 | 0 |
| Static / constant 63 | 17 / 8 | Load, LLVM specialization | 327 | 9 / 9 | 2,048 |
| Global, own source guard / masked | 20 / 9 | Load, named global safe | 332 | 7 / 7 | 2,048 |
| Global, own source mask / masked | 20 / 9 | Load, named global safe | 332 | 6 / 6 | 2,048 |

Accepted translated/emitted counts equal; JIT sizes 121/113/127/125 bytes in
table order. Maximum states/instruction: 4 both rejects/static constant,
3 other accepted cases.

Initial level-one logs filled both rejects' 32 MiB buffers: `load_rc=-28`
(`ENOSPC`), tails retained 1,000,001-instruction limit. Only these two reloaded
in a second stock KVM guest: identical object bytes, `BPF_LOG_STATS` (level 4),
1 MiB log. Both returned `-7` (`E2BIG`), explicitly same processed count/states.
Original buffer failures retained; logging changed, program/verifier budgets unchanged.

**Finding/open:** ordinary scalar global prototypes carry neither caller bound
into independent loop verification. Identical loops pass in static caller
context; source-bounded globals pass. Guard/mask controls differ for out-of-range
callee inputs: inserting them into arbitrary Linux changes semantics. Zero
kernel admissions, no scalar-range contract/product lowering/WK fix proposed.
[Lesson](../../../../../archive/lessons/px2-global-loop-caller-bounds.md).
Next: proof-work growth for repeated static bounded calls versus one independently
bounded global callee?

[Compressed raw](../../../../../results/proto-global-loop-bounds-20261010) (~8.3 MiB):
exact sources, optimized IR, objects/symbols/disassembly, loader builds, both
KVM serial/archive sets, original/statistics verifier logs, every native comparison,
summaries. Canonical image/library read in place; no IR/BTF/image copy or batch.
[Full report/reproduction](../../../../../archive/history/2026-10-10-proto-global-loop-bounds-rounds.md).
[Preservation audit](../../../../../results/docs-cleanup-global-loop-bounds-20261010.tar.gz).
