# Native loop placement — retained report

Commands retain their original repository working-directory context.

## Original README

# Native loop placement and backedge form

**Question.** Can native loop placement and branch form produce a substantial
cycle difference with the same array, arithmetic and iteration count?

**Setup.** A follow-up to [resident JIT loads](../../experiments/proto/archive/performance/jit-load-placement/analysis.md).
Fixed native assembly fills a 128-byte task-stack array and folds it with
`sum = sum * 33 ^ word`, 16 iterations each. Its arithmetic/address operations
follow the earlier synthetic BPF loops. The fold backedge is either `jne`
backward, or `je` to the exit followed by `jmp` backward. Sixteen fold offsets
(0, 4, …, 60 modulo 64) give 32 functions. Fill loops stay aligned to 64;
forward jumps skip all placement padding. No BPF/JIT text is executed or edited.

The C++ harness uses one batch function and a uniform native indirect call
for every variant; scratch addresses follow the same task-stack call path.
It checks 1,024 varied unsigned inputs per function, including overflow, and
warms each variant once before measurement. Each of 101 rounds rotates the
phase visited first and alternates the two forms. Each timed batch calls the
function 4,096 times on input 255; every sum is checked. Hardware task cycles
include user/kernel execution, exclude the hypervisor and subtract an empty
measurement bracket. Paired differences cancel the bracket. TSC ticks remain
separate. These totals include the common native call and batch-loop costs.

Clang/LLVM 18.1.3 assembles and links the static native executable. Both runs
use real one-vCPU KVM, `-cpu host`, 2 GiB, canonical stock Linux 7.1.8 #10
(source `2d3e88d9f`, image read in place), AMD EPYC 7R12 host.

**Result (2026-10-10).** Both runs matched 32,768 individual input comparisons
and 3,232 timed batch sums each. The corrected local-target run used two-byte
branches, with fold text lengths 36/38 bytes. Actual addresses confirmed all
requested phases. Cycles per call; parentheses give the middle half of the
101 paired samples. Positive extra cost means the two-branch form was slower.

| Fold offset modulo 64 | One backward branch | Exit plus backward branch | Paired extra cycles (middle half) |
|---|---:|---:|---:|
| 0 | 69.205 | 70.276 | +1.343 (+0.639 to +3.315) |
| 4 | 69.472 | 70.376 | +1.279 (-0.107 to +5.563) |
| 8 | 69.506 | 70.604 | +1.330 (+0.438 to +6.237) |
| 12 | 69.290 | 70.250 | +1.413 (+0.634 to +2.258) |
| 16 | 69.452 | 70.334 | +1.139 (+0.504 to +2.010) |
| 20 | 69.419 | 70.313 | +1.130 (-1.183 to +1.911) |
| 24 | 69.044 | 70.324 | +1.425 (+0.560 to +4.374) |
| 28 | 69.473 | 75.121 | +5.772 (+4.999 to +6.371) |
| 32 | 69.565 | 70.309 | +1.196 (+0.106 to +1.905) |
| 36 | 69.513 | 70.466 | +1.238 (+0.525 to +5.743) |
| 40 | 72.226 | 70.482 | -1.082 (-6.761 to +1.429) |
| 44 | 71.054 | 72.183 | +0.609 (-0.651 to +5.318) |
| 48 | 68.744 | 70.345 | +1.709 (+1.125 to +4.142) |
| 52 | 70.233 | 70.503 | +1.228 (-0.510 to +3.102) |
| 56 | 76.620 | 74.101 | -0.320 (-13.463 to +5.147) |
| 60 | 74.916 | 81.961 | +5.211 (+0.362 to +14.733) |

One-branch medians spanned 68.744–76.620 cycles; two-branch medians spanned
70.250–81.961. At offset 28, the extra jump begins at the next 64-byte boundary
and the paired extra cost is +5.772 (4.999–6.371). Several other paired ranges
cross zero; neither a universal extra-branch price nor a best alignment follows.

**What it teaches.** Native placement/branch form affects this loop control,
but it does not isolate the mechanism behind the previous 28.712-cycle BPF
spread. Native task storage, call context, memory-instruction encodings and
measurement windows differ from BPF. Full function addresses also change with
phase; host scheduling/frequency and predictor interference are uncontrolled.
These native timings cannot be subtracted from the earlier BPF timings.

There was a concrete assembler trap. Initial branches named exported loop
labels: LLVM emitted `R_X86_64_PLT32` relocations and retained six-byte conditional
and five-byte unconditional branches after static linking. Fold lengths were
40/45 bytes, despite nearby targets. Local `.L` targets produced the intended
short encodings; exported aliases still report addresses. The initial run and
its wider/noisier timing ranges remain retained. It is a separate guest, so
the two runs do not isolate the cycle cost of branch width.

**Raw paths.** `results/proto-native-loop-placement-short-20261010/` and
`results/proto-native-loop-placement-20261010/` (about 3.6 MiB combined, compressed):
KVM serial with CPU identity, 6,464 timing samples, summaries, assembler source,
object relocation disassembly, linked executable and actual per-function
addresses/disassembly. No canonical inputs were copied.

```sh
python3 experiments/proto/archive/loops/native-loop-placement/run.py --out results/proto-native-loop-placement-NEW
# Reproduce the initial exported-target branch form:
python3 experiments/proto/archive/loops/native-loop-placement/run.py --global-targets --out results/proto-native-loop-placement-global-NEW
```

Next question: with branch form fixed, does changing only the native scratch
array's offset show a stable placement effect?
