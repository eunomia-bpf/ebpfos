# Native direct history — retained report

Commands retain their original repository working-directory context.

## Original README

# Direct inner calls after foreign native target history

**Question:** Does the history/recovery difference remain when the measured loop uses a direct inner call?

**Setup:** Stock canonical Linux 7.1.8 #10 (`2d3e88d9f`), one-vCPU KVM, host CPU, 2 GiB, AMD EPYC 7R12; Clang/LLVM 18.1.3 static native executable. One function fills/folds sixteen eight-byte words, `sum = sum * 33 ^ word`. Its 64 foreign copies have identical 166-byte instructions, aligned loop heads and short branches. All access the same aligned scratch at offset 1,024 within a page-aligned array.

Two 107-byte assembly batches match except relative address operands: one calls the measured function directly; the other calls `history_call`, whose native `jmp *%rdx` reaches it. Both load the target into RDX, preserve the same registers, and have 64-byte-aligned, 28-byte batch loops. Both have one outer function-pointer call per timed batch. Ordinary native code; no BPF JIT text.

Each sample warms 256 calls through its selected mode, then makes 256 calls through the shared indirect jump to self or cyclic sets of 1/8/64 foreign targets. Recovery is 0/1/2/16/256 calls through the selected mode, outside timing; zero enters the wrapper without a target call. The timed batch has sixteen calls, input 255. 101 rounds rotate forty cases and alternate self/foreign order; zero foreign targets compares identical histories. Brackets: `lfence; rdtsc` and `rdtscp; lfence`, no counter-read syscall after history. Elapsed **TSC ticks, not hardware CPU cycles**, including outer call, setup, accumulation and result store. Pairing is foreign versus self within each mode; modes are separate cases.

**Result:** KVM matched 66,560 varied input/word/guard-byte checks and 8,080 history, recovery and timed sums each. Extra ticks for the whole sixteen-call batch: median (middle half of 101 pairs).

| Inner call | Recovery calls | Identical-history control | 1 foreign target | 8 foreign targets | 64 foreign targets |
|---|---:|---:|---:|---:|---:|
| Direct | 0 | 0 (0 to 22) | 22 (0 to 22) | 0 (0 to 22) | 22 (0 to 44) |
| Direct | 1 | 0 (-22 to 22) | 22 (0 to 22) | 0 (-22 to 0) | 0 (-22 to 22) |
| Direct | 2 | 0 (0 to 0) | 0 (-22 to 22) | 0 (-22 to 22) | 0 (-22 to 22) |
| Indirect | 0 | 0 (-22 to 0) | 22 (22 to 44) | 22 (0 to 22) | 22 (22 to 44) |
| Indirect | 1 | 0 (-22 to 44) | 0 (0 to 22) | 0 (0 to 22) | 0 (0 to 22) |
| Indirect | 2 | 0 (-22 to 0) | 0 (0 to 22) | 0 (0 to 22) | 0 (0 to 22) |

At 16/256 recovery calls, all medians were zero and middle halves included zero. At two or more, all three consecutive trial-group medians were also zero. All elapsed samples were multiples of 22 ticks, with most absolute medians 814 or 836. Every direct paired middle half included zero; smaller effects remain unresolved. Indirect zero-recovery ranges for 1/64 targets were positive, with positive medians in each trial group.

**What it teaches:** The indirect short-batch effect survives removal of the timed C++ target-selection branch. Direct-path evidence is weaker at this granularity. The [earlier negative recovery differences](../../experiments/proto/archive/performance/native-history-recovery/analysis.md) did not recur even in indirect mode: batch instructions, addresses and execution window changed. Retain the full batch call structure. No isolated predictor/cache cause, individual jump price, universal recovery count or BPF admission/performance result. [Lesson](../lessons/px2-direct-history-batch-context.md).

**Raw:** [results/proto-native-direct-history-20261010/](../../results/proto-native-direct-history-20261010) (~1.7 MiB, compressed): frozen sources, builds, object/executable, full disassembly, read-only batch-byte comparison, addresses, KVM serial/identity, every sample and trial groups. Image read in place; no canonical copies, product changes or whole-image batch.

```sh
python3 experiments/proto/archive/performance/native-direct-history/run.py --out results/proto-native-direct-history-rerun
```

Next: can a caller's scalar bound reduce loop proof work at a BPF global call, or must it appear in the callee's instructions or contract?
