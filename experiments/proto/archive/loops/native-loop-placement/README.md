# Native loop placement and backedge form

Native assembly fills/folds a 128-byte task-stack array, 16 iterations, `sum = sum * 33 ^ word`. Compare backward `jne` against exit `je` plus backward `jmp`, 16 offsets modulo 64; 32 functions. Fill loops stay 64-byte aligned; forward jumps skip padding. Uniform indirect calls/scratch path; no BPF/JIT execution.

Clang/LLVM 18.1.3; two one-vCPU KVM guests, `-cpu host`, 2 GiB, canonical stock Linux 7.1.8 #10 (`2d3e88d9f`); AMD EPYC 7R12. Images read in place. Each run: 32,768 matching inputs (including overflow), 3,232 matching batch sums. Warmup; 101 rounds rotate phases/alternate forms; 4,096 calls per batch, input 255. Task cycles exclude hypervisor and subtract empty brackets; paired differences cancel brackets. Call/batch overhead remains; TSC separate.

Corrected run: two-byte branches, 36/38-byte folds; addresses confirm phases. Cycles/call, paired middle-half ranges:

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

One-branch medians span 68.744–76.620; two-branch 70.250–81.961. Offset 28's extra jump starts at the 64-byte boundary. Ranges cross zero: no universal branch price/best alignment.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Use local branch targets for intended short encodings | 0 | Native value/batch checks above; encoding diagnostic |

Exported targets produced `R_X86_64_PLT32` relocations and retained six-byte conditional/five-byte unconditional branches after static linking (40/45-byte folds). Local `.L` targets fix encodings; exported aliases retain address reporting. [Existing assembler lesson](../../../../../archive/lessons/px2-exported-loop-branch-encoding.md). Initial wider/noisier run retained; separate guests do not isolate branch-width cost.

**Open:** placement affects this native loop but does not isolate the earlier 28.712-cycle BPF spread. Storage, context, encodings and windows differ; addresses change with phase; scheduling/frequency/predictor interference uncontrolled. Do not subtract these native timings from BPF. Scratch-offset effects unmeasured.

[Corrected raw](../../../../../results/proto-native-loop-placement-short-20261010) and [initial raw](../../../../../results/proto-native-loop-placement-20261010): compressed ~3.6 MiB, identity/serial, 6,464 samples, summaries, source, relocations, executable, addresses/disassembly; no canonical copies. [Full report/reproduction](../../../../../archive/history/2026-10-10-proto-native-loop-placement-rounds.md). [Preservation audit](../../../../../results/docs-cleanup-native-loop-placement-20261010.tar.gz).
