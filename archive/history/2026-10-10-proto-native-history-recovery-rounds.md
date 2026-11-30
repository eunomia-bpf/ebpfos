# Native history recovery — retained report

Commands retain their original repository working-directory context.

## Original README

# Recovery calls after foreign native target history

**Question:** How many calls to a fixed loop remove the short-batch timing difference after calls through other targets?

**Setup:** Follow-up to [native call history](../../experiments/proto/archive/performance/native-call-history/analysis.md), entirely native code. Stock canonical Linux 7.1.8 #10 (`2d3e88d9f`), one-vCPU KVM, host CPU, 2 GiB, AMD EPYC 7R12; Clang/LLVM 18.1.3 static executable. The measured function fills/folds sixteen eight-byte words, `sum = sum * 33 ^ word`. All 65 loop bodies have identical 166-byte instructions, short backward branches and 64-byte-aligned loop heads, at distinct addresses spaced 192 bytes apart. Scratch stays fixed and eight-byte aligned, at offset 1,024 within a page-aligned array. All phases reach one native assembly indirect jump from one C++ batch callsite.

Each sample first runs 256 calls to the measured function, then 256 either to itself or cyclically to 1/8/64 other functions, then 0/1/2/4/8/16/64/256 calls to the measured function. Those recovery calls are outside timing; the timed batch is always sixteen calls. All targets perform the same arithmetic and scratch accesses. Zero recovery still enters the batch wrapper and returns without calling a target, on both sides of the pair; this differs from the preceding prototype's protocol. Code addresses also differ between executables.

101 rounds rotate 32 cases and alternate self/foreign pair order. Zero foreign targets compares identical histories at every recovery length. Brackets: `lfence; rdtsc` and `rdtscp; lfence`, with no counter-read syscall between history and timing. Units are elapsed **TSC ticks, not hardware CPU cycles**. The timed batch includes setup, calls, accumulation and result store; paired differences use identical brackets without subtraction of an empty measurement.

**Result:** KVM matched 66,560 varied input/word/guard-byte checks, 6,464 history sums, 6,464 recovery sums (including empty batches) and 6,464 timed sums. Extra ticks for the entire sixteen-call batch, median (middle half of 101 pairs):

| Recovery calls | Identical-history control | 1 foreign target | 8 foreign targets | 64 foreign targets |
|---|---:|---:|---:|---:|
| 0 | 0 (-22 to 22) | 44 (22 to 66) | 44 (22 to 44) | 44 (44 to 66) |
| 1 | 0 (0 to 22) | 0 (-22 to 22) | 0 (-22 to 0) | 0 (0 to 22) |
| 2 | 0 (-22 to 22) | -22 (-44 to -22) | -22 (-44 to -22) | -22 (-44 to -22) |
| 4 | 0 (-22 to 22) | -22 (-44 to -22) | -22 (-44 to -22) | -22 (-44 to 0) |
| 8 | 0 (-22 to 22) | -22 (-44 to -22) | -22 (-44 to -22) | -22 (-22 to 0) |
| 16 | 0 (0 to 22) | -22 (-44 to -22) | -22 (-44 to -22) | -22 (-44 to -22) |
| 64 | 0 (-22 to 22) | -22 (-44 to -22) | -22 (-44 to -22) | -22 (-22 to -22) |
| 256 | 0 (0 to 22) | 0 (0 to 0) | 0 (0 to 22) | 0 (0 to 22) |

All elapsed samples were multiples of 22 ticks; this does not identify the clock mechanism. Self-history medians were 814 or 836 ticks (up to 858 on the foreign side after one recovery call). At zero recovery, the three consecutive trial groups had positive foreign-history medians in every target set. At 2–64 calls, their medians were all negative. At 256, group medians were zero except 64 targets in the final group (+11 ticks); all group middle halves included zero.

**What it teaches:** One call removed the positive median penalty in this setup, but subsequent lengths reversed the difference before it returned to zero at 256. There is no demonstrated monotonic recovery threshold or universal warmup count. Report recovery length and identical-history controls when comparing short code paths. The setup combines indirect-target and loop-branch histories, code-fetch state, wrapper control flow and temporal effects; it does not identify a predictor/cache cause, measure a BPF entry cost, explain the resident JIT reversal or admit any new kernel function. [Lesson](../lessons/px2-history-recovery-nonmonotonic.md).

**Raw:** [results/proto-native-history-recovery-20261010/](../../results/proto-native-history-recovery-20261010) (~1.7 MiB, compressed): exact measurement sources, compiler/build commands, native object/executable and disassembly, addresses, KVM identity/serial, every sample, pair spreads and trial groups. Canonical image read in place; no IR/BTF/image copy, product change or whole-image batch.

```sh
python3 experiments/proto/archive/performance/native-history-recovery/run.py --out results/proto-native-history-recovery-rerun
```

Next question: does the same history/recovery effect remain when calls to the measured function use a direct callsite instead of the shared indirect jump?
