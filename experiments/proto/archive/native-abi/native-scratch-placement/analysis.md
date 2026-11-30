# Native scratch-array placement with fixed code

Two fixed assembly functions fill/fold sixteen eight-byte words, `sum = sum * 33 ^ word`; caller supplies array-end pointer. Backedges: backward `jne`, or exit `je` plus backward `jmp`. Code/addresses fixed, loop heads aligned 64 bytes, short branches, 36/38-byte folds; no BPF text.

Page-aligned 8 KiB static buffer: starts at 1,024/3,968 plus shifts 0/1/7/8/15/16/56/63. First cohort stays inside 4 KiB; second ends at boundary for zero, crosses when shifted. Unaligned shifts split two words across 64-byte boundaries; second cohort splits one across 4 KiB. Aligned shifts split none. Virtual geometry, not measured translation-page size.

Clang/LLVM 18.1.3 static executable; one-vCPU KVM, host CPU, 2 GiB, canonical stock Linux 7.1.8 #10 (`2d3e88d9f`), AMD EPYC 7R12. Both boundary sides touched. Harness checks 1,024 unsigned inputs/case, sixteen words via byte-safe copies, outside bytes; 4,096 indirect calls/batch, input 255. 101 rounds rotate 32 cases/alternate baseline order; two warmup batches/address; zero shift compares same pointer. Task cycles include user/kernel, exclude hypervisor, subtract empty brackets; paired differences cancel brackets. Call/batch costs included, TSC separate.

**Result:** 32,768 input/content/boundary checks and 6,464 timed sums match. Extra cycles/call relative to zero shift; parentheses: middle half of 101 paired samples.

| Byte shift | Inside, `jne` | Inside, exit + jump | Boundary, `jne` (middle half) | Boundary, exit + jump (middle half) |
|---|---:|---:|---:|---:|
| 0 | -0.135 | +0.191 | +0.170 (-1.062 to +1.411) | -0.181 (-2.341 to +0.352) |
| 1 | -0.226 | +0.003 | +7.629 (+6.493 to +8.289) | +5.533 (+1.675 to +5.954) |
| 7 | +0.113 | +0.104 | +7.001 (+6.026 to +7.798) | +5.740 (+5.231 to +6.010) |
| 8 | +0.194 | -0.200 | +0.214 (-1.024 to +1.137) | +0.197 (-3.972 to +0.526) |
| 15 | +2.066 | +0.433 | +9.000 (+7.688 to +10.262) | +4.679 (+4.052 to +7.196) |
| 16 | +0.124 | +0.109 | -0.167 (-1.508 to +0.957) | -0.097 (-0.312 to +0.785) |
| 56 | -0.147 | -0.145 | +0.083 (-1.071 to +1.142) | -0.171 (-0.452 to +0.481) |
| 63 | +1.999 | -0.858 | +9.697 (+8.011 to +11.376) | +8.049 (+4.528 to +8.569) |

Aligned shifts 8/16/56 and same-pointer controls cross zero in both cohorts/forms. All unaligned boundary ranges positive: median penalties `jne` 7.001–9.697, exit/jump 4.679–8.049 cycles. Inside-cohort penalties smaller/inconsistent; only `jne` 15/63 positive.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Include access geometry in code-quality measurements | 0 | Native value/storage/timing controls above |

**Open:** no isolated cache/store-forwarding/translation mechanism, universal cost or source-layout justification. Scheduling/frequency/time effects uncontrolled. Static native storage differs from JIT per-CPU private storage: [resident JIT](../../performance/jit-load-placement/analysis.md) observed eight-byte-aligned frame operands, not resolved pointers. No causal explanation of its reversal or verifier-admission/product-change claim. [Existing lesson](../../../../../archive/lessons/px2-native-scratch-access-boundaries.md).

[Compressed raw](../../../../../results/proto-native-scratch-placement-20261010) (~1.9 MiB): identity/serial, 6,464 samples, addresses/geometry/spreads, frozen sources/relocations/executable/disassembly. Image read in place; no canonical copies. [Full report/reproduction/next question](../../../../../archive/history/2026-10-10-proto-native-scratch-placement-rounds.md). [Preservation audit](../../../../../results/docs-cleanup-native-scratch-placement-20261010.tar.gz).
