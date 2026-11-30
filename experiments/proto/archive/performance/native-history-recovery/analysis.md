# Recovery calls after foreign native target history

Follow-up to [prior history](../native-call-history/analysis.md). Stock Linux 7.1.8 #10 (`2d3e88d9f`), one-vCPU KVM, host CPU, 2 GiB, AMD EPYC 7R12; Clang/LLVM 18.1.3. 65 bodies: identical 166-byte instructions, short backward branches, 64-byte-aligned heads, addresses spaced 192 bytes. Sixteen words use `sum = sum * 33 ^ word`; fixed aligned scratch offset 1,024/page-aligned array. One native indirect jump/C++ batch callsite.

Each sample: 256 measured-function calls, 256 self or cyclic 1/8/64 foreign calls, then 0/1/2/4/8/16/64/256 measured-function recovery calls. Recovery untimed; timed batch sixteen calls. Targets share arithmetic/scratch. Zero recovery still enters/returns from empty wrapper on both sides; preceding prototype omitted that wrapper, and executable addresses differ.

101 rounds rotate 32 cases/alternate pairs; identical-history controls at every length. Brackets `lfence; rdtsc` / `rdtscp; lfence`, no counter syscall. **TSC ticks, not CPU cycles**; includes batch setup/calls/accumulation/store. Paired brackets, no empty subtraction.

**Result:** 66,560 input/word/guard checks and 6,464 each history/recovery/timed sums match, including empty batches. Extra ticks per entire sixteen-call batch, median (middle half):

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

Samples multiples of 22; mechanism unidentified. Self medians 814/836 ticks, up to 858 on foreign side after one recovery. Three trial groups: zero recovery positive for all target sets; 2–64 negative; 256 zero except final 64-target group +11, all group middle halves include zero.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Report recovery length and identical-history controls | 0 | Native value/storage/timing controls above |

**Open:** one call removed the positive median; further calls reversed it before zero at 256. No monotonic threshold/universal warmup count. Target/branch/fetch/wrapper/time effects mixed; no predictor/cache attribution, BPF entry cost, resident-JIT reversal explanation or kernel admission. [Existing lesson](../../../../../archive/lessons/px2-history-recovery-nonmonotonic.md).

[Compressed raw](../../../../../results/proto-native-history-recovery-20261010) (~1.7 MiB): sources/build, object/executable/disassembly/addresses, KVM identity/serial, samples/spreads/trial groups. Image read in place; no input copies/product change/full batch. [Full report/reproduction/next question](../../../../../archive/history/2026-10-10-proto-native-history-recovery-rounds.md). [Preservation audit](../../../../../results/docs-cleanup-native-history-recovery-20261010.tar.gz).
