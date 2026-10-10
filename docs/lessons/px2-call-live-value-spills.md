# Loop state consumed the preserved registers before all inputs fit

The [live-value call prototype](../../experiments/proto/call-live-values/README.md)
executed ten small programs in unchanged stock Linux KVM on 2026-10-10.
Callers with 0/2/4/8/16 input values needed after a call used 0/0/16/48/120
BPF stack bytes. Four inputs already spilled two values: the loop's index and
sum consumed two of the four preserved registers. At sixteen inputs, LLVM
kept the input address in another preserved register and spilled the sum,
giving fifteen slots rather than fourteen. No source local arrays existed.

Paired called-minus-inline costs were 4.073/4.992/6.999/6.195/9.989 hardware
cycles per iteration. All 1,010 timed batch sums matched the native arithmetic
oracle. Raw: `results/proto-call-live-values-shared-20261010/`, including stack
metadata, exact stock JIT bytes, samples and disassembly.

Estimating basic-block or component splitting from explicit input values alone
misses loop-carried state and retained addresses. Count actual live values and
inspect allocation. Inlining can change instruction scheduling as well as
remove calls; these complete-boundary timings do not isolate a cost per spill.
The largest case also used the stock private-stack mode described in the
[call-chain lesson](px2-private-stack-call-chains.md). No compiler or verifier
change is proposed; P2/P3/P6 remain in [design.md](../design.md).
