# Native call history — retained report

Commands retain their original repository working-directory context.

## Original README

# Prior native call history with fixed loop code and scratch

**Question:** Do calls through other targets immediately before a fixed native fill/fold loop change its measured cost, even with its instructions, address and scratch placement fixed?

**Setup:** One stock Linux 7.1.8 #10 KVM guest (canonical source `2d3e88d9f`), one host-model vCPU, 2 GiB, AMD EPYC 7R12; Clang/LLVM 18.1.3, static native executable. The measured function fills/folds sixteen eight-byte words (`sum = sum * 33 ^ word`). Its two loop heads are 64-byte aligned, with short backward `jne` branches and a 36-byte fold. Scratch is fixed at virtual offset 1,024 within a page-aligned array; every word is aligned and stays inside that 4 KiB region.

Before each measurement, 256 calls warm the measured function, followed by 256 calls either to itself or through a cyclic set of 1, 2, 8 or 64 other functions. Disassembly confirms all 65 loop bodies have identical 166-byte native instruction sequences. Other functions have the same arithmetic and scratch accesses, at distinct addresses spaced 192 bytes apart. All calls use one native assembly `jmp *%rdx` at the same address, reached from one C++ batch callsite. This is ordinary native code, with a native return address, not generated or copied BPF JIT text. The prior-target phase is outside timing. Both history choices touch the same sixteen scratch words.

Time brackets are `lfence; rdtsc` and `rdtscp; lfence`, with no counter-read syscall between history and timing. Results are elapsed **TSC ticks, not hardware CPU cycles**; batch setup, calls, accumulation and the result store are included. For batch lengths 1/16/4,096, 101 rounds rotate fifteen cases and alternate self/changed-history measurement order. A zero-other-target case compares identical histories. No empty-bracket subtraction: paired differences use identical brackets.

**Result:** All 66,560 varied unsigned input/word/guard-byte checks across 65 functions, 3,030 history sums and 3,030 timed sums matched the C++ oracle in KVM. Paired extra ticks for the *entire measured batch*, median (middle half of 101 pairs):

| Other targets in prior history | 1 call | 16 calls | 4,096 calls |
|---|---:|---:|---:|
| 0, identical-history control | 0 (-22 to 0) | 0 (0 to 22) | 0 (-1,628 to 3,256) |
| 1 | 0 (0 to 22) | 44 (22 to 66) | 44 (-3,234 to 748) |
| 2 | 0 (0 to 22) | 44 (22 to 66) | 44 (-3,234 to 3,322) |
| 8 | 0 (0 to 22) | 44 (22 to 44) | 44 (-3,234 to 3,300) |
| 64 | 22 (0 to 22) | 66 (44 to 88) | 2,288 (110 to 4,994) |

Self-history medians were 110–132 ticks for one call, 814 for sixteen, and 191,224 for 4,096. The sixteen-call penalties are 2.750 ticks/call for 1–8 other targets and 4.125 for 64. All recorded elapsed samples were multiples of 22 ticks; this observation does not identify the clock or hardware mechanism. One-call measurements cannot resolve a smaller penalty.

The long 64-target result is 0.559 extra ticks/call overall, with a broad spread. Its three consecutive trial groups had medians 1,738/2,332/1,331 extra ticks; the final group's middle half crossed zero (-1,562 to 4,972). The long identical-history control also had a broad spread. This is not a stable universal per-call price.

**What it teaches:** Prior target history changed the sixteen-call measurements while measured code and scratch stayed fixed. A long warm batch can obscure that difference. Retain prior-target sequences, batch length, paired order and identical-history controls in code-quality comparisons. This setup combines indirect-target history, loop-branch history, code-fetch state and temporal effects; it does not isolate a predictor or cache cause, explain the earlier resident JIT timing reversal, or establish BPF performance/admission. No product, kernel, verifier or JIT change. [Lesson](../lessons/px2-native-call-history.md).

**Raw:** [results/proto-native-call-history-20261010/](../../results/proto-native-call-history-20261010) (~1.6 MiB, compressed): compiler/build commands, frozen measurement sources, object/executable, relocation and linked disassembly, function addresses, KVM identity/serial, every timing sample and summary. The canonical image was read in place; no IR, BTF or image copy and no whole-image batch.

Reproduce from the repository root:

```sh
python3 experiments/proto/archive/performance/native-call-history/run.py --out results/proto-native-call-history-rerun
```

Next question: after a foreign-target history, how many calls to the measured function are needed before its short-batch difference disappears?
