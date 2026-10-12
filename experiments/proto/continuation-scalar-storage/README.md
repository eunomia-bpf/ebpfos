# Store carried scalars at their source widths

Question: can a saved parser loop use the original scalar widths instead of
one eight-byte cell per value, while preserving repeated calls and resumptions?

Setup: a C++ LLVM transformation lays out the 27 carried values of the real
Linux parser at their original widths, with natural alignment. Keep the seven
header words, pointers, caller-local objects and source operations unchanged.
Compare wide/compact records with one/sixteen steps per entry. Execute native
Linux separately in KVM, then run each compiled form on 62 inputs forward and
backward while retaining child storage.

Result: all four forms admit with unchanged limits; all 496 comparisons match
native returns, outputs and ordered source effects. The loop record shrinks
272→232 bytes and the complete saved call 536→496 bytes. Loaded programs lose
22 BPF instructions and 135 JIT bytes. Verifier work falls
819/917→792/890 instructions. All 20,428 entry checks pass.

What it teaches: compiler-private transport can use a value's original width
if reloads reconstruct the original IR value before its source uses. This
changes no source temporary width, arithmetic, range check or output store.
Typed pointer storage, escaping state and concurrent entry remain outside
this measurement.

[Analysis](analysis.md), [measurements](measurements.csv),
[field layout](scalar-storage.csv), [execution](execution.csv),
[cases](cases.csv), [attempts](attempts.csv).
Raw: `results/proto-continuation-scalar-storage-20261012-{01,02,03}/`.

```sh
python3 experiments/proto/continuation-scalar-storage/run.py --out results/proto-scalar-repeat
python3 experiments/proto/continuation-scalar-storage/extract.py --raw results/proto-scalar-repeat
```

This closes the saved-storage series. The next question is loop splitting of
WK's real `copy_from_kernel_nofault` hub, preserving its source fault effects
and execution context, for V's compiler rule.
