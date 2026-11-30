# Native scratch placement — retained report

Commands retain their original repository working-directory context.

## Original README

# Native scratch-array placement with fixed code

**Question.** Does changing only the scratch-array address change a native
loop's cycle cost, with branch form and code placement fixed?

**Setup.** A follow-up to [native loop placement](../../experiments/proto/archive/loops/native-loop-placement/analysis.md).
Two fixed assembly functions fill and fold sixteen eight-byte words through
`sum = sum * 33 ^ word`. The caller supplies the array-end pointer. The fold
backedge is either one backward `jne`, or an exit `je` plus backward `jmp`.
Each function's code/addresses stay fixed; both loop heads align to 64 bytes,
with local short branches and fold text sizes 36/38 bytes. No BPF text is used.

A page-aligned 8 KiB static buffer supplies array starts at offsets
1,024 or 3,968, plus shifts 0, 1, 7, 8, 15, 16, 56 and 63. The first cohort
stays within one 4 KiB interval; the second ends at its boundary when shift
is zero, and crosses it when shifted. Unaligned shifts split two of the
sixteen word accesses across 64-byte boundaries; in the boundary cohort,
one also crosses a 4 KiB boundary. Eight-byte-aligned shifts split no word.
These describe virtual address geometry, not measured translation-page size.

The C++ harness checks 1,024 varied unsigned inputs per case, all sixteen
stored words using byte-safe copies, and the bytes immediately outside the
array. One common batch function makes 4,096 native indirect calls on input
255. Across 101 rounds it rotates the 32 cases and alternates shifted/baseline
order, warming each measured address with two batches. Every timed sum is
checked. Shift zero compares the same pointer twice as a timing control.
Hardware task cycles include user/kernel time, exclude the hypervisor and
subtract an empty measurement bracket. Paired differences cancel the bracket;
TSC ticks remain separate. Totals include the common call and batch-loop costs.

Clang/LLVM 18.1.3, native static executable; real one-vCPU KVM, `-cpu host`,
2 GiB, canonical stock Linux 7.1.8 #10 (source `2d3e88d9f`, image read in place),
AMD EPYC 7R12 host. Both sides of the boundary are touched before timing.

**Result (2026-10-10).** All 32,768 input/content/boundary-byte checks and all
6,464 timed sums matched. Paired extra hardware cycles per call relative to
shift zero; parentheses give the middle half of the 101 paired samples:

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

All aligned shifts (8, 16, 56) and same-pointer controls had middle-half
ranges crossing zero in both cohorts/forms. All four unaligned shifts had
positive boundary-cohort ranges: median penalties 7.001–9.697 cycles for
`jne`, 4.679–8.049 for exit/jump. The within-page penalties were smaller
and inconsistent across forms; only `jne` shifts 15/63 had positive ranges.

**What it teaches.** The same emitted instructions can have different costs
on valid addresses. Access width, alignment and boundary crossing belong in
code-quality measurements alongside instruction/stack counts. This small
control does not isolate cache, store-forwarding or translation mechanisms,
prove a universal boundary cost, or justify changing source data layout.
Host scheduling/frequency and temporal effects remain uncontrolled.

This is static native storage, not the stock JIT's per-CPU private storage.
The earlier [resident-JIT control](../../experiments/proto/archive/performance/jit-load-placement/analysis.md) recorded
8-byte-aligned private-frame address operands; it did not observe the resolved
per-CPU pointers. No causal explanation of its timing reversal follows here.
There is no stock-verifier admission claim or product compiler change.

**Raw path.** `results/proto-native-scratch-placement-20261010/` (about 1.9 MiB,
compressed): KVM serial/CPU identity, 6,464 timing samples, observed data/code
addresses, geometry, paired spreads, frozen sources, object relocations,
linked executable and disassembly. Canonical inputs were not copied.

```sh
python3 experiments/proto/archive/native-abi/native-scratch-placement/run.py --out results/proto-native-scratch-placement-NEW
```

Next question: do branch-prediction histories from other component entries
change the cost of an otherwise fixed native loop and aligned scratch array?
