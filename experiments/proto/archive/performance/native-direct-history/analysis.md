# Direct inner calls after foreign native target history

Stock Linux 7.1.8 #10 (`2d3e88d9f`), one-vCPU KVM, host CPU, 2 GiB, AMD EPYC 7R12; Clang/LLVM 18.1.3 static native executable. Measured fill/fold: sixteen eight-byte words, `sum = sum * 33 ^ word`; 64 foreign copies have identical 166-byte instructions, aligned loop heads/short branches. Shared aligned scratch at offset 1,024/page-aligned array.

Two 107-byte assembly batches match except relative operands: direct measured call versus `history_call`/`jmp *%rdx`. Same RDX target/register preservation, 64-byte-aligned 28-byte loops; one outer indirect call/batch. Native code, no BPF/JIT text.

Warm 256 calls/selected mode; then 256 indirect self or cyclic 1/8/64 foreign calls. Recovery 0/1/2/16/256 untimed selected-mode calls; zero enters empty wrapper. Timed batch sixteen calls, input 255. 101 rounds rotate forty cases/alternate pairs; identical histories control. `lfence; rdtsc` / `rdtscp; lfence`, no intervening counter syscall. **TSC ticks, not CPU cycles**; outer call/setup/accumulation/store included. Pairs compare foreign/self within each mode, not modes against each other.

**Result:** 66,560 input/word/guard checks and 8,080 each history/recovery/timed sums match. Extra ticks/entire sixteen-call batch; median (middle half):

| Inner call | Recovery calls | Identical-history control | 1 foreign target | 8 foreign targets | 64 foreign targets |
|---|---:|---:|---:|---:|---:|
| Direct | 0 | 0 (0 to 22) | 22 (0 to 22) | 0 (0 to 22) | 22 (0 to 44) |
| Direct | 1 | 0 (-22 to 22) | 22 (0 to 22) | 0 (-22 to 0) | 0 (-22 to 22) |
| Direct | 2 | 0 (0 to 0) | 0 (-22 to 22) | 0 (-22 to 22) | 0 (-22 to 22) |
| Indirect | 0 | 0 (-22 to 0) | 22 (22 to 44) | 22 (0 to 22) | 22 (22 to 44) |
| Indirect | 1 | 0 (-22 to 44) | 0 (0 to 22) | 0 (0 to 22) | 0 (0 to 22) |
| Indirect | 2 | 0 (-22 to 0) | 0 (0 to 22) | 0 (0 to 22) | 0 (0 to 22) |

At 16/256 recovery, medians zero/middle halves include zero; at ≥2 all three trial-group medians zero. Samples multiples of 22, most absolute medians 814/836. All direct middle halves include zero; smaller effects unresolved. Indirect zero-recovery 1/64-target ranges and every trial-group median positive.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Retain full batch call structure in timing comparisons | 0 | Native value/storage/timing checks above |

**Open:** indirect effect survives removing timed C++ target-selection branch; direct evidence weaker. [Earlier negative recovery differences](../native-history-recovery/analysis.md) did not recur: batch instructions/addresses/window changed. No predictor/cache attribution, individual jump price, universal recovery count or BPF admission/performance. [Existing lesson](../../../../../archive/lessons/px2-direct-history-batch-context.md).

[Compressed raw](../../../../../results/proto-native-direct-history-20261010) (~1.7 MiB): frozen sources/builds, object/executable/disassembly, batch-byte comparison, addresses, KVM serial/identity, all samples/groups. Image read in place; no canonical copies/product changes/full batch. [Full report/reproduction/next question](../../../../../archive/history/2026-10-10-proto-native-direct-history-rounds.md). [Preservation audit](../../../../../results/docs-cleanup-native-direct-history-20261010.tar.gz).
