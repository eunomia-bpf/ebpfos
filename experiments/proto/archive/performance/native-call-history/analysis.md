# Prior native call history with fixed loop code and scratch

Stock Linux 7.1.8 #10 (`2d3e88d9f`), one-vCPU KVM, host CPU, 2 GiB, AMD EPYC 7R12; Clang/LLVM 18.1.3 static native executable. Fixed measured function fills/folds sixteen eight-byte words, `sum = sum * 33 ^ word`. Loop heads align 64 bytes, short backward `jne`, 36-byte fold. Scratch fixed at offset 1,024 in a page-aligned array; aligned words stay inside 4 KiB.

Warm measured function 256 calls; then 256 to itself or cyclically to 1/2/8/64 other functions. All 65 bodies have identical 166-byte instructions, same arithmetic/scratch, addresses spaced 192 bytes. One native `jmp *%rdx` from one C++ batch callsite; ordinary native return addresses, no BPF/JIT text. History phase untimed.

Brackets `lfence; rdtsc` / `rdtscp; lfence`, no intervening counter syscall. Elapsed **TSC ticks, not CPU cycles**; timed setup/calls/accumulation/store included. For 1/16/4,096-call batches, 101 rounds rotate fifteen cases/alternate pair order. Zero foreign targets compares identical histories; paired brackets, no empty-bracket subtraction.

**Result:** 66,560 varied unsigned input/word/guard checks, 3,030 history sums and 3,030 timed sums match C++ oracle. Extra ticks per entire batch; median (middle half):

| Other targets in prior history | 1 call | 16 calls | 4,096 calls |
|---|---:|---:|---:|
| 0, identical-history control | 0 (-22 to 0) | 0 (0 to 22) | 0 (-1,628 to 3,256) |
| 1 | 0 (0 to 22) | 44 (22 to 66) | 44 (-3,234 to 748) |
| 2 | 0 (0 to 22) | 44 (22 to 66) | 44 (-3,234 to 3,322) |
| 8 | 0 (0 to 22) | 44 (22 to 44) | 44 (-3,234 to 3,300) |
| 64 | 22 (0 to 22) | 66 (44 to 88) | 2,288 (110 to 4,994) |

Self medians: 110–132/814/191,224 ticks for 1/16/4,096 calls. Sixteen-call penalties: 2.750 ticks/call (1–8 targets), 4.125 (64). All elapsed samples multiples of 22; no clock-mechanism inference; smaller one-call penalties unresolved. Long 64-target median 0.559 ticks/call; trial-group medians 1,738/2,332/1,331 ticks, final middle half −1,562–4,972. Long identical-history control also broad: no universal price.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Retain target history, batch length and paired controls | 0 | Native value/storage/timing controls above |

**Open:** target history affects short batches; long warm batches can obscure it. Indirect-target/loop-branch history, fetch state and temporal effects mixed; no predictor/cache attribution, resident-JIT reversal explanation or BPF performance/admission. No product/kernel/verifier/JIT change. [Existing lesson](../../../../../archive/lessons/px2-native-call-history.md).

[Compressed raw](../../../../../results/proto-native-call-history-20261010) (~1.6 MiB): sources/build, object/executable, relocations/disassembly/addresses, KVM identity/serial, every sample/summary. Canonical image read in place; no input copies/full batch. [Full report/reproduction/next question](../../../../../archive/history/2026-10-10-proto-native-call-history-rounds.md). [Preservation audit](../../../../../results/docs-cleanup-native-call-history-20261010.tar.gz).
